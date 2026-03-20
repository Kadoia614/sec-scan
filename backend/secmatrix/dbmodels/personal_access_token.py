import secrets

from django.conf import settings
from django.db import models

from secmatrix.dbmodels.base import Base


class PersonalAccessToken(Base):
    ACCESS_CHOICES = [
        ('read', 'Somente leitura'),
        ('write', 'Leitura e escrita'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='personal_access_tokens',
    )
    name = models.CharField(max_length=255)
    token_hash = models.CharField(max_length=128, unique=True)
    token_prefix = models.CharField(max_length=20, default='')
    access = models.CharField(max_length=10, choices=ACCESS_CHOICES, default='read')
    expires_at = models.DateTimeField()
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Personal Access Token'
        verbose_name_plural = 'Personal Access Tokens'
        ordering = ['-created']

    def __str__(self):
        return f'{self.name} ({self.token_prefix}...)'

    @property
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() >= self.expires_at

    @staticmethod
    def generate_token():
        """Generate a secure random token. Returns (raw_token, hashed_token, prefix)."""
        import hashlib
        raw = f'sm_pat_{secrets.token_urlsafe(48)}'
        hashed = hashlib.sha256(raw.encode()).hexdigest()
        prefix = raw[:12]
        return raw, hashed, prefix

    @staticmethod
    def hash_token(raw_token):
        import hashlib
        return hashlib.sha256(raw_token.encode()).hexdigest()
