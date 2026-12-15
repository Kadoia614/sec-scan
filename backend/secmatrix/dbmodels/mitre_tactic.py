from django.db import models

from secmatrix.dbmodels.base import Base


class MitreTactic(Base):
    DOMAIN_CHOICES = [
        ('enterprise', 'Enterprise'),
        ('ics', 'ICS'),
        ('mobile', 'Mobile'),
    ]

    mitre_id = models.CharField(max_length=20, unique=True, db_index=True)
    domain = models.CharField(
        max_length=20, choices=DOMAIN_CHOICES, default='enterprise', db_index=True,
    )
    stix_id = models.CharField(max_length=100, blank=True, default='')
    name = models.CharField(max_length=200)
    name_pt = models.CharField(max_length=200, blank=True, default='')
    short_name = models.CharField(max_length=100, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    order = models.IntegerField(default=0)

    class Meta:
        db_table = 'mitre_tactic'
        ordering = ['order', 'mitre_id']
        verbose_name = 'MITRE ATT&CK Tactic'
        verbose_name_plural = 'MITRE ATT&CK Tactics'

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.mitre_id} - {label}'
