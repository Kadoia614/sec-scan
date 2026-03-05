import base64
import io

import pyotp
import qrcode
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html

from .models import User


# Authentication

class UserCreationForm(forms.ModelForm):
    """A form for creating new users. Includes all the required
    fields, plus a repeated password."""
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Password confirmation', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('email',)
        USERNAME_FIELD = 'email'

    def clean_password2(self):
        # Check that the two password entries match
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        # Save the provided password in hashed format
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    """A form for updating users. Includes all the fields on
    the user, but replaces the password field with admin's
    disabled password hash display field.
    """
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = ('email', 'password', 'is_active', 'is_admin')


class UserAdmin(BaseUserAdmin):
    # The forms to add and change user instances
    form = UserChangeForm
    add_form = UserCreationForm

    # The fields to be used in displaying the User model.
    # These override the definitions on the base UserAdmin
    # that reference specific fields on auth.User.
    list_display = (
        'email', 'first_name', 'last_name', 'is_admin', 'mfa_qrcode_link')
    list_filter = ('is_admin',)
    fieldsets = (
        (None, {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {'fields': ('is_admin',)}),
    )
    # add_fieldsets is not a standard ModelAdmin attribute. UserAdmin
    # overrides get_fieldsets to use this attribute when creating a user.
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('first_name', 'last_name', 'email', 'mobile_phone', 'password1', 'password2'),
        }),
    )
    search_fields = ('first_name', 'last_name', 'email')
    ordering = ('first_name', 'last_name', 'email',)
    filter_horizontal = ()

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
        totp = pyotp.TOTP(user.otp_key)
        uri = totp.provisioning_uri(name=user.email, issuer_name=issuer)

        img = qrcode.make(uri, box_size=8, border=2)
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        img_b64 = base64.b64encode(buf.read()).decode()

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
