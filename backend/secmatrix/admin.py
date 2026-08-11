import base64
import logging

import pyotp
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    User, Company, CompanyMember, PasswordPolicy, CompanyPasswordPolicy,
    Framework, PentestType, OwaspItem, OwaspTestGuide,
    MitreTactic, MitreTechnique, MitreMitigation,
    MitreGroup, MitreSoftware, MitreDataSource, MitreDataComponent,
    Pentest, PentestMember,
)
from .mail import (
    generate_random_password, generate_mfa_qrcode_png, send_new_user_email,
)

logger = logging.getLogger(__name__)


# Forms

class UserCreationForm(forms.ModelForm):
    """Form for creating new users with auto-generated password."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'mobile_phone')
        USERNAME_FIELD = 'email'


class UserChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = ('email', 'password', 'is_active', 'is_admin')


class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm

    list_display = (
        'email', 'first_name', 'last_name', 'is_admin', 'mfa_qrcode_link')
    list_filter = ('is_admin',)
    fieldsets = (
        (None, {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {'fields': ('is_admin',)}),
        ('Password', {'fields': ('change_password_next_login',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('first_name', 'last_name', 'email', 'mobile_phone'),
        }),
    )
    search_fields = ('first_name', 'last_name', 'email')
    ordering = ('first_name', 'last_name', 'email',)
    filter_horizontal = ()

    def save_model(self, request, obj, form, change):
        if not change:
            # New user: generate random password, set change_password flag, send welcome email
            plain_password = generate_random_password()
            obj.set_password(plain_password)
            obj.change_password_next_login = True
            obj.save()
            send_new_user_email(obj, plain_password)
        else:
            obj.save()

    @admin.display(description='MFA QR Code')
    def mfa_qrcode_link(self, obj):
        if not obj.otp_key:
            return '-'
        url = reverse('admin:secmatrix_user_mfa_qrcode', args=[obj.pk])
        return format_html('<a href="{}" target="_blank">QR Code</a>', url)

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom = [
            path(
                '<path:object_id>/mfa-qrcode/',
                self.admin_site.admin_view(self.mfa_qrcode_view),
                name='secmatrix_user_mfa_qrcode',
            ),
        ]
        return custom + urls

    def mfa_qrcode_view(self, request, object_id):
        user = self.get_object(request, object_id)
        if user is None:
            return HttpResponse('User not found', status=404)

        issuer = user._meta.app_config.verbose_name
        qr_png = generate_mfa_qrcode_png(user)
        img_b64 = base64.b64encode(qr_png).decode()

        html = f"""<!DOCTYPE html>
<html>
<head><title>MFA QR Code - {user.email}</title></head>
<body style="font-family:sans-serif;text-align:center;padding:40px">
    <h2>MFA QR Code</h2>
    <p><strong>{user.email}</strong></p>
    <p>Issuer: <strong>{issuer}</strong></p>
    <img src="data:image/png;base64,{img_b64}" />
    <p style="font-size:12px;color:#666;margin-top:16px">
        Secret: <code>{user.otp_key}</code>
    </p>
</body>
</html>"""
        return HttpResponse(html)


admin.site.register(User, UserAdmin)


class CompanyMemberInline(admin.TabularInline):
    model = CompanyMember
    extra = 1
    autocomplete_fields = ['user']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'cnpj', 'enabled', 'created')
    search_fields = ('name', 'cnpj')
    list_filter = ('enabled',)
    inlines = [CompanyMemberInline]


@admin.register(CompanyMember)
class CompanyMemberAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'is_admin', 'created')
    list_filter = ('is_admin', 'company')
    autocomplete_fields = ['user', 'company']


@admin.register(Framework)
class FrameworkAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'framework_type', 'version', 'enabled')
    search_fields = ('name', 'slug')
    list_filter = ('framework_type', 'enabled')


@admin.register(PentestType)
class PentestTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'color', 'enabled')
    search_fields = ('name', 'slug')
    list_filter = ('enabled',)
    filter_horizontal = ('frameworks',)


@admin.register(OwaspItem)
class OwaspItemAdmin(admin.ModelAdmin):
    list_display = ('owasp_id', 'name', 'name_pt', 'framework', 'order', 'enabled')
    search_fields = ('owasp_id', 'name', 'name_pt')
    list_filter = ('framework', 'enabled')
    ordering = ('framework', 'order', 'owasp_id')


@admin.register(OwaspTestGuide)
class OwaspTestGuideAdmin(admin.ModelAdmin):
    list_display = ('test_id', 'name', 'name_pt', 'owasp_item', 'order', 'enabled')
    search_fields = ('test_id', 'name', 'name_pt')
    list_filter = ('owasp_item__framework', 'enabled')
    ordering = ('owasp_item', 'order', 'test_id')


class PentestMemberInline(admin.TabularInline):
    model = PentestMember
    extra = 1
    autocomplete_fields = ['user']


@admin.register(Pentest)
class PentestAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'pentest_type', 'start_date', 'end_date', 'blue_team_enabled', 'enabled')
    search_fields = ('name', 'company__name')
    list_filter = ('pentest_type', 'blue_team_enabled', 'enabled')
    autocomplete_fields = ['company']
    inlines = [PentestMemberInline]

    def get_queryset(self, request):
        """Private pentests stay hidden here too, staff status notwithstanding."""
        return super().get_queryset(request).visible_to(request.user)


@admin.register(PentestMember)
class PentestMemberAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        """Do not leak a private pentest through its membership rows."""
        return super().get_queryset(request).filter(
            Pentest.visibility_filter(request.user, 'pentest'),
        )

    list_display = ('user', 'pentest', 'team', 'created')
    list_filter = ('team', 'pentest')
    autocomplete_fields = ['user', 'pentest']


@admin.register(PasswordPolicy)
class PasswordPolicyAdmin(admin.ModelAdmin):
    list_display = ('min_length', 'require_uppercase', 'require_lowercase', 'require_special_char', 'enabled')


@admin.register(CompanyPasswordPolicy)
class CompanyPasswordPolicyAdmin(admin.ModelAdmin):
    list_display = ('company', 'min_length', 'require_uppercase', 'require_lowercase', 'require_special_char', 'enabled')
    list_filter = ('company',)


# MITRE ATT&CK Admin

@admin.register(MitreTactic)
class MitreTacticAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'name_pt', 'order', 'enabled')
    search_fields = ('mitre_id', 'name', 'name_pt')
    list_filter = ('enabled',)
    ordering = ('order', 'mitre_id')


@admin.register(MitreTechnique)
class MitreTechniqueAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'name_pt', 'is_subtechnique', 'deprecated', 'enabled')
    search_fields = ('mitre_id', 'name', 'name_pt')
    list_filter = ('is_subtechnique', 'deprecated', 'revoked', 'enabled')
    filter_horizontal = ('tactics', 'data_sources')
    raw_id_fields = ('parent',)


@admin.register(MitreMitigation)
class MitreMitigationAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'name_pt', 'enabled')
    search_fields = ('mitre_id', 'name', 'name_pt')
    list_filter = ('enabled',)
    filter_horizontal = ('techniques',)


@admin.register(MitreGroup)
class MitreGroupAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'enabled')
    search_fields = ('mitre_id', 'name')
    list_filter = ('enabled',)
    filter_horizontal = ('techniques', 'software')


@admin.register(MitreSoftware)
class MitreSoftwareAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'software_type', 'enabled')
    search_fields = ('mitre_id', 'name')
    list_filter = ('software_type', 'enabled')
    filter_horizontal = ('techniques',)


class MitreDataComponentInline(admin.TabularInline):
    model = MitreDataComponent
    extra = 0


@admin.register(MitreDataSource)
class MitreDataSourceAdmin(admin.ModelAdmin):
    list_display = ('mitre_id', 'name', 'name_pt', 'enabled')
    search_fields = ('mitre_id', 'name', 'name_pt')
    list_filter = ('enabled',)
    inlines = [MitreDataComponentInline]
