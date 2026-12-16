"""MCP HTTP transport, OAuth discovery, and token endpoint.

Auth model (per the user's design):
  - The OAuth *client_id* is the user's id and the *client_secret* is a Personal
    Access Token (the same credentials used by the REST API). No client
    pre-registration / dynamic registration is required.
  - Discovery: a 401 from /mcp names the protected-resource metadata, which
    points at this server as its own authorization server; the token endpoint
    accepts client_credentials and returns a Bearer access token.
  - For simple/static-header clients, the PAT may also be sent directly as the
    Bearer token on /mcp (the PAT hash uniquely identifies the user).

All data access goes through services/mcp/* which reuses the REST API views, so
MCP enforces exactly the same permissions as the API.
"""

import base64
import json
import logging

from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from secmatrix.i18n import tr
from secmatrix.jwe_auth import create_token, decode_token
from secmatrix.services.mcp import server
from secmatrix.services.pat_auth import (
    authenticate_pat, authenticate_pat_by_secret, pat_scope, PatError,
)

logger = logging.getLogger(__name__)

MCP_SCOPE = "mcp:tools"
_MCP_PATH = "/mcp"


def _base_url(request):
    """Public origin as the client reached it (honours the TLS proxy)."""
    proto = request.META.get("HTTP_X_FORWARDED_PROTO")
    if not proto:
        proto = "https" if request.is_secure() else "http"
    return f"{proto}://{request.get_host()}"


def _resource_metadata_url(request):
    return f"{_base_url(request)}/.well-known/oauth-protected-resource{_MCP_PATH}"


def _www_authenticate(request):
    return (f'Bearer resource_metadata="{_resource_metadata_url(request)}", '
            f'scope="{MCP_SCOPE}"')


def _unauthorized(request, detail="Autenticação necessária."):
    resp = JsonResponse({"error": "invalid_token", "detail": detail}, status=401)
    resp["WWW-Authenticate"] = _www_authenticate(request)
    return resp


def _bearer(request):
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if header.startswith("Bearer "):
        return header[len("Bearer "):].strip()
    return None


def _authenticate(request):
    """Resolve the MCP caller from the Bearer token.

    Accepts either a raw PAT (`sm_pat_...`) or a JWE access token minted by the
    token endpoint. Returns (user, scope) or raises PatError.
    """
    token = _bearer(request)
    if not token:
        raise PatError(tr(request, 'mcp.tokenMissing'), 401)

    if token.startswith("sm_pat_"):
        user, pat = authenticate_pat_by_secret(token)
        return user, pat_scope(pat)

    # JWE access token
    from secmatrix.models import User
    try:
        payload = decode_token(token)
        user = User.objects.get(pk=payload["sub"])
    except Exception:
        raise PatError(tr(request, 'mcp.tokenInvalid'), 401)
    if not user.is_active:
        raise PatError(tr(request, 'error.userDisabled'), 401)
    return user, payload.get("scope", "read")


# --------------------------------------------------------------------------
# Discovery metadata (RFC 9728 / RFC 8414)
# --------------------------------------------------------------------------

class OAuthProtectedResourceView(APIView):
    """`/.well-known/oauth-protected-resource[/mcp]` — names this server's
    authorization server and the scope needed to call it."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        base = _base_url(request)
        return JsonResponse({
            "resource": f"{base}{_MCP_PATH}",
            "authorization_servers": [base],
            "scopes_supported": [MCP_SCOPE],
            "bearer_methods_supported": ["header"],
            "resource_documentation": f"{base}/admin/mcp-docs",
        })


class OAuthAuthorizationServerView(APIView):
    """`/.well-known/oauth-authorization-server` — advertises the
    client_credentials token endpoint. No registration endpoint: the client_id
    and client_secret are the user's id and PAT."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        base = _base_url(request)
        return JsonResponse({
            "issuer": base,
            "token_endpoint": f"{base}{_MCP_PATH}/token",
            "grant_types_supported": ["client_credentials"],
            "token_endpoint_auth_methods_supported":
                ["client_secret_post", "client_secret_basic"],
            "scopes_supported": [MCP_SCOPE],
            "response_types_supported": ["token"],
        })


# --------------------------------------------------------------------------
# OAuth token endpoint (client_credentials)
# --------------------------------------------------------------------------

def _oauth_error(error, status=400, description=None):
    body = {"error": error}
    if description:
        body["error_description"] = description
    return JsonResponse(body, status=status)


@method_decorator(csrf_exempt, name="dispatch")
class MCPTokenView(APIView):
    """OAuth 2.0 token endpoint. grant_type=client_credentials, where
    client_id=user id and client_secret=PAT. Returns a Bearer access token."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        data = request.data or {}

        grant_type = data.get("grant_type")
        if grant_type and grant_type != "client_credentials":
            return _oauth_error("unsupported_grant_type", 400,
                                tr(request, 'mcp.onlyClientCredentials'))

        client_id = data.get("client_id")
        client_secret = data.get("client_secret")

        # client_secret_basic: Authorization: Basic base64(client_id:secret)
        if not client_id or not client_secret:
            header = request.META.get("HTTP_AUTHORIZATION", "")
            if header.startswith("Basic "):
                try:
                    decoded = base64.b64decode(header[len("Basic "):]).decode("utf-8")
                    client_id, client_secret = decoded.split(":", 1)
                except Exception:
                    return _oauth_error("invalid_client", 401)

        try:
            user, pat = authenticate_pat(client_id, client_secret)
        except PatError as e:
            return _oauth_error("invalid_client", 401, e.detail)

        lifetime = getattr(settings, "MCP_TOKEN_LIFETIME", 3600)
        access_token = create_token(user, scope=pat_scope(pat),
                                    lifetime=lifetime, source="pat")
        return JsonResponse({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": lifetime,
            "scope": MCP_SCOPE,
        })


# --------------------------------------------------------------------------
# MCP endpoint (JSON-RPC over HTTP)
# --------------------------------------------------------------------------

@method_decorator(csrf_exempt, name="dispatch")
class MCPView(APIView):
    """The MCP Streamable-HTTP endpoint. POST carries JSON-RPC; an unauthenticated
    request gets 401 + WWW-Authenticate so the client can discover OAuth."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        try:
            user, scope = _authenticate(request)
        except PatError as e:
            return _unauthorized(request, e.detail)

        try:
            payload = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse(
                {"jsonrpc": "2.0", "id": None,
                 "error": {"code": -32700, "message": "Parse error"}},
                status=400,
            )

        response = server.handle_payload(payload, user, scope)
        if response is None:
            return HttpResponse(status=202)
        return JsonResponse(response, safe=False)

    def get(self, request, *args, **kwargs):
        # No server-initiated SSE stream; require auth, then 405.
        try:
            _authenticate(request)
        except PatError as e:
            return _unauthorized(request, e.detail)
        resp = HttpResponse(status=405)
        resp["Allow"] = "POST"
        return resp
