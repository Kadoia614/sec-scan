"""Create the initial super-admin on first startup and print its credentials.

Runs from the container entrypoint after migrations. It is a no-op once any
admin account exists, so it only fires on a fresh install. When it does create
the account it prints — to stdout, i.e. the container logs — the e-mail, the
generated password, the MFA provisioning URI and an ASCII-art QR code of that
URI so the operator can enrol an authenticator app straight from the logs.

Overridable via env: SUPERADMIN_EMAIL, SUPERADMIN_PASSWORD (a strong random one
is generated when unset).
"""

import io
import os

import pyotp
import qrcode
from django.conf import settings
from django.core.management.base import BaseCommand

from secmatrix.mail import generate_random_password
from secmatrix.models import User


def _ascii_qr(uri):
    """Return the QR code for ``uri`` as ASCII art (half-block rows)."""
    qr = qrcode.QRCode(border=2)
    qr.add_data(uri)
    qr.make(fit=True)
    buf = io.StringIO()
    qr.print_ascii(out=buf, invert=True)
    return buf.getvalue()


class Command(BaseCommand):
    help = "Create the initial super-admin on first startup (no-op afterwards)."

    def handle(self, *args, **options):
        if User.objects.filter(is_admin=True).exists():
            self.stdout.write("Super-admin já existe; nada a fazer.")
            return

        company = getattr(settings, "COMPANY_NAME", "") or "SecMatrix"
        email = (os.environ.get("SUPERADMIN_EMAIL") or "admin@example.com").strip()
        password = os.environ.get("SUPERADMIN_PASSWORD") or generate_random_password()

        user = User(email=email, is_admin=True, is_superuser=True, is_active=True)
        user.set_password(password)
        # otp_key is generated in User.save() when blank.
        user.save()

        uri = pyotp.TOTP(user.otp_key).provisioning_uri(name=user.email, issuer_name=company)

        line = "=" * 72
        self.stdout.write("\n".join([
            "",
            line,
            f"  {company} — SUPER ADMIN CRIADO (primeiro startup)".rstrip(),
            line,
            f"  Usuário (e-mail) : {email}",
            f"  Senha            : {password}",
            f"  MFA URI          : {uri}",
            line,
            "  Escaneie o QRCode abaixo no seu app de autenticação (MFA):",
            "",
            _ascii_qr(uri).rstrip("\n"),
            "",
            line,
            "  Guarde estas credenciais. Esta mensagem só é exibida uma vez,",
            "  na criação da conta. Troque a senha após o primeiro acesso.",
            line,
            "",
        ]))
