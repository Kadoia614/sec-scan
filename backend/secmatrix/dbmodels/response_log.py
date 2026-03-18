from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class ResponseLog(Base):
    STATUS_CHOICES = [
        ('no_incident', 'Não gerou incidente'),
        ('responding', 'Respondendo'),
        ('contained', 'Contido'),
        ('eradicated', 'Erradicado'),
        ('recovered', 'Recuperado'),
        ('closed', 'Encerrado'),
    ]

    detection = models.ForeignKey(
        'secmatrix.DetectionLog',
        on_delete=models.CASCADE,
        related_name='responses',
    )
    responded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='responses_made',
    )
    response_started_at = models.DateTimeField(
        help_text='Data/hora em que a resposta foi iniciada',
    )
    response_completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Data/hora em que a resposta foi concluida',
    )
    containment_action = models.TextField(
        blank=True,
        default='',
        help_text='Acoes de contencao realizadas',
    )
    eradication_action = models.TextField(
        blank=True,
        default='',
        help_text='Acoes de erradicacao realizadas',
    )
    recovery_action = models.TextField(
        blank=True,
        default='',
        help_text='Acoes de recuperacao realizadas',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='no_incident',
    )
    observations = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = 'Response Log'
        verbose_name_plural = 'Response Logs'
        ordering = ['-response_started_at']

    def __str__(self):
        return f'Response to {self.detection} by {self.responded_by}'
