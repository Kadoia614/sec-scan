from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.dbmodels.password_policy import PasswordPolicy
from secmatrix.dbmodels.company_password_policy import CompanyPasswordPolicy
from secmatrix.decorators import require_scope
from secmatrix.serializers import PasswordPolicySerializer, CompanyPasswordPolicySerializer
from secmatrix.views.base import CompanyBaseView


class SystemPasswordPolicyView(APIView):
    """GET/PUT system-wide password policy. Admin only."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Obter política de senha do sistema",
        responses={200: PasswordPolicySerializer},
    )
    @require_scope(required_scope='admin')
    def get(self, request):
        policy = PasswordPolicy.get_active()
        serializer = PasswordPolicySerializer(policy)
        return Response(serializer.data)

    @extend_schema(
        summary="Atualizar política de senha do sistema",
        request=PasswordPolicySerializer,
        responses={
            200: PasswordPolicySerializer,
            400: inline_serializer('SystemPolicyBadRequest', fields={
                'min_length': serializers.ListField(child=serializers.CharField()),
            }),
        },
    )
    @require_scope(required_scope='admin')
    def put(self, request):
        policy = PasswordPolicy.get_active()
        serializer = PasswordPolicySerializer(policy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        min_length = serializer.validated_data.get('min_length', policy.min_length)
        if min_length < 8 or min_length > 40:
            return Response(
                {'min_length': ['O comprimento mínimo deve ser entre 8 e 40.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()
        return Response(serializer.data)


class CompanyPasswordPolicyView(CompanyBaseView):
    """GET/PUT password policy for a specific company. Admin or company admin."""

    @extend_schema(
        summary="Obter política de senha da empresa",
        responses={
            200: CompanyPasswordPolicySerializer,
            404: inline_serializer('CompanyPolicyNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    def get(self, request, pk):
        company, error = self.get_company(pk, request.user)
        if error:
            return error

        policy, _created = CompanyPasswordPolicy.objects.get_or_create(
            company=company,
            defaults={'enabled': True},
        )
        serializer = CompanyPasswordPolicySerializer(policy)
        return Response(serializer.data)

    @extend_schema(
        summary="Atualizar política de senha da empresa",
        request=CompanyPasswordPolicySerializer,
        responses={
            200: CompanyPasswordPolicySerializer,
            400: inline_serializer('CompanyPolicyBadRequest', fields={
                'min_length': serializers.ListField(child=serializers.CharField()),
            }),
            404: inline_serializer('CompanyPolicyUpdateNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    def put(self, request, pk):
        company, error = self.get_company(pk, request.user)
        if error:
            return error

        policy, _created = CompanyPasswordPolicy.objects.get_or_create(
            company=company,
            defaults={'enabled': True},
        )
        serializer = CompanyPasswordPolicySerializer(policy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        min_length = serializer.validated_data.get('min_length', policy.min_length)
        if min_length < 8 or min_length > 40:
            return Response(
                {'min_length': ['O comprimento mínimo deve ser entre 8 e 40.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()
        return Response(serializer.data)
