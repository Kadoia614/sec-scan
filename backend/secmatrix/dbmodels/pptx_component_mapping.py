from django.db import models

from secmatrix.dbmodels.base import Base
from secmatrix.dbmodels.pptx_slide_layout import COMPONENT_TYPE_CHOICES


class PptxComponentMapping(Base):
    """Maps a component type to a slide layout for a given template.

    Allows multiple components to share the same layout, each with
    its own set of placeholder data-field mappings.
    """
    template = models.ForeignKey(
        'secmatrix.PptxTemplate',
        on_delete=models.CASCADE,
        related_name='component_mappings',
    )
    component_type = models.CharField(
        max_length=30, choices=COMPONENT_TYPE_CHOICES,
    )
    slide_layout = models.ForeignKey(
        'secmatrix.PptxSlideLayout',
        on_delete=models.CASCADE,
        related_name='component_mappings',
    )

    class Meta:
        verbose_name = 'PPTX Component Mapping'
        verbose_name_plural = 'PPTX Component Mappings'
        unique_together = [('template', 'component_type')]
        ordering = ['component_type']

    def __str__(self):
        return f'{self.component_type} → {self.slide_layout.layout_name}'
