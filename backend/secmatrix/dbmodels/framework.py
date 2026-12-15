from django.db import models

from secmatrix.dbmodels.base import Base


class Framework(Base):
    TYPE_CHOICES = [
        ('mitre_attack', 'MITRE ATT&CK'),
        ('mitre_ics', 'MITRE ATT&CK for ICS'),
        ('owasp_web', 'OWASP Web'),
        ('owasp_api', 'OWASP API'),
        ('owasp_mobile', 'OWASP Mobile'),
    ]

    name = models.CharField(max_length=255)
    slug = models.CharField(max_length=50, unique=True, db_index=True)
    framework_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    description = models.TextField(blank=True, default='')
    version = models.CharField(max_length=50, blank=True, default='')
    url = models.URLField(max_length=500, blank=True, default='')

    class Meta:
        verbose_name = 'Framework'
        verbose_name_plural = 'Frameworks'
        ordering = ['name']

    def __str__(self):
        version_str = f' {self.version}' if self.version else ''
        return f'{self.name}{version_str}'
