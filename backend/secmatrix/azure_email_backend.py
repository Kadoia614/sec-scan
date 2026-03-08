"""
Django email backend for Azure Communication Services Email.

Expects the setting AZURE_EMAIL with the full connection string, e.g.:
    AZURE_EMAIL=endpoint=https://xxx.communication.azure.com/;accesskey=BASE64KEY

DEFAULT_FROM_EMAIL must match a verified sender in the Azure resource.
"""

import logging

from azure.communication.email import EmailClient
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class AzureEmailBackend(BaseEmailBackend):

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        conn_str = getattr(settings, 'AZURE_EMAIL', '')
        if not conn_str:
            raise ValueError("AZURE_EMAIL connection string is not configured.")
        self.client = EmailClient.from_connection_string(conn_str)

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
                logger.exception("Azure email send failed")
        return sent

    def _send(self, msg):
        sender = msg.from_email or settings.DEFAULT_FROM_EMAIL

        to_recipients = [{"address": addr} for addr in msg.to]
        cc_recipients = [{"address": addr} for addr in (msg.cc or [])]
        bcc_recipients = [{"address": addr} for addr in (msg.bcc or [])]

        # Build content dict
        content = {"subject": msg.subject, "plainText": msg.body}

        # Check for HTML alternative
        for content_tuple in getattr(msg, 'alternatives', []):
            body, mime = content_tuple
            if mime == 'text/html':
                content["html"] = body
                break

        # Build attachments list
        attachments = []
        for attachment in msg.attachments:
            if isinstance(attachment, tuple):
                filename, data, mime_type = attachment
                import base64
                attachments.append({
                    "name": filename or "attachment",
                    "contentType": mime_type or "application/octet-stream",
                    "contentInBase64": base64.b64encode(
                        data if isinstance(data, bytes) else data.encode()
                    ).decode(),
                })
            else:
                # MIMEBase objects (e.g. inline images)
                import base64
                payload = attachment.get_payload(decode=True)
                if payload is None:
                    continue
                filename = attachment.get_filename() or "inline"
                mime_type = attachment.get_content_type()
                content_id = attachment.get('Content-ID', '').strip('<>')
                att = {
                    "name": filename,
                    "contentType": mime_type,
                    "contentInBase64": base64.b64encode(payload).decode(),
                }
                if content_id:
                    att["contentId"] = content_id
                attachments.append(att)

        azure_message = {
            "senderAddress": sender,
            "recipients": {
                "to": to_recipients,
            },
            "content": content,
        }
        if cc_recipients:
            azure_message["recipients"]["cc"] = cc_recipients
        if bcc_recipients:
            azure_message["recipients"]["bcc"] = bcc_recipients
        if attachments:
            azure_message["attachments"] = attachments

        poller = self.client.begin_send(azure_message)
        result = poller.result()
        logger.info("Azure email sent id=%s status=%s", result.get("id"), result.get("status"))
