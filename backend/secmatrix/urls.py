from django.urls import path, re_path
from django.views.generic import RedirectView

from secmatrix.views.auth import (
    EmailStepView, MfaStepView, PasswordStepView, TokenRefreshView,
    ChangePasswordView,
)
from secmatrix.views.company import CompanyListCreateView, CompanyDetailView
from secmatrix.views.me import MeView
from secmatrix.views.password_policy import (
    SystemPasswordPolicyView, CompanyPasswordPolicyView,
)
from secmatrix.views.user import (
    UserListCreateView, UserDetailView, UserToggleActiveView,
    UserResetPasswordView,
)


app_name = 'secmatrix'

favicon_view = RedirectView.as_view(url='/static/favicon.png', permanent=True)

urlpatterns = [

    # General
    re_path(r'^favicon\.ico', favicon_view),
    re_path(r'^favicon\.png', favicon_view),

    # Auth - 3-step login flow
    path('api/auth/email/', EmailStepView.as_view(), name='auth-email'),
    path('api/auth/mfa/', MfaStepView.as_view(), name='auth-mfa'),
    path('api/auth/password/', PasswordStepView.as_view(), name='auth-password'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('api/auth/me/', MeView.as_view(), name='auth-me'),
    path('api/auth/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),

    # Company CRUD
    path('api/companies/', CompanyListCreateView.as_view(), name='company-list'),
    path('api/companies/<uuid:pk>/', CompanyDetailView.as_view(), name='company-detail'),

    # Users
    path('api/users/', UserListCreateView.as_view(), name='user-list'),
    path('api/users/<uuid:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('api/users/<uuid:pk>/toggle-active/', UserToggleActiveView.as_view(), name='user-toggle-active'),
    path('api/users/<uuid:pk>/reset-password/', UserResetPasswordView.as_view(), name='user-reset-password'),

    # Password Policy
    path('api/password-policy/', SystemPasswordPolicyView.as_view(), name='password-policy'),
    path('api/companies/<uuid:pk>/password-policy/', CompanyPasswordPolicyView.as_view(), name='company-password-policy'),

]
