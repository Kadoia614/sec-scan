import os
import time

from django.conf import settings as django_settings
from django.http import FileResponse

from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.jwe_auth import OptionalJWEAuthentication
from secmatrix.i18n import tr
from secmatrix.dbmodels.ui_settings import UiSettings
from secmatrix.serializers import UiSettingsSerializer


# Persistent directory mapped on the host as ./secmatrix_data/branding
BRANDING_DIR = os.path.join(django_settings.DATA_DIR, 'branding')

# Accepted file types per "kind" (content-type -> extension)
_BRANDING_KINDS = {
    'logo': {
        'setting_field': 'logo_url',
        'content_types': {
            'image/svg+xml': '.svg', 'image/png': '.png', 'image/jpeg': '.jpg',
            'image/gif': '.gif', 'image/webp': '.webp', 'image/x-icon': '.ico',
            'image/vnd.microsoft.icon': '.ico',
        },
    },
    'favicon': {
        'setting_field': 'favicon_url',
        'content_types': {
            'image/x-icon': '.ico', 'image/vnd.microsoft.icon': '.ico',
            'image/png': '.png', 'image/svg+xml': '.svg', 'image/gif': '.gif',
        },
    },
}


def _find_branding_file(kind):
    """Return the path of the existing branding file for the kind, or None."""
    if not os.path.isdir(BRANDING_DIR):
        return None
    for name in os.listdir(BRANDING_DIR):
        if name.startswith(f'{kind}.'):
            return os.path.join(BRANDING_DIR, name)
    return None


class UiSettingsView(APIView):
    """GET/PUT the system-wide appearance settings (logo, favicon, logo
    alignment and selected sidebar item color).

    GET is public so the branding renders for every viewer (including before
    login and for non-admin users). PUT is restricted to system admins."""
    permission_classes = [AllowAny]
    # Optional auth so an expired token in the browser does not turn this public
    # GET (called on every page load) into a 401 that looks like a dead session.
    # A valid admin token still authenticates, so the PUT below stays protected.
    authentication_classes = [OptionalJWEAuthentication]

    @extend_schema(
        summary='Obter configurações de aparência',
        responses={200: UiSettingsSerializer},
    )
    def get(self, request):
        ui = UiSettings.get_active()
        serializer = UiSettingsSerializer(ui)
        data = dict(serializer.data)
        # Brand/company name (settings-driven), so the whole UI — including the
        # pre-login page — can render it in place of any hard-coded name.
        data['company_name'] = getattr(django_settings, 'COMPANY_NAME', 'SecMatrix')
        return Response(data)

    @extend_schema(
        summary='Atualizar configurações de aparência',
        request=UiSettingsSerializer,
        responses={200: UiSettingsSerializer},
    )
    @require_scope(required_scope='admin')
    def put(self, request):
        ui = UiSettings.get_active()
        serializer = UiSettingsSerializer(ui, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class BrandingUploadView(APIView):
    """Upload (admin) and serve (public) the logo/favicon files.

    The uploaded file is stored under ./secmatrix_data/branding and the matching
    UI setting is pointed at the served URL (with a cache-busting query)."""
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    MAX_UPLOAD_BYTES = 5 * 1024 * 1024

    @extend_schema(
        summary='Servir arquivo de branding (logo/favicon)',
        responses={200: {'type': 'string', 'format': 'binary'}},
    )
    def get(self, request, kind):
        if kind not in _BRANDING_KINDS:
            return Response({'detail': tr(request, 'uiSettings.invalidType')}, status=status.HTTP_400_BAD_REQUEST)

        path = _find_branding_file(kind)
        if not path or not os.path.isfile(path):
            return Response({'detail': tr(request, 'error.fileNotFound')}, status=status.HTTP_404_NOT_FOUND)

        return FileResponse(open(path, 'rb'))

    @extend_schema(
        summary='Upload de logo/favicon',
        request={'multipart/form-data': inline_serializer('BrandingUpload', fields={
            'file': serializers.FileField(),
        })},
        responses={200: inline_serializer('BrandingUploadResponse', fields={
            'success': serializers.BooleanField(),
            'kind': serializers.CharField(),
            'url': serializers.CharField(),
        })},
    )
    @require_scope(required_scope='admin')
    def post(self, request, kind):
        if kind not in _BRANDING_KINDS:
            return Response(
                {'detail': tr(request, 'uiSettings.invalidTypeLogoFavicon')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        uploaded = request.FILES.get('file')
        if not uploaded:
            return Response(
                {'detail': tr(request, 'error.noFileSent')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if uploaded.size > self.MAX_UPLOAD_BYTES:
            return Response(
                {'detail': tr(request, 'image.maxSize5mb')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        allowed = _BRANDING_KINDS[kind]['content_types']
        ext = allowed.get((uploaded.content_type or '').lower())
        if not ext:
            # Fallback by filename extension
            _, name_ext = os.path.splitext(uploaded.name or '')
            if name_ext.lower() in set(allowed.values()):
                ext = name_ext.lower()
        if not ext:
            accepted = ', '.join(sorted(set(allowed.values())))
            return Response(
                {'detail': tr(request, 'uiSettings.unsupportedFormat', kind=kind, accepted=accepted)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        os.makedirs(BRANDING_DIR, exist_ok=True)

        # Remove previous files of the same kind (avoid multiple extensions)
        existing = _find_branding_file(kind)
        if existing and os.path.isfile(existing):
            try:
                os.remove(existing)
            except OSError:
                pass

        dest = os.path.join(BRANDING_DIR, f'{kind}{ext}')
        with open(dest, 'wb') as out:
            for chunk in uploaded.chunks():
                out.write(chunk)

        # Point the setting at the served file (cache-busted)
        served_url = f'/api/branding/{kind}/?v={int(time.time())}'
        ui = UiSettings.get_active()
        field = _BRANDING_KINDS[kind]['setting_field']
        setattr(ui, field, served_url)
        ui.save(update_fields=[field, 'updated'])

        return Response({'success': True, 'kind': kind, 'url': served_url})
