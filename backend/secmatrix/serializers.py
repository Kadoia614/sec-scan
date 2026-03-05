from rest_framework import serializers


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
