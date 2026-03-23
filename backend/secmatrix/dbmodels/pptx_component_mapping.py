from django.db import models

from secmatrix.dbmodels.base import Base
from secmatrix.dbmodels.pptx_slide_layout import COMPONENT_TYPE_CHOICES


class PptxComponentMapping(Base):
    """Maps a component type to a slide layout for a given template.

    Allows multiple layouts per component type (e.g., pentest_type_*
    can have multiple slides in a specific order).
    """
    template = models.ForeignKey(
        'secmatrix.PptxTemplate',
        on_delete=models.CASCADE,
        related_name='component_mappings',
    )
    component_type = models.CharField(
        max_length=80,
    )
    slide_layout = models.ForeignKey(
        'secmatrix.PptxSlideLayout',
        on_delete=models.CASCADE,
        related_name='component_mappings',
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text='Ordem do slide dentro do mesmo component_type',
    )

    class Meta:
        verbose_name = 'PPTX Component Mapping'
        verbose_name_plural = 'PPTX Component Mappings'
        ordering = ['component_type', 'order']

    def __str__(self):
        return f'{self.component_type} [{self.order}] → {self.slide_layout.layout_name}'
