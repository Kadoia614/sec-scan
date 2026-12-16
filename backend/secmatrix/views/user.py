from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

import pyotp

from secmatrix.decorators import require_scope
from secmatrix.i18n import language_for, tr, translate
from secmatrix.mail import generate_random_password, send_new_user_email, send_password_reset_email
from secmatrix.models import User, CompanyMember
from secmatrix.serializers import UserManagementSerializer, UserCreateSerializer


class UserBaseView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_managed_users(self, user):
        """Return queryset of users this user can manage.
        System admin: all users. Company admin: users from their companies."""
        if user.is_admin:
            return User.objects.all().order_by('first_name', 'email')

        admin_companies = user.company_memberships.filter(
            is_admin=True
        ).values_list('company_id', flat=True)

        if not admin_companies:
            return User.objects.none()

        user_ids = CompanyMember.objects.filter(
            company_id__in=admin_companies
        ).values_list('user_id', flat=True)

        return User.objects.filter(pk__in=user_ids).order_by('first_name', 'email')

    def _can_manage(self, user):
        """Check if user has any management permission."""
        if user.is_admin:
            return True
        return user.company_memberships.filter(is_admin=True).exists()


class UserListCreateView(UserBaseView):

    @extend_schema(
        summary="Listar usuários gerenciados",
        responses={
            200: UserManagementSerializer(many=True),
            403: inline_serializer('UserListForbidden', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def get(self, request):
        if not self._can_manage(request.user):
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        users = self._get_managed_users(request.user)
        serializer = UserManagementSerializer(users, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Criar usuário",
        request=UserCreateSerializer,
        responses={
            201: UserManagementSerializer,
            403: inline_serializer('UserCreateForbidden', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def post(self, request):
        if not self._can_manage(request.user):
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Only system admin can set is_admin
        is_admin_flag = data.get('is_admin', False)
        if is_admin_flag and not request.user.is_admin:
            return Response(
                {'detail': tr(request, 'user.onlyAdminCreateAdmin')},
                status=status.HTTP_403_FORBIDDEN,
            )

        plain_password = generate_random_password()
        user = User.objects.create_user(
            email=data['email'],
            password=plain_password,
        )
        user.first_name = data.get('first_name', '')
        user.last_name = data.get('last_name', '')
        user.company_name = data.get('company_name', '')
        user.is_admin = is_admin_flag
        user.change_password_next_login = True
        user.save()

        send_new_user_email(user, plain_password)

        # Link user to company
        company_id = data.get('company_id')
        is_company_admin = data.get('is_company_admin', False)

        if company_id:
            # System admin explicitly chose a company
            from secmatrix.models import Company
            try:
                company = Company.objects.get(pk=company_id, enabled=True)
            except Company.DoesNotExist:
                pass
            else:
                if request.user.is_admin or request.user.company_memberships.filter(
                    company=company, is_admin=True
                ).exists():
                    CompanyMember.objects.create(
                        company=company,
                        user=user,
                        is_admin=is_company_admin,
                    )
        elif not request.user.is_admin:
            # Company admin: auto-link to all their admin companies
            admin_memberships = request.user.company_memberships.filter(is_admin=True)
            for membership in admin_memberships:
                CompanyMember.objects.create(
                    company=membership.company,
                    user=user,
                    is_admin=is_company_admin,
                )

        result = UserManagementSerializer(user).data
        return Response(result, status=status.HTTP_201_CREATED)


class UserDetailView(UserBaseView):

    def _get_user(self, pk, requester):
        try:
            target = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return None, Response(
                {'detail': translate('error.userNotFound', language_for(requester))},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Check access
        managed = self._get_managed_users(requester)
        if not managed.filter(pk=pk).exists():
            return None, Response(
                {'detail': translate('error.accessDenied', language_for(requester))},
                status=status.HTTP_403_FORBIDDEN,
            )

        return target, None

    @extend_schema(
        summary="Obter detalhes do usuário",
        responses={
            200: UserManagementSerializer,
            403: inline_serializer('UserDetailForbidden', fields={
                'detail': serializers.CharField(),
            }),
            404: inline_serializer('UserDetailNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def get(self, request, pk):
        target, error = self._get_user(pk, request.user)
        if error:
            return error
        serializer = UserManagementSerializer(target)
        return Response(serializer.data)

    @extend_schema(
        summary="Atualizar usuário",
        request=inline_serializer('UserUpdateRequest', fields={
            'first_name': serializers.CharField(required=False),
            'last_name': serializers.CharField(required=False),
            'company_name': serializers.CharField(required=False),
            'is_admin': serializers.BooleanField(required=False),
        }),
        responses={
            200: UserManagementSerializer,
            403: inline_serializer('UserUpdateForbidden', fields={
                'detail': serializers.CharField(),
            }),
            404: inline_serializer('UserUpdateNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def put(self, request, pk):
        target, error = self._get_user(pk, request.user)
        if error:
            return error

        data = request.data

        # Only system admin can toggle is_admin
        if 'is_admin' in data and not request.user.is_admin:
            return Response(
                {'detail': tr(request, 'user.onlyAdminChangeField')},
                status=status.HTTP_403_FORBIDDEN,
            )

        if 'first_name' in data:
            target.first_name = data['first_name']
        if 'last_name' in data:
            target.last_name = data['last_name']
        if 'company_name' in data:
            target.company_name = data['company_name']
        if 'is_admin' in data:
            target.is_admin = data['is_admin']

        target.save()

        serializer = UserManagementSerializer(target)
        return Response(serializer.data)

    @extend_schema(
        summary="Excluir usuário",
        responses={
            204: None,
            400: inline_serializer('UserDeleteBadRequest', fields={
                'detail': serializers.CharField(),
            }),
            403: inline_serializer('UserDeleteForbidden', fields={
                'detail': serializers.CharField(),
            }),
            404: inline_serializer('UserDeleteNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def delete(self, request, pk):
        target, error = self._get_user(pk, request.user)
        if error:
            return error

        # Prevent self-deletion
        if target.pk == request.user.pk:
            return Response(
                {'detail': tr(request, 'user.cannotDeleteSelf')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserToggleActiveView(UserBaseView):

    @extend_schema(
        summary="Alternar status ativo/inativo do usuário",
        responses={
            200: UserManagementSerializer,
            400: inline_serializer('UserToggleBadRequest', fields={
                'detail': serializers.CharField(),
            }),
            403: inline_serializer('UserToggleForbidden', fields={
                'detail': serializers.CharField(),
            }),
            404: inline_serializer('UserToggleNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def patch(self, request, pk):
        if not self._can_manage(request.user):
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            target = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {'detail': tr(request, 'error.userNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Check access
        managed = self._get_managed_users(request.user)
        if not managed.filter(pk=pk).exists():
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Prevent self-blocking
        if target.pk == request.user.pk:
            return Response(
                {'detail': tr(request, 'user.cannotBlockSelf')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target.is_active = not target.is_active
        target.save()

        serializer = UserManagementSerializer(target)
        return Response(serializer.data)


class UserResetPasswordView(UserBaseView):

    @extend_schema(
        summary="Redefinir senha do usuário",
        responses={
            200: inline_serializer('UserResetPasswordResponse', fields={
                'detail': serializers.CharField(),
            }),
            403: inline_serializer('UserResetPasswordForbidden', fields={
                'detail': serializers.CharField(),
            }),
            404: inline_serializer('UserResetPasswordNotFound', fields={
                'detail': serializers.CharField(),
            }),
        },
    )
    @require_scope(required_scope='auth')
    def post(self, request, pk):
        if not self._can_manage(request.user):
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            target = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {'detail': tr(request, 'error.userNotFound')},
                status=status.HTTP_404_NOT_FOUND,
            )

        managed = self._get_managed_users(request.user)
        if not managed.filter(pk=pk).exists():
            return Response(
                {'detail': tr(request, 'error.accessDenied')},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Generate new password and reset MFA
        plain_password = generate_random_password()
        target.set_password(plain_password)
        target.otp_key = pyotp.random_base32()
        target.change_password_next_login = True
        target.save()

        send_password_reset_email(target, plain_password)

        return Response({'detail': tr(request, 'user.passwordResetSuccess')})
