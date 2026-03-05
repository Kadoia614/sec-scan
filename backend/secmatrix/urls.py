from django.urls import path, re_path
from django.views.generic import RedirectView

from secmatrix.views.auth import EmailStepView, MfaStepView, PasswordStepView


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

]

