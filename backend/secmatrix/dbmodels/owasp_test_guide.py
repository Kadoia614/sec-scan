from django.db import models

from secmatrix.dbmodels.base import Base


class OwaspTestGuide(Base):
    owasp_item = models.ForeignKey(
        'secmatrix.OwaspItem',
        on_delete=models.CASCADE,
        related_name='test_guides',
    )
    test_id = models.CharField(max_length=30, db_index=True)
    name = models.CharField(max_length=300)
    name_pt = models.CharField(max_length=300, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    order = models.IntegerField(default=0)

    class Meta:
        db_table = 'owasp_test_guide'
        ordering = ['owasp_item', 'order', 'test_id']
        verbose_name = 'OWASP Test Guide'
        verbose_name_plural = 'OWASP Test Guides'
        unique_together = ('owasp_item', 'test_id')

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.test_id} - {label}'
