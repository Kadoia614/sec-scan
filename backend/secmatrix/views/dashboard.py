from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.i18n import tr
from secmatrix.models import Pentest, PentestMember
from secmatrix.stats_service import get_or_compute_stats


class PentestDashboardView(APIView):
    """
    Returns cached dashboard stats for a pentest.
    If stats are outdated (stats_updated=False), recomputes them on the fly.
    """
    permission_classes = [IsAuthenticated]

    def _has_access(self, user, pentest):
        if user.is_admin:
            return True
        if user.company_memberships.filter(
            company=pentest.company, is_admin=True
        ).exists():
            return True
        return PentestMember.objects.filter(
            pentest=pentest, user=user, enabled=True,
        ).exists()

    @extend_schema(
        summary="Obter estatísticas do dashboard do teste de invasão",
        responses={200: inline_serializer(
            name='PentestDashboardResponse',
            fields={
                'pentest_id': serializers.CharField(),
                'pentest_name': serializers.CharField(),
                'stats_updated': serializers.BooleanField(),
                'stats': serializers.DictField(
                    child=serializers.JSONField(),
                    help_text='Estatísticas calculadas do teste (atividades, detecções, retestes, etc.)',
                ),
            },
        )},
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        try:
            pentest = Pentest.objects.visible_to(request.user).select_related(
                'company', 'pentest_type',
            ).get(pk=pk, enabled=True)
        except Pentest.DoesNotExist:
            return Response(
                {'detail': tr(request, 'pentest.notFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not self._has_access(request.user, pentest):
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        stats = get_or_compute_stats(pentest)

        return Response({
            'pentest_id': str(pentest.id),
            'pentest_name': pentest.name,
            'stats_updated': pentest.stats_updated,
            'stats': stats,
        })
