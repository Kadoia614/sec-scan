from django.db import models

from secmatrix.dbmodels.base import Base


class MitreTechnique(Base):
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
    name = models.CharField(max_length=300)
    name_pt = models.CharField(max_length=300, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_pt = models.TextField(blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')
    is_subtechnique = models.BooleanField(default=False, db_index=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subtechniques',
    )
    tactics = models.ManyToManyField(
        'secmatrix.MitreTactic',
        blank=True,
        related_name='techniques',
    )
    platforms = models.JSONField(default=list, blank=True)
    detection = models.TextField(blank=True, default='')
    data_sources = models.ManyToManyField(
        'secmatrix.MitreDataSource',
        blank=True,
        related_name='techniques',
    )
    deprecated = models.BooleanField(default=False)
    revoked = models.BooleanField(default=False)
    # Lowercased bag of words aggregating this technique's own text plus the
    # names/aliases/descriptions of correlated software, groups, mitigations and
    # data sources. Built during ingestion so the nav search can match a
    # technique by complementary info (e.g. a tool name like "bloodhound").
    search_index = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'mitre_technique'
        ordering = ['mitre_id']
        verbose_name = 'MITRE ATT&CK Technique'
        verbose_name_plural = 'MITRE ATT&CK Techniques'

    def __str__(self):
        label = self.name_pt or self.name
        return f'{self.mitre_id} - {label}'
