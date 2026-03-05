import base64
import io
import logging
import secrets
import string
from datetime import datetime

import pyotp
import qrcode
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import format_html

from .models import User, Company, CompanyMember, PasswordPolicy, CompanyPasswordPolicy

logger = logging.getLogger(__name__)


def generate_random_password(length=20):
    upper = string.ascii_uppercase
    lower = string.ascii_lowercase
    digits = string.digits
    symbols = "!@#$%&*+-_=?"
    # Guarantee at least one of each category
    password = [
        secrets.choice(upper),
        secrets.choice(lower),
        secrets.choice(digits),
        secrets.choice(symbols),
    ]
    all_chars = upper + lower + digits + symbols
    password += [secrets.choice(all_chars) for _ in range(length - 4)]
    # Shuffle to avoid predictable positions
    result = list(password)
    secrets.SystemRandom().shuffle(result)
    return ''.join(result)


def generate_mfa_qrcode_png(user):
    issuer = user._meta.app_config.verbose_name
    totp = pyotp.TOTP(user.otp_key)
    uri = totp.provisioning_uri(name=user.email, issuer_name=issuer)
    img = qrcode.make(uri, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf.getvalue()


def send_new_user_email(user, plain_password):
    issuer = user._meta.app_config.verbose_name
    qr_png = generate_mfa_qrcode_png(user)

    context = {
        'issuer': issuer,
        'user_name': user.first_name or user.email,
        'email': user.email,
        'password': plain_password,
        'otp_key': user.otp_key,
        'year': datetime.now().year,
    }

    html_body = render_to_string('new_user.html', context)
    text_body = (
        f"Bem-vindo ao {issuer}!\n\n"
        f"E-mail: {user.email}\n"
        f"Senha: {plain_password}\n"
        f"Chave MFA: {user.otp_key}\n"
    )

    msg = EmailMultiAlternatives(
        subject=f'Bem-vindo ao {issuer} - Suas credenciais de acesso',
        body=text_body,
        to=[user.email],
    )
    msg.attach_alternative(html_body, 'text/html')
    msg.attach('mfa_qrcode.png', qr_png, 'image/png')
    msg.mixed_subtype = 'related'

    # Inline image for the HTML template (cid:mfa_qrcode)
    from email.mime.image import MIMEImage
    mime_img = MIMEImage(qr_png, _subtype='png')
    mime_img.add_header('Content-ID', '<mfa_qrcode>')
    mime_img.add_header('Content-Disposition', 'inline', filename='mfa_qrcode.png')
    msg.attach(mime_img)

    try:
        msg.send()
        logger.info(f"Welcome email sent to {user.email}")
    except Exception:
        logger.exception(f"Failed to send welcome email to {user.email}")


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


@admin.register(PasswordPolicy)
class PasswordPolicyAdmin(admin.ModelAdmin):
    list_display = ('min_length', 'require_uppercase', 'require_lowercase', 'require_special_char', 'enabled')


@admin.register(CompanyPasswordPolicy)
class CompanyPasswordPolicyAdmin(admin.ModelAdmin):
    list_display = ('company', 'min_length', 'require_uppercase', 'require_lowercase', 'require_special_char', 'enabled')
    list_filter = ('company',)
