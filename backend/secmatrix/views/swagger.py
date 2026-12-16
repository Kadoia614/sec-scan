from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

from secmatrix.i18n import tr


class AdminSchemaPermission:
    """Mixin that restricts access to system admins and company admins."""

    def check_admin_access(self, request):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_admin:
            return True
        return request.user.company_memberships.filter(is_admin=True).exists()


class ProtectedSchemaView(AdminSchemaPermission, SpectacularAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        if not self.check_admin_access(request):
            return Response(
                {'detail': tr(request, 'swagger.adminOnly')},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().get(request, *args, **kwargs)


class ProtectedSwaggerView(AdminSchemaPermission, SpectacularSwaggerView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        if not self.check_admin_access(request):
            return Response(
                {'detail': tr(request, 'swagger.adminOnly')},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().get(request, *args, **kwargs)


class ProtectedRedocView(AdminSchemaPermission, SpectacularRedocView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        if not self.check_admin_access(request):
            return Response(
                {'detail': tr(request, 'swagger.adminOnly')},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().get(request, *args, **kwargs)
