from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from secmatrix.models import Company
from secmatrix.serializers import CompanySerializer


class CompanyPermission:
    """Only allow system admins (is_admin on User model)."""

    @staticmethod
    def check(user):
        return user.is_authenticated and user.is_admin


class CompanyListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not CompanyPermission.check(request.user):
            return Response({'detail': 'Acesso negado.'}, status=status.HTTP_403_FORBIDDEN)

        companies = Company.objects.filter(enabled=True)
        serializer = CompanySerializer(companies, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not CompanyPermission.check(request.user):
            return Response({'detail': 'Acesso negado.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = CompanySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CompanyDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        try:
            return Company.objects.get(pk=pk, enabled=True)
        except Company.DoesNotExist:
            return None

    def get(self, request, pk):
        if not CompanyPermission.check(request.user):
            return Response({'detail': 'Acesso negado.'}, status=status.HTTP_403_FORBIDDEN)

        company = self.get_object(pk)
        if not company:
            return Response({'detail': 'Empresa não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = CompanySerializer(company)
        return Response(serializer.data)

    def put(self, request, pk):
        if not CompanyPermission.check(request.user):
            return Response({'detail': 'Acesso negado.'}, status=status.HTTP_403_FORBIDDEN)

        company = self.get_object(pk)
        if not company:
            return Response({'detail': 'Empresa não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = CompanySerializer(company, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        if not CompanyPermission.check(request.user):
            return Response({'detail': 'Acesso negado.'}, status=status.HTTP_403_FORBIDDEN)

        company = self.get_object(pk)
        if not company:
            return Response({'detail': 'Empresa não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        company.enabled = False
        company.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
