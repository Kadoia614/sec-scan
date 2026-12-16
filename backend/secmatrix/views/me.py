from django.conf import settings as django_settings
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.i18n import SUPPORTED_LANGUAGES, set_language_cookie, tr
from secmatrix.serializers import UserSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def _payload(self, user):
        data = UserSerializer(user).data
        data['is_company_admin'] = user.company_memberships.filter(
            is_admin=True
        ).exists()
        data['app_version'] = django_settings.VERSION
        return data

    @extend_schema(
        summary="Obter dados do usuário autenticado",
        responses={
            200: inline_serializer('MeResponse', fields={
                'user_id': serializers.UUIDField(),
                'email': serializers.EmailField(),
                'first_name': serializers.CharField(),
                'last_name': serializers.CharField(),
                'is_admin': serializers.BooleanField(),
                'is_company_admin': serializers.BooleanField(),
                'language': serializers.CharField(),
                'effective_language': serializers.CharField(),
                'app_version': serializers.CharField(),
            }),
        },
    )
    def get(self, request):
        return Response(self._payload(request.user))

    @extend_schema(
        summary="Gravar a preferência de idioma do próprio usuário",
        request=inline_serializer('MeLanguageRequest', fields={
            'language': serializers.CharField(allow_blank=True),
        }),
        responses={200: inline_serializer('MeResponse2', fields={
            'language': serializers.CharField(),
            'effective_language': serializers.CharField(),
        })},
    )
    def patch(self, request):
        """Grava a preferência de idioma do próprio usuário.

        O seletor do cabeçalho manda a escolha para cá: sem persistir em
        ``User.language``, a troca só vivia no estado do React e sumia no
        reload/próximo login. Vazio ('') limpa a preferência individual — o
        usuário volta a herdar o idioma da Company. Além de salvar, carimba o
        cookie de idioma na resposta para que a escolha também sobreviva até a
        tela de login, que lê o cookie antes de falar com a API.
        """
        raw = request.data.get('language', None)
        if raw is None:
            return Response(
                {'detail': tr(request, 'me.languageRequired')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        value = str(raw).strip().lower().replace('_', '-')
        if value and value not in SUPPORTED_LANGUAGES:
            return Response(
                {'detail': tr(request, 'me.languageInvalid')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        user.language = value
        user.save(update_fields=['language'])

        response = Response(self._payload(user))
        set_language_cookie(response, user.effective_language)
        return response
