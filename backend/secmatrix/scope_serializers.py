from rest_framework import serializers

from secmatrix.models import PentestScope, PentestScheduleItem


class PentestScopeListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PentestScope
        fields = [
            'id', 'pentest', 'name', 'description', 'display_order',
            'created_by', 'created_by_name', 'created', 'updated',
        ]
        read_only_fields = ['id', 'pentest', 'created', 'updated']

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        u = obj.created_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email


class PentestScopeCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PentestScope
        fields = ['name', 'description', 'display_order']
        extra_kwargs = {
            'description': {'required': False},
            'display_order': {'required': False},
        }


class PentestScheduleItemListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    is_milestone = serializers.BooleanField(read_only=True)

    class Meta:
        model = PentestScheduleItem
        fields = [
            'id', 'pentest', 'name', 'start_date', 'end_date', 'is_milestone',
            'display_order', 'created_by', 'created_by_name', 'created', 'updated',
        ]
        read_only_fields = ['id', 'pentest', 'created', 'updated']

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        u = obj.created_by
        return f'{u.first_name} {u.last_name}'.strip() or u.email


class PentestScheduleItemCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PentestScheduleItem
        fields = ['name', 'start_date', 'end_date', 'display_order']
        extra_kwargs = {
            'end_date': {'required': False, 'allow_null': True},
            'display_order': {'required': False},
        }

    def validate(self, attrs):
        start = attrs.get('start_date', getattr(self.instance, 'start_date', None))
        end = attrs.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end and end < start:
            raise serializers.ValidationError(
                {'end_date': 'A data de fim não pode ser anterior à data de início.'}
            )
        return attrs
