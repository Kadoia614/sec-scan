from django.db import models

from secmatrix.dbmodels.base import Base


class PasswordPolicy(Base):
    """System-wide password policy. Only one active record should exist."""

    min_length = models.IntegerField(default=12)
    require_uppercase = models.BooleanField(default=True)
    require_lowercase = models.BooleanField(default=True)
    require_special_char = models.BooleanField(default=True)
    blacklist_words = models.TextField(
        blank=True,
        default='sec4us,stratasec,admin,123456,password,senha,qwerty,abc123',
        help_text='Comma-separated list of blacklisted words',
    )

    class Meta:
        verbose_name = 'Password Policy'
        verbose_name_plural = 'Password Policies'

    def __str__(self):
        return f'System Password Policy (min {self.min_length} chars)'

    @classmethod
    def get_active(cls):
        """Return the active system password policy, creating defaults if needed."""
        policy = cls.objects.filter(enabled=True).first()
        if not policy:
            policy = cls.objects.create()
        return policy
