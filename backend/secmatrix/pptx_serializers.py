import base64
import mimetypes
import os

from django.core.files.storage import default_storage
from rest_framework import serializers

from secmatrix.models import PptxTemplate, PptxSlideLayout, PptxComponentMapping, PptxPlaceholderMapping
from secmatrix.dbmodels.pptx_slide_layout import COMPONENT_TYPE_CHOICES
from secmatrix.services.pptx_generator import COMPONENT_DATA_FIELDS


def _is_pid_alive(pid):
    """Check if a process with the given PID is still running."""
    if not pid or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


class PptxPlaceholderMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PptxPlaceholderMapping
        fields = [
            'id', 'placeholder_idx', 'placeholder_name',
            'placeholder_type', 'data_field',
        ]
        read_only_fields = ['id', 'placeholder_idx', 'placeholder_name', 'placeholder_type']


def _thumbnail_to_base64(thumbnail_field):
    """Convert a thumbnail ImageField to a data URI base64 string."""
    if not thumbnail_field:
        return None
    try:
        mime, _ = mimetypes.guess_type(thumbnail_field.name or 'thumb.png')
        if not mime:
            mime = 'image/png'
        with default_storage.open(thumbnail_field.name, 'rb') as f:
            content = f.read()
        b64 = base64.b64encode(content).decode('ascii')
        return f'data:{mime};base64,{b64}'
    except Exception:
        return None


class PptxSlideLayoutSerializer(serializers.ModelSerializer):
    placeholder_mappings = PptxPlaceholderMappingSerializer(many=True, read_only=True)
    thumbnail_base64 = serializers.SerializerMethodField()

    class Meta:
        model = PptxSlideLayout
        fields = [
            'id', 'master_name', 'master_index', 'layout_name', 'layout_index',
            'thumbnail_base64', 'placeholder_count', 'placeholders_json',
            'component_type', 'placeholder_mappings',
        ]
        read_only_fields = [
            'id', 'master_name', 'master_index', 'layout_name', 'layout_index',
            'thumbnail_base64', 'placeholder_count', 'placeholders_json',
        ]

    def get_thumbnail_base64(self, obj):
        return _thumbnail_to_base64(obj.thumbnail)


class PptxSlideLayoutListSerializer(serializers.ModelSerializer):
    thumbnail_base64 = serializers.SerializerMethodField()

    class Meta:
        model = PptxSlideLayout
        fields = [
            'id', 'master_name', 'master_index', 'layout_name', 'layout_index',
            'thumbnail_base64', 'placeholder_count', 'component_type',
        ]

    def get_thumbnail_base64(self, obj):
        return _thumbnail_to_base64(obj.thumbnail)


class PptxTemplateListSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()
    parse_process_alive = serializers.SerializerMethodField()

    class Meta:
        model = PptxTemplate
        fields = [
            'id', 'name', 'description', 'parsed',
            'parse_stage', 'parse_total_layouts', 'parse_current_layout',
            'parse_pid', 'parse_error', 'parse_process_alive',
            'uploaded_by', 'uploaded_by_name',
            'slide_width', 'slide_height',
            'created', 'updated', 'enabled',
        ]
        read_only_fields = [
            'id', 'parsed',
            'parse_stage', 'parse_total_layouts', 'parse_current_layout',
            'parse_pid', 'parse_error',
            'uploaded_by', 'slide_width', 'slide_height',
            'created', 'updated',
        ]

    def get_uploaded_by_name(self, obj):
        if obj.uploaded_by:
            name = f'{obj.uploaded_by.first_name} {obj.uploaded_by.last_name}'.strip()
            return name or obj.uploaded_by.email
        return None

    def get_parse_process_alive(self, obj):
        if not obj.parse_pid or obj.parse_pid <= 0:
            return False
        return _is_pid_alive(obj.parse_pid)


class PptxComponentMappingSerializer(serializers.ModelSerializer):
    slide_layout_id = serializers.UUIDField(source='slide_layout.id', read_only=True)
    slide_layout_name = serializers.CharField(source='slide_layout.layout_name', read_only=True)
    placeholder_mappings = PptxPlaceholderMappingSerializer(many=True, read_only=True)

    class Meta:
        model = PptxComponentMapping
        fields = [
            'id', 'component_type', 'slide_layout', 'slide_layout_id',
            'slide_layout_name', 'order', 'placeholder_mappings',
        ]
        read_only_fields = ['id']


class PptxComponentMappingCreateUpdateSerializer(serializers.Serializer):
    component_type = serializers.CharField(max_length=80)
    slide_layout_id = serializers.UUIDField()
    order = serializers.IntegerField(required=False, default=0)


class PptxTemplateDetailSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()
    parse_process_alive = serializers.SerializerMethodField()
    slide_layouts = PptxSlideLayoutListSerializer(many=True, read_only=True)
    component_mappings = PptxComponentMappingSerializer(many=True, read_only=True)

    class Meta:
        model = PptxTemplate
        fields = [
            'id', 'name', 'description', 'parsed',
            'parse_stage', 'parse_total_layouts', 'parse_current_layout',
            'parse_pid', 'parse_error', 'parse_process_alive',
            'uploaded_by', 'uploaded_by_name',
            'slide_width', 'slide_height',
            'slide_layouts', 'component_mappings',
            'created', 'updated', 'enabled',
        ]
        read_only_fields = [
            'id', 'parsed',
            'parse_stage', 'parse_total_layouts', 'parse_current_layout',
            'parse_pid', 'parse_error',
            'uploaded_by', 'slide_width', 'slide_height',
            'created', 'updated',
        ]

    def get_uploaded_by_name(self, obj):
        if obj.uploaded_by:
            name = f'{obj.uploaded_by.first_name} {obj.uploaded_by.last_name}'.strip()
            return name or obj.uploaded_by.email
        return None

    def get_parse_process_alive(self, obj):
        if not obj.parse_pid or obj.parse_pid <= 0:
            return False
        return _is_pid_alive(obj.parse_pid)


class PptxTemplateUploadSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    file = serializers.FileField()

    def validate_file(self, value):
        if not value.name.lower().endswith('.pptx'):
            raise serializers.ValidationError(
                'O arquivo deve ser um PPTX válido (.pptx).'
            )
        return value


class PptxPlaceholderMappingBulkUpdateSerializer(serializers.Serializer):
    mappings = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=False,
    )

    def validate_mappings(self, value):
        for item in value:
            if 'id' not in item:
                raise serializers.ValidationError(
                    'Cada mapeamento deve conter um "id".'
                )
            if 'data_field' not in item:
                raise serializers.ValidationError(
                    'Cada mapeamento deve conter um "data_field".'
                )
        return value


class PptxComponentTypeSerializer(serializers.Serializer):
    component_type = serializers.CharField()
    label = serializers.CharField()
    available_data_fields = serializers.ListField(child=serializers.CharField())


class PptxSlideLayoutComponentUpdateSerializer(serializers.Serializer):
    component_type = serializers.CharField(
        max_length=80, allow_blank=True,
    )
