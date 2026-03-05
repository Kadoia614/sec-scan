from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class CompanyMember(Base):
    company = models.ForeignKey(
        'secmatrix.Company',
        on_delete=models.CASCADE,
        related_name='members',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='company_memberships',
    )
    is_admin = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Company Member'
        verbose_name_plural = 'Company Members'
        unique_together = ('company', 'user')

    def __str__(self):
        return f'{self.user} @ {self.company}'
