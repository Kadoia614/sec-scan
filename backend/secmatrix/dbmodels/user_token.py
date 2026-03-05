import datetime

import pyotp
from django.db import models
from secmatrix.dbmodels.base import Base
from secmatrix.models import User


class UserToken(Base):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    check_count = models.IntegerField(default=0)
    user_ip = models.CharField(max_length=50, blank=True, null=True)
    token = models.CharField(max_length=6, blank=True, null=True, editable=False)

    class Meta:
        ordering = ['-created']
        verbose_name = 'User TOTP'
        verbose_name_plural = 'User TOTPs'

    def __str__(self):
        return f"User Token {self.user.email} - {self.token}"

    def __repr__(self):
        return str(self)

    def save(self, *args, **kwargs):
        if self.token is None or self.token == '':
            totp = pyotp.TOTP(self.user.otp_key)
            self.token = totp.now()

        super(UserToken, self).save(*args, **kwargs)

    def check_token(self, token: str) -> bool:
        if self.check_count >= 3:
            self.enabled = False
            return False

        # Expired (5 minutes)
        if self.created < (datetime.datetime.now() - datetime.timedelta(minutes=5)):
            self.enabled = False
            return False

        self.check_count += 1
        self.save()
        if self.token == token:
            self.enabled = False
            self.save()
            return True

        return False
