import logging

from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.i18n import tr
from secmatrix.models import ChatGPTSettings, Pentest
from secmatrix.services.chatgpt_service import generate_pentest_texts

logger = logging.getLogger(__name__)


class ChatGPTSettingsView(APIView):
    """GET/PUT the singleton ChatGPT settings."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Obter configurações do ChatGPT',
        responses={
            200: inline_serializer(
                name='ChatGPTSettingsResponse',
                fields={
                    'id': serializers.CharField(),
                    'api_key': serializers.CharField(),
                    'model': serializers.CharField(),
                    'temperature': serializers.FloatField(),
                    'max_tokens': serializers.IntegerField(),
                    'prompt': serializers.CharField(),
                },
            ),
        },
    )
    @require_scope('admin')
    def get(self, request):
        settings = ChatGPTSettings.get_settings()
        return Response({
            'id': str(settings.id),
            'api_key': settings.api_key,
            'model': settings.model,
            'temperature': settings.temperature,
            'max_tokens': settings.max_tokens,
            'prompt': settings.prompt,
        })

    @extend_schema(
        summary='Atualizar configurações do ChatGPT',
        request=inline_serializer(
            name='ChatGPTSettingsUpdateRequest',
            fields={
                'api_key': serializers.CharField(required=False),
                'model': serializers.CharField(required=False),
                'temperature': serializers.FloatField(required=False),
                'max_tokens': serializers.IntegerField(required=False),
                'prompt': serializers.CharField(required=False),
            },
        ),
        responses={
            200: inline_serializer(
                name='ChatGPTSettingsUpdateResponse',
                fields={
                    'id': serializers.CharField(),
                    'api_key': serializers.CharField(),
                    'model': serializers.CharField(),
                    'temperature': serializers.FloatField(),
                    'max_tokens': serializers.IntegerField(),
                    'prompt': serializers.CharField(),
                },
            ),
        },
    )
    @require_scope('admin')
    def put(self, request):
        settings = ChatGPTSettings.get_settings()

        fields = ['api_key', 'model', 'temperature', 'max_tokens', 'prompt']
        for field in fields:
            if field in request.data:
                value = request.data[field]
                if field == 'temperature':
                    value = float(value)
                elif field == 'max_tokens':
                    value = int(value)
                setattr(settings, field, value)

        settings.save()

        return Response({
            'id': str(settings.id),
            'api_key': settings.api_key,
            'model': settings.model,
            'temperature': settings.temperature,
            'max_tokens': settings.max_tokens,
            'prompt': settings.prompt,
        })


class PentestGenerateAITextsView(APIView):
    """POST: Generate pentest report texts using ChatGPT."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Gerar textos do relatório via ChatGPT',
        request=None,
        responses={
            200: inline_serializer(
                name='PentestGenerateAITextsResponse',
                fields={
                    'overview': serializers.CharField(),
                    'scope': serializers.CharField(),
                    'methodology': serializers.CharField(),
                    'observations': serializers.CharField(),
                    'final_considerations': serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name='PentestGenerateAITextsError400',
                fields={
                    'detail': serializers.CharField(),
                },
            ),
            403: inline_serializer(
                name='PentestGenerateAITextsError403',
                fields={
                    'detail': serializers.CharField(),
                },
            ),
            404: inline_serializer(
                name='PentestGenerateAITextsError404',
                fields={
                    'detail': serializers.CharField(),
                },
            ),
        },
    )
    def post(self, request, pk):
        # Check access
        if not request.user.is_admin:
            return Response(
                {'detail': tr(request, 'chatgpt.onlyAdminGenerate')},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            pentest = Pentest.objects.visible_to(request.user).select_related(
                'company', 'pentest_type',
            ).get(pk=pk, enabled=True)
        except Pentest.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pentest.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            result = generate_pentest_texts(pentest)
        except ValueError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Save to pentest
        pentest.overview = result.get('overview', pentest.overview)
        pentest.scope = result.get('scope', pentest.scope)
        pentest.methodology = result.get('methodology', pentest.methodology)
        pentest.observations = result.get('observations', pentest.observations)
        pentest.final_considerations = result.get('final_considerations', pentest.final_considerations)
        pentest.save()

        return Response({
            'overview': pentest.overview,
            'scope': pentest.scope,
            'methodology': pentest.methodology,
            'observations': pentest.observations,
            'final_considerations': pentest.final_considerations,
        })
