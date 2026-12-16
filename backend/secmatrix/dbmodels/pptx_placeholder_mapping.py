from django.db import models

from secmatrix.dbmodels.base import Base


class PptxPlaceholderMapping(Base):
    component_mapping = models.ForeignKey(
        'secmatrix.PptxComponentMapping',
        on_delete=models.CASCADE,
        related_name='placeholder_mappings',
        null=True, blank=True,
    )
    # Legacy FK — kept for backward compat during migration
    slide_layout = models.ForeignKey(
        'secmatrix.PptxSlideLayout',
        on_delete=models.CASCADE,
        related_name='placeholder_mappings',
        null=True, blank=True,
    )
    # PowerPoint placeholder idx is an OOXML unsignedInt (<p:ph idx="...">),
    # so it can legitimately be as large as 4294967295 (0xFFFFFFFF) — well past
    # the Postgres `integer` range. Use BigInteger to avoid "integer out of range".
    placeholder_idx = models.BigIntegerField()
    placeholder_name = models.CharField(max_length=255, blank=True, default='')
    placeholder_type = models.CharField(
        max_length=50, blank=True, default='',
        help_text='Tipo do placeholder: TITLE, BODY, PICTURE, etc.',
    )
    data_field = models.CharField(
        max_length=100, blank=True, default='',
        help_text='Campo de dados mapeado para este placeholder',
    )

    class Meta:
        verbose_name = 'PPTX Placeholder Mapping'
        verbose_name_plural = 'PPTX Placeholder Mappings'
        ordering = ['placeholder_idx']

    def __str__(self):
        return f'Placeholder {self.placeholder_idx} ({self.placeholder_name}) → {self.data_field}'
