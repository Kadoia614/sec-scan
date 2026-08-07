from rest_framework import serializers

from secmatrix.models import Report


class ReportListSerializer(serializers.ModelSerializer):
    generated_by_name = serializers.SerializerMethodField()
    pentest_name = serializers.CharField(source='pentest.name', read_only=True)
    retest_name = serializers.CharField(source='retest.name', read_only=True, default=None)
    pptx_template_name = serializers.CharField(
        source='pptx_template.name', read_only=True, default=None,
    )

    class Meta:
        model = Report
        fields = [
            'id', 'pentest', 'pentest_name', 'status', 'classification',
            'version', 'format', 'generated_by', 'generated_by_name',
            'retest', 'retest_name',
            'pptx_template', 'pptx_template_name',
            'include_stakeholders',
            'overview', 'scope', 'methodology', 'observations',
            'final_considerations',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'status', 'generated_by', 'created', 'updated']

    def get_generated_by_name(self, obj):
        if obj.generated_by:
            name = f'{obj.generated_by.first_name} {obj.generated_by.last_name}'.strip()
            return name or obj.generated_by.email
        return None


class ReportDetailSerializer(serializers.ModelSerializer):
    generated_by_name = serializers.SerializerMethodField()
    pentest_name = serializers.CharField(source='pentest.name', read_only=True)
    retest_name = serializers.CharField(source='retest.name', read_only=True, default=None)
    pptx_template_name = serializers.CharField(
        source='pptx_template.name', read_only=True, default=None,
    )
    has_file = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            'id', 'pentest', 'pentest_name', 'status', 'classification',
            'version', 'format', 'generated_by', 'generated_by_name',
            'retest', 'retest_name',
            'pptx_template', 'pptx_template_name',
            'include_stakeholders',
            'overview', 'scope', 'methodology', 'observations',
            'final_considerations', 'error_message', 'has_file',
            'created', 'updated',
        ]
        read_only_fields = [
            'id', 'status', 'generated_by', 'error_message',
            'created', 'updated',
        ]

    def get_generated_by_name(self, obj):
        if obj.generated_by:
            name = f'{obj.generated_by.first_name} {obj.generated_by.last_name}'.strip()
            return name or obj.generated_by.email
        return None

    def get_has_file(self, obj):
        return bool(obj.file)


class ReportCreateSerializer(serializers.Serializer):
    classification = serializers.ChoiceField(
        choices=Report.CLASSIFICATION_CHOICES, default='tlp_red',
    )
    version = serializers.CharField(max_length=20, default='v1.0')
    format = serializers.ChoiceField(
        choices=Report.FORMAT_CHOICES, default='pdf',
    )
    retest = serializers.UUIDField(required=False, allow_null=True, default=None)
    pptx_template = serializers.UUIDField(required=False, allow_null=True, default=None)
    include_stakeholders = serializers.BooleanField(default=True)
    overview = serializers.CharField(required=False, allow_blank=True, default='')
    scope = serializers.CharField(required=False, allow_blank=True, default='')
    methodology = serializers.CharField(required=False, allow_blank=True, default='')
    observations = serializers.CharField(required=False, allow_blank=True, default='')
    final_considerations = serializers.CharField(required=False, allow_blank=True, default='')
