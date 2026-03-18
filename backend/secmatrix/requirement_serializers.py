from rest_framework import serializers

from secmatrix.models import PentestRequirement


class PentestRequirementListSerializer(serializers.ModelSerializer):
    requirement_type_display = serializers.CharField(
        source='get_requirement_type_display', read_only=True,
    )
    created_by_name = serializers.SerializerMethodField()
    created_by_email = serializers.EmailField(
        source='created_by.email', read_only=True, default=None,
    )
    fulfilled_by_name = serializers.SerializerMethodField()
    fulfilled_by_email = serializers.EmailField(
        source='fulfilled_by.email', read_only=True, default=None,
    )

    class Meta:
        model = PentestRequirement
        fields = [
            'id', 'pentest', 'name', 'requirement_type', 'requirement_type_display',
            'details', 'fulfilled', 'fulfilled_by', 'fulfilled_by_name',
            'fulfilled_by_email', 'fulfilled_at', 'fulfillment_notes',
            'created_by', 'created_by_name', 'created_by_email',
            'created', 'updated',
        ]
        read_only_fields = ['id', 'pentest', 'created', 'updated']

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        u = obj.created_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email

    def get_fulfilled_by_name(self, obj):
        if not obj.fulfilled_by:
            return None
        u = obj.fulfilled_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email


class PentestRequirementCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PentestRequirement
        fields = ['name', 'requirement_type', 'details']


class PentestRequirementFulfillSerializer(serializers.Serializer):
    fulfilled = serializers.BooleanField()
    fulfillment_notes = serializers.CharField(required=False, allow_blank=True, default='')
