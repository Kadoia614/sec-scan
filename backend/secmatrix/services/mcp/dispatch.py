"""Internal dispatch from an MCP tool call to the real DRF API view.

We build a DRF request with APIRequestFactory, force-authenticate it as the MCP
user (carrying the PAT's scope so @require_scope behaves exactly as over HTTP),
and invoke the actual view. The view runs its own permissions, serializers and
business logic — so an MCP call and the equivalent REST call are the same code
path. Nothing here knows about any specific resource.
"""

import base64
import importlib

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIRequestFactory, force_authenticate

_factory = APIRequestFactory()

# Reports etc. can be large; cap the base64 we embed in a tool result.
_MAX_BINARY_BYTES = 25 * 1024 * 1024  # 25 MiB


def _resolve_view(dotted):
    module_path, _, attr = dotted.rpartition(".")
    return getattr(importlib.import_module(module_path), attr)


def call_api(tool, user, scope, arguments):
    """Run the view behind `tool`. Returns the DRF/Django response object."""
    # Fill URL template + view kwargs from the agent-supplied path params.
    url_kwargs = {}
    for arg_name, url_name in tool.get("path_params", []):
        value = arguments.get(arg_name)
        if value in (None, ""):
            raise ValueError(f"Parâmetro obrigatório ausente: {arg_name}")
        url_kwargs[url_name] = value
    path = tool["path"].format(**url_kwargs)

    method = tool["method"].lower()
    if tool.get("upload"):
        # Multipart upload: a base64 file plus any extra form fields in `data`.
        file_b64 = arguments.get("file_base64")
        file_name = arguments.get("file_name")
        if not file_b64 or not file_name:
            raise ValueError("file_base64 e file_name são obrigatórios.")
        try:
            raw = base64.b64decode(file_b64)
        except Exception:
            raise ValueError("file_base64 inválido (base64 esperado).")
        form = {k: v for k, v in (arguments.get("data") or {}).items()}
        form["file"] = SimpleUploadedFile(file_name, raw)
        request = getattr(_factory, method)(path, data=form, format="multipart")
    elif method in ("get", "delete"):
        request = getattr(_factory, method)(path, data=arguments.get("query") or {})
    else:
        request = getattr(_factory, method)(
            path, data=arguments.get("data") or {}, format="json",
        )

    # token=payload makes request.auth = payload, so @require_scope reads the
    # real scope ('auth' for read+write PATs, 'read' otherwise).
    force_authenticate(request, user=user, token={"scope": scope})

    view = _resolve_view(tool["view"]).as_view()
    return view(request, **url_kwargs)


def read_binary(response):
    """Read a file response body. Returns (base64_str | None, size, truncated)."""
    if hasattr(response, "streaming_content"):
        chunks, size = [], 0
        for chunk in response.streaming_content:
            size += len(chunk)
            if size <= _MAX_BINARY_BYTES:
                chunks.append(chunk)
        raw = b"".join(chunks) if size <= _MAX_BINARY_BYTES else b""
    else:
        if hasattr(response, "render") and not getattr(response, "is_rendered", True):
            response.render()
        raw = response.content or b""
        size = len(raw)
    if size > _MAX_BINARY_BYTES:
        return None, size, True
    return base64.b64encode(raw).decode("ascii"), size, False
