from rest_framework import serializers

from secmatrix.models import ScanArtifact, ScanFinding, ScanJob, ScanTask


class ScanTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScanTask
        exclude = ['enabled']


class ScanFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScanFinding
        exclude = ['enabled']
        read_only_fields = [field.name for field in ScanFinding._meta.fields]


class ScanArtifactSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = ScanArtifact
        fields = ['id', 'task', 'kind', 'name', 'content_type', 'size', 'sha256', 'created', 'download_url']

    def get_download_url(self, obj):
        return f'/api/scans/{obj.job_id}/artifacts/{obj.id}/download/'


class ScanJobSerializer(serializers.ModelSerializer):
    tasks = ScanTaskSerializer(many=True, read_only=True)
    finding_counts = serializers.SerializerMethodField()
    artifacts = ScanArtifactSerializer(many=True, read_only=True)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True, default=None)

    class Meta:
        model = ScanJob
        exclude = ['credentials_encrypted', 'enabled']
        read_only_fields = [
            'id', 'created_by', 'status', 'progress', 'current_tool', 'error', 'summary',
            'started_at', 'finished_at', 'heartbeat_at', 'retention_until', 'created', 'updated',
        ]

    def get_finding_counts(self, obj):
        counts = {severity: 0 for severity in ('critical', 'high', 'medium', 'low', 'info', 'unknown')}
        for severity in obj.findings.filter(enabled=True).values_list('severity', flat=True):
            counts[severity if severity in counts else 'unknown'] += 1
        counts['total'] = sum(counts.values())
        return counts
