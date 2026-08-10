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
    uses = models.PositiveIntegerField(default=0)
    max_uses = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = 'Download Token'
        verbose_name_plural = 'Download Tokens'

    @classmethod
    def create_for(cls, user, evidence, ttl_seconds=30, max_uses=1):
        """Mint a download token.

        The default is a single use valid for 30 seconds, which is what the
        download buttons need. The document editor renders images straight from
        <img src>, where the browser may refetch the same URL (reload, cache
        eviction, opening the image viewer), so it asks for a longer-lived token
        with several uses.
        """
        return cls.objects.create(
            token=secrets.token_urlsafe(48),
            evidence=evidence,
            user=user,
            expires_at=timezone.now() + timezone.timedelta(seconds=ttl_seconds),
            max_uses=max(1, int(max_uses)),
        )

    def is_valid(self):
        return (
            not self.used
            and self.uses < self.max_uses
            and timezone.now() < self.expires_at
        )