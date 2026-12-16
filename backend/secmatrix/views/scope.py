from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from secmatrix.decorators import require_scope
from secmatrix.i18n import language_for, tr, translate
from secmatrix.models import (
    Pentest, PentestScope, PentestScheduleItem,
)
from secmatrix.scope_serializers import (
    PentestScopeListSerializer,
    PentestScopeCreateUpdateSerializer,
    PentestScheduleItemListSerializer,
    PentestScheduleItemCreateUpdateSerializer,
)


class _PentestChildBaseView(APIView):
    """Shared access control for pentest sub-resources (scope, schedule)."""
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

    def _can_manage(self, user, pentest):
        """Admin, company admin, or purple team can manage these items."""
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

    def get_pentest(self, pk, user):
        try:
            pentest = Pentest.objects.visible_to(user).select_related(
                'company', 'pentest_type'
            ).get(pk=pk, enabled=True)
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


# ----------------------------------------------------------------------------
# Scope (Escopo)
# ----------------------------------------------------------------------------

class ScopeListCreateView(_PentestChildBaseView):

    @extend_schema(
        summary='Listar escopos de um pentest',
        responses={200: PentestScopeListSerializer(many=True)},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        scopes = PentestScope.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('created_by')
        return Response(PentestScopeListSerializer(scopes, many=True).data)

    @extend_schema(
        summary='Criar escopo em um pentest',
        request=PentestScopeCreateUpdateSerializer,
        responses={201: PentestScopeListSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleCreateScope')},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = PentestScopeCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        scope = serializer.save(pentest=pentest, created_by=request.user)
        return Response(
            PentestScopeListSerializer(scope).data,
            status=status.HTTP_201_CREATED,
        )


class ScopeDetailView(_PentestChildBaseView):

    def _get_scope(self, pentest, scope_pk):
        try:
            return PentestScope.objects.select_related('created_by').get(
                pk=scope_pk, pentest=pentest, enabled=True
            )
        except PentestScope.DoesNotExist:
            return None

    @extend_schema(
        summary='Atualizar escopo',
        request=PentestScopeCreateUpdateSerializer,
        responses={200: PentestScopeListSerializer},
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk, scope_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleUpdateScope')},
                status=status.HTTP_403_FORBIDDEN,
            )
        scope = self._get_scope(pentest, scope_pk)
        if not scope:
            return Response(
                {'detail': tr(request, 'scope.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = PentestScopeCreateUpdateSerializer(scope, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(PentestScopeListSerializer(scope).data)

    @extend_schema(summary='Excluir escopo (soft delete)', responses={204: None})
    @require_scope(required_scope='auth')
    def delete(self, request, pk, scope_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleDeleteScope')},
                status=status.HTTP_403_FORBIDDEN,
            )
        scope = self._get_scope(pentest, scope_pk)
        if not scope:
            return Response(
                {'detail': tr(request, 'scope.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        scope.enabled = False
        scope.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------------
# Schedule (Cronograma)
# ----------------------------------------------------------------------------

class ScheduleListCreateView(_PentestChildBaseView):

    @extend_schema(
        summary='Listar itens de cronograma de um pentest',
        responses={200: PentestScheduleItemListSerializer(many=True)},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        items = PentestScheduleItem.objects.filter(
            pentest=pentest, enabled=True
        ).select_related('created_by')
        return Response(PentestScheduleItemListSerializer(items, many=True).data)

    @extend_schema(
        summary='Criar item de cronograma em um pentest',
        request=PentestScheduleItemCreateUpdateSerializer,
        responses={201: PentestScheduleItemListSerializer},
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleCreateSchedule')},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = PentestScheduleItemCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(pentest=pentest, created_by=request.user)
        return Response(
            PentestScheduleItemListSerializer(item).data,
            status=status.HTTP_201_CREATED,
        )


class ScheduleDetailView(_PentestChildBaseView):

    def _get_item(self, pentest, item_pk):
        try:
            return PentestScheduleItem.objects.select_related('created_by').get(
                pk=item_pk, pentest=pentest, enabled=True
            )
        except PentestScheduleItem.DoesNotExist:
            return None

    @extend_schema(
        summary='Atualizar item de cronograma',
        request=PentestScheduleItemCreateUpdateSerializer,
        responses={200: PentestScheduleItemListSerializer},
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk, item_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleUpdateSchedule')},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = self._get_item(pentest, item_pk)
        if not item:
            return Response(
                {'detail': tr(request, 'scope.scheduleItemNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = PentestScheduleItemCreateUpdateSerializer(item, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(PentestScheduleItemListSerializer(item).data)

    @extend_schema(summary='Excluir item de cronograma (soft delete)', responses={204: None})
    @require_scope(required_scope='auth')
    def delete(self, request, pk, item_pk):
        pentest, error = self.get_pentest(pk, request.user)
        if error:
            return error
        if not self._can_manage(request.user, pentest):
            return Response(
                {'detail': tr(request, 'scope.onlyAdminPurpleDeleteSchedule')},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = self._get_item(pentest, item_pk)
        if not item:
            return Response(
                {'detail': tr(request, 'scope.scheduleItemNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        item.enabled = False
        item.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
