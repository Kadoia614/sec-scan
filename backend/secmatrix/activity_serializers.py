import base64
import mimetypes

from django.core.files.storage import default_storage
from rest_framework import serializers

from secmatrix.models import Activity, ActivityEvidence


class ActivityEvidenceSerializer(serializers.ModelSerializer):
    file_type_display = serializers.CharField(source='get_file_type_display', read_only=True)
    thumbnail_base64 = serializers.SerializerMethodField()

    class Meta:
        model = ActivityEvidence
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


class ActivityListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    risk_display = serializers.CharField(source='get_risk_display', read_only=True, default=None)
    technique_name = serializers.SerializerMethodField()
    technique_mitre_id = serializers.CharField(source='technique.mitre_id', read_only=True, default=None)
    owasp_item_name = serializers.SerializerMethodField()
    owasp_item_owasp_id = serializers.CharField(source='owasp_item.owasp_id', read_only=True, default=None)
    evidence_count = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'status_display', 'risk', 'risk_display',
            'origin', 'destination',
            'technique', 'technique_name', 'technique_mitre_id',
            'owasp_item', 'owasp_item_name', 'owasp_item_owasp_id',
            'depends_on', 'evidence_count',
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


class ActivityDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    risk_display = serializers.CharField(source='get_risk_display', read_only=True, default=None)
    technique_name = serializers.SerializerMethodField()
    owasp_item_name = serializers.SerializerMethodField()
    depends_on_name = serializers.CharField(source='depends_on.name', read_only=True, default=None)
    evidences = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'pentest', 'technique', 'technique_name',
            'owasp_item', 'owasp_item_name',
            'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'status_display', 'risk', 'risk_display',
            'caveat_description', 'recommendation',
            'origin', 'destination', 'depends_on', 'depends_on_name',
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

    class Meta:
        model = Activity
        fields = [
            'name', 'description', 'start_datetime', 'end_datetime',
            'status', 'risk', 'caveat_description', 'recommendation',
            'origin', 'destination', 'technique', 'owasp_item', 'depends_on',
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
