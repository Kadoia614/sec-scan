import logging

from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from secmatrix.decorators import require_scope
from secmatrix.i18n import tr
from secmatrix.models import PersonalAccessToken

logger = logging.getLogger(__name__)


class ProfileUpdateView(APIView):
    """Update the authenticated user's profile (first_name, last_name, password)."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Atualizar perfil do usuário autenticado",
        request=inline_serializer(
            name="ProfileUpdateRequest",
            fields={
                "first_name": serializers.CharField(required=False),
                "last_name": serializers.CharField(required=False),
                "current_password": serializers.CharField(required=False),
                "new_password": serializers.CharField(required=False),
                "confirm_password": serializers.CharField(required=False),
            },
        ),
        responses={
            200: inline_serializer(
                name="ProfileUpdateResponse",
                fields={
                    "user_id": serializers.CharField(),
                    "email": serializers.EmailField(),
                    "first_name": serializers.CharField(),
                    "last_name": serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name="ProfileUpdateErrorResponse",
                fields={
                    "detail": serializers.CharField(),
                },
            ),
        },
    )
    @require_scope('auth')
    def put(self, request):
        user = request.user
        data = request.data

        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']

        # Password change
        new_password = data.get('new_password', '').strip()
        if new_password:
            current_password = data.get('current_password', '').strip()
            if not current_password:
                return Response(
                    {'detail': tr(request, 'profile.currentPasswordRequired')},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not user.check_password(current_password):
                return Response(
                    {'detail': tr(request, 'profile.currentPasswordWrong')},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            confirm_password = data.get('confirm_password', '').strip()
            if new_password != confirm_password:
                return Response(
                    {'detail': tr(request, 'profile.newPasswordMismatch')},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if len(new_password) < 8:
                return Response(
                    {'detail': tr(request, 'profile.passwordTooShort')},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.set_password(new_password)

        user.save()

        return Response({
            'user_id': str(user.pk),
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
        })


class PersonalAccessTokenListCreateView(APIView):
    """List and create PATs for the authenticated user."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Listar tokens de acesso pessoal do usuário",
        responses={
            200: inline_serializer(
                name="PersonalAccessTokenListResponse",
                fields={
                    "id": serializers.CharField(),
                    "name": serializers.CharField(),
                    "token_prefix": serializers.CharField(),
                    "access": serializers.CharField(),
                    "expires_at": serializers.CharField(),
                    "is_expired": serializers.BooleanField(),
                    "revoked": serializers.BooleanField(),
                    "last_used_at": serializers.CharField(allow_null=True),
                    "created": serializers.CharField(),
                },
                many=True,
            ),
        },
    )
    @require_scope('auth')
    def get(self, request):
        tokens = PersonalAccessToken.objects.filter(
            user=request.user, enabled=True,
        ).order_by('-created')

        data = []
        for t in tokens:
            data.append({
                'id': str(t.id),
                'name': t.name,
                'token_prefix': t.token_prefix,
                'access': t.access,
                'expires_at': t.expires_at.isoformat(),
                'is_expired': t.is_expired,
                'revoked': t.revoked,
                'last_used_at': t.last_used_at.isoformat() if t.last_used_at else None,
                'created': t.created.isoformat(),
            })

        return Response(data)

    @extend_schema(
        summary="Criar token de acesso pessoal",
        request=inline_serializer(
            name="PersonalAccessTokenCreateRequest",
            fields={
                "name": serializers.CharField(),
                "expires_at": serializers.CharField(),
                "access": serializers.ChoiceField(choices=["read", "write"], required=False, default="read"),
            },
        ),
        responses={
            201: inline_serializer(
                name="PersonalAccessTokenCreateResponse",
                fields={
                    "id": serializers.CharField(),
                    "name": serializers.CharField(),
                    "token": serializers.CharField(),
                    "token_prefix": serializers.CharField(),
                    "access": serializers.CharField(),
                    "expires_at": serializers.CharField(),
                    "created": serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name="PersonalAccessTokenCreateErrorResponse",
                fields={
                    "detail": serializers.CharField(),
                },
            ),
        },
    )
    @require_scope('auth')
    def post(self, request):
        name = (request.data.get('name') or '').strip()
        if not name:
            return Response(
                {'detail': tr(request, 'profile.tokenNameRequired')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        expires_at = request.data.get('expires_at')
        if not expires_at:
            return Response(
                {'detail': tr(request, 'profile.tokenExpiryRequired')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        access = request.data.get('access', 'read')
        if access not in ('read', 'write'):
            access = 'read'

        raw_token, hashed, prefix = PersonalAccessToken.generate_token()

        pat = PersonalAccessToken.objects.create(
            user=request.user,
            name=name,
            token_hash=hashed,
            token_prefix=prefix,
            access=access,
            expires_at=expires_at,
        )
        pat.refresh_from_db()

        return Response({
            'id': str(pat.id),
            'name': pat.name,
            'token': raw_token,
            'token_prefix': pat.token_prefix,
            'access': pat.access,
            'expires_at': pat.expires_at.isoformat(),
            'created': pat.created.isoformat(),
        }, status=status.HTTP_201_CREATED)


class PersonalAccessTokenRevokeView(APIView):
    """Revoke a PAT."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Revogar token de acesso pessoal",
        responses={
            200: inline_serializer(
                name="PersonalAccessTokenRevokeResponse",
                fields={
                    "detail": serializers.CharField(),
                },
            ),
            404: inline_serializer(
                name="PersonalAccessTokenRevokeErrorResponse",
                fields={
                    "detail": serializers.CharField(),
                },
            ),
        },
    )
    @require_scope('auth')
    def post(self, request, pat_pk):
        try:
            pat = PersonalAccessToken.objects.get(
                pk=pat_pk, user=request.user, enabled=True,
            )
        except PersonalAccessToken.DoesNotExist:
            return Response(
                {'detail': tr(request, 'profile.tokenNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        pat.revoked = True
        pat.save(update_fields=['revoked', 'updated'])

        return Response({'detail': tr(request, 'profile.tokenRevoked')})
