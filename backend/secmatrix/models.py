from django.contrib.auth.base_user import AbstractBaseUser
from django.utils import timezone

import pyotp
from django.db import models
from django.contrib.auth.models import (
    BaseUserManager, PermissionsMixin
)
import uuid

from secmatrix.dbmodels.abstract_user import AbstractUser
from secmatrix.dbmodels.company import Company
from secmatrix.dbmodels.company_member import CompanyMember
from secmatrix.dbmodels.password_policy import PasswordPolicy
from secmatrix.dbmodels.company_password_policy import CompanyPasswordPolicy
from secmatrix.dbmodels.ui_settings import UiSettings
from secmatrix.dbmodels.report_theme import ReportTheme
from secmatrix.dbmodels.framework import Framework
from secmatrix.dbmodels.mitre_tactic import MitreTactic
from secmatrix.dbmodels.mitre_technique import MitreTechnique
from secmatrix.dbmodels.mitre_mitigation import MitreMitigation
from secmatrix.dbmodels.mitre_group import MitreGroup
from secmatrix.dbmodels.mitre_software import MitreSoftware
from secmatrix.dbmodels.mitre_data_source import MitreDataSource, MitreDataComponent
from secmatrix.dbmodels.owasp_item import OwaspItem
from secmatrix.dbmodels.owasp_test_guide import OwaspTestGuide
from secmatrix.dbmodels.pentest_type import PentestType
from secmatrix.dbmodels.pentest import Pentest
from secmatrix.dbmodels.pentest_member import PentestMember
from secmatrix.dbmodels.activity import Activity
from secmatrix.dbmodels.activity_evidence import ActivityEvidence
from secmatrix.dbmodels.activity_share import ActivityShare
from secmatrix.dbmodels.download_token import DownloadToken
from secmatrix.dbmodels.report import Report
from secmatrix.dbmodels.retest import Retest, RetestActivity
from secmatrix.dbmodels.retest_evidence import RetestEvidence
from secmatrix.dbmodels.pentest_history import PentestHistory
from secmatrix.dbmodels.tactical_position import TacticalPosition
from secmatrix.dbmodels.detection_tool import DetectionTool
from secmatrix.dbmodels.detection_log import DetectionLog
from secmatrix.dbmodels.response_log import ResponseLog
from secmatrix.dbmodels.detection_evidence import DetectionEvidence
from secmatrix.dbmodels.refuted_detection import RefutedDetection
from secmatrix.dbmodels.pentest_requirement import PentestRequirement
from secmatrix.dbmodels.pentest_scope import PentestScope
from secmatrix.dbmodels.pentest_schedule_item import PentestScheduleItem
from secmatrix.dbmodels.pentest_stats import PentestStats
from secmatrix.dbmodels.chatgpt_settings import ChatGPTSettings
from secmatrix.dbmodels.personal_access_token import PersonalAccessToken
from secmatrix.dbmodels.pptx_template import PptxTemplate
from secmatrix.dbmodels.pptx_slide_layout import PptxSlideLayout
from secmatrix.dbmodels.pptx_component_mapping import PptxComponentMapping
from secmatrix.dbmodels.pptx_placeholder_mapping import PptxPlaceholderMapping
from secmatrix.dbmodels.backup_archive import BackupArchive
from secmatrix.dbmodels.scan import ScanJob, ScanTask, ScanFinding, ScanArtifact


class UserManager(BaseUserManager):
    def create_user(self, email, password=None):
        """
        Creates and saves a User with the given email, date of
        birth and password.
        """
        if not email:
            raise ValueError('Users must have an email address')

        user = self.model(
            email=self.normalize_email(email),
        )

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None):
        """
        Creates and saves a superuser with the given email, date of
        birth and password.
        """
        user = self.create_user(
            email=email,
            password=password,
        )
        user.is_admin = True
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractUser, AbstractBaseUser, PermissionsMixin):
    is_admin = models.BooleanField(default=False)
    otp_key = models.CharField(max_length=50, blank=True, null=True, editable=False)
    change_password_next_login = models.BooleanField(default=False)
    # Preferência de idioma do próprio usuário; vazio = herda o idioma da
    # Company (report_language) e, na falta dela, o padrão do sistema.
    language = models.CharField(max_length=10, blank=True, default='')
    last_login = models.DateTimeField(blank=True, null=True)
    company_name = models.CharField(
        max_length=255, blank=True, default='',
        help_text='Nome da empresa do usuário (campo livre, independente do cadastro de empresas)',
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    list_filter = ('is_admin',)

    objects = UserManager()

    def __str__(self):
        return f'{self.email}'

    def __repr__(self):
        return str(self)

    def save(self, *args, **kwargs):
        if self.otp_key is None or self.otp_key == "":
            self.otp_key = pyotp.random_base32()

        super(User, self).save(*args, **kwargs)

    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return self.is_admin

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, always
        return self.is_admin

    @property
    def is_staff(self):
        "Is the user a member of staff?"
        # Simplest possible answer: All admins are staff
        return self.is_admin

    @property
    def company(self):
        """Primeira Company ativa à qual o usuário está vinculado (ou None)."""
        member = (self.company_memberships
                  .select_related('company')
                  .filter(company__enabled=True)
                  .first())
        return member.company if member else None

    @property
    def effective_language(self):
        """Idioma efetivo: preferência do usuário -> Company (report_language)
        -> padrão do sistema. Normalizado para um idioma suportado."""
        from secmatrix.i18n import normalize_language, system_default_language

        if self.language:
            return normalize_language(self.language)
        company = self.company
        if company and getattr(company, 'report_language', ''):
            return normalize_language(company.report_language)
        return system_default_language()
