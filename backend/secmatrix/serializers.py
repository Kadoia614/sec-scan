from rest_framework import serializers

from secmatrix.models import Company, CompanyMember


class EmailStepSerializer(serializers.Serializer):
    email = serializers.EmailField()


class MfaStepSerializer(serializers.Serializer):
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("O código deve conter exatamente 6 dígitos.")
        return value


class PasswordStepSerializer(serializers.Serializer):
    password = serializers.CharField()


class UserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    is_admin = serializers.BooleanField()


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'cnpj', 'enabled', 'created', 'updated']
        read_only_fields = ['id', 'created', 'updated']


class CompanyMemberSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = CompanyMember
        fields = ['id', 'company', 'user', 'user_email', 'user_name', 'is_admin', 'created']
        read_only_fields = ['id', 'created']
