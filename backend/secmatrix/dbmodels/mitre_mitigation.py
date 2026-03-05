from django.db import models

from secmatrix.dbmodels.base import Base


class MitreMitigation(Base):
    mitre_id = models.CharField(max_length=20, unique=True, db_index=True)
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=300)
    name_pt = models.CharField(max_length=300, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    techniques = models.ManyToManyField(
        'secmatrix.MitreTechnique',
        blank=True,
        related_name='mitigations',
    )

    class Meta:
        db_table = 'mitre_mitigation'
        ordering = ['mitre_id']
        verbose_name = 'MITRE ATT&CK Mitigation'
        verbose_name_plural = 'MITRE ATT&CK Mitigations'

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.mitre_id} - {label}'
