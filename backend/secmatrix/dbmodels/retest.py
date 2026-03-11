from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class Retest(Base):
    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.CASCADE,
        related_name='retests',
    )
    name = models.CharField(max_length=255)
    analyst = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='retests',
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'Retest'
        verbose_name_plural = 'Retests'
        ordering = ['-created']

    def __str__(self):
        return f'Retest: {self.name} ({self.pentest})'


class RetestActivity(Base):
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('mitigated', 'Mitigado'),
        ('not_reproducible', 'Nao foi possivel reproduzir'),
        ('not_fixed', 'Nao corrigido'),
    ]

    retest = models.ForeignKey(
        'secmatrix.Retest',
        on_delete=models.CASCADE,
        related_name='retest_activities',
    )
    activity = models.ForeignKey(
        'secmatrix.Activity',
        on_delete=models.CASCADE,
        related_name='retest_entries',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
    )
    observations = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = 'Retest Activity'
        verbose_name_plural = 'Retest Activities'
        unique_together = [('retest', 'activity')]
        ordering = ['activity__start_datetime']

    def __str__(self):
        return f'{self.activity.name} - {self.get_status_display()}'
