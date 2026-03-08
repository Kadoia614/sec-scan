"""
Django email backend for Mailgun (messages.mime API).

Expects settings:
    MAILGUN_TOKEN       – API key
    MAILGUN_DOMAIN      – sending domain (default: stratasec.com.br)
    MAILGUN_API_URL     – base URL (default: https://api.mailgun.net/v3)
"""

import logging

import requests
from email.utils import formataddr

from django.conf import settings as conf_settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class MailgunBackend(BaseEmailBackend):

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = getattr(conf_settings, 'MAILGUN_TOKEN', '')
        if not self.api_key:
            raise ValueError("MAILGUN_TOKEN is not configured.")
        self.domain = getattr(conf_settings, 'MAILGUN_DOMAIN', 'stratasec.com.br')
        self.api_url = getattr(conf_settings, 'MAILGUN_API_URL', 'https://api.mailgun.net/v3')

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        sent = 0
        for msg in email_messages:
            try:
                self._send(msg)
                sent += 1
            except Exception:
                if not self.fail_silently:
                    raise
                logger.exception("Mailgun email send failed")
        return sent

    def _send(self, msg):
        url = f"{self.api_url}/{self.domain}/messages.mime"

        sender = msg.from_email or conf_settings.DEFAULT_FROM_EMAIL
        mail_from_alias = getattr(conf_settings, 'DEFAULT_FROM_NAME', 'SecMatrix - StrataSec')

        to = list(msg.to)

        data = {
            "from": formataddr((mail_from_alias, sender)),
            "to": to,
            "subject": msg.subject,
            "o:dkim": "yes",
            "o:tracking": "no",
            "o:tracking-clicks": "no",
            "o:tracking-opens": "no",
            "o:require-tls": "yes",
            "o:skip-verification": "yes",
        }

        mime_bytes = msg.message().as_bytes()

        response = requests.post(
            url,
            data=data,
            files={"message": ("message.mime", mime_bytes)},
            auth=('api', self.api_key),
            timeout=30,
        )
        response.raise_for_status()
        logger.info("Mailgun email sent to=%s response=%s", to, response.json())
