import base64
import mimetypes

from django.core.files.storage import default_storage
from rest_framework import serializers

from secmatrix.models import DetectionLog, DetectionTool, ResponseLog, DetectionEvidence, TacticalPosition


class DetectionToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetectionTool
        fields = ['id', 'name', 'order']
        read_only_fields = ['id']


class TacticalPositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TacticalPosition
        fields = ['id', 'name', 'order']
        read_only_fields = ['id']


class DetectionEvidenceSerializer(serializers.ModelSerializer):
    file_type_display = serializers.CharField(source='get_file_type_display', read_only=True)
    thumbnail_base64 = serializers.SerializerMethodField()

    class Meta:
        model = DetectionEvidence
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


class ResponseLogListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    responded_by_name = serializers.SerializerMethodField()
    responded_by_email = serializers.EmailField(source='responded_by.email', read_only=True)
    evidence_count = serializers.SerializerMethodField()

    class Meta:
        model = ResponseLog
        fields = [
            'id', 'detection', 'responded_by', 'responded_by_name', 'responded_by_email',
            'response_started_at', 'response_completed_at',
            'containment_action', 'eradication_action', 'recovery_action',
            'status', 'status_display', 'observations',
            'evidence_count',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'created', 'updated']

    def get_responded_by_name(self, obj):
        u = obj.responded_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_evidence_count(self, obj):
        return obj.evidences.filter(enabled=True).count()


class ResponseLogDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    responded_by_name = serializers.SerializerMethodField()
    responded_by_email = serializers.EmailField(source='responded_by.email', read_only=True)
    evidences = serializers.SerializerMethodField()

    class Meta:
        model = ResponseLog
        fields = [
            'id', 'detection', 'responded_by', 'responded_by_name', 'responded_by_email',
            'response_started_at', 'response_completed_at',
            'containment_action', 'eradication_action', 'recovery_action',
            'status', 'status_display', 'observations',
            'evidences',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'created', 'updated']

    def get_responded_by_name(self, obj):
        u = obj.responded_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_evidences(self, obj):
        qs = obj.evidences.filter(enabled=True)
        return DetectionEvidenceSerializer(qs, many=True, context=self.context).data


class ResponseLogCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResponseLog
        fields = [
            'response_started_at', 'response_completed_at',
            'containment_action', 'eradication_action', 'recovery_action',
            'status', 'observations',
        ]

    def validate(self, data):
        started = data.get('response_started_at', getattr(self.instance, 'response_started_at', None))
        completed = data.get('response_completed_at', getattr(self.instance, 'response_completed_at', None))
        if started and completed and completed < started:
            raise serializers.ValidationError({
                'response_completed_at': 'A data de conclusao deve ser posterior a data de inicio.'
            })
        return data


class DetectionLogListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    status_tool_display = serializers.CharField(source='get_status_tool_display', read_only=True)
    status_siem_display = serializers.CharField(source='get_status_siem_display', read_only=True)
    confidence_display = serializers.CharField(source='get_confidence_display', read_only=True)
    detection_method_display = serializers.CharField(source='get_detection_method_display', read_only=True)
    detected_by_name = serializers.SerializerMethodField()
    detected_by_email = serializers.EmailField(source='detected_by.email', read_only=True)
    activity_name = serializers.CharField(source='activity.name', read_only=True, default=None)
    tactical_position_name = serializers.CharField(source='tactical_position.name', read_only=True, default=None)
    evidence_count = serializers.SerializerMethodField()
    response_count = serializers.SerializerMethodField()
    earliest_response_started_at = serializers.SerializerMethodField()
    refuted_by_name = serializers.SerializerMethodField()
    refuted_by_email = serializers.EmailField(source='refuted_by.email', read_only=True, default=None)
    tools = DetectionToolSerializer(many=True, read_only=True)

    class Meta:
        model = DetectionLog
        fields = [
            'id', 'pentest', 'activity', 'activity_name',
            'detected_by', 'detected_by_name', 'detected_by_email',
            'detected_at', 'detection_method', 'detection_method_display',
            'detection_source', 'alert_triggered_at',
            'is_true_positive', 'confidence', 'confidence_display',
            'status', 'status_display',
            'status_tool', 'status_tool_display',
            'status_siem', 'status_siem_display',
            'tactical_position', 'tactical_position_name',
            'tools', 'tool_other',
            'tool_detected_at', 'tool_contained_at',
            'siem_detected_at', 'siem_contained_at',
            'observations',
            'refuted', 'refuted_by', 'refuted_by_name', 'refuted_by_email',
            'refuted_at', 'refutation_reason',
            'evidence_count', 'response_count', 'earliest_response_started_at',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'created', 'updated']

    def get_detected_by_name(self, obj):
        u = obj.detected_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_refuted_by_name(self, obj):
        if not obj.refuted_by:
            return None
        u = obj.refuted_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_evidence_count(self, obj):
        return obj.evidences.filter(enabled=True).count()

    def get_response_count(self, obj):
        return obj.responses.filter(enabled=True).count()

    def get_earliest_response_started_at(self, obj):
        resp = obj.responses.filter(enabled=True).order_by('response_started_at').first()
        return resp.response_started_at if resp else None


class DetectionLogDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    status_tool_display = serializers.CharField(source='get_status_tool_display', read_only=True)
    status_siem_display = serializers.CharField(source='get_status_siem_display', read_only=True)
    confidence_display = serializers.CharField(source='get_confidence_display', read_only=True)
    detection_method_display = serializers.CharField(source='get_detection_method_display', read_only=True)
    detected_by_name = serializers.SerializerMethodField()
    detected_by_email = serializers.EmailField(source='detected_by.email', read_only=True)
    activity_name = serializers.CharField(source='activity.name', read_only=True, default=None)
    tactical_position_name = serializers.CharField(source='tactical_position.name', read_only=True, default=None)
    refuted_by_name = serializers.SerializerMethodField()
    refuted_by_email = serializers.EmailField(source='refuted_by.email', read_only=True, default=None)
    evidences = serializers.SerializerMethodField()
    responses = serializers.SerializerMethodField()
    tools = DetectionToolSerializer(many=True, read_only=True)

    class Meta:
        model = DetectionLog
        fields = [
            'id', 'pentest', 'activity', 'activity_name',
            'detected_by', 'detected_by_name', 'detected_by_email',
            'detected_at', 'detection_method', 'detection_method_display',
            'detection_source', 'alert_triggered_at',
            'is_true_positive', 'confidence', 'confidence_display',
            'status', 'status_display',
            'status_tool', 'status_tool_display',
            'status_siem', 'status_siem_display',
            'tactical_position', 'tactical_position_name',
            'tools', 'tool_other',
            'tool_detected_at', 'tool_contained_at',
            'siem_detected_at', 'siem_contained_at',
            'observations',
            'refuted', 'refuted_by', 'refuted_by_name', 'refuted_by_email',
            'refuted_at', 'refutation_reason',
            'evidences', 'responses',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'pentest', 'created', 'updated']

    def get_detected_by_name(self, obj):
        u = obj.detected_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_refuted_by_name(self, obj):
        if not obj.refuted_by:
            return None
        u = obj.refuted_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_evidences(self, obj):
        qs = obj.evidences.filter(enabled=True)
        return DetectionEvidenceSerializer(qs, many=True, context=self.context).data

    def get_responses(self, obj):
        qs = obj.responses.filter(enabled=True).select_related('responded_by')
        return ResponseLogListSerializer(qs, many=True).data


class DetectionLogCreateUpdateSerializer(serializers.ModelSerializer):
    tool_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, write_only=True,
    )

    class Meta:
        model = DetectionLog
        fields = [
            'activity', 'detected_at', 'detection_method', 'detection_source',
            'alert_triggered_at', 'is_true_positive', 'confidence',
            'status', 'status_tool', 'status_siem',
            'tactical_position',
            'tool_ids', 'tool_other',
            'tool_detected_at', 'tool_contained_at',
            'siem_detected_at', 'siem_contained_at',
            'observations',
        ]

    def create(self, validated_data):
        tool_ids = validated_data.pop('tool_ids', [])
        detection = super().create(validated_data)
        if tool_ids:
            tools = DetectionTool.objects.filter(id__in=tool_ids, enabled=True)
            detection.tools.set(tools)
        return detection

    def update(self, instance, validated_data):
        tool_ids = validated_data.pop('tool_ids', None)
        detection = super().update(instance, validated_data)
        if tool_ids is not None:
            tools = DetectionTool.objects.filter(id__in=tool_ids, enabled=True)
            detection.tools.set(tools)
        return detection


class DetectionRefuteSerializer(serializers.Serializer):
    refutation_reason = serializers.CharField(
        required=True,
        min_length=1,
        error_messages={
            'required': 'O motivo da refutacao e obrigatorio.',
            'blank': 'O motivo da refutacao e obrigatorio.',
        },
    )
