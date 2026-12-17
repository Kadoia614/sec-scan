import json
from datetime import timedelta

from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.decorators import require_scope
from secmatrix.models import (
    Activity, ActivityEvidence, Pentest, ScanArtifact, ScanFinding, ScanJob, ScanTask,
)
from secmatrix.scan_serializers import ScanFindingSerializer, ScanJobSerializer
from secmatrix.services.scan_service import encrypt_credentials, select_tools, validate_scan_inputs


MAX_SOURCE_ARCHIVE = 250 * 1024 * 1024
MAX_IMAGE_ARCHIVE = 4 * 1024 * 1024 * 1024
UPLOAD_FIELDS = (
    ('source_archive', 'source-input', MAX_SOURCE_ARCHIVE),
    ('image_archive', 'image-input', MAX_IMAGE_ARCHIVE),
    ('api_spec_file', 'api-spec-input', MAX_SOURCE_ARCHIVE),
)


def _pentest_access(user, pentest, manage=False):
    if not pentest.is_visible_to(user):
        return False
    if user.is_admin or user.company_memberships.filter(company=pentest.company, is_admin=True).exists():
        return True
    member = pentest.members.filter(user=user).first()
    return bool(member and not manage)


def _job_access(user, job, manage=False):
    if user.is_admin or job.created_by_id == user.id:
        return True
    return bool(job.pentest and _pentest_access(user, job.pentest, manage=manage))


def _visible_jobs(user):
    if user.is_admin:
        return ScanJob.objects.all()
    visible_pentests = Pentest.objects.visible_to(user).filter(
        Q(company__members__user=user) | Q(members__user=user)
    )
    return ScanJob.objects.filter(Q(created_by=user) | Q(pentest__in=visible_pentests)).distinct()


class ScanListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @require_scope('auth')
    def get(self, request):
        jobs = _visible_jobs(request.user).filter(enabled=True).select_related('created_by', 'pentest').prefetch_related('tasks', 'artifacts')
        return Response(ScanJobSerializer(jobs[:200], many=True, context={'request': request}).data)

    @require_scope('auth')
    @transaction.atomic
    def post(self, request):
        raw = request.data.get('inputs', {})
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                return Response({'inputs': 'Invalid JSON.'}, status=400)
        if not isinstance(raw, dict):
            return Response({'inputs': 'Inputs must be a JSON object.'}, status=400)
        raw = dict(raw)
        for field, _, maximum in UPLOAD_FIELDS:
            uploaded = request.FILES.get(field)
            if uploaded:
                if uploaded.size > maximum:
                    return Response({field: 'File exceeds the configured size limit.'}, status=413)
                raw['api_spec' if field == 'api_spec_file' else field] = True
        profile = request.data.get('profile', 'smart')
        valid_profiles = {choice[0] for choice in ScanJob.PROFILE_CHOICES}
        if profile not in valid_profiles:
            return Response({'profile': 'Invalid profile.'}, status=400)
        authorized = str(request.data.get('authorized', '')).lower() in ('true', '1', 'yes')
        active_scan = str(request.data.get('active_scan', '')).lower() in ('true', '1', 'yes')
        active_authorized = str(request.data.get('active_authorized', '')).lower() in ('true', '1', 'yes')
        try:
            clean_inputs = validate_scan_inputs(
                raw, authorized=authorized, active_scan=active_scan,
                active_authorized=active_authorized,
                confirmation=request.data.get('active_confirmation', ''),
            )
            explicit = request.data.get('tools')
            if isinstance(explicit, str):
                explicit = [item.strip() for item in explicit.split(',') if item.strip()]
            tools = select_tools(profile, clean_inputs, explicit)
            credentials = request.data.get('credentials') or {}
            if isinstance(credentials, str):
                credentials = json.loads(credentials)
            if not isinstance(credentials, dict):
                raise ValueError('Credentials must be a JSON object.')
            auth_type = (credentials.get('zap') or {}).get('type')
            if auth_type in ('script', 'client-certificate') and not request.user.is_admin:
                raise ValueError('Script and client-certificate authentication require a system administrator.')
            config = request.data.get('config') or {}
            if isinstance(config, str):
                config = json.loads(config)
            if not isinstance(config, dict):
                raise ValueError('Configuration must be a JSON object.')
            encrypted = encrypt_credentials(credentials)
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            return Response({'detail': str(exc)}, status=400)

        pentest = None
        pentest_id = request.data.get('pentest')
        if pentest_id:
            try:
                pentest = Pentest.objects.select_related('company').get(pk=pentest_id, enabled=True)
            except (Pentest.DoesNotExist, ValueError):
                return Response({'pentest': 'Pentest not found.'}, status=404)
            if not _pentest_access(request.user, pentest, manage=True) or pentest.closed:
                return Response({'pentest': 'Access denied or pentest is closed.'}, status=403)

        job = ScanJob.objects.create(
            created_by=request.user, pentest=pentest, name=request.data.get('name', '')[:255],
            profile=profile, authorized=True, active_scan=active_scan,
            active_authorized=active_authorized, inputs=clean_inputs,
            config=config, credentials_encrypted=encrypted,
            retention_until=timezone.now() + timedelta(days=30),
        )
        ScanTask.objects.bulk_create([
            ScanTask(job=job, tool=tool, order=index) for index, tool in enumerate(tools)
        ])
        for field, kind, _ in UPLOAD_FIELDS:
            uploaded = request.FILES.get(field)
            if not uploaded:
                continue
            artifact = ScanArtifact.objects.create(
                job=job, kind=kind, name=uploaded.name[:255], file=uploaded,
                content_type=uploaded.content_type or 'application/octet-stream', size=uploaded.size,
            )
            job.inputs[f'{field}_artifact'] = str(artifact.id)
        job.save(update_fields=['inputs', 'updated'])
        return Response(ScanJobSerializer(job, context={'request': request}).data, status=status.HTTP_201_CREATED)


class ScanDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, pk, manage=False):
        try:
            job = ScanJob.objects.select_related('created_by', 'pentest', 'pentest__company').prefetch_related('tasks', 'artifacts').get(pk=pk, enabled=True)
        except ScanJob.DoesNotExist:
            return None, Response({'detail': 'Scan not found.'}, status=404)
        if not _job_access(request.user, job, manage=manage):
            return None, Response({'detail': 'Access denied.'}, status=403)
        return job, None

    @require_scope('auth')
    def get(self, request, pk):
        job, error = self._get(request, pk)
        return error or Response(ScanJobSerializer(job, context={'request': request}).data)


class ScanCancelView(ScanDetailView):
    @require_scope('auth')
    def post(self, request, pk):
        job, error = self._get(request, pk, manage=True)
        if error:
            return error
        if job.status not in ('queued', 'running'):
            return Response({'detail': 'Only queued or running scans can be cancelled.'}, status=409)
        job.status = 'cancelled'
        job.finished_at = timezone.now()
        job.credentials_encrypted = ''
        job.save(update_fields=['status', 'finished_at', 'credentials_encrypted', 'updated'])
        job.tasks.filter(status='queued').update(status='cancelled', finished_at=timezone.now())
        return Response(ScanJobSerializer(job, context={'request': request}).data)


class ScanFindingListView(ScanDetailView):
    @require_scope('auth')
    def get(self, request, pk):
        job, error = self._get(request, pk)
        if error:
            return error
        findings = job.findings.filter(enabled=True).select_related('accepted_activity')
        for field in ('status', 'severity', 'tool'):
            if request.query_params.get(field):
                findings = findings.filter(**{field: request.query_params[field]})
        return Response(ScanFindingSerializer(findings, many=True).data)


class ScanFindingReviewView(ScanDetailView):
    @require_scope('auth')
    @transaction.atomic
    def post(self, request, pk, finding_pk):
        job, error = self._get(request, pk, manage=True)
        if error:
            return error
        try:
            finding = job.findings.select_for_update().get(pk=finding_pk, enabled=True)
        except ScanFinding.DoesNotExist:
            return Response({'detail': 'Finding not found.'}, status=404)
        decision = request.data.get('status')
        allowed = {choice[0] for choice in ScanFinding.STATUS_CHOICES} - {'candidate'}
        if decision not in allowed:
            return Response({'status': 'Invalid review decision.'}, status=400)
        if decision == 'accepted':
            if not job.pentest or job.pentest.closed:
                return Response({'detail': 'Accepting a finding requires an open pentest.'}, status=409)
            location = finding.location or {}
            affected = location.get('url') or location.get('path') or location.get('image') or job.inputs.get('url', '')
            activity = Activity.objects.create(
                pentest=job.pentest, name=finding.title[:255], description=finding.description,
                recommendation=finding.recommendation, risk=finding.severity if finding.severity != 'unknown' else 'info',
                status='success', destination=[str(affected)] if affected else [],
            )
            evidence = json.dumps({
                'tool': finding.tool, 'rule_id': finding.rule_id, 'location': location,
                'identifiers': finding.identifiers, 'evidence': finding.evidence,
                'references': finding.references,
            }, indent=2, ensure_ascii=False)
            ActivityEvidence.objects.create(
                activity=activity, name='SecScan automated evidence', file_name='secscan-evidence.json',
                file_type='text', uploaded_by=request.user,
                file=ContentFile(evidence.encode('utf-8'), name='secscan-evidence.json'),
            )
            finding.accepted_activity = activity
        finding.status = decision
        finding.reviewed_by = request.user
        finding.reviewed_at = timezone.now()
        finding.save()
        return Response(ScanFindingSerializer(finding).data)


class ScanArtifactDownloadView(ScanDetailView):
    @require_scope('auth')
    def get(self, request, pk, artifact_pk):
        job, error = self._get(request, pk)
        if error:
            return error
        try:
            artifact = job.artifacts.get(pk=artifact_pk, enabled=True)
        except ScanArtifact.DoesNotExist:
            return Response({'detail': 'Artifact not found.'}, status=404)
        return FileResponse(artifact.file.open('rb'), as_attachment=True, filename=artifact.name, content_type=artifact.content_type)
