import logging
import mimetypes
import os
import re
import subprocess
import sys

from django.http import FileResponse

from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer, OpenApiResponse
from drf_spectacular.types import OpenApiTypes

from django.conf import settings as django_settings

from secmatrix.decorators import require_scope
from secmatrix.i18n import tr
from secmatrix.models import (
    PptxTemplate, PptxSlideLayout, PptxComponentMapping, PptxPlaceholderMapping,
    PentestType,
)
from secmatrix.dbmodels.pptx_slide_layout import COMPONENT_TYPE_CHOICES
from secmatrix.pptx_serializers import (
    PptxTemplateListSerializer,
    PptxTemplateDetailSerializer,
    PptxTemplateUploadSerializer,
    PptxSlideLayoutSerializer,
    PptxSlideLayoutListSerializer,
    PptxSlideLayoutComponentUpdateSerializer,
    PptxPlaceholderMappingSerializer,
    PptxPlaceholderMappingBulkUpdateSerializer,
    PptxComponentTypeSerializer,
    PptxComponentMappingSerializer,
    PptxComponentMappingCreateUpdateSerializer,
)
from secmatrix.services.pptx_generator import (
    COMPONENT_DATA_FIELDS, COMPONENT_GENERATION_ORDER,
    PENTEST_TYPE_COMPONENT_FIELDS,
)

logger = logging.getLogger(__name__)


class PptxTemplateListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar templates PPTX',
        responses={200: PptxTemplateListSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request):
        """List all PPTX templates (active and inactive). Deleted templates are
        hard-deleted, so every row returned here is a real, restorable template
        — the active one first, then the disabled ones."""
        templates = PptxTemplate.objects.all().select_related(
            'uploaded_by',
        ).order_by('-enabled', '-created')
        serializer = PptxTemplateListSerializer(templates, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary='Upload de novo template PPTX',
        request={'multipart/form-data': PptxTemplateUploadSerializer},
        responses={201: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def post(self, request):
        """Upload a new PPTX template. Deactivates any existing active template."""
        serializer = PptxTemplateUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Deactivate all existing templates
        PptxTemplate.objects.filter(enabled=True).update(enabled=False)

        template = PptxTemplate.objects.create(
            name=serializer.validated_data['name'],
            description=serializer.validated_data.get('description', ''),
            file=serializer.validated_data['file'],
            uploaded_by=request.user,
        )

        # Parse template in background process
        _parse_template_background(template.id)

        return Response(
            PptxTemplateDetailSerializer(template, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class PptxTemplateDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Obter detalhes de um template PPTX',
        responses={200: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk):
        """Get template details including slide layouts."""
        try:
            template = PptxTemplate.objects.select_related('uploaded_by').prefetch_related(
                'slide_layouts',
            ).get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = PptxTemplateDetailSerializer(
            template, context={'request': request},
        )
        return Response(serializer.data)

    @extend_schema(
        summary='Atualizar template PPTX',
        request=inline_serializer(
            name='PptxTemplateUpdateRequest',
            fields={
                'name': serializers.CharField(required=False),
                'description': serializers.CharField(required=False, allow_blank=True),
            },
        ),
        responses={200: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def put(self, request, pk):
        """Update template name/description."""
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        if 'name' in request.data:
            template.name = request.data['name']
        if 'description' in request.data:
            template.description = request.data['description']
        template.save()

        return Response(
            PptxTemplateDetailSerializer(template, context={'request': request}).data,
        )

    @extend_schema(
        summary='Excluir template PPTX (permanente)',
        responses={204: None},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def delete(self, request, pk):
        """Hard-delete a PPTX template: its layouts, component and placeholder
        mappings cascade, and the physical files (the .pptx and each layout
        thumbnail) are removed from storage. Reports that referenced it keep
        their row — the Report.pptx_template FK is SET_NULL."""
        try:
            template = PptxTemplate.objects.get(pk=pk)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Django's .delete() does not remove FileField/ImageField files, so we
        # delete them explicitly before dropping the rows to avoid orphans.
        for layout in template.slide_layouts.all():
            if layout.thumbnail:
                try:
                    layout.thumbnail.delete(save=False)
                except Exception:
                    logger.warning('Falha ao remover thumbnail do layout %s', layout.pk)
        if template.file:
            try:
                template.file.delete(save=False)
            except Exception:
                logger.warning('Falha ao remover arquivo do template %s', template.pk)

        template.delete()  # cascade: layouts, component/placeholder mappings
        return Response(status=status.HTTP_204_NO_CONTENT)


class PptxTemplateDownloadView(APIView):
    """Download the original .pptx file of a template (admin only)."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Baixar o arquivo PPTX do template',
        responses={200: OpenApiResponse(
            response=OpenApiTypes.BINARY,
            description='Arquivo .pptx como anexo.',
        )},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk):
        try:
            # Também permite baixar um template desativado (não só o ativo).
            template = PptxTemplate.objects.get(pk=pk)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not template.file:
            return Response(
                {'detail': tr(request, 'pptx.fileNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Nome amigável a partir do nome do template, terminando em .pptx.
        base = re.sub(r'[^\w\-. ]', '_', (template.name or 'template')).strip()
        base = base or 'template'
        if not base.lower().endswith('.pptx'):
            base = f'{base}.pptx'

        try:
            template.file.open('rb')
            content_type = (
                mimetypes.guess_type(base)[0]
                or 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
            )
            return FileResponse(
                template.file,
                content_type=content_type,
                as_attachment=True,
                filename=base,
            )
        except (FileNotFoundError, OSError):
            return Response(
                {'detail': tr(request, 'pptx.fileAccessError')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PptxTemplateUploadFileView(APIView):
    """Replace the PPTX file on an existing template and re-parse."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Enviar novo arquivo PPTX para template existente',
        request=inline_serializer(
            name='PptxTemplateFileUploadRequest',
            fields={'file': serializers.FileField()},
        ),
        responses={200: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def post(self, request, pk):
        """Upload a new PPTX file to replace the existing one, then re-parse."""
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        new_file = request.FILES.get('file')
        if not new_file:
            return Response(
                {'detail': tr(request, 'pptx.fileRequired')},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not new_file.name.lower().endswith('.pptx'):
            return Response(
                {'detail': tr(request, 'pptx.invalidFile')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Replace file
        template.file = new_file
        template.parsed = False
        template.parse_stage = ''
        template.parse_total_layouts = 0
        template.parse_current_layout = 0
        template.parse_pid = 0
        template.parse_error = ''
        template.save()

        # Re-parse in background
        _parse_template_background(template.id)

        return Response(
            PptxTemplateDetailSerializer(template, context={'request': request}).data,
        )


class PptxTemplateReparseView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Re-extrair layouts do template PPTX',
        responses={200: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def post(self, request, pk):
        """Re-parse the template to extract layouts and placeholders."""
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        template.parsed = False
        template.parse_stage = ''
        template.parse_total_layouts = 0
        template.parse_current_layout = 0
        template.parse_pid = 0
        template.parse_error = ''
        template.save(update_fields=[
            'parsed', 'parse_stage', 'parse_total_layouts', 'parse_current_layout',
            'parse_pid', 'parse_error',
        ])

        # Parse template in background process
        _parse_template_background(template.id)

        return Response(
            PptxTemplateDetailSerializer(template, context={'request': request}).data,
        )


class PptxTemplateReactivateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Reativar um template PPTX (desativa os demais)',
        responses={200: PptxTemplateDetailSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def post(self, request, pk):
        """Reactivate a (disabled) template. Only one template can be active at
        a time, so every other template is deactivated."""
        try:
            template = PptxTemplate.objects.get(pk=pk)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Garante um único template ativo: desativa todos os outros.
        PptxTemplate.objects.exclude(pk=pk).update(enabled=False)
        if not template.enabled:
            template.enabled = True
            template.save(update_fields=['enabled'])

        return Response(
            PptxTemplateDetailSerializer(template, context={'request': request}).data,
        )


class PptxTemplateActiveView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Obter template PPTX ativo',
        responses={
            200: PptxTemplateListSerializer,
            404: inline_serializer(
                name='PptxTemplateActiveNotFound',
                fields={'detail': serializers.CharField()},
            ),
        },
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='auth')
    def get(self, request):
        """Get the active (enabled) PPTX template, if any."""
        template = PptxTemplate.objects.filter(
            enabled=True,
        ).select_related('uploaded_by').first()

        if not template:
            return Response(
                {'detail': tr(request, 'pptx.noActiveTemplate')},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(PptxTemplateListSerializer(template).data)


class PptxLayoutListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar layouts do template agrupados por master',
        responses={200: PptxSlideLayoutListSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk):
        """List all slide layouts for a template, grouped by master."""
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        layouts = PptxSlideLayout.objects.filter(
            template=template, enabled=True,
        ).order_by('master_index', 'layout_index')

        serializer = PptxSlideLayoutListSerializer(
            layouts, many=True, context={'request': request},
        )
        return Response(serializer.data)


class PptxLayoutDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Obter detalhes de um layout',
        responses={200: PptxSlideLayoutSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk, layout_pk):
        """Get layout details with placeholder mappings."""
        try:
            layout = PptxSlideLayout.objects.prefetch_related(
                'placeholder_mappings',
            ).get(pk=layout_pk, template_id=pk, enabled=True)
        except PptxSlideLayout.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.layoutNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PptxSlideLayoutSerializer(
            layout, context={'request': request},
        )
        return Response(serializer.data)

    @extend_schema(
        summary='Atualizar component_type de um layout',
        request=PptxSlideLayoutComponentUpdateSerializer,
        responses={200: PptxSlideLayoutSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def put(self, request, pk, layout_pk):
        """Update the component_type mapping for a layout."""
        try:
            layout = PptxSlideLayout.objects.get(
                pk=layout_pk, template_id=pk, enabled=True,
            )
        except PptxSlideLayout.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.layoutNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PptxSlideLayoutComponentUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        layout.component_type = serializer.validated_data['component_type']
        layout.save()

        return Response(
            PptxSlideLayoutSerializer(layout, context={'request': request}).data,
        )


class PptxLayoutMappingsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar mapeamentos de placeholder de um layout',
        responses={200: PptxPlaceholderMappingSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk, layout_pk):
        """List placeholder mappings for a layout."""
        try:
            layout = PptxSlideLayout.objects.get(
                pk=layout_pk, template_id=pk, enabled=True,
            )
        except PptxSlideLayout.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.layoutNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        mappings = PptxPlaceholderMapping.objects.filter(
            slide_layout=layout, enabled=True,
        ).order_by('placeholder_idx')
        serializer = PptxPlaceholderMappingSerializer(mappings, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary='Atualizar mapeamentos de placeholder em lote',
        request=PptxPlaceholderMappingBulkUpdateSerializer,
        responses={200: PptxPlaceholderMappingSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def put(self, request, pk, layout_pk):
        """Bulk update data_field for placeholder mappings."""
        try:
            layout = PptxSlideLayout.objects.get(
                pk=layout_pk, template_id=pk, enabled=True,
            )
        except PptxSlideLayout.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.layoutNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PptxPlaceholderMappingBulkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        mapping_ids = {
            str(m.id): m
            for m in PptxPlaceholderMapping.objects.filter(
                slide_layout=layout, enabled=True,
            )
        }

        for item in serializer.validated_data['mappings']:
            mapping = mapping_ids.get(str(item['id']))
            if mapping:
                mapping.data_field = item['data_field']
                mapping.save()

        # Return updated mappings
        mappings = PptxPlaceholderMapping.objects.filter(
            slide_layout=layout, enabled=True,
        ).order_by('placeholder_idx')
        return Response(
            PptxPlaceholderMappingSerializer(mappings, many=True).data,
        )


class PptxComponentMappingView(APIView):
    """Manage component-to-layout mappings for a template."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar mapeamentos componente→layout',
        responses={200: PptxComponentMappingSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk):
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        mappings = PptxComponentMapping.objects.filter(
            template=template, enabled=True,
        ).select_related('slide_layout').prefetch_related('placeholder_mappings')
        return Response(PptxComponentMappingSerializer(mappings, many=True).data)

    @extend_schema(
        summary='Criar/atualizar mapeamento componente→layout',
        request=PptxComponentMappingCreateUpdateSerializer,
        responses={200: PptxComponentMappingSerializer},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def post(self, request, pk):
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        ser = PptxComponentMappingCreateUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        component_type = ser.validated_data['component_type']
        layout_id = ser.validated_data['slide_layout_id']
        order = ser.validated_data.get('order', 0)

        try:
            layout = PptxSlideLayout.objects.get(
                pk=layout_id, template=template, enabled=True,
            )
        except PptxSlideLayout.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.layoutNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # For pentest_type_* components, allow multiple mappings (multi-slide)
        # For other components, use update_or_create (single slide)
        if component_type.startswith('pentest_type_'):
            # Check if this exact combo already exists
            cm = PptxComponentMapping.objects.filter(
                template=template, component_type=component_type,
                slide_layout=layout, enabled=True,
            ).first()
            if cm:
                cm.order = order
                cm.save()
            else:
                cm = PptxComponentMapping.objects.create(
                    template=template, component_type=component_type,
                    slide_layout=layout, order=order,
                )
                for ph in layout.placeholders_json or []:
                    PptxPlaceholderMapping.objects.create(
                        component_mapping=cm,
                        placeholder_idx=ph['idx'],
                        placeholder_name=ph.get('name', ''),
                        placeholder_type=ph.get('type', ''),
                    )
        else:
            # Capture the currently-assigned layout BEFORE update_or_create
            # overwrites it: reading slide_layout_id afterwards would always see
            # the new value, so a layout change would never be detected and the
            # placeholder rows from the old layout would linger.
            old_layout_id = PptxComponentMapping.objects.filter(
                template=template, component_type=component_type,
            ).values_list('slide_layout_id', flat=True).first()

            cm, created = PptxComponentMapping.objects.update_or_create(
                template=template, component_type=component_type,
                defaults={'slide_layout': layout, 'enabled': True, 'order': order},
            )
            if created or str(old_layout_id) != str(layout_id):
                # New component, or its layout changed: rebuild placeholder rows
                # from the new layout, dropping any carried over from the old one.
                cm.placeholder_mappings.all().delete()
                for ph in layout.placeholders_json or []:
                    PptxPlaceholderMapping.objects.create(
                        component_mapping=cm,
                        placeholder_idx=ph['idx'],
                        placeholder_name=ph.get('name', ''),
                        placeholder_type=ph.get('type', ''),
                    )

        # Reconcile with the layout and auto-resolve data_fields (prunes stale
        # rows, adds any missing, fills blanks) so the new layout's placeholders
        # — and only those — are mapped.
        try:
            from secmatrix.services.pptx_automatch import sync_placeholder_mappings
            sync_placeholder_mappings(cm)
        except Exception:
            logger.exception('placeholder sync failed for %s', component_type)

        cm.refresh_from_db()
        return Response(PptxComponentMappingSerializer(cm).data)


class PptxComponentMappingDeleteView(APIView):
    """Delete a component mapping."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Remover mapeamento componente→layout',
        responses={204: None},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def delete(self, request, pk, component_type):
        try:
            template = PptxTemplate.objects.get(pk=pk, enabled=True)
        except PptxTemplate.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.templateNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # If mapping_id is provided, delete specific mapping (for multi-slide components)
        mapping_id = request.query_params.get('mapping_id')
        if mapping_id:
            deleted, _ = PptxComponentMapping.objects.filter(
                pk=mapping_id, template=template, component_type=component_type,
            ).delete()
        else:
            deleted, _ = PptxComponentMapping.objects.filter(
                template=template, component_type=component_type,
            ).delete()

        if not deleted:
            return Response(
                {'detail': tr(request, 'pptx.mappingNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)


class PptxComponentMappingPlaceholdersView(APIView):
    """Manage placeholder mappings for a component mapping."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar placeholders de um mapeamento componente→layout',
        responses={200: PptxPlaceholderMappingSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request, pk, component_type):
        try:
            cm = PptxComponentMapping.objects.get(
                template_id=pk, component_type=component_type, enabled=True,
            )
        except PptxComponentMapping.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.mappingNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Reconcile the stored rows with the layout's actual placeholders, so a
        # placeholder physically present in the PPTX but missing a mapping row
        # (e.g. a dedicated 'Titulo (title)' on a section cover) becomes mappable
        # here, auto-resolving its data_field. Existing mappings are untouched.
        try:
            from secmatrix.services.pptx_automatch import sync_placeholder_mappings
            sync_placeholder_mappings(cm)
        except Exception:
            logger.exception('placeholder sync failed for %s', component_type)

        mappings = cm.placeholder_mappings.filter(enabled=True).order_by('placeholder_idx')
        return Response(PptxPlaceholderMappingSerializer(mappings, many=True).data)

    @extend_schema(
        summary='Atualizar placeholders de um mapeamento em lote',
        request=PptxPlaceholderMappingBulkUpdateSerializer,
        responses={200: PptxPlaceholderMappingSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def put(self, request, pk, component_type):
        try:
            cm = PptxComponentMapping.objects.get(
                template_id=pk, component_type=component_type, enabled=True,
            )
        except PptxComponentMapping.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pptx.mappingNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        ser = PptxPlaceholderMappingBulkUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        mapping_ids = {
            str(m.id): m for m in cm.placeholder_mappings.filter(enabled=True)
        }

        for item in ser.validated_data['mappings']:
            mapping = mapping_ids.get(str(item['id']))
            if mapping:
                mapping.data_field = item['data_field']
                mapping.save()

        mappings = cm.placeholder_mappings.filter(enabled=True).order_by('placeholder_idx')
        return Response(PptxPlaceholderMappingSerializer(mappings, many=True).data)


class PptxComponentTypesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Listar tipos de componente e seus data fields disponíveis',
        responses={200: PptxComponentTypeSerializer(many=True)},
        tags=['Templates PPTX'],
    )
    @require_scope(required_scope='admin')
    def get(self, request):
        """List all component types with their available data fields,
        ordered by PPTX generation order. Includes dynamic pentest_type components."""
        choices_map = dict(COMPONENT_TYPE_CHOICES)

        # Build dynamic pentest_type components
        pentest_types = PentestType.objects.filter(enabled=True).order_by('name')
        pt_components = []
        for pt in pentest_types:
            comp_type = f'pentest_type_{pt.slug}'
            pt_components.append({
                'component_type': comp_type,
                'label': f'Tipo: {pt.name}',
                'available_data_fields': PENTEST_TYPE_COMPONENT_FIELDS,
            })

        # Build ordered list following generation order
        result = []
        seen = set()
        for comp_type in COMPONENT_GENERATION_ORDER:
            label = choices_map.get(comp_type)
            if label:
                result.append({
                    'component_type': comp_type,
                    'label': label,
                    'available_data_fields': COMPONENT_DATA_FIELDS.get(comp_type, []),
                })
                seen.add(comp_type)

            # Insert pentest_type components right after 'cover'
            if comp_type == 'cover':
                for ptc in pt_components:
                    result.append(ptc)
                    seen.add(ptc['component_type'])

        # Append any remaining types not in generation order
        for value, label in COMPONENT_TYPE_CHOICES:
            if value and value not in seen:
                result.append({
                    'component_type': value,
                    'label': label,
                    'available_data_fields': COMPONENT_DATA_FIELDS.get(value, []),
                })

        return Response(result)


def _parse_template_background(template_id):
    """Launch template parsing as an independent background process.

    Uses manage.py parse_pptx_template so the process survives
    uWSGI worker recycling and browser refreshes.
    """
    manage_py = os.path.join(django_settings.BASE_DIR, 'manage.py')
    # sys.executable may point to uWSGI instead of Python; find the real python
    python = sys.executable
    if not python or 'uwsgi' in python.lower():
        import shutil
        python = shutil.which('python3') or shutil.which('python') or 'python3'

    # Log output to DATA_DIR/pptx_parse.log
    log_dir = str(getattr(django_settings, 'DATA_DIR', django_settings.BASE_DIR))
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, 'pptx_parse.log')

    # Ensure proper PATH for LibreOffice and other tools
    env = os.environ.copy()
    env['PATH'] = (
        '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:'
        f"/bin:/usr/games:/usr/local/games:/snap/bin:{env.get('PATH', '')}"
    )

    try:
        fout = open(log_file, 'a')
    except Exception:
        fout = None

    try:
        args = [python, manage_py, 'parse_pptx_template', str(template_id)]
        logger.info(f'Launching background parse: {" ".join(args)}')
        proc = subprocess.Popen(
            args,
            env=env,
            stdout=fout if fout else subprocess.DEVNULL,
            stderr=fout if fout else subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
        # Save PID for monitoring
        try:
            from secmatrix.models import PptxTemplate
            PptxTemplate.objects.filter(pk=template_id).update(parse_pid=proc.pid)
        except Exception:
            pass
        logger.info(f'Started background parsing for template {template_id} (pid={proc.pid})')
    except Exception as e:
        logger.exception(f'Failed to start background parsing: {e}')
        try:
            from secmatrix.models import PptxTemplate
            PptxTemplate.objects.filter(pk=template_id).update(
                parse_stage='error', parse_error=str(e),
            )
        except Exception:
            pass
