import os

from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class BackupArchive(Base):
    """A full-system backup bundle generated in the background.

    The .tar.gz lives under DATA_DIR/backups/ (outside MEDIA_ROOT, so backups
    are never nested inside other backups). This model is operational metadata
    and is intentionally excluded from the backup engine itself
    (see services/backup/spec.py EXCLUDED_MODELS).
    """

    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('running', 'Gerando'),
        ('completed', 'Concluído'),
        ('failed', 'Falhou'),
    ]

    KIND_CHOICES = [
        ('full', 'Backup completo'),
        ('pentest', 'Exportação de teste'),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='backup_archives',
    )
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='full')
    # The pentest a scoped export covers (null for a full backup). SET_NULL so
    # deleting the pentest leaves the generated bundle downloadable.
    pentest = models.ForeignKey(
        'secmatrix.Pentest',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='export_archives',
    )
    sections = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    filename = models.CharField(max_length=255, default='')
    size_bytes = models.BigIntegerField(default=0)
    manifest = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'{self.filename or self.id} ({self.status})'

    @staticmethod
    def storage_dir():
        path = os.path.join(str(settings.DATA_DIR), 'backups')
        os.makedirs(path, exist_ok=True)
        return path

    def file_path(self):
        return os.path.join(self.storage_dir(), f'{self.id}.tar.gz')
