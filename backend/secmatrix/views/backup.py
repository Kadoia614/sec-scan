"""Admin endpoints for the full-system backup/restore engine.

GET  /api/backup/sections/        list selectable sections
POST /api/backup/export/          {sections:[...]} -> streams a .tar.gz
POST /api/backup/import/plan/      multipart file -> {token, report}  (dry run)
POST /api/backup/import/apply/     {token, sections:[...]} -> summary

See services/backup/ and repo CLAUDE.md.
"""

import json
import logging
import os
import threading
import time
import uuid

from urllib.parse import quote

from django.conf import settings
from django.db import close_old_connections
from django.http import FileResponse, HttpResponse
from django.utils import timezone

from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from secmatrix.decorators import require_scope
from secmatrix.i18n import tr
from secmatrix.permissions import DenyPatToken
from secmatrix.models import BackupArchive, DownloadToken, Pentest
from secmatrix.services import backup
from secmatrix.services.backup import spec

logger = logging.getLogger(__name__)

_TMP_SUBDIR = "backup_tmp"
_TMP_TTL_SECONDS = 60 * 60  # 1h


def _tmp_dir():
    path = os.path.join(str(settings.DATA_DIR), _TMP_SUBDIR)
    os.makedirs(path, exist_ok=True)
    return path


def _sweep_tmp():
    """Best-effort removal of stale temp bundles."""
    try:
        now = time.time()
        d = _tmp_dir()
        for name in os.listdir(d):
            p = os.path.join(d, name)
            if os.path.isfile(p) and now - os.path.getmtime(p) > _TMP_TTL_SECONDS:
                try:
                    os.remove(p)
                except OSError:
                    pass
    except OSError:
        pass


def _clean_sections(raw):
    valid = {s["key"] for s in spec.SECTIONS}
    return [s for s in (raw or []) if s in valid]


# --------------------------------------------------------------------------- #
# Async import (analyse + apply) — large bundles must not block the request.
# Job state is kept in JSON sidecar files next to the uploaded bundle in the
# temp dir (no extra model), swept together with the bundle after the TTL.
# --------------------------------------------------------------------------- #

def _status_path(token, phase):
    return os.path.join(_tmp_dir(), f"import-{token}.{phase}.json")


def _write_status(token, phase, data):
    """Atomically write the job status so a concurrent poll never sees half a file."""
    p = _status_path(token, phase)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, p)


def _read_status(token, phase):
    try:
        with open(_status_path(token, phase), "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _run_plan_async(token, path):
    """Analyse an uploaded bundle in a background thread; write the plan status."""
    close_old_connections()
    try:
        manifest = backup.read_manifest(path)
        available = _clean_sections(manifest.get("sections"))
        plan = backup.plan_import(
            path, available,
            progress=lambda stage: _write_status(
                token, "plan", {"status": "running", "stage": stage}),
        )
        plan["token"] = token
        plan["available_sections"] = available
        _write_status(token, "plan", {"status": "completed", "plan": plan})
    except Exception:
        logger.exception("Falha ao analisar backup em background")
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass
        _write_status(token, "plan", {
            "status": "failed",
            "error": "Arquivo de backup inválido ou corrompido."})
    finally:
        close_old_connections()


def _run_apply_async(token, path, sections):
    """Apply a restore in a background thread; write the apply status."""
    close_old_connections()
    try:
        summary = backup.apply_import(
            path, sections,
            progress=lambda stage: _write_status(
                token, "apply", {"status": "running", "stage": stage}),
        )
        _write_status(token, "apply", {"status": "completed", "summary": summary})
    except Exception:
        logger.exception("Falha ao aplicar backup em background")
        _write_status(token, "apply", {
            "status": "failed", "error": "Falha ao aplicar o backup."})
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
        close_old_connections()


class BackupSectionsView(APIView):
    """List the sections that can be exported/imported. Admin only."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Listar seções de backup")
    @require_scope(required_scope="admin")
    def get(self, request):
        return Response({"sections": [
            {k: s.get(k) for k in ("key", "label", "description", "sensitive")}
            for s in spec.SECTIONS
        ]})


def _archive_dict(a):
    m = a.manifest or {}
    return {
        "id": str(a.id),
        "kind": a.kind,
        "pentest": str(a.pentest_id) if a.pentest_id else None,
        "pentest_name": (m.get("pentest") or {}).get("name", ""),
        "status": a.status,
        "sections": a.sections,
        "filename": a.filename,
        "size_bytes": a.size_bytes,
        "created": a.created,
        "created_by": a.created_by.email if a.created_by else None,
        "error": a.error,
        "system_version": m.get("system_version", ""),
        "includes_secrets": bool(m.get("includes_secrets")),
    }


def _run_backup_async(archive_id):
    """Generate the bundle in a background thread, updating the archive row."""
    close_old_connections()
    try:
        archive = BackupArchive.objects.get(pk=archive_id)
        archive.status = "running"
        archive.save(update_fields=["status", "updated"])
        manifest = backup.export_bundle(archive.sections, archive.file_path())
        archive.manifest = manifest
        archive.size_bytes = os.path.getsize(archive.file_path())
        archive.status = "completed"
        archive.save(update_fields=["manifest", "size_bytes", "status", "updated"])
    except Exception as e:
        logger.exception("Falha ao gerar backup em background")
        try:
            archive = BackupArchive.objects.get(pk=archive_id)
            archive.status = "failed"
            archive.error = str(e)[:2000]
            archive.save(update_fields=["status", "error", "updated"])
        except Exception:
            pass
    finally:
        close_old_connections()


def _run_pentest_export_async(archive_id):
    """Generate a scoped per-pentest bundle in a background thread."""
    close_old_connections()
    try:
        archive = BackupArchive.objects.select_related("pentest__company").get(pk=archive_id)
        archive.status = "running"
        archive.save(update_fields=["status", "updated"])
        if archive.pentest is None:
            raise ValueError("Teste não encontrado para exportação.")
        manifest = backup.export_pentest_bundle(archive.pentest, archive.file_path())
        archive.manifest = manifest
        archive.size_bytes = os.path.getsize(archive.file_path())
        archive.status = "completed"
        archive.save(update_fields=["manifest", "size_bytes", "status", "updated"])
    except Exception as e:
        logger.exception("Falha ao exportar teste em background")
        try:
            archive = BackupArchive.objects.get(pk=archive_id)
            archive.status = "failed"
            archive.error = str(e)[:2000]
            archive.save(update_fields=["status", "error", "updated"])
        except Exception:
            pass
    finally:
        close_old_connections()


class PentestExportView(APIView):
    """Start / list scoped per-pentest exports. Super-admin + interactive only.

    A scoped export reuses the backup engine but covers only one pentest (its
    company, content, report theme, PPTX templates and generated reports), so a
    single report can be shared between teams and re-imported to summarise the
    work in one place. Because it is built on the backup engine, it carries the
    same guard as full backup (Rule 4): system admins, interactive session only
    (DenyPatToken), never via a PAT/API token or MCP."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Listar exportações de um teste")
    @require_scope(required_scope="admin")
    def get(self, request, pk):
        qs = (BackupArchive.objects
              .filter(enabled=True, kind="pentest", pentest_id=pk)
              .select_related("created_by")[:50])
        return Response({"archives": [_archive_dict(a) for a in qs]})

    @extend_schema(summary="Iniciar exportação de um teste (em background)")
    @require_scope(required_scope="admin")
    def post(self, request, pk):
        try:
            pentest = Pentest.objects.select_related("company").get(pk=pk)
        except Pentest.DoesNotExist:
            return Response({"detail": tr(request, 'pentest.notFound')},
                            status=status.HTTP_404_NOT_FOUND)
        stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")
        slug = "".join(c for c in (pentest.name or "teste")
                       if c.isalnum() or c in "-_")[:40] or "teste"
        archive = BackupArchive.objects.create(
            created_by=request.user,
            kind="pentest",
            pentest=pentest,
            sections=["users", "themes", "pptx_templates", "companies", "settings", "tests"],
            status="pending",
            filename=f"secmatrix-export-{slug}-{stamp}.tar.gz",
        )
        threading.Thread(
            target=_run_pentest_export_async, args=(archive.id,), daemon=True,
        ).start()
        return Response(_archive_dict(archive), status=status.HTTP_201_CREATED)


class BackupExportView(APIView):
    """Start a background backup of the selected sections. Admin only."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Iniciar geração de backup (em background)")
    @require_scope(required_scope="admin")
    def post(self, request):
        sections = _clean_sections(request.data.get("sections"))
        if not sections:
            return Response({"detail": tr(request, 'backup.selectSection')},
                            status=status.HTTP_400_BAD_REQUEST)
        stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")
        archive = BackupArchive.objects.create(
            created_by=request.user,
            sections=sections,
            status="pending",
            filename=f"secmatrix-backup-{stamp}.tar.gz",
        )
        threading.Thread(
            target=_run_backup_async, args=(archive.id,), daemon=True,
        ).start()
        return Response(_archive_dict(archive), status=status.HTTP_201_CREATED)


class BackupArchiveListView(APIView):
    """List generated backups, most recent first. Admin only."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Listar backups gerados")
    @require_scope(required_scope="admin")
    def get(self, request):
        # Both full backups and per-pentest exports show here (most recent first);
        # the UI distinguishes them by `kind` / `pentest_name`.
        qs = (BackupArchive.objects
              .filter(enabled=True)
              .select_related("created_by")[:100])
        return Response({"archives": [_archive_dict(a) for a in qs]})


def _stream_archive(archive):
    """Return a streaming download response for a backup bundle.

    Backups can be several GB, so in production we hand the file to nginx via
    X-Accel-Redirect: the uwsgi worker returns immediately (empty body) and
    nginx streams the file straight off disk, never buffering it in Python, the
    worker, or the browser. Enabled by BACKUP_X_ACCEL (set in the Docker image,
    where nginx mounts the backups dir at BACKUP_X_ACCEL_LOCATION). Without it
    (e.g. `manage.py runserver` in dev) we fall back to a chunked FileResponse,
    which also streams and never loads the whole file into memory.
    """
    filename = archive.filename or f"{archive.id}.tar.gz"
    disposition = f"attachment; filename*=UTF-8''{quote(filename)}"

    if getattr(settings, "BACKUP_X_ACCEL", False):
        location = settings.BACKUP_X_ACCEL_LOCATION.rstrip("/")
        resp = HttpResponse(content_type="application/gzip")
        resp["X-Accel-Redirect"] = f"{location}/{archive.id}.tar.gz"
        resp["Content-Disposition"] = disposition
        try:
            resp["Content-Length"] = str(os.path.getsize(archive.file_path()))
        except OSError:
            pass
        return resp

    resp = FileResponse(open(archive.file_path(), "rb"),
                        content_type="application/gzip")
    resp["Content-Disposition"] = disposition
    return resp


class BackupArchiveDownloadTokenView(APIView):
    """Mint a short-lived single-use token to download a backup. Admin only.

    The browser then downloads natively from BackupDownloadView (no auth header
    needed, no front-end buffering). Access is enforced here, when minting."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Gerar token de download de backup")
    @require_scope(required_scope="admin")
    def post(self, request, pk):
        try:
            a = BackupArchive.objects.get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": tr(request, 'backup.notFound')},
                            status=status.HTTP_404_NOT_FOUND)
        if a.status != "completed" or not os.path.isfile(a.file_path()):
            return Response({"detail": tr(request, 'backup.unavailable')},
                            status=status.HTTP_409_CONFLICT)
        tok = DownloadToken.create_for_archive(user=request.user, archive=a)
        return Response({"token": tok.token})


class BackupDownloadView(APIView):
    """Stream a backup bundle natively using a single-use token (no buffering).

    Public (token-authenticated) so the browser can download it directly via a
    plain navigation; the access check happened when the token was minted."""
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(summary="Baixar backup via token de uso único")
    def get(self, request):
        token_str = request.query_params.get("token")
        if not token_str:
            return Response({"detail": tr(request, 'token.notProvided')},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            tok = DownloadToken.objects.select_related("archive").get(token=token_str)
        except DownloadToken.DoesNotExist:
            return Response({"detail": tr(request, 'token.invalid')},
                            status=status.HTTP_403_FORBIDDEN)
        if not tok.is_valid() or tok.archive_id is None:
            return Response({"detail": tr(request, 'token.expiredOrUsed')},
                            status=status.HTTP_403_FORBIDDEN)

        tok.uses = (tok.uses or 0) + 1
        tok.used = tok.uses >= tok.max_uses
        tok.save(update_fields=["uses", "used"])

        a = tok.archive
        if not a or not a.enabled or a.status != "completed" or not os.path.isfile(a.file_path()):
            return Response({"detail": tr(request, 'backup.unavailable')},
                            status=status.HTTP_409_CONFLICT)
        return _stream_archive(a)


class BackupArchiveDownloadView(APIView):
    """Download a completed backup bundle via Bearer auth (API/programmatic).

    The admin UI uses the token + native-download flow instead
    (BackupArchiveDownloadTokenView → BackupDownloadView)."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Baixar backup gerado")
    @require_scope(required_scope="admin")
    def get(self, request, pk):
        try:
            a = BackupArchive.objects.get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": tr(request, 'backup.notFound')},
                            status=status.HTTP_404_NOT_FOUND)
        if a.status != "completed" or not os.path.isfile(a.file_path()):
            return Response({"detail": tr(request, 'backup.unavailable')},
                            status=status.HTTP_409_CONFLICT)
        return _stream_archive(a)


class BackupArchiveDeleteView(APIView):
    """Retrieve status of / delete a generated bundle. Admin only."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Status de um bundle gerado")
    @require_scope(required_scope="admin")
    def get(self, request, pk):
        try:
            a = BackupArchive.objects.select_related("created_by").get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": tr(request, 'backup.bundleNotFound')},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(_archive_dict(a))

    @extend_schema(summary="Excluir backup gerado")
    @require_scope(required_scope="admin")
    def delete(self, request, pk):
        try:
            a = BackupArchive.objects.get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": tr(request, 'backup.notFound')},
                            status=status.HTTP_404_NOT_FOUND)
        try:
            p = a.file_path()
            if os.path.isfile(p):
                os.remove(p)
        except OSError:
            pass
        a.enabled = False
        a.save(update_fields=["enabled", "updated"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class BackupImportPlanView(APIView):
    """Upload a backup and start an async dry-run analysis. Admin only.

    Returns a token immediately; poll BackupImportStatusView (phase=plan) for the
    conflict report. Large bundles would otherwise block the request past the
    proxy/worker timeout."""
    permission_classes = [IsAuthenticated, DenyPatToken]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(summary="Analisar backup (prévia de conflitos, assíncrono)")
    @require_scope(required_scope="admin")
    def post(self, request):
        _sweep_tmp()
        f = request.FILES.get("file")
        if not f:
            return Response({"detail": tr(request, 'backup.sendFile')},
                            status=status.HTTP_400_BAD_REQUEST)
        token = uuid.uuid4().hex
        path = os.path.join(_tmp_dir(), f"import-{token}.tar.gz")
        with open(path, "wb") as out:
            for chunk in f.chunks():
                out.write(chunk)
        _write_status(token, "plan", {"status": "running"})
        threading.Thread(
            target=_run_plan_async, args=(token, path), daemon=True,
        ).start()
        return Response({"token": token, "status": "running"},
                        status=status.HTTP_202_ACCEPTED)


class BackupImportApplyView(APIView):
    """Start an async restore of a previously uploaded backup. Admin only.

    Returns immediately with status=running; poll BackupImportStatusView
    (phase=apply) for the summary."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Aplicar restauração de backup (assíncrono)")
    @require_scope(required_scope="admin")
    def post(self, request):
        _sweep_tmp()
        token = (request.data.get("token") or "").strip()
        sections = _clean_sections(request.data.get("sections"))
        if not token or not sections:
            return Response({"detail": tr(request, 'backup.tokenAndSectionsRequired')},
                            status=status.HTTP_400_BAD_REQUEST)
        # Guard against path traversal in the token.
        if not token.isalnum():
            return Response({"detail": tr(request, 'token.invalid')},
                            status=status.HTTP_400_BAD_REQUEST)
        path = os.path.join(_tmp_dir(), f"import-{token}.tar.gz")
        if not os.path.isfile(path):
            return Response({"detail": tr(request, 'backup.expired')},
                            status=status.HTTP_410_GONE)
        # Re-check hard blockers server-side (never trust the client preview):
        # e.g. a scoped bundle with no frameworks into an install that has none.
        try:
            blockers = backup.import_blockers(backup.read_manifest(path))
        except Exception:
            logger.exception("Falha ao reavaliar restrições de importação")
            blockers = []
        if blockers:
            return Response(
                {"detail": blockers[0]["message"], "blockers": blockers},
                status=status.HTTP_409_CONFLICT)
        _write_status(token, "apply", {"status": "running"})
        threading.Thread(
            target=_run_apply_async, args=(token, path, sections), daemon=True,
        ).start()
        return Response({"status": "running"}, status=status.HTTP_202_ACCEPTED)


class BackupImportStatusView(APIView):
    """Poll the status of an async import analysis (phase=plan) or restore
    (phase=apply). Admin only."""
    permission_classes = [IsAuthenticated, DenyPatToken]

    @extend_schema(summary="Status da análise/restauração de backup")
    @require_scope(required_scope="admin")
    def get(self, request):
        token = (request.query_params.get("token") or "").strip()
        phase = (request.query_params.get("phase") or "plan").strip()
        if not token.isalnum() or phase not in ("plan", "apply"):
            return Response({"detail": tr(request, 'backup.invalidParams')},
                            status=status.HTTP_400_BAD_REQUEST)
        data = _read_status(token, phase)
        if data is None:
            return Response({"status": "unknown"},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(data)
