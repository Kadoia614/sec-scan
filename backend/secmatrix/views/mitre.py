from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.i18n import tr
from secmatrix.models import (
    MitreTactic, MitreTechnique, MitreMitigation,
    MitreGroup, MitreSoftware,
)
from secmatrix.mitre_serializers import (
    MitreTacticListSerializer, MitreTacticDetailSerializer,
    MitreTechniqueListSerializer, MitreTechniqueDetailSerializer,
    MitreTechniqueMinimalSerializer,
    MitreMitigationListSerializer, MitreMitigationDetailSerializer,
    MitreGroupListSerializer, MitreGroupDetailSerializer,
    MitreSoftwareListSerializer, MitreSoftwareDetailSerializer,
)

_VALID_DOMAINS = {'enterprise', 'ics', 'mobile'}


def _domain_filter(request):
    """Resolve a MITRE domain filter from the ?domain= query param.

    Returns a Q filter. Default (no param) is Enterprise so screens written
    before other domains existed keep showing only Enterprise. Pass
    ?domain=ics for ICS, or ?domain=all for every domain.
    """
    domain = (request.query_params.get('domain') or 'enterprise').lower()
    if domain == 'all':
        return Q()
    if domain not in _VALID_DOMAINS:
        domain = 'enterprise'
    return Q(domain=domain)


class MitreTacticListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tactics = MitreTactic.objects.filter(_domain_filter(request), enabled=True)
        serializer = MitreTacticListSerializer(tactics, many=True)
        return Response(serializer.data)


class MitreTacticDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            tactic = MitreTactic.objects.get(pk=pk, enabled=True)
        except MitreTactic.DoesNotExist:
            return Response(
                {'error': tr(request, 'mitre.tacticNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = MitreTacticDetailSerializer(tactic)
        return Response(serializer.data)


class MitreTechniqueListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = MitreTechnique.objects.filter(
            _domain_filter(request),
            enabled=True, deprecated=False, revoked=False,
        ).prefetch_related('tactics')

        tactic_id = request.query_params.get('tactic')
        if tactic_id:
            qs = qs.filter(tactics__mitre_id=tactic_id)

        parent_only = request.query_params.get('parent_only')
        if parent_only and parent_only.lower() in ('true', '1'):
            qs = qs.filter(is_subtechnique=False)

        platform = request.query_params.get('platform')
        if platform:
            qs = qs.filter(platforms__contains=[platform])

        serializer = MitreTechniqueListSerializer(qs.distinct(), many=True)
        return Response(serializer.data)


class MitreTechniqueDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            technique = MitreTechnique.objects.prefetch_related(
                'tactics', 'subtechniques', 'data_sources__components',
            ).get(pk=pk, enabled=True)
        except MitreTechnique.DoesNotExist:
            return Response(
                {'error': tr(request, 'mitre.techniqueNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = MitreTechniqueDetailSerializer(technique)
        return Response(serializer.data)


class MitreMitigationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = MitreMitigation.objects.filter(enabled=True)

        technique_id = request.query_params.get('technique')
        if technique_id:
            qs = qs.filter(techniques__mitre_id=technique_id)

        serializer = MitreMitigationListSerializer(qs.distinct(), many=True)
        return Response(serializer.data)


class MitreMitigationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            mitigation = MitreMitigation.objects.prefetch_related(
                'techniques',
            ).get(pk=pk, enabled=True)
        except MitreMitigation.DoesNotExist:
            return Response(
                {'error': tr(request, 'mitre.mitigationNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = MitreMitigationDetailSerializer(mitigation)
        return Response(serializer.data)


class MitreGroupListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        groups = MitreGroup.objects.filter(enabled=True)
        serializer = MitreGroupListSerializer(groups, many=True)
        return Response(serializer.data)


class MitreGroupDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            group = MitreGroup.objects.prefetch_related(
                'techniques', 'software',
            ).get(pk=pk, enabled=True)
        except MitreGroup.DoesNotExist:
            return Response(
                {'error': tr(request, 'mitre.groupNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = MitreGroupDetailSerializer(group)
        return Response(serializer.data)


class MitreSoftwareListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = MitreSoftware.objects.filter(enabled=True)

        sw_type = request.query_params.get('type')
        if sw_type in ('malware', 'tool'):
            qs = qs.filter(software_type=sw_type)

        serializer = MitreSoftwareListSerializer(qs, many=True)
        return Response(serializer.data)


class MitreSoftwareDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            sw = MitreSoftware.objects.prefetch_related(
                'techniques',
            ).get(pk=pk, enabled=True)
        except MitreSoftware.DoesNotExist:
            return Response(
                {'error': tr(request, 'mitre.softwareNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = MitreSoftwareDetailSerializer(sw)
        return Response(serializer.data)


class MitreSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if len(q) < 2:
            return Response(
                {'error': tr(request, 'mitre.minSearchChars')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        base_filter = Q(enabled=True)
        dom = _domain_filter(request)
        text_q = Q(name__icontains=q) | Q(name_pt__icontains=q) | Q(mitre_id__icontains=q)

        techniques = MitreTechnique.objects.filter(
            base_filter & dom & text_q & Q(deprecated=False, revoked=False),
        )[:20]
        tactics = MitreTactic.objects.filter(base_filter & dom & text_q)[:10]
        mitigations = MitreMitigation.objects.filter(base_filter & text_q)[:10]

        group_q = Q(name__icontains=q) | Q(mitre_id__icontains=q) | Q(aliases__contains=[q])
        groups = MitreGroup.objects.filter(base_filter & group_q)[:10]

        sw_q = Q(name__icontains=q) | Q(mitre_id__icontains=q) | Q(aliases__contains=[q])
        software = MitreSoftware.objects.filter(base_filter & sw_q)[:10]

        return Response({
            'techniques': MitreTechniqueMinimalSerializer(techniques, many=True).data,
            'tactics': MitreTacticListSerializer(tactics, many=True).data,
            'mitigations': MitreMitigationListSerializer(mitigations, many=True).data,
            'groups': MitreGroupListSerializer(groups, many=True).data,
            'software': MitreSoftwareListSerializer(software, many=True).data,
        })


class MitreStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        base = Q(enabled=True) & _domain_filter(request)
        return Response({
            'tactics': MitreTactic.objects.filter(base).count(),
            'techniques': MitreTechnique.objects.filter(base & Q(is_subtechnique=False, deprecated=False, revoked=False)).count(),
            'subtechniques': MitreTechnique.objects.filter(base & Q(is_subtechnique=True, deprecated=False, revoked=False)).count(),
            'mitigations': MitreMitigation.objects.filter(base).count(),
            'groups': MitreGroup.objects.filter(base).count(),
            'software': MitreSoftware.objects.filter(base).count(),
        })
