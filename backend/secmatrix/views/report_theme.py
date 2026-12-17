import logging

from django.conf import settings
from django.http import HttpResponse
from django.template.loader import render_to_string

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from secmatrix.decorators import require_scope
from secmatrix.dbmodels.report_theme import ReportTheme
from secmatrix.serializers import ReportThemeSerializer

logger = logging.getLogger(__name__)


def _render_preview(validated_data, want_pdf):
    """Render the sample report for a theme described by validated_data.

    Returns (content, content_type). An unsaved ReportTheme instance is used so
    nothing is persisted while the user is only previewing.
    """
    from secmatrix.services.report_preview import build_preview_context

    theme = ReportTheme(**{
        k: v for k, v in validated_data.items()
        if k not in ('id', 'created', 'updated')
    })
    context = build_preview_context(theme)
    html = render_to_string('reports/pentest_report.html', context)

    if not want_pdf:
        return html, 'text/html; charset=utf-8'

    import weasyprint
    from secmatrix.services.pdf_safety import safe_report_url_fetcher
    pdf = weasyprint.HTML(
        string=html,
        base_url=str(settings.BASE_DIR) if hasattr(settings, 'BASE_DIR') else '.',
        url_fetcher=safe_report_url_fetcher,
    ).write_pdf(custom_metadata=True)
    return pdf, 'application/pdf'


class ReportThemeListCreateView(APIView):
    """List report themes, or create a new one. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar temas de relatório',
        responses={200: ReportThemeSerializer(many=True)},
    )
    @require_scope(required_scope='admin')
    def get(self, request):
        themes = ReportTheme.objects.filter(enabled=True)
        return Response(ReportThemeSerializer(themes, many=True).data)

    @extend_schema(
        summary='Criar tema de relatório',
        request=ReportThemeSerializer,
        responses={201: ReportThemeSerializer},
    )
    @require_scope(required_scope='admin')
    def post(self, request):
        serializer = ReportThemeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ReportThemeDetailView(APIView):
    """Retrieve, update or delete a single report theme. Admin only."""
    permission_classes = [IsAuthenticated]

    def _get(self, pk):
        return ReportTheme.objects.filter(pk=pk, enabled=True).first()

    @extend_schema(summary='Obter tema de relatório', responses={200: ReportThemeSerializer})
    @require_scope(required_scope='admin')
    def get(self, request, pk):
        theme = self._get(pk)
        if not theme:
            return Response({'detail': 'Tema não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ReportThemeSerializer(theme).data)

    @extend_schema(
        summary='Atualizar tema de relatório',
        request=ReportThemeSerializer,
        responses={200: ReportThemeSerializer},
    )
    @require_scope(required_scope='admin')
    def put(self, request, pk):
        theme = self._get(pk)
        if not theme:
            return Response({'detail': 'Tema não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ReportThemeSerializer(theme, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @extend_schema(summary='Remover tema de relatório', responses={204: None})
    @require_scope(required_scope='admin')
    def delete(self, request, pk):
        theme = self._get(pk)
        if not theme:
            return Response({'detail': 'Tema não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        if theme.is_default:
            return Response(
                {'detail': 'Não é possível remover o tema padrão. Defina outro como padrão primeiro.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Soft delete: companies pointing here fall back to the default theme.
        theme.enabled = False
        theme.save(update_fields=['enabled', 'updated'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReportThemePreviewView(APIView):
    """Render a sample report for a theme payload, without persisting it.

    POST body is a theme (same shape as ReportThemeSerializer). The query
    param ``output=pdf`` returns a PDF; anything else returns HTML. Admin only.

    Note: the parameter is ``output`` (not ``format``) on purpose — DRF reserves
    ``format`` for content negotiation, so ``?format=pdf`` would 404 before this
    view ran because no ``pdf`` renderer is registered.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Pré-visualizar um tema de relatório',
        request=ReportThemeSerializer,
        responses={200: {'type': 'string', 'format': 'binary'}},
    )
    @require_scope(required_scope='admin')
    def post(self, request):
        serializer = ReportThemeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Accept the new 'output' param; keep 'format' as a fallback for any
        # caller that still sends it (harmless, though DRF 404s on ?format=pdf).
        want_pdf = 'pdf' in (
            request.query_params.get('output'),
            request.query_params.get('format'),
        )
        try:
            content, content_type = _render_preview(serializer.validated_data, want_pdf)
        except Exception as e:
            logger.exception(f'Theme preview failed: {e}')
            return Response(
                {'detail': f'Falha ao gerar a pré-visualização: {e}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return HttpResponse(content, content_type=content_type)
