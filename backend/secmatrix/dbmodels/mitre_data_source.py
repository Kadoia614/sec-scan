from django.db import models

from secmatrix.dbmodels.base import Base


class MitreDataSource(Base):
    mitre_id = models.CharField(max_length=20, unique=True, db_index=True)
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=200)
    name_pt = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')

    class Meta:
        db_table = 'mitre_data_source'
        ordering = ['mitre_id']
        verbose_name = 'MITRE ATT&CK Data Source'
        verbose_name_plural = 'MITRE ATT&CK Data Sources'

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.mitre_id} - {label}'


class MitreDataComponent(Base):
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=200)
    name_pt = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    data_source = models.ForeignKey(
        MitreDataSource,
        on_delete=models.CASCADE,
        related_name='components',
    )

    class Meta:
        db_table = 'mitre_data_component'
        ordering = ['name']
        verbose_name = 'MITRE ATT&CK Data Component'
        verbose_name_plural = 'MITRE ATT&CK Data Components'

    def __str__(self):
        return self.name_pt or self.name
