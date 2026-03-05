from django.db import models

from secmatrix.dbmodels.base import Base


class MitreSoftware(Base):
    MALWARE = 'malware'
    TOOL = 'tool'
    TYPE_CHOICES = [
        (MALWARE, 'Malware'),
        (TOOL, 'Tool'),
    ]

    mitre_id = models.CharField(max_length=20, unique=True, db_index=True)
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=300)
    aliases = models.JSONField(default=list, blank=True)
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    software_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TOOL)
    platforms = models.JSONField(default=list, blank=True)
    techniques = models.ManyToManyField(
        'secmatrix.MitreTechnique',
        blank=True,
        related_name='software',
    )

    class Meta:
        db_table = 'mitre_software'
        ordering = ['mitre_id']
        verbose_name = 'MITRE ATT&CK Software'
        verbose_name_plural = 'MITRE ATT&CK Software'

    def __str__(self):
        return f'{self.mitre_id} - {self.name}'
