import os

from django.db import models as db_models
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.i18n import language_for, tr, translate
from secmatrix.models import Pentest, Activity, Retest, RetestActivity, RetestEvidence
from secmatrix.retest_serializers import (
    RetestListSerializer,
    RetestDetailSerializer,
    RetestCreateSerializer,
    RetestActivityUpdateSerializer,
    RetestActivitySerializer,
    RetestEvidenceSerializer,
)


class RetestBaseView(APIView):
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

    def get_pentest(self, pk, user, write=False):
        try:
            pentest = Pentest.objects.visible_to(user).select_related('company').get(pk=pk, enabled=True)
        except Pentest.DoesNotExist:
            return None, Response(
                {'detail': translate('pentest.notFound', language_for(user))},
                status=status.HTTP_404_NOT_FOUND,
            )

        if write and pentest.closed:
            return None, Response(
                {'detail': translate('pentest.closed', language_for(user))},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not self._can_view_pentest(user, pentest):
            return None, Response(
                {'detail': translate('error.accessDenied', language_for(user))},
                status=status.HTTP_403_FORBIDDEN,
            )

        return pentest, None

    def get_retest_activity(self, request, pk, retest_pk, retest_activity_pk, write=False):
        pentest, error = self.get_pentest(pk, request.user, write=write)
        if error:
            return None, None, error

        try:
            ra = RetestActivity.objects.select_related(
                'retest', 'retest__pentest__company', 'activity'
            ).get(
                pk=retest_activity_pk,
                retest__pk=retest_pk,
                retest__pentest=pentest,
                enabled=True,
            )
        except RetestActivity.DoesNotExist:
            return None, None, Response(
                {'detail': tr(request, 'retest.activityNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        return pentest, ra, None


class RetestListCreateView(RetestBaseView):

    @extend_schema(
        summary='Listar retestes de um pentest',
        responses={200: RetestListSerializer(many=True)},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        retests = Retest.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('analyst')

        serializer = RetestListSerializer(retests, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary='Criar reteste para um pentest',
        request=RetestCreateSerializer,
        responses={201: RetestDetailSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user, write=True)
        if error:
            return error

        serializer = RetestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        retest = serializer.save(pentest=pentest)

        # Auto-create RetestActivity for each enabled activity in the pentest
        activities = Activity.objects.filter(
            pentest=pentest, enabled=True
        ).order_by('start_datetime')

        retest_activities = [
            RetestActivity(retest=retest, activity=activity)
            for activity in activities
        ]
        RetestActivity.objects.bulk_create(retest_activities)

        detail = RetestDetailSerializer(retest).data
        return Response(detail, status=status.HTTP_201_CREATED)


class RetestDetailView(RetestBaseView):

    @extend_schema(
        summary='Obter detalhes de um reteste',
        responses={200: RetestDetailSerializer},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk, retest_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        try:
            retest = Retest.objects.select_related('analyst').get(
                pk=retest_pk, pentest=pentest, enabled=True
            )
        except Retest.DoesNotExist:
            return Response(
                {'detail': tr(request, 'retest.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RetestDetailSerializer(retest)
        return Response(serializer.data)

    @extend_schema(
        summary='Atualizar reteste',
        request=RetestCreateSerializer,
        responses={200: RetestDetailSerializer},
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk, retest_pk):
        pentest, error = self.get_pentest(pk, request.user, write=True)
        if error:
            return error

        try:
            retest = Retest.objects.get(
                pk=retest_pk, pentest=pentest, enabled=True
            )
        except Retest.DoesNotExist:
            return Response(
                {'detail': tr(request, 'retest.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RetestCreateSerializer(retest, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        detail = RetestDetailSerializer(retest).data
        return Response(detail)

    @extend_schema(
        summary='Excluir reteste (soft delete)',
        responses={204: None},
    )
    @require_scope(required_scope='auth')
    def delete(self, request, pk, retest_pk):
        pentest, error = self.get_pentest(pk, request.user, write=True)
        if error:
            return error

        try:
            retest = Retest.objects.get(
                pk=retest_pk, pentest=pentest, enabled=True
            )
        except Retest.DoesNotExist:
            return Response(
                {'detail': tr(request, 'retest.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        retest.enabled = False
        retest.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RetestActivityUpdateView(RetestBaseView):

    @extend_schema(
        summary='Obter detalhes de um apontamento do reteste',
        responses={200: RetestActivitySerializer},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk, retest_pk, retest_activity_pk):
        pentest, ra, error = self.get_retest_activity(request, pk, retest_pk, retest_activity_pk)
        if error:
            return error

        serializer = RetestActivitySerializer(ra, context={'request': request})
        return Response(serializer.data)

    @extend_schema(
        summary='Atualizar apontamento do reteste',
        request=RetestActivityUpdateSerializer,
        responses={200: RetestActivitySerializer},
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk, retest_pk, retest_activity_pk):
        pentest, ra, error = self.get_retest_activity(request, pk, retest_pk, retest_activity_pk, write=True)
        if error:
            return error

        serializer = RetestActivityUpdateSerializer(ra, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        detail = RetestActivitySerializer(ra, context={'request': request}).data
        return Response(detail)


class RetestEvidenceListCreateView(RetestBaseView):
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Listar evidências de um apontamento do reteste',
        responses={200: RetestEvidenceSerializer(many=True)},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk, retest_pk, retest_activity_pk):
        pentest, ra, error = self.get_retest_activity(request, pk, retest_pk, retest_activity_pk)
        if error:
            return error

        evidences = ra.evidences.filter(enabled=True)
        serializer = RetestEvidenceSerializer(evidences, many=True, context={'request': request})
        return Response(serializer.data)

    @extend_schema(
        summary='Enviar evidência para apontamento do reteste',
        request=inline_serializer(
            name='RetestEvidenceUploadRequest',
            fields={
                'file': serializers.FileField(help_text='Arquivo da evidência'),
                'file_type': serializers.ChoiceField(
                    choices=['image', 'text', 'source_code', 'note', 'body_text', 'other'],
                    required=False,
                    help_text='Tipo do arquivo (auto-detectado para imagens)',
                ),
            },
        ),
        responses={201: RetestEvidenceSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk, retest_pk, retest_activity_pk):
        pentest, ra, error = self.get_retest_activity(request, pk, retest_pk, retest_activity_pk, write=True)
        if error:
            return error

        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response(
                {'detail': tr(request, 'error.noFileSent')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Auto-detect image type by extension
        image_extensions = {'.jpg', '.jpeg', '.gif', '.png', '.mp4'}
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext in image_extensions:
            file_type = 'image'
        else:
            file_type = request.data.get('file_type', 'other')
            if file_type not in dict(RetestEvidence.TYPE_CHOICES):
                file_type = 'other'

        # Auto-assign next order
        max_order = ra.evidences.filter(enabled=True).aggregate(
            m=db_models.Max('order')
        )['m'] or 0
        next_order = max_order + 1

        evidence = RetestEvidence.objects.create(
            retest_activity=ra,
            file='',
            file_name=uploaded_file.name,
            file_type=file_type,
            order=next_order,
        )

        # Build path: retest_evidences/{company_id}/{pentest_id}/{retest_id}/{evidence_id}
        file_path = os.path.join(
            'retest_evidences',
            str(pentest.company_id),
            str(pentest.id),
            str(ra.retest_id),
            str(evidence.id),
        )

        file_content = uploaded_file.read()
        saved_path = default_storage.save(file_path, ContentFile(file_content))
        evidence.file = saved_path

        # Generate thumbnail
        thumbnail_extensions = {'.jpg', '.jpeg', '.gif', '.png'}
        text_types = {'text', 'source_code', 'note'}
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
        elif file_type in text_types:
            try:
                from secmatrix.views.activity import _generate_text_thumbnail
                evidence.thumbnail = _generate_text_thumbnail(
                    file_content, file_path, file_type
                )
            except Exception:
                pass

        evidence.save(update_fields=['file', 'thumbnail'])

        serializer = RetestEvidenceSerializer(evidence, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class RetestEvidenceDetailView(RetestBaseView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _get_evidence(self, request, pk, retest_pk, retest_activity_pk, evidence_pk, write=False):
        pentest, ra, error = self.get_retest_activity(request, pk, retest_pk, retest_activity_pk, write=write)
        if error:
            return None, error

        try:
            evidence = RetestEvidence.objects.get(
                pk=evidence_pk,
                retest_activity=ra,
                enabled=True,
            )
        except RetestEvidence.DoesNotExist:
            return None, Response(
                {'detail': tr(request, 'activity.evidenceNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        return evidence, None

    @extend_schema(
        summary='Baixar arquivo de evidência do reteste',
        responses={
            200: {
                'type': 'string',
                'format': 'binary',
                'description': 'Arquivo da evidência',
            },
        },
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk, retest_pk, retest_activity_pk, evidence_pk):
        import mimetypes as mt
        from django.http import StreamingHttpResponse

        evidence, error = self._get_evidence(request, pk, retest_pk, retest_activity_pk, evidence_pk, write=False)
        if error:
            return error

        if not evidence.file or not default_storage.exists(evidence.file.name):
            return Response(
                {'detail': tr(request, 'error.fileNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        file_handle = default_storage.open(evidence.file.name, 'rb')
        mime, _ = mt.guess_type(evidence.file_name)
        if not mime:
            mime = 'application/octet-stream'

        response = StreamingHttpResponse(file_handle, content_type=mime)
        response['Content-Disposition'] = f'inline; filename="{evidence.file_name}"'
        return response

    @extend_schema(
        summary='Atualizar evidência do reteste (nome e/ou tipo)',
        request=inline_serializer(
            name='RetestEvidencePatchRequest',
            fields={
                'name': serializers.CharField(
                    required=False,
                    help_text='Nome da evidência',
                ),
                'file_type': serializers.ChoiceField(
                    choices=['image', 'text', 'source_code', 'note', 'body_text', 'other'],
                    required=False,
                    help_text='Tipo do arquivo',
                ),
            },
        ),
        responses={200: RetestEvidenceSerializer},
    )
    @require_scope(required_scope='auth')
    def patch(self, request, pk, retest_pk, retest_activity_pk, evidence_pk):
        evidence, error = self._get_evidence(request, pk, retest_pk, retest_activity_pk, evidence_pk, write=True)
        if error:
            return error

        update_fields = []
        name = request.data.get('name')
        if name is not None:
            evidence.name = name.strip()
            update_fields.append('name')

        file_type = request.data.get('file_type')
        if file_type is not None and file_type in dict(RetestEvidence.TYPE_CHOICES):
            old_type = evidence.file_type
            evidence.file_type = file_type
            update_fields.append('file_type')

            # Regenerate thumbnail when changing to/from text types
            text_types = {'text', 'source_code', 'note'}
            if file_type in text_types:
                try:
                    from secmatrix.views.activity import _generate_text_thumbnail
                    evidence.file.open('rb')
                    file_content = evidence.file.read()
                    evidence.file.close()
                    file_path = evidence.file.name
                    evidence.thumbnail = _generate_text_thumbnail(
                        file_content, file_path, file_type
                    )
                    if 'thumbnail' not in update_fields:
                        update_fields.append('thumbnail')
                except Exception:
                    pass
            elif old_type in text_types and file_type not in text_types:
                evidence.thumbnail = ''
                if 'thumbnail' not in update_fields:
                    update_fields.append('thumbnail')

        if update_fields:
            evidence.save(update_fields=update_fields)

        serializer = RetestEvidenceSerializer(evidence, context={'request': request})
        return Response(serializer.data)

    @extend_schema(
        summary='Excluir evidência do reteste (soft delete)',
        responses={204: None},
    )
    @require_scope(required_scope='auth')
    def delete(self, request, pk, retest_pk, retest_activity_pk, evidence_pk):
        evidence, error = self._get_evidence(request, pk, retest_pk, retest_activity_pk, evidence_pk, write=True)
        if error:
            return error

        evidence.enabled = False
        evidence.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
