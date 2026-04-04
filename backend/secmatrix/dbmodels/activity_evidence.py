from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class ActivityEvidence(Base):
    TYPE_CHOICES = [
        ('image', 'Imagem'),
        ('source_code', 'Codigo fonte'),
        ('text', 'Arquivo texto'),
        ('note', 'Nota'),
        ('body_text', 'Body text'),
        ('other', 'Outro'),
    ]

    TEAM_CHOICES = [
        ('red_team', 'Red Team'),
        ('blue_team', 'Blue Team'),
        ('purple_team', 'Purple Team'),
    ]

    activity = models.ForeignKey(
        'secmatrix.Activity',
        on_delete=models.CASCADE,
        related_name='evidences',
    )
    file = models.FileField(upload_to='evidences', max_length=500)
    thumbnail = models.FileField(upload_to='evidences', max_length=500, blank=True, default='')
    name = models.CharField(max_length=255, blank=True, default='')
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    order = models.PositiveIntegerField(default=0)
    detection = models.BooleanField(
        default=False,
        help_text='True se a evidencia foi cadastrada pelo Blue/Purple Team como prova de deteccao',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_evidences',
    )
    team = models.CharField(
        max_length=20,
        choices=TEAM_CHOICES,
        default='red_team',
        help_text='Time que cadastrou a evidencia',
    )

    class Meta:
        verbose_name = 'Activity Evidence'
        verbose_name_plural = 'Activity Evidences'
        ordering = ['order', 'created']

    def __str__(self):
        return f'{self.file_name} ({self.activity})'
