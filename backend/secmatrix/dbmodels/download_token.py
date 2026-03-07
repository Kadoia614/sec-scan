import secrets

from django.db import models
from django.utils import timezone

from secmatrix.dbmodels.base import Base


class DownloadToken(Base):
    token = models.CharField(max_length=64, unique=True, db_index=True)
    evidence = models.ForeignKey(
        'secmatrix.ActivityEvidence',
        on_delete=models.CASCADE,
        related_name='download_tokens',
    )
    user = models.ForeignKey(
        'secmatrix.User',
        on_delete=models.CASCADE,
        related_name='download_tokens',
    )
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Download Token'
        verbose_name_plural = 'Download Tokens'

    @classmethod
    def create_for(cls, user, evidence, ttl_seconds=30):
        return cls.objects.create(
            token=secrets.token_urlsafe(48),
            evidence=evidence,
            user=user,
            expires_at=timezone.now() + timezone.timedelta(seconds=ttl_seconds),
        )

    def is_valid(self):
        return not self.used and timezone.now() < self.expires_at