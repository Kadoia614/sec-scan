from django.db import models

from secmatrix.dbmodels.base import Base


class DetectionEvidence(Base):
    TYPE_CHOICES = [
        ('image', 'Imagem'),
        ('source_code', 'Codigo fonte'),
        ('text', 'Arquivo texto'),
        ('note', 'Nota'),
        ('body_text', 'Body text'),
        ('other', 'Outro'),
    ]

    detection = models.ForeignKey(
        'secmatrix.DetectionLog',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='evidences',
    )
    response = models.ForeignKey(
        'secmatrix.ResponseLog',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='evidences',
    )
    file = models.FileField(upload_to='detection_evidences', max_length=500)
    thumbnail = models.FileField(upload_to='detection_evidences', max_length=500, blank=True, default='')
    name = models.CharField(max_length=255, blank=True, default='')
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Detection Evidence'
        verbose_name_plural = 'Detection Evidences'
        ordering = ['order', 'created']

    def __str__(self):
        parent = self.detection or self.response
        return f'{self.file_name} ({parent})'
