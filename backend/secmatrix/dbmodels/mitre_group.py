from django.db import models

from secmatrix.dbmodels.base import Base


class MitreGroup(Base):
    mitre_id = models.CharField(max_length=20, unique=True, db_index=True)
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=300)
    aliases = models.JSONField(default=list, blank=True)
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    techniques = models.ManyToManyField(
        'secmatrix.MitreTechnique',
        blank=True,
        related_name='groups',
    )
    software = models.ManyToManyField(
        'secmatrix.MitreSoftware',
        blank=True,
        related_name='groups',
    )

    class Meta:
        db_table = 'mitre_group'
        ordering = ['mitre_id']
        verbose_name = 'MITRE ATT&CK Group'
        verbose_name_plural = 'MITRE ATT&CK Groups'

    def __str__(self):
        return f'{self.mitre_id} - {self.name}'
