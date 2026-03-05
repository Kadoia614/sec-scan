from rest_framework import serializers

from secmatrix.models import (
    MitreTactic, MitreTechnique, MitreMitigation,
    MitreGroup, MitreSoftware, MitreDataSource, MitreDataComponent,
)


class MitreTacticListSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = MitreTactic
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'short_name', 'url', 'order']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreTacticDetailSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    techniques_count = serializers.IntegerField(source='techniques.count', read_only=True)

    class Meta:
        model = MitreTactic
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'short_name', 'description', 'description_pt',
                  'url', 'order', 'techniques_count']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreTechniqueMinimalSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = MitreTechnique
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'is_subtechnique', 'url']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreTechniqueListSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    tactics = MitreTacticListSerializer(many=True, read_only=True)
    subtechniques_count = serializers.IntegerField(source='subtechniques.count', read_only=True)

    class Meta:
        model = MitreTechnique
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'is_subtechnique', 'parent', 'url', 'platforms',
                  'deprecated', 'revoked', 'tactics', 'subtechniques_count']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreDataComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = MitreDataComponent
        fields = ['id', 'name', 'name_pt', 'description']


class MitreDataSourceSerializer(serializers.ModelSerializer):
    components = MitreDataComponentSerializer(many=True, read_only=True)

    class Meta:
        model = MitreDataSource
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'description',
                  'description_pt', 'url', 'components']


class MitreTechniqueDetailSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    tactics = MitreTacticListSerializer(many=True, read_only=True)
    subtechniques = MitreTechniqueMinimalSerializer(many=True, read_only=True)
    data_sources = MitreDataSourceSerializer(many=True, read_only=True)
    parent_detail = MitreTechniqueMinimalSerializer(source='parent', read_only=True)

    class Meta:
        model = MitreTechnique
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'description', 'description_pt', 'url',
                  'is_subtechnique', 'parent', 'parent_detail',
                  'tactics', 'subtechniques', 'platforms',
                  'detection', 'data_sources', 'deprecated', 'revoked']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreMitigationListSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = MitreMitigation
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name', 'url']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreMitigationDetailSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    techniques = MitreTechniqueMinimalSerializer(many=True, read_only=True)

    class Meta:
        model = MitreMitigation
        fields = ['id', 'mitre_id', 'name', 'name_pt', 'display_name',
                  'description', 'description_pt', 'url', 'techniques']

    def get_display_name(self, obj):
        return obj.name_pt or obj.name


class MitreGroupListSerializer(serializers.ModelSerializer):
    class Meta:
        model = MitreGroup
        fields = ['id', 'mitre_id', 'name', 'aliases', 'url']


class MitreGroupDetailSerializer(serializers.ModelSerializer):
    techniques = MitreTechniqueMinimalSerializer(many=True, read_only=True)

    class Meta:
        model = MitreGroup
        fields = ['id', 'mitre_id', 'name', 'aliases', 'description',
                  'description_pt', 'url', 'techniques', 'software']


class MitreSoftwareListSerializer(serializers.ModelSerializer):
    class Meta:
        model = MitreSoftware
        fields = ['id', 'mitre_id', 'name', 'aliases', 'software_type',
                  'platforms', 'url']


class MitreSoftwareDetailSerializer(serializers.ModelSerializer):
    techniques = MitreTechniqueMinimalSerializer(many=True, read_only=True)

    class Meta:
        model = MitreSoftware
        fields = ['id', 'mitre_id', 'name', 'aliases', 'description',
                  'description_pt', 'url', 'software_type', 'platforms',
                  'techniques']
