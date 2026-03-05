from rest_framework import status
from rest_framework.response import Response

from secmatrix.dbmodels.company_password_policy import CompanyPasswordPolicy
from secmatrix.dbmodels.password_policy import PasswordPolicy
from secmatrix.decorators import require_scope
from secmatrix.models import Company
from secmatrix.serializers import CompanySerializer
from secmatrix.views.base import CompanyBaseView


class CompanyListCreateView(CompanyBaseView):

    @require_scope(required_scope='admin')
    def get(self, request):
        companies = Company.objects.filter(enabled=True)
        serializer = CompanySerializer(companies, many=True)
        return Response(serializer.data)

    @require_scope(required_scope='admin')
    def post(self, request):
        serializer = CompanySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = serializer.save()

        # Create company password policy from system defaults + company name in blacklist
        sp = PasswordPolicy.get_active()
        CompanyPasswordPolicy.objects.create(
            company=company,
            min_length=sp.min_length,
            require_uppercase=sp.require_uppercase,
            require_lowercase=sp.require_lowercase,
            require_special_char=sp.require_special_char,
            blacklist_words=company.name.strip().lower(),
            enabled=True,
        )

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CompanyDetailView(CompanyBaseView):

    @require_scope(required_scope='admin')
    def get(self, request, pk):
        company, error = self.get_company(pk, request.user)
        if error:
            return error

        serializer = CompanySerializer(company)
        return Response(serializer.data)

    @require_scope(required_scope='admin')
    def put(self, request, pk):
        company, error = self.get_company(pk, request.user)
        if error:
            return error

        serializer = CompanySerializer(company, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @require_scope(required_scope='admin')
    def delete(self, request, pk):
        company, error = self.get_company(pk, request.user)
        if error:
            return error

        company.enabled = False
        company.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
