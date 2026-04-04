import base64
import mimetypes

from django.core.files.storage import default_storage
from rest_framework import serializers

from secmatrix.models import Activity, ActivityEvidence, OwaspTestGuide, DetectionLog, ResponseLog, TacticalPosition


class ActivityEvidenceSerializer(serializers.ModelSerializer):
    file_type_display = serializers.CharField(source='get_file_type_display', read_only=True)
    team_display = serializers.CharField(source='get_team_display', read_only=True)
    thumbnail_base64 = serializers.SerializerMethodField()
    uploaded_by_name = serializers.SerializerMethodField()
    uploaded_by_email = serializers.EmailField(source='uploaded_by.email', read_only=True, default=None)

    class Meta:
        model = ActivityEvidence
        fields = [
            'id', 'name', 'file', 'file_name', 'file_type', 'file_type_display',
            'thumbnail_base64', 'order', 'detection', 'team', 'team_display',
            'uploaded_by', 'uploaded_by_name', 'uploaded_by_email',
            'created',
        ]
        read_only_fields = ['id', 'created']

    def get_uploaded_by_name(self, obj):
        if not obj.uploaded_by:
            return None
        u = obj.uploaded_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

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


class OwaspTestGuideMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = OwaspTestGuide
        fields = ['id', 'test_id', 'name', 'name_pt']
        read_only_fields = ['id']


class ActivityListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    risk_display = serializers.CharField(source='get_risk_display', read_only=True, default=None)
    technique_name = serializers.SerializerMethodField()
    technique_mitre_id = serializers.CharField(source='technique.mitre_id', read_only=True, default=None)
    owasp_item_name = serializers.SerializerMethodField()
    owasp_item_owasp_id = serializers.CharField(source='owasp_item.owasp_id', read_only=True, default=None)
    owasp_test_guides = OwaspTestGuideMinimalSerializer(many=True, read_only=True)
    tactical_position_name = serializers.CharField(source='tactical_position.name', read_only=True, default=None)
    evidence_count = serializers.SerializerMethodField()
    detection_status = serializers.SerializerMethodField()
    response_status = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'status_display', 'risk', 'risk_display',
            'tactical_position', 'tactical_position_name',
            'origin', 'destination',
            'technique', 'technique_name', 'technique_mitre_id',
            'owasp_item', 'owasp_item_name', 'owasp_item_owasp_id',
            'owasp_test_guides',
            'depends_on_activities', 'recommendation', 'display_order',
            'evidence_count', 'detection_status', 'response_status',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'created', 'updated']

    def get_technique_name(self, obj):
        if obj.technique:
            return obj.technique.name_pt or obj.technique.name
        return None

    def get_owasp_item_name(self, obj):
        if obj.owasp_item:
            return obj.owasp_item.name_pt or obj.owasp_item.name
        return None

    def get_evidence_count(self, obj):
        return obj.evidences.filter(enabled=True).count()

    def get_detection_status(self, obj):
        if self.context.get('hide_blue_team'):
            return None
        det = DetectionLog.objects.filter(
            activity=obj, enabled=True, refuted=False,
        ).values_list('status', flat=True).first()
        return det  # None if no detection

    def get_response_status(self, obj):
        if self.context.get('hide_blue_team'):
            return None
        resp = ResponseLog.objects.filter(
            detection__activity=obj, detection__enabled=True,
            detection__refuted=False, enabled=True,
        ).values_list('status', flat=True).first()
        return resp  # None if no response


class ActivityDependencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Activity
        fields = ['id', 'name']
        read_only_fields = ['id', 'name']


class ActivityDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    risk_display = serializers.CharField(source='get_risk_display', read_only=True, default=None)
    technique_name = serializers.SerializerMethodField()
    owasp_item_name = serializers.SerializerMethodField()
    owasp_test_guides = OwaspTestGuideMinimalSerializer(many=True, read_only=True)
    tactical_position_name = serializers.CharField(source='tactical_position.name', read_only=True, default=None)
    depends_on_activities = ActivityDependencySerializer(many=True, read_only=True)
    evidences = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'pentest', 'technique', 'technique_name',
            'owasp_item', 'owasp_item_name', 'owasp_test_guides',
            'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'status_display', 'risk', 'risk_display',
            'tactical_position', 'tactical_position_name',
            'caveat_description', 'recommendation', 'display_order',
            'origin', 'destination', 'depends_on_activities',
            'evidences',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'pentest', 'created', 'updated']

    def get_technique_name(self, obj):
        if obj.technique:
            return obj.technique.name_pt or obj.technique.name
        return None

    def get_owasp_item_name(self, obj):
        if obj.owasp_item:
            return obj.owasp_item.name_pt or obj.owasp_item.name
        return None

    def get_evidences(self, obj):
        qs = obj.evidences.filter(enabled=True)
        return ActivityEvidenceSerializer(qs, many=True, context=self.context).data


class ActivityCreateUpdateSerializer(serializers.ModelSerializer):
    origin = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    destination = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    owasp_test_guide_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, write_only=True,
    )
    depends_on_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, write_only=True,
    )

    class Meta:
        model = Activity
        fields = [
            'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'risk', 'caveat_description', 'recommendation',
            'tactical_position', 'display_order',
            'origin', 'destination', 'technique', 'owasp_item',
            'owasp_test_guide_ids', 'depends_on_ids',
        ]

    def validate(self, data):
        start = data.get('start_datetime', getattr(self.instance, 'start_datetime', None))
        end = data.get('end_datetime', getattr(self.instance, 'end_datetime', None))
        if start and end and end < start:
            raise serializers.ValidationError({
                'end_datetime': 'A data/hora de conclusao deve ser posterior a data/hora de inicio.'
            })

        status = data.get('status', getattr(self.instance, 'status', None))
        caveat = data.get('caveat_description', getattr(self.instance, 'caveat_description', ''))
        if status == 'caveat' and not caveat.strip():
            raise serializers.ValidationError({
                'caveat_description': 'Descricao das ressalvas e obrigatoria quando o status for "Executado com ressalvas".'
            })

        return data

    def _set_m2m(self, activity, validated_data):
        guide_ids = validated_data.pop('owasp_test_guide_ids', None)
        dep_ids = validated_data.pop('depends_on_ids', None)
        if guide_ids is not None:
            guides = OwaspTestGuide.objects.filter(id__in=guide_ids, enabled=True)
            activity.owasp_test_guides.set(guides)
        if dep_ids is not None:
            deps = Activity.objects.filter(id__in=dep_ids, enabled=True)
            activity.depends_on_activities.set(deps)

    def create(self, validated_data):
        guide_ids = validated_data.pop('owasp_test_guide_ids', [])
        dep_ids = validated_data.pop('depends_on_ids', [])
        activity = super().create(validated_data)
        self._set_m2m(activity, {'owasp_test_guide_ids': guide_ids, 'depends_on_ids': dep_ids})
        return activity

    def update(self, instance, validated_data):
        m2m_data = {
            'owasp_test_guide_ids': validated_data.pop('owasp_test_guide_ids', None),
            'depends_on_ids': validated_data.pop('depends_on_ids', None),
        }
        activity = super().update(instance, validated_data)
        self._set_m2m(activity, m2m_data)
        return activity
