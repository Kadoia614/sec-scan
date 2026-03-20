from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class PptxTemplate(Base):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    file = models.FileField(upload_to='pptx_templates')
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pptx_templates',
    )
    slide_width = models.IntegerField(
        default=0, help_text='Largura do slide em EMUs',
    )
    slide_height = models.IntegerField(
        default=0, help_text='Altura do slide em EMUs',
    )
    parsed = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'PPTX Template'
        verbose_name_plural = 'PPTX Templates'
        ordering = ['-created']

    def __str__(self):
        return self.name
