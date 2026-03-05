from django.db import models

from secmatrix.dbmodels.base import Base
from secmatrix.dbmodels.company import Company


class CompanyPasswordPolicy(Base):
    """Per-company password policy. Takes precedence over system policy."""

    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name='password_policy',
    )
    min_length = models.IntegerField(default=8)
    require_uppercase = models.BooleanField(default=True)
    require_lowercase = models.BooleanField(default=True)
    require_special_char = models.BooleanField(default=True)
    blacklist_words = models.TextField(
        blank=True,
        default='',
        help_text='Comma-separated list of blacklisted words',
    )

    class Meta:
        verbose_name = 'Company Password Policy'
        verbose_name_plural = 'Company Password Policies'

    def __str__(self):
        return f'Password Policy for {self.company.name}'
