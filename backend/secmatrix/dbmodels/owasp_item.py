from django.db import models

from secmatrix.dbmodels.base import Base


class OwaspItem(Base):
    framework = models.ForeignKey(
        'secmatrix.Framework',
        on_delete=models.CASCADE,
        related_name='owasp_items',
    )
    owasp_id = models.CharField(max_length=20, db_index=True)
    name = models.CharField(max_length=300)
    name_pt = models.CharField(max_length=300, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    order = models.IntegerField(default=0)

    class Meta:
        db_table = 'owasp_item'
        ordering = ['framework', 'order', 'owasp_id']
        verbose_name = 'OWASP Item'
        verbose_name_plural = 'OWASP Items'
        unique_together = ('framework', 'owasp_id')

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.owasp_id} - {label}'
