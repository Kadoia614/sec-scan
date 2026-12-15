"""Admin endpoints for the full-system backup/restore engine.

GET  /api/backup/sections/        list selectable sections
POST /api/backup/export/          {sections:[...]} -> streams a .tar.gz
POST /api/backup/import/plan/      multipart file -> {token, report}  (dry run)
POST /api/backup/import/apply/     {token, sections:[...]} -> summary

See services/backup/ and repo CLAUDE.md.
"""

import logging
import os
import threading
import time
import uuid

from django.conf import settings
from django.db import close_old_connections
from django.http import FileResponse
from django.utils import timezone

from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from secmatrix.decorators import require_scope
from secmatrix.models import BackupArchive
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


class BackupSectionsView(APIView):
    """List the sections that can be exported/imported. Admin only."""
    permission_classes = [IsAuthenticated]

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


class BackupExportView(APIView):
    """Start a background backup of the selected sections. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Iniciar geração de backup (em background)")
    @require_scope(required_scope="admin")
    def post(self, request):
        sections = _clean_sections(request.data.get("sections"))
        if not sections:
            return Response({"detail": "Selecione ao menos uma seção."},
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
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Listar backups gerados")
    @require_scope(required_scope="admin")
    def get(self, request):
        qs = BackupArchive.objects.filter(enabled=True).select_related("created_by")[:100]
        return Response({"archives": [_archive_dict(a) for a in qs]})


class BackupArchiveDownloadView(APIView):
    """Download a completed backup bundle. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Baixar backup gerado")
    @require_scope(required_scope="admin")
    def get(self, request, pk):
        try:
            a = BackupArchive.objects.get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": "Backup não encontrado."},
                            status=status.HTTP_404_NOT_FOUND)
        if a.status != "completed" or not os.path.isfile(a.file_path()):
            return Response({"detail": "Backup indisponível."},
                            status=status.HTTP_409_CONFLICT)
        return FileResponse(open(a.file_path(), "rb"), as_attachment=True,
                            filename=a.filename or f"{a.id}.tar.gz",
                            content_type="application/gzip")


class BackupArchiveDeleteView(APIView):
    """Delete a generated backup (file + record). Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Excluir backup gerado")
    @require_scope(required_scope="admin")
    def delete(self, request, pk):
        try:
            a = BackupArchive.objects.get(pk=pk, enabled=True)
        except BackupArchive.DoesNotExist:
            return Response({"detail": "Backup não encontrado."},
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
    """Upload a backup and get a conflict report (dry run). Admin only."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(summary="Analisar backup (prévia de conflitos)")
    @require_scope(required_scope="admin")
    def post(self, request):
        _sweep_tmp()
        f = request.FILES.get("file")
        if not f:
            return Response({"detail": "Envie o arquivo de backup (.tar.gz)."},
                            status=status.HTTP_400_BAD_REQUEST)
        token = uuid.uuid4().hex
        path = os.path.join(_tmp_dir(), f"import-{token}.tar.gz")
        with open(path, "wb") as out:
            for chunk in f.chunks():
                out.write(chunk)
        try:
            manifest = backup.read_manifest(path)
            available = _clean_sections(manifest.get("sections"))
            plan = backup.plan_import(path, available)
        except Exception:
            logger.exception("Falha ao analisar backup")
            if os.path.exists(path):
                os.remove(path)
            return Response({"detail": "Arquivo de backup inválido ou corrompido."},
                            status=status.HTTP_400_BAD_REQUEST)
        plan["token"] = token
        plan["available_sections"] = available
        return Response(plan)


class BackupImportApplyView(APIView):
    """Apply a previously uploaded backup. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Aplicar restauração de backup")
    @require_scope(required_scope="admin")
    def post(self, request):
        _sweep_tmp()
        token = (request.data.get("token") or "").strip()
        sections = _clean_sections(request.data.get("sections"))
        if not token or not sections:
            return Response({"detail": "Token e seções são obrigatórios."},
                            status=status.HTTP_400_BAD_REQUEST)
        # Guard against path traversal in the token.
        if not token.isalnum():
            return Response({"detail": "Token inválido."},
                            status=status.HTTP_400_BAD_REQUEST)
        path = os.path.join(_tmp_dir(), f"import-{token}.tar.gz")
        if not os.path.isfile(path):
            return Response({"detail": "Backup expirado. Envie o arquivo novamente."},
                            status=status.HTTP_410_GONE)
        try:
            summary = backup.apply_import(path, sections)
        except Exception:
            logger.exception("Falha ao aplicar backup")
            return Response({"detail": "Falha ao aplicar o backup."},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
        return Response(summary)
