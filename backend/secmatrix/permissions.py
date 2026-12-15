from rest_framework.permissions import BasePermission


class DenyPatToken(BasePermission):
    """Denies access to tokens minted from a Personal Access Token (src='pat').

    Used for endpoints that must be reachable only from an interactive session,
    never via the API or MCP — e.g. the Backup/Restore engine, which is
    super-admin + interactive-session only.
    """

    message = 'Este recurso não está disponível via API ou MCP.'

    def has_permission(self, request, view):
        payload = getattr(request, 'auth', None)
        if isinstance(payload, dict) and payload.get('src') == 'pat':
            return False
        return True


class DenyPasswordChangeToken(BasePermission):
    """
    Denies access if the token scope is 'password_change'.
    This restricts password_change tokens to only the change-password endpoint.
    """

    def has_permission(self, request, view):
        payload = getattr(request, 'auth', None)
        if isinstance(payload, dict) and payload.get('scope') == 'password_change':
            return False
        return True
