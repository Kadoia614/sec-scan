"""Shared Personal Access Token (PAT) credential checks.

Single source of truth for validating API credentials, used by both the API
token endpoint (`/api/auth/token/`) and the MCP OAuth token endpoint / MCP
Bearer auth. Keeping it here means the API and MCP enforce the exact same rules
(active user, enabled/non-revoked/non-expired token, read vs write scope).
"""

from django.core.exceptions import ValidationError
from django.utils import timezone


class PatError(Exception):
    """A PAT credential failure, carrying an HTTP status and a detail message."""

    def __init__(self, detail, status=401):
        super().__init__(detail)
        self.detail = detail
        self.status = status


def pat_scope(pat):
    """Map a PAT's access level to a JWE token scope ('auth' = read+write)."""
    return 'auth' if pat.access == 'write' else 'read'


def _touch(pat):
    pat.last_used_at = timezone.now()
    pat.save(update_fields=['last_used_at', 'updated'])


def authenticate_pat(client_id, raw_token, *, touch=True):
    """Validate a (client_id = user id, raw PAT) pair.

    Returns (user, pat). Raises PatError(detail, status) on any failure.
    """
    from secmatrix.models import User, PersonalAccessToken

    client_id = (client_id or '').strip()
    raw_token = (raw_token or '').strip()
    if not client_id or not raw_token:
        raise PatError('Os campos client_id e token são obrigatórios.', 400)

    try:
        user = User.objects.get(pk=client_id)
    except (User.DoesNotExist, ValueError, ValidationError):
        raise PatError('Credenciais inválidas.', 401)

    if not user.is_active:
        raise PatError('Usuário desativado.', 401)

    token_hash = PersonalAccessToken.hash_token(raw_token)
    try:
        pat = PersonalAccessToken.objects.get(
            user=user, token_hash=token_hash, enabled=True, revoked=False,
        )
    except PersonalAccessToken.DoesNotExist:
        raise PatError('Credenciais inválidas.', 401)

    if pat.is_expired:
        raise PatError('Token expirado.', 401)

    if touch:
        _touch(pat)
    return user, pat


def authenticate_pat_by_secret(raw_token, *, touch=True):
    """Validate a raw PAT on its own.

    The token hash is globally unique, so the PAT alone identifies the user —
    which is what lets an MCP client send the PAT directly as a Bearer token
    (no separate client_id). Returns (user, pat); raises PatError on failure.
    """
    from secmatrix.models import PersonalAccessToken

    raw_token = (raw_token or '').strip()
    if not raw_token:
        raise PatError('Token não fornecido.', 401)

    token_hash = PersonalAccessToken.hash_token(raw_token)
    try:
        pat = PersonalAccessToken.objects.select_related('user').get(
            token_hash=token_hash, enabled=True, revoked=False,
        )
    except PersonalAccessToken.DoesNotExist:
        raise PatError('Credenciais inválidas.', 401)

    if not pat.user.is_active:
        raise PatError('Usuário desativado.', 401)

    if pat.is_expired:
        raise PatError('Token expirado.', 401)

    if touch:
        _touch(pat)
    return pat.user, pat
