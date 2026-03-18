import io
import logging
import secrets
import string
from datetime import datetime
from email.mime.image import MIMEImage

import pyotp
import qrcode
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def generate_random_password(length=20):
    upper = string.ascii_uppercase
    lower = string.ascii_lowercase
    digits = string.digits
    symbols = "!@#$%&*+-_=?"
    password = [
        secrets.choice(upper),
        secrets.choice(lower),
        secrets.choice(digits),
        secrets.choice(symbols),
    ]
    all_chars = upper + lower + digits + symbols
    password += [secrets.choice(all_chars) for _ in range(length - 4)]
    result = list(password)
    secrets.SystemRandom().shuffle(result)
    return ''.join(result)


def generate_mfa_qrcode_png(user):
    issuer = user._meta.app_config.verbose_name
    totp = pyotp.TOTP(user.otp_key)
    uri = totp.provisioning_uri(name=user.email, issuer_name=issuer)
    img = qrcode.make(uri, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf.getvalue()


def _build_credential_email(user, plain_password, template_name, subject):
    from django.conf import settings as django_settings
    issuer = user._meta.app_config.verbose_name
    qr_png = generate_mfa_qrcode_png(user)
    app_url = getattr(django_settings, 'APP_URL', '')

    context = {
        'issuer': issuer,
        'user_name': user.first_name or user.email,
        'email': user.email,
        'password': plain_password,
        'otp_key': user.otp_key,
        'year': datetime.now().year,
        'app_url': app_url,
    }

    html_body = render_to_string(template_name, context)
    text_body = (
        f"E-mail: {user.email}\n"
        f"Senha: {plain_password}\n"
        f"Chave MFA: {user.otp_key}\n"
    )

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        to=[user.email],
    )
    msg.attach_alternative(html_body, 'text/html')
    msg.attach('mfa_qrcode.png', qr_png, 'image/png')
    msg.mixed_subtype = 'related'

    mime_img = MIMEImage(qr_png, _subtype='png')
    mime_img.add_header('Content-ID', '<mfa_qrcode>')
    mime_img.add_header('Content-Disposition', 'inline', filename='mfa_qrcode.png')
    msg.attach(mime_img)

    return msg


def send_new_user_email(user, plain_password):
    issuer = user._meta.app_config.verbose_name
    msg = _build_credential_email(
        user, plain_password,
        'new_user.html',
        f'Bem-vindo ao {issuer} - Suas credenciais de acesso',
    )
    try:
        msg.send()
        logger.info(f"Welcome email sent to {user.email}")
    except Exception:
        logger.exception(f"Failed to send welcome email to {user.email}")


def send_password_reset_email(user, plain_password):
    issuer = user._meta.app_config.verbose_name
    msg = _build_credential_email(
        user, plain_password,
        'password_reset.html',
        f'{issuer} - Sua senha foi redefinida',
    )
    try:
        msg.send()
        logger.info(f"Password reset email sent to {user.email}")
    except Exception:
        logger.exception(f"Failed to send password reset email to {user.email}")
