import os

from django.conf import settings as django_settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.decorators import require_scope
from secmatrix.models import Activity, ActivityEvidence, Pentest, MitreTechnique
from secmatrix.activity_serializers import (
    ActivityListSerializer,
    ActivityDetailSerializer,
    ActivityCreateUpdateSerializer,
    ActivityEvidenceSerializer,
)


class ActivityBaseView(APIView):
    permission_classes = [IsAuthenticated]

    def _can_view_pentest(self, user, pentest):
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        membership = pentest.members.filter(user=user).first()
        if not membership:
            return False
        if membership.team == 'blue_team' and not pentest.blue_team_enabled:
            return False
        return True

    def _has_pentest_access(self, user, pentest):
        if user.is_admin:
            return True
        return user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists()

    def get_pentest(self, pk, user, manage=False):
        try:
            pentest = Pentest.objects.select_related('company').get(pk=pk, enabled=True)
        except Pentest.DoesNotExist:
            return None, Response(
                {'detail': 'Teste de invasao nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if manage:
            if not self._has_pentest_access(user, pentest):
                return None, Response(
                    {'detail': 'Acesso negado.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
        else:
            if not self._can_view_pentest(user, pentest):
                return None, Response(
                    {'detail': 'Acesso negado.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        return pentest, None


class ActivityListCreateView(ActivityBaseView):

    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        activities = Activity.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('technique')

        technique_id = request.query_params.get('technique')
        if technique_id:
            activities = activities.filter(technique_id=technique_id)

        serializer = ActivityListSerializer(activities, many=True)
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        serializer = ActivityCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        activity = serializer.save(pentest=pentest)
        return Response(
            ActivityDetailSerializer(activity, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ActivityDetailView(ActivityBaseView):

    @require_scope(required_scope='auth')
    def get(self, request, pk, activity_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            activity = Activity.objects.select_related('technique').get(
                pk=activity_pk, pentest=pentest, enabled=True
            )
        except Activity.DoesNotExist:
            return Response(
                {'detail': 'Cenario nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ActivityDetailSerializer(activity, context={'request': request})
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def put(self, request, pk, activity_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            activity = Activity.objects.get(
                pk=activity_pk, pentest=pentest, enabled=True
            )
        except Activity.DoesNotExist:
            return Response(
                {'detail': 'Cenario nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ActivityCreateUpdateSerializer(activity, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            ActivityDetailSerializer(activity, context={'request': request}).data,
        )

    @require_scope(required_scope='auth')
    def delete(self, request, pk, activity_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            activity = Activity.objects.get(
                pk=activity_pk, pentest=pentest, enabled=True
            )
        except Activity.DoesNotExist:
            return Response(
                {'detail': 'Cenario nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        activity.enabled = False
        activity.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ActivityEvidenceListCreateView(ActivityBaseView):
    parser_classes = [MultiPartParser, FormParser]

    @require_scope(required_scope='auth')
    def get(self, request, pk, activity_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            activity = Activity.objects.get(
                pk=activity_pk, pentest=pentest, enabled=True
            )
        except Activity.DoesNotExist:
            return Response(
                {'detail': 'Cenario nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        evidences = activity.evidences.filter(enabled=True)
        serializer = ActivityEvidenceSerializer(
            evidences, many=True, context={'request': request}
        )
        return Response(serializer.data)

    @require_scope(required_scope='auth')
    def post(self, request, pk, activity_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            activity = Activity.objects.get(
                pk=activity_pk, pentest=pentest, enabled=True
            )
        except Activity.DoesNotExist:
            return Response(
                {'detail': 'Cenario nao encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response(
                {'detail': 'Nenhum arquivo enviado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Auto-detect image type by extension
        image_extensions = {'.jpg', '.jpeg', '.gif', '.png', '.mp4'}
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext in image_extensions:
            file_type = 'image'
        else:
            file_type = request.data.get('file_type', 'other')
            if file_type not in dict(ActivityEvidence.TYPE_CHOICES):
                file_type = 'other'

        # Create evidence record first (to get the UUID)
        evidence = ActivityEvidence.objects.create(
            activity=activity,
            file='',
            file_name=uploaded_file.name,
            file_type=file_type,
        )

        # Build path: evidences/{company_id}/{pentest_id}/{evidence_id}
        file_path = os.path.join(
            'evidences', str(pentest.company_id), str(pentest.id), str(evidence.id)
        )

        # Save file to storage
        saved_path = default_storage.save(file_path, ContentFile(uploaded_file.read()))
        evidence.file = saved_path
        evidence.save(update_fields=['file'])

        serializer = ActivityEvidenceSerializer(evidence, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ActivityEvidenceDeleteView(ActivityBaseView):

    @require_scope(required_scope='auth')
    def delete(self, request, pk, activity_pk, evidence_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            evidence = ActivityEvidence.objects.select_related('activity').get(
                pk=evidence_pk,
                activity__pk=activity_pk,
                activity__pentest=pentest,
                enabled=True,
            )
        except ActivityEvidence.DoesNotExist:
            return Response(
                {'detail': 'Evidencia nao encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        evidence.enabled = False
        evidence.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
