from django.conf import settings as django_settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.serializers import UserSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        data = UserSerializer(user).data
        data['is_company_admin'] = user.company_memberships.filter(
            is_admin=True
        ).exists()
        data['app_version'] = django_settings.VERSION
        return Response(data)
