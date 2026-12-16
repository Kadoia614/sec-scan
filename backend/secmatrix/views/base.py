from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.i18n import language_for, translate
from secmatrix.models import Company


class CompanyBaseView(APIView):
    """Base view for company-related endpoints. Provides access check for
    system admins and company admins."""
    permission_classes = [IsAuthenticated]

    def _has_access(self, user, company):
        if user.is_admin:
            return True
        return user.company_memberships.filter(
            company=company, is_admin=True
        ).exists()

    def get_company(self, pk, user):
        """Returns (company, error_response). If error_response is not None,
        return it directly from the view method."""
        try:
            company = Company.objects.get(pk=pk, enabled=True)
        except Company.DoesNotExist:
            return None, Response({'detail': translate('company.notFound', language_for(user))}, status=status.HTTP_404_NOT_FOUND)

        if not self._has_access(user, company):
            return None, Response({'detail': translate('error.accessDenied', language_for(user))}, status=status.HTTP_403_FORBIDDEN)

        return company, None
