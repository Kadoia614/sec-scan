from rest_framework import serializers

from secmatrix.models import Company, CompanyMember
from secmatrix.dbmodels.password_policy import PasswordPolicy
from secmatrix.dbmodels.company_password_policy import CompanyPasswordPolicy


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


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=8)
    confirm_password = serializers.CharField(min_length=8)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'As senhas não coincidem.'})
        return data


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


class PasswordPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = PasswordPolicy
        fields = ['id', 'min_length', 'require_uppercase', 'require_lowercase',
                  'require_special_char', 'blacklist_words']
        read_only_fields = ['id']


class CompanyPasswordPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyPasswordPolicy
        fields = ['id', 'company', 'min_length', 'require_uppercase', 'require_lowercase',
                  'require_special_char', 'blacklist_words']
        read_only_fields = ['id', 'company']
