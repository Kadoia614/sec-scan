import os
import shutil
import tempfile

import py7zr
from django.contrib import messages
from django.core.files.base import ContentFile
from django.db.models import Sum
from django.contrib import admin
from django.contrib.admin import display
from django.contrib.auth import login
from django.http import HttpResponseRedirect, Http404, HttpResponse, FileResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.contrib.admin.utils import unquote
from django.utils.html import escape
from django.utils.translation import gettext_lazy as _
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError, PermissionDenied
from django.conf import settings as conf_settings

from .dbmodels.user_token import UserToken
from .models import User
from .tools import format_bytes, decrypt_string


@admin.register(UserToken)
class UserTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'token', 'check_count', 'user_ip', 'updated', 'created', 'enabled')
    search_fields = ('user__email', 'user__first_name', 'user__last_name',)
    list_filter = ('enabled', )


#####
## Authentication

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
    'email', 'first_name', 'last_name', 'is_admin')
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


admin.site.register(User, UserAdmin)
