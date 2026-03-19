import os

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import models as db_models
from django.db.models import Avg, Count, Q, F, ExpressionWrapper, DurationField
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.decorators import require_scope
from secmatrix.models import (
    Pentest, PentestMember, Activity,
    DetectionLog, DetectionTool, ResponseLog, DetectionEvidence,
)
from secmatrix.detection_serializers import (
    DetectionLogListSerializer,
    DetectionLogDetailSerializer,
    DetectionLogCreateUpdateSerializer,
    DetectionRefuteSerializer,
    DetectionToolSerializer,
    ResponseLogListSerializer,
    ResponseLogDetailSerializer,
    ResponseLogCreateUpdateSerializer,
    DetectionEvidenceSerializer,
)


class DetectionToolListView(APIView):
    """List all enabled detection tools (for dropdown)."""
    permission_classes = [IsAuthenticated]

    @require_scope(required_scope='auth')
    def get(self, request):
        tools = DetectionTool.objects.filter(enabled=True)
        serializer = DetectionToolSerializer(tools, many=True)
        return Response(serializer.data)


class DetectionBaseView(APIView):
    permission_classes = [IsAuthenticated]

    def _is_pentest_active(self, pentest):
        """Check if the pentest is currently within its execution period."""
        from datetime import date
        today = date.today()
        return pentest.start_date <= today <= pentest.end_date

    def _get_membership(self, user, pentest):
        return pentest.members.filter(user=user).first()

    def _can_view_pentest(self, user, pentest):
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        membership = self._get_membership(user, pentest)
        if not membership:
            return False
        if membership.team == 'blue_team' and not pentest.blue_team_enabled:
            return False
        # Red team cannot see detections while pentest is active
        if membership.team == 'red_team' and self._is_pentest_active(pentest):
            return False
        return True

    def _is_blue_purple_or_admin(self, user, pentest):
        """Check if user is blue/purple team member, company admin, or system admin."""
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        membership = self._get_membership(user, pentest)
        if not membership:
            return False
        return membership.team in ('blue_team', 'purple_team')

    def _is_red_purple_or_admin(self, user, pentest):
        """Check if user is red/purple team member, company admin, or system admin.
        Red team can only refute AFTER the pentest period ends."""
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        membership = self._get_membership(user, pentest)
        if not membership:
            return False
        if membership.team == 'red_team' and self._is_pentest_active(pentest):
            return False
        return membership.team in ('red_team', 'purple_team')

    def get_pentest(self, pk, user):
        """Returns (pentest, error_response). Enforces blue_team_enabled."""
        try:
            pentest = Pentest.objects.select_related('company', 'pentest_type').get(
                pk=pk, enabled=True
            )
        except Pentest.DoesNotExist:
            return None, Response(
                {'detail': 'Teste de invasao nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not pentest.blue_team_enabled:
            return None, Response(
                {'detail': 'Blue Team nao esta habilitado para este teste.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not self._can_view_pentest(user, pentest):
            return None, Response(
                {'detail': 'Acesso negado.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        return pentest, None

    def _check_write_access(self, user, pentest):
        """Only blue/purple team, company admin, or system admin can write detection data."""
        if pentest.closed:
            return Response(
                {'detail': 'Este teste está encerrado e não pode ser alterado.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not self._is_blue_purple_or_admin(user, pentest):
            return Response(
                {'detail': 'Apenas membros do Blue Team ou Purple Team podem registrar Detecções.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


# ──────────────────────────────────────────────
# Detection Logs
# ──────────────────────────────────────────────

class DetectionLogListCreateView(DetectionBaseView):

    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        detections = DetectionLog.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('activity', 'detected_by')

        activity_filter = request.query_params.get('activity')
        if activity_filter:
            detections = detections.filter(activity_id=activity_filter)

        true_positive_filter = request.query_params.get('is_true_positive')
        if true_positive_filter is not None:
            detections = detections.filter(is_true_positive=true_positive_filter.lower() == 'true')

        status_filter = request.query_params.get('status')
        if status_filter:
            detections = detections.filter(status=status_filter)

        serializer = DetectionLogListSerializer(detections, many=True)
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        serializer = DetectionLogCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Validate activity belongs to this pentest if provided
        activity = serializer.validated_data.get('activity')
        if activity and activity.pentest_id != pentest.id:
            return Response(
                {'detail': 'A atividade nao pertence a este teste.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        detection = serializer.save(
            pentest=pentest,
            detected_by=request.user,
        )
        return Response(
            DetectionLogDetailSerializer(detection, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class DetectionLogDetailView(DetectionBaseView):

    def _get_detection(self, pk, detection_pk, user):
        pentest, error = self.get_pentest(pk, user)
        if error:
            return None, None, error

        try:
            detection = DetectionLog.objects.select_related(
                'activity', 'detected_by'
            ).get(pk=detection_pk, pentest=pentest, enabled=True)
        except DetectionLog.DoesNotExist:
            return None, None, Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return pentest, detection, None

    @require_scope(required_scope='auth')
    def get(self, request, pk, detection_pk):
        pentest, detection, error = self._get_detection(pk, detection_pk, request.user)
        if error:
            return error

        serializer = DetectionLogDetailSerializer(detection, context={'request': request})
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def put(self, request, pk, detection_pk):
        pentest, detection, error = self._get_detection(pk, detection_pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        serializer = DetectionLogCreateUpdateSerializer(detection, data=request.data)
        serializer.is_valid(raise_exception=True)

        activity = serializer.validated_data.get('activity')
        if activity and activity.pentest_id != pentest.id:
            return Response(
                {'detail': 'A atividade nao pertence a este teste.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()
        return Response(
            DetectionLogDetailSerializer(detection, context={'request': request}).data,
        )

    @require_scope(required_scope='auth')
    def delete(self, request, pk, detection_pk):
        pentest, detection, error = self._get_detection(pk, detection_pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        detection.enabled = False
        detection.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ──────────────────────────────────────────────
# Refutation (Purple/Red Team)
# ──────────────────────────────────────────────

class DetectionRefuteView(DetectionBaseView):
    """
    Allows Purple/Red Team to refute a Blue Team detection.
    Refuted detections are kept for history but excluded from metrics.
    """

    @require_scope(required_scope='auth')
    def post(self, request, pk, detection_pk):
        """Refute a detection — requires reason."""
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        if not self._is_red_purple_or_admin(request.user, pentest):
            return Response(
                {'detail': 'Apenas membros do Purple Team ou Red Team podem refutar Detecções.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            detection = DetectionLog.objects.select_related(
                'activity', 'detected_by'
            ).get(pk=detection_pk, pentest=pentest, enabled=True)
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if detection.refuted:
            return Response(
                {'detail': 'Esta deteccao ja foi refutada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = DetectionRefuteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        from django.utils import timezone
        detection.refuted = True
        detection.refuted_by = request.user
        detection.refuted_at = timezone.now()
        detection.refutation_reason = serializer.validated_data['refutation_reason']
        detection.save(update_fields=[
            'refuted', 'refuted_by', 'refuted_at', 'refutation_reason', 'updated',
        ])

        return Response(
            DetectionLogDetailSerializer(detection, context={'request': request}).data,
        )

    @require_scope(required_scope='auth')
    def delete(self, request, pk, detection_pk):
        """Undo a refutation — restores the detection to active state."""
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        if not self._is_red_purple_or_admin(request.user, pentest):
            return Response(
                {'detail': 'Apenas membros do Purple Team ou Red Team podem desfazer refutacoes.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            detection = DetectionLog.objects.select_related(
                'activity', 'detected_by'
            ).get(pk=detection_pk, pentest=pentest, enabled=True)
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not detection.refuted:
            return Response(
                {'detail': 'Esta deteccao nao esta refutada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        detection.refuted = False
        detection.refuted_by = None
        detection.refuted_at = None
        detection.refutation_reason = ''
        detection.save(update_fields=[
            'refuted', 'refuted_by', 'refuted_at', 'refutation_reason', 'updated',
        ])

        return Response(
            DetectionLogDetailSerializer(detection, context={'request': request}).data,
        )


# ──────────────────────────────────────────────
# Response Logs
# ──────────────────────────────────────────────

class ResponseLogListCreateView(DetectionBaseView):

    @require_scope(required_scope='auth')
    def get(self, request, pk, detection_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            detection = DetectionLog.objects.get(
                pk=detection_pk, pentest=pentest, enabled=True
            )
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        responses = detection.responses.filter(enabled=True).select_related('responded_by')
        serializer = ResponseLogListSerializer(responses, many=True)
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def post(self, request, pk, detection_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        try:
            detection = DetectionLog.objects.get(
                pk=detection_pk, pentest=pentest, enabled=True
            )
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ResponseLogCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        response_log = serializer.save(
            detection=detection,
            responded_by=request.user,
        )
        return Response(
            ResponseLogDetailSerializer(response_log, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ResponseLogDetailView(DetectionBaseView):

    def _get_response(self, pk, detection_pk, response_pk, user):
        pentest, error = self.get_pentest(pk, user)
        if error:
            return None, None, error

        try:
            response_log = ResponseLog.objects.select_related(
                'detection', 'responded_by'
            ).get(
                pk=response_pk,
                detection__pk=detection_pk,
                detection__pentest=pentest,
                enabled=True,
            )
        except ResponseLog.DoesNotExist:
            return None, None, Response(
                {'detail': 'Resposta nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return pentest, response_log, None

    @require_scope(required_scope='auth')
    def get(self, request, pk, detection_pk, response_pk):
        pentest, response_log, error = self._get_response(
            pk, detection_pk, response_pk, request.user
        )
        if error:
            return error

        serializer = ResponseLogDetailSerializer(response_log, context={'request': request})
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def put(self, request, pk, detection_pk, response_pk):
        pentest, response_log, error = self._get_response(
            pk, detection_pk, response_pk, request.user
        )
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        serializer = ResponseLogCreateUpdateSerializer(response_log, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            ResponseLogDetailSerializer(response_log, context={'request': request}).data,
        )

    @require_scope(required_scope='auth')
    def delete(self, request, pk, detection_pk, response_pk):
        pentest, response_log, error = self._get_response(
            pk, detection_pk, response_pk, request.user
        )
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        response_log.enabled = False
        response_log.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ──────────────────────────────────────────────
# Detection Evidence (upload for detections and responses)
# ──────────────────────────────────────────────

class DetectionEvidenceListCreateView(DetectionBaseView):
    parser_classes = [MultiPartParser, FormParser]

    @require_scope(required_scope='auth')
    def get(self, request, pk, detection_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            detection = DetectionLog.objects.get(
                pk=detection_pk, pentest=pentest, enabled=True
            )
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        evidences = detection.evidences.filter(enabled=True)
        serializer = DetectionEvidenceSerializer(
            evidences, many=True, context={'request': request}
        )
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def post(self, request, pk, detection_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        try:
            detection = DetectionLog.objects.get(
                pk=detection_pk, pentest=pentest, enabled=True
            )
        except DetectionLog.DoesNotExist:
            return Response(
                {'detail': 'Deteccao nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response(
                {'detail': 'Nenhum arquivo enviado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Determine type from request or auto-detect for images
        image_extensions = {'.jpg', '.jpeg', '.gif', '.png', '.mp4'}
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext in image_extensions:
            file_type = 'image'
        else:
            file_type = request.data.get('file_type', 'other')
            if file_type not in dict(DetectionEvidence.TYPE_CHOICES):
                file_type = 'other'

        # Determine parent (detection or response)
        response_pk = request.data.get('response_id')
        response_log = None
        if response_pk:
            try:
                response_log = ResponseLog.objects.get(
                    pk=response_pk, detection=detection, enabled=True
                )
            except ResponseLog.DoesNotExist:
                return Response(
                    {'detail': 'Resposta nao encontrada.'},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # Auto-assign next order
        if response_log:
            max_order = response_log.evidences.filter(enabled=True).aggregate(
                m=db_models.Max('order')
            )['m'] or 0
        else:
            max_order = detection.evidences.filter(enabled=True).aggregate(
                m=db_models.Max('order')
            )['m'] or 0
        next_order = max_order + 1

        evidence = DetectionEvidence.objects.create(
            detection=detection if not response_log else None,
            response=response_log,
            file='',
            file_name=uploaded_file.name,
            file_type=file_type,
            order=next_order,
        )

        file_path = os.path.join(
            'detection_evidences', str(pentest.company_id), str(pentest.id), str(evidence.id)
        )

        file_content = uploaded_file.read()
        saved_path = default_storage.save(file_path, ContentFile(file_content))
        evidence.file = saved_path

        # Generate thumbnail for images
        thumbnail_extensions = {'.jpg', '.jpeg', '.gif', '.png'}
        if ext in thumbnail_extensions:
            try:
                from PIL import Image as PILImage
                from io import BytesIO

                img = PILImage.open(BytesIO(file_content))
                img.thumbnail((200, 200))
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                thumb_io = BytesIO()
                img.save(thumb_io, format='JPEG', quality=80)
                thumb_io.seek(0)
                thumb_path = file_path + '_thumb'
                saved_thumb = default_storage.save(thumb_path, ContentFile(thumb_io.read()))
                evidence.thumbnail = saved_thumb
            except Exception:
                pass

        evidence.save(update_fields=['file', 'thumbnail'])

        serializer = DetectionEvidenceSerializer(evidence, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class DetectionEvidenceDetailView(DetectionBaseView):

    @require_scope(required_scope='auth')
    def get(self, request, pk, detection_pk, evidence_pk):
        """Download a detection evidence file."""
        import mimetypes as mt
        from django.http import StreamingHttpResponse

        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            evidence = DetectionEvidence.objects.get(
                pk=evidence_pk, enabled=True,
            )
            if evidence.detection:
                if evidence.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            elif evidence.response:
                if evidence.response.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            else:
                raise DetectionEvidence.DoesNotExist
        except DetectionEvidence.DoesNotExist:
            return Response(
                {'detail': 'Evidencia nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not evidence.file or not default_storage.exists(evidence.file.name):
            return Response(
                {'detail': 'Arquivo nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        file_handle = default_storage.open(evidence.file.name, 'rb')
        mime, _ = mt.guess_type(evidence.file_name)
        if not mime:
            mime = 'application/octet-stream'

        response = StreamingHttpResponse(file_handle, content_type=mime)
        response['Content-Disposition'] = f'inline; filename="{evidence.file_name}"'
        return response

    @require_scope(required_scope='auth')
    def delete(self, request, pk, detection_pk, evidence_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        try:
            evidence = DetectionEvidence.objects.get(
                pk=evidence_pk,
                enabled=True,
            )
            # Verify it belongs to this pentest's detection
            if evidence.detection:
                if evidence.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            elif evidence.response:
                if evidence.response.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            else:
                raise DetectionEvidence.DoesNotExist
        except DetectionEvidence.DoesNotExist:
            return Response(
                {'detail': 'Evidencia nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        evidence.enabled = False
        evidence.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @require_scope(required_scope='auth')
    def patch(self, request, pk, detection_pk, evidence_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        write_error = self._check_write_access(request.user, pentest)
        if write_error:
            return write_error

        try:
            evidence = DetectionEvidence.objects.get(
                pk=evidence_pk, enabled=True,
            )
            if evidence.detection:
                if evidence.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            elif evidence.response:
                if evidence.response.detection.pentest_id != pentest.id:
                    raise DetectionEvidence.DoesNotExist
            else:
                raise DetectionEvidence.DoesNotExist
        except DetectionEvidence.DoesNotExist:
            return Response(
                {'detail': 'Evidencia nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        name = request.data.get('name')
        if name is not None:
            evidence.name = name
            evidence.save(update_fields=['name', 'updated'])

        return Response({'id': str(evidence.id), 'name': evidence.name})


# ──────────────────────────────────────────────
# Metrics
# ──────────────────────────────────────────────

class DetectionMetricsView(DetectionBaseView):
    """
    Calculates Blue Team / Purple Team metrics for a pentest:
    - MTTD (Mean Time To Detect)
    - MTTR (Mean Time To Respond)
    - Detection Coverage
    - False Positive Rate
    - False Negative Rate
    - Simulation Efficiency
    """

    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        # All red team activities (attack scenarios)
        total_activities = Activity.objects.filter(
            pentest=pentest, enabled=True,
        )

        total_count = total_activities.count()

        # All detection logs for this pentest (exclude refuted)
        all_detections = DetectionLog.objects.filter(
            pentest=pentest, enabled=True, refuted=False,
        )

        # True positive detections (linked to an activity)
        true_positive_detections = all_detections.filter(
            is_true_positive=True, activity__isnull=False,
        )

        # False positive detections
        false_positive_detections = all_detections.filter(is_true_positive=False)

        # Activities that were detected (true positives)
        detected_activity_ids = true_positive_detections.values_list(
            'activity_id', flat=True
        ).distinct()
        detected_count = total_activities.filter(id__in=detected_activity_ids).count()

        # Activities not detected (false negatives)
        undetected_count = total_count - detected_count

        # ── MTTD (Mean Time To Detect) ──
        # For each detected activity: first detection time - activity start_datetime
        mttd_seconds = None
        if detected_count > 0:
            # Get earliest detection per activity
            from django.db.models import Min
            earliest_detections = true_positive_detections.filter(
                activity__start_datetime__isnull=False,
            ).values('activity_id').annotate(
                first_detected=Min('detected_at'),
            )

            total_detect_time = 0
            mttd_count = 0
            for entry in earliest_detections:
                activity = total_activities.filter(id=entry['activity_id']).first()
                if activity and activity.start_datetime:
                    delta = (entry['first_detected'] - activity.start_datetime).total_seconds()
                    if delta >= 0:
                        total_detect_time += delta
                        mttd_count += 1

            if mttd_count > 0:
                mttd_seconds = total_detect_time / mttd_count

        # ── MTTR (Mean Time To Respond) ──
        # For each detection with a completed response: response_completed - detected_at
        mttr_seconds = None
        completed_responses = ResponseLog.objects.filter(
            detection__pentest=pentest,
            detection__enabled=True,
            detection__refuted=False,
            enabled=True,
            response_completed_at__isnull=False,
        ).select_related('detection')

        if completed_responses.exists():
            total_response_time = 0
            mttr_count = 0
            for resp in completed_responses:
                delta = (resp.response_completed_at - resp.detection.detected_at).total_seconds()
                if delta >= 0:
                    total_response_time += delta
                    mttr_count += 1

            if mttr_count > 0:
                mttr_seconds = total_response_time / mttr_count

        # ── Detection Coverage ──
        # Count activities with detection status indicating some form of detection
        _detected_statuses = ('blocked', 'partial_block', 'detected', 'partial_detect')
        overall_detected = all_detections.filter(
            activity__isnull=False,
            status__in=_detected_statuses,
        ).values('activity_id').distinct().count()

        detection_coverage = 0
        if total_count > 0:
            detection_coverage = round((overall_detected / total_count) * 100, 2)

        # ── False Positive Rate ──
        total_detections = all_detections.count()
        false_positive_count = false_positive_detections.count()
        false_positive_rate = 0
        if total_detections > 0:
            false_positive_rate = round((false_positive_count / total_detections) * 100, 2)

        # ── False Negative Rate ──
        false_negative_rate = 0
        if total_count > 0:
            false_negative_rate = round((undetected_count / total_count) * 100, 2)

        # ── Simulation Efficiency ──
        # Activities that have both detection AND at least one completed response
        activities_with_response = ResponseLog.objects.filter(
            detection__pentest=pentest,
            detection__enabled=True,
            detection__refuted=False,
            detection__is_true_positive=True,
            detection__activity__isnull=False,
            enabled=True,
            response_completed_at__isnull=False,
        ).values_list('detection__activity_id', flat=True).distinct()

        fully_handled_count = total_activities.filter(
            id__in=activities_with_response
        ).count()

        simulation_efficiency = 0
        if total_count > 0:
            simulation_efficiency = round((fully_handled_count / total_count) * 100, 2)

        # ── Per-activity breakdown ──
        activity_breakdown = []
        for activity in total_activities.select_related('technique', 'owasp_item'):
            activity_detections = true_positive_detections.filter(activity=activity)
            first_detection = activity_detections.order_by('detected_at').first()

            detect_time = None
            response_time = None
            detection_status = 'undetected'

            if first_detection:
                detection_status = 'detected'
                if activity.start_datetime:
                    detect_time = (first_detection.detected_at - activity.start_datetime).total_seconds()

                # Check for response
                first_response = ResponseLog.objects.filter(
                    detection__in=activity_detections,
                    enabled=True,
                    response_completed_at__isnull=False,
                ).order_by('response_completed_at').first()

                if first_response:
                    detection_status = 'responded'
                    response_time = (
                        first_response.response_completed_at - first_detection.detected_at
                    ).total_seconds()

            activity_breakdown.append({
                'activity_id': str(activity.id),
                'activity_name': activity.name,
                'status': activity.status,
                'risk': activity.risk,
                'technique_name': (activity.technique.name_pt or activity.technique.name) if activity.technique else None,
                'detection_status': detection_status,
                'detect_time_seconds': detect_time,
                'response_time_seconds': response_time,
            })

        return Response({
            'summary': {
                'total_activities': total_count,
                'detected_activities': detected_count,
                'undetected_activities': undetected_count,
                'total_detections': total_detections,
                'true_positive_detections': true_positive_detections.count(),
                'false_positive_detections': false_positive_count,
                'fully_handled_activities': fully_handled_count,
            },
            'metrics': {
                'mttd_seconds': mttd_seconds,
                'mttd_formatted': _format_duration(mttd_seconds) if mttd_seconds else None,
                'mttr_seconds': mttr_seconds,
                'mttr_formatted': _format_duration(mttr_seconds) if mttr_seconds else None,
                'detection_coverage': detection_coverage,
                'false_positive_rate': false_positive_rate,
                'false_negative_rate': false_negative_rate,
                'simulation_efficiency': simulation_efficiency,
            },
            'activity_breakdown': activity_breakdown,
        })


def _format_duration(seconds):
    """Format seconds into a human-readable duration string."""
    if seconds is None:
        return None
    seconds = int(seconds)
    if seconds < 60:
        return f'{seconds}s'
    minutes = seconds // 60
    secs = seconds % 60
    if minutes < 60:
        return f'{minutes}m {secs}s'
    hours = minutes // 60
    mins = minutes % 60
    if hours < 24:
        return f'{hours}h {mins}m'
    days = hours // 24
    hrs = hours % 24
    return f'{days}d {hrs}h {mins}m'
