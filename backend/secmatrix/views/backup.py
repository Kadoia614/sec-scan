"""Admin endpoints for the full-system backup/restore engine.

GET  /api/backup/sections/        list selectable sections
POST /api/backup/export/          {sections:[...]} -> streams a .tar.gz
POST /api/backup/import/plan/      multipart file -> {token, report}  (dry run)
POST /api/backup/import/apply/     {token, sections:[...]} -> summary

See services/backup/ and repo CLAUDE.md.
"""

import logging
import os
import time
import uuid

from django.conf import settings
from django.http import FileResponse
from django.utils import timezone

from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from secmatrix.decorators import require_scope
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


class BackupExportView(APIView):
    """Build and stream a .tar.gz backup of the selected sections. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Exportar backup (.tar.gz)")
    @require_scope(required_scope="admin")
    def post(self, request):
        _sweep_tmp()
        sections = _clean_sections(request.data.get("sections"))
        if not sections:
            return Response({"detail": "Selecione ao menos uma seção."},
                            status=status.HTTP_400_BAD_REQUEST)
        stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")
        fname = f"secmatrix-backup-{stamp}.tar.gz"
        out_path = os.path.join(_tmp_dir(), f"export-{uuid.uuid4().hex}.tar.gz")
        try:
            backup.export_bundle(sections, out_path)
        except Exception:
            logger.exception("Falha ao gerar backup")
            if os.path.exists(out_path):
                os.remove(out_path)
            return Response({"detail": "Falha ao gerar o backup."},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        resp = FileResponse(open(out_path, "rb"), as_attachment=True, filename=fname,
                            content_type="application/gzip")
        # Delete the temp file once the response is fully streamed.
        _delete_after_close(resp, out_path)
        return resp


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


def _delete_after_close(response, path):
    """Delete ``path`` when the FileResponse's underlying file is closed."""
    f = response.file_to_stream
    if f is None:
        return
    original_close = f.close

    def _close():
        try:
            original_close()
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    f.close = _close
