from django.db import models

from secmatrix.dbmodels.base import Base


class RetestEvidence(Base):
    TYPE_CHOICES = [
        ('image', 'Imagem'),
        ('source_code', 'Codigo fonte'),
        ('text', 'Arquivo texto'),
        ('note', 'Nota'),
        ('body_text', 'Body text'),
        ('other', 'Outro'),
    ]

    retest_activity = models.ForeignKey(
        'secmatrix.RetestActivity',
        on_delete=models.CASCADE,
        related_name='evidences',
    )
    file = models.FileField(upload_to='retest_evidences', max_length=500)
    thumbnail = models.FileField(upload_to='retest_evidences', max_length=500, blank=True, default='')
    name = models.CharField(max_length=255, blank=True, default='')
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Retest Evidence'
        verbose_name_plural = 'Retest Evidences'
        ordering = ['order', 'created']

    def __str__(self):
        return f'{self.file_name} ({self.retest_activity})'
