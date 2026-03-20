from django.conf import settings as django_settings
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.serializers import UserSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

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
                'app_version': serializers.CharField(),
            }),
        },
    )
    def get(self, request):
        user = request.user
        data = UserSerializer(user).data
        data['is_company_admin'] = user.company_memberships.filter(
            is_admin=True
        ).exists()
        data['app_version'] = django_settings.VERSION
        return Response(data)
