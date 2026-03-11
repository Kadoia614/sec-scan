import base64
import mimetypes

from django.core.files.storage import default_storage
from rest_framework import serializers

from secmatrix.models import Retest, RetestActivity, RetestEvidence


class RetestEvidenceSerializer(serializers.ModelSerializer):
    file_type_display = serializers.CharField(source='get_file_type_display', read_only=True)
    thumbnail_base64 = serializers.SerializerMethodField()

    class Meta:
        model = RetestEvidence
        fields = [
            'id', 'name', 'file', 'file_name', 'file_type', 'file_type_display',
            'thumbnail_base64', 'order', 'created',
        ]
        read_only_fields = ['id', 'created']

    def get_thumbnail_base64(self, obj):
        if not obj.thumbnail:
            return None
        try:
            mime, _ = mimetypes.guess_type('thumb.jpg')
            if not mime:
                mime = 'application/octet-stream'
            with default_storage.open(obj.thumbnail.name, 'rb') as f:
                content = f.read()
            b64 = base64.b64encode(content).decode('ascii')
            return f'data:{mime};base64,{b64}'
        except Exception:
            return None


class RetestActivitySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    activity_description = serializers.CharField(source='activity.description', read_only=True)
    activity_risk = serializers.CharField(source='activity.risk', read_only=True)
    activity_risk_display = serializers.CharField(source='activity.get_risk_display', read_only=True)
    activity_status = serializers.CharField(source='activity.status', read_only=True)
    activity_status_display = serializers.CharField(source='activity.get_status_display', read_only=True)
    activity_recommendation = serializers.CharField(source='activity.recommendation', read_only=True)
    activity_caveat_description = serializers.CharField(source='activity.caveat_description', read_only=True)
    activity_origin = serializers.JSONField(source='activity.origin', read_only=True)
    activity_destination = serializers.JSONField(source='activity.destination', read_only=True)
    activity_technique = serializers.UUIDField(source='activity.technique_id', read_only=True)
    activity_start_datetime = serializers.DateTimeField(source='activity.start_datetime', read_only=True)
    activity_end_datetime = serializers.DateTimeField(source='activity.end_datetime', read_only=True)
    original_evidence_count = serializers.SerializerMethodField()
    retest_evidence_count = serializers.SerializerMethodField()
    retest_evidences = serializers.SerializerMethodField()

    class Meta:
        model = RetestActivity
        fields = [
            'id', 'activity', 'status', 'status_display', 'observations',
            'activity_name', 'activity_description',
            'activity_risk', 'activity_risk_display',
            'activity_status', 'activity_status_display',
            'activity_recommendation', 'activity_caveat_description',
            'activity_origin', 'activity_destination',
            'activity_technique',
            'activity_start_datetime', 'activity_end_datetime',
            'original_evidence_count', 'retest_evidence_count',
            'retest_evidences',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'activity', 'created', 'updated']

    def get_original_evidence_count(self, obj):
        return obj.activity.evidences.filter(enabled=True).count()

    def get_retest_evidence_count(self, obj):
        return obj.evidences.filter(enabled=True).count()

    def get_retest_evidences(self, obj):
        qs = obj.evidences.filter(enabled=True)
        return RetestEvidenceSerializer(qs, many=True, context=self.context).data


class RetestActivityListSerializer(serializers.ModelSerializer):
    """Lighter serializer for list view (no evidences)."""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    activity_risk = serializers.CharField(source='activity.risk', read_only=True)
    activity_risk_display = serializers.CharField(source='activity.get_risk_display', read_only=True)
    activity_status = serializers.CharField(source='activity.status', read_only=True)
    activity_status_display = serializers.CharField(source='activity.get_status_display', read_only=True)
    activity_technique = serializers.UUIDField(source='activity.technique_id', read_only=True)
    original_evidence_count = serializers.SerializerMethodField()
    retest_evidence_count = serializers.SerializerMethodField()

    class Meta:
        model = RetestActivity
        fields = [
            'id', 'activity', 'status', 'status_display', 'observations',
            'activity_name',
            'activity_risk', 'activity_risk_display',
            'activity_status', 'activity_status_display',
            'activity_technique',
            'original_evidence_count', 'retest_evidence_count',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'activity', 'created', 'updated']

    def get_original_evidence_count(self, obj):
        return obj.activity.evidences.filter(enabled=True).count()

    def get_retest_evidence_count(self, obj):
        return obj.evidences.filter(enabled=True).count()


class RetestActivityUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RetestActivity
        fields = ['status', 'observations']


class RetestListSerializer(serializers.ModelSerializer):
    analyst_name = serializers.SerializerMethodField()
    total_activities = serializers.SerializerMethodField()
    mitigated_count = serializers.SerializerMethodField()
    not_fixed_count = serializers.SerializerMethodField()
    pending_count = serializers.SerializerMethodField()

    class Meta:
        model = Retest
        fields = [
            'id', 'name', 'analyst', 'analyst_name',
            'start_date', 'end_date',
            'total_activities', 'mitigated_count', 'not_fixed_count', 'pending_count',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'created', 'updated']

    def get_analyst_name(self, obj):
        if obj.analyst:
            name = f'{obj.analyst.first_name} {obj.analyst.last_name}'.strip()
            return name or obj.analyst.email
        return None

    def get_total_activities(self, obj):
        return obj.retest_activities.filter(enabled=True).count()

    def get_mitigated_count(self, obj):
        return obj.retest_activities.filter(enabled=True, status='mitigated').count()

    def get_not_fixed_count(self, obj):
        return obj.retest_activities.filter(enabled=True, status='not_fixed').count()

    def get_pending_count(self, obj):
        return obj.retest_activities.filter(enabled=True, status='pending').count()


class RetestDetailSerializer(RetestListSerializer):
    retest_activities = serializers.SerializerMethodField()

    class Meta(RetestListSerializer.Meta):
        fields = RetestListSerializer.Meta.fields + ['retest_activities']

    def get_retest_activities(self, obj):
        qs = obj.retest_activities.filter(enabled=True).select_related('activity', 'activity__technique')
        return RetestActivityListSerializer(qs, many=True).data


class RetestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Retest
        fields = ['name', 'analyst', 'start_date', 'end_date']

    def validate(self, data):
        start = data.get('start_date')
        end = data.get('end_date')
        if start and end and end < start:
            raise serializers.ValidationError({
                'end_date': 'A data de conclusao deve ser posterior a data de inicio.'
            })
        return data
