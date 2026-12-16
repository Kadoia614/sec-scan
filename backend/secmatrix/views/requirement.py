from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.i18n import language_for, tr, translate
from secmatrix.models import Pentest, PentestMember, PentestRequirement
from secmatrix.requirement_serializers import (
    PentestRequirementListSerializer,
    PentestRequirementCreateUpdateSerializer,
    PentestRequirementFulfillSerializer,
)


class RequirementBaseView(APIView):
    permission_classes = [IsAuthenticated]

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
        return True

    def _is_admin_or_purple(self, user, pentest):
        """Admin, company admin, or purple team can manage requirements."""
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        membership = self._get_membership(user, pentest)
        if not membership:
            return False
        return membership.team == 'purple_team'

    def _is_blue_team(self, user, pentest):
        membership = self._get_membership(user, pentest)
        if not membership:
            return False
        return membership.team == 'blue_team'

    def get_pentest(self, pk, user):
        try:
            pentest = Pentest.objects.visible_to(user).select_related('company', 'pentest_type').get(
                pk=pk, enabled=True
            )
        except Pentest.DoesNotExist:
            return None, Response(
                {'detail': translate('pentest.notFound', language_for(user))},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not self._can_view_pentest(user, pentest):
            return None, Response(
                {'detail': translate('error.accessDenied', language_for(user))},
                status=status.HTTP_403_FORBIDDEN,
            )
        return pentest, None


class RequirementListCreateView(RequirementBaseView):

    @extend_schema(
        summary='Listar requisitos de um pentest',
        responses={200: PentestRequirementListSerializer(many=True)},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        requirements = PentestRequirement.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('created_by', 'fulfilled_by')
        serializer = PentestRequirementListSerializer(requirements, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary='Criar requisito em um pentest',
        request=PentestRequirementCreateUpdateSerializer,
        responses={201: PentestRequirementListSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        if not self._is_admin_or_purple(request.user, pentest):
            return Response(
                {'detail': tr(request, 'requirement.onlyAdminPurpleCreate')},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = PentestRequirementCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requirement = serializer.save(
            pentest=pentest,
            created_by=request.user,
        )
        return Response(
            PentestRequirementListSerializer(requirement).data,
            status=status.HTTP_201_CREATED,
        )


class RequirementDetailView(RequirementBaseView):

    def _get_requirement(self, pentest, requirement_pk):
        try:
            return PentestRequirement.objects.select_related(
                'created_by', 'fulfilled_by'
            ).get(pk=requirement_pk, pentest=pentest, enabled=True)
        except PentestRequirement.DoesNotExist:
            return None

    @extend_schema(
        summary='Obter detalhes de um requisito',
        responses={200: PentestRequirementListSerializer},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk, requirement_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        requirement = self._get_requirement(pentest, requirement_pk)
        if not requirement:
            return Response(
                {'detail': tr(request, 'requirement.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(PentestRequirementListSerializer(requirement).data)

    @extend_schema(
        summary='Atualizar requisito',
        request=PentestRequirementCreateUpdateSerializer,
        responses={200: PentestRequirementListSerializer},
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk, requirement_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        if not self._is_admin_or_purple(request.user, pentest):
            return Response(
                {'detail': tr(request, 'requirement.onlyAdminPurpleUpdate')},
                status=status.HTTP_403_FORBIDDEN,
            )

        requirement = self._get_requirement(pentest, requirement_pk)
        if not requirement:
            return Response(
                {'detail': tr(request, 'requirement.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PentestRequirementCreateUpdateSerializer(
            requirement, data=request.data
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(PentestRequirementListSerializer(requirement).data)

    @extend_schema(
        summary='Excluir requisito (soft delete)',
        responses={204: None},
    )
    @require_scope(required_scope='auth')
    def delete(self, request, pk, requirement_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        if not self._is_admin_or_purple(request.user, pentest):
            return Response(
                {'detail': tr(request, 'requirement.onlyAdminPurpleDelete')},
                status=status.HTTP_403_FORBIDDEN,
            )

        requirement = self._get_requirement(pentest, requirement_pk)
        if not requirement:
            return Response(
                {'detail': tr(request, 'requirement.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        requirement.enabled = False
        requirement.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RequirementFulfillView(RequirementBaseView):
    """Blue team (or admin/purple) can mark a requirement as fulfilled."""

    @extend_schema(
        summary='Marcar requisito como atendido ou não atendido',
        request=PentestRequirementFulfillSerializer,
        responses={200: PentestRequirementListSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk, requirement_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error

        # Blue team, purple team, company admin, or system admin
        user = request.user
        can_fulfill = (
            self._is_admin_or_purple(user, pentest)
            or self._is_blue_team(user, pentest)
        )
        if not can_fulfill:
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            requirement = PentestRequirement.objects.get(
                pk=requirement_pk, pentest=pentest, enabled=True
            )
        except PentestRequirement.DoesNotExist:
            return Response(
                {'detail': tr(request, 'requirement.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PentestRequirementFulfillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        requirement.fulfilled = serializer.validated_data['fulfilled']
        requirement.fulfillment_notes = serializer.validated_data.get('fulfillment_notes', '')
        if requirement.fulfilled:
            requirement.fulfilled_by = user
            requirement.fulfilled_at = timezone.now()
        else:
            requirement.fulfilled_by = None
            requirement.fulfilled_at = None
        requirement.save()

        return Response(
            PentestRequirementListSerializer(requirement).data
        )
