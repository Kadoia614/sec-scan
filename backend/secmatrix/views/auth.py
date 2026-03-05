import time

import pyotp
from django.conf import settings
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.jwe_auth import create_token
from secmatrix.models import User
from secmatrix.serializers import (
    EmailStepSerializer,
    MfaStepSerializer,
    PasswordStepSerializer,
)
from secmatrix.tools import sanitize_email

# Lockout settings
MAX_PASSWORD_ATTEMPTS = 5
LOCKOUT_SECONDS = 15 * 60  # 15 minutes


class CsrfExemptSessionAuth(SessionAuthentication):
    """SessionAuthentication without CSRF enforcement (login flow only)."""

    def enforce_csrf(self, request):
        return


class EmailStepView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [CsrfExemptSessionAuth]

    def post(self, request):
        serializer = EmailStepSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = sanitize_email(serializer.validated_data['email']).lower()

        # Clear any previous auth state
        request.session.pop('mfa_verified', None)
        request.session.pop('password_attempts', None)
        request.session.pop('lockout_until', None)

        # Store email in session
        request.session['login_email'] = email

        # In DEBUG mode, skip MFA step
        if settings.DEBUG:
            request.session['mfa_verified'] = True
            return Response({'detail': 'ok', 'skip_mfa': True})

        # Always return 200 to avoid leaking user existence
        return Response({'detail': 'ok'})


class MfaStepView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [CsrfExemptSessionAuth]

    def post(self, request):
        email = request.session.get('login_email')
        if not email:
            return Response(
                {'detail': 'Sessão inválida.'},
                status=400,
            )

        serializer = MfaStepSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data['code']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Código inválido.'},
                status=400,
            )

        totp = pyotp.TOTP(user.otp_key)
        if not totp.verify(code, valid_window=1):
            return Response(
                {'detail': 'Código inválido.'},
                status=400,
            )

        request.session['mfa_verified'] = True
        return Response({'detail': 'ok'})


class PasswordStepView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [CsrfExemptSessionAuth]

    def post(self, request):
        email = request.session.get('login_email')
        if not email:
            return Response(
                {'detail': 'Sessão inválida.'},
                status=400,
            )

        if not settings.DEBUG and not request.session.get('mfa_verified'):
            return Response(
                {'detail': 'Etapa de MFA não concluída.'},
                status=400,
            )

        # Check lockout
        lockout_until = request.session.get('lockout_until', 0)
        if time.time() < lockout_until:
            return Response(
                {'detail': 'Conta temporariamente bloqueada. Tente novamente mais tarde.'},
                status=400,
            )

        serializer = PasswordStepSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        password = serializer.validated_data['password']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Senha incorreta.'},
                status=400,
            )

        if not user.check_password(password):
            attempts = request.session.get('password_attempts', 0) + 1
            request.session['password_attempts'] = attempts

            if attempts >= MAX_PASSWORD_ATTEMPTS:
                request.session['lockout_until'] = time.time() + LOCKOUT_SECONDS
                return Response(
                    {'detail': 'Conta temporariamente bloqueada. Tente novamente mais tarde.'},
                    status=400,
                )

            return Response(
                {'detail': 'Senha incorreta.'},
                status=400,
            )

        # Successful login - clear session state, issue JWE token
        request.session.flush()

        return Response({
            'user': {
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_admin': user.is_admin,
            },
            'token': create_token(user),
        })


class TokenRefreshView(APIView):
    """Authenticated endpoint: exchange current valid token for a fresh one."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response({
            'token': create_token(request.user),
        })
