from __future__ import annotations

import ipaddress
import json
import socket
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


class PolicyError(ValueError):
    """Raised when a target is outside the explicitly approved policy."""


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    hostname: str
    port: int
    resolved_addresses: tuple[str, ...]


def _is_non_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return any(
        (
            ip.is_private,
            ip.is_loopback,
            ip.is_link_local,
            ip.is_multicast,
            ip.is_reserved,
            ip.is_unspecified,
        )
    )


def _load_scope(scope_file: Path | None) -> set[str] | None:
    if scope_file is None:
        return None
    try:
        payload = json.loads(scope_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PolicyError(f"unable to read scope file: {exc}") from exc
    hosts = payload.get("allowed_hosts") if isinstance(payload, dict) else None
    if not isinstance(hosts, list) or not hosts:
        raise PolicyError("scope file must contain a non-empty allowed_hosts array")
    normalized = {str(host).strip().lower().rstrip(".") for host in hosts if str(host).strip()}
    if not normalized:
        raise PolicyError("scope file does not contain a valid host")
    return normalized


def validate_target(
    target: str,
    *,
    authorized: bool,
    allow_private: bool = False,
    scope_file: Path | None = None,
) -> ValidatedTarget:
    if not authorized:
        raise PolicyError("explicit authorization is required (--authorized)")

    parsed = urlsplit(target.strip())
    if parsed.scheme not in {"http", "https"}:
        raise PolicyError("target must use http:// or https://")
    if not parsed.hostname:
        raise PolicyError("target must include a hostname")
    if parsed.username or parsed.password:
        raise PolicyError("credentials in target URLs are not accepted")
    if parsed.fragment:
        raise PolicyError("URL fragments are not accepted")

    hostname = parsed.hostname.lower().rstrip(".")
    allowed_hosts = _load_scope(scope_file)
    if allowed_hosts is not None and hostname not in allowed_hosts:
        raise PolicyError(f"target host {hostname!r} is not present in allowed_hosts")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise PolicyError(f"invalid target port: {exc}") from exc
    try:
        addresses = tuple(
            sorted({item[4][0] for item in socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)})
        )
    except socket.gaierror as exc:
        raise PolicyError(f"unable to resolve target hostname: {exc}") from exc
    if not addresses:
        raise PolicyError("target hostname did not resolve to an address")
    if not allow_private and any(_is_non_public(address) for address in addresses):
        raise PolicyError("target resolves to a non-public address; use --allow-private for authorized internal scans")

    normalized_url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))
    return ValidatedTarget(normalized_url, hostname, port, addresses)
