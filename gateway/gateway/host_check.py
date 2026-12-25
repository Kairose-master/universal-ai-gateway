"""Host header allow list and listen settings for the served entry points.

- `GATEWAY_ALLOWED_HOSTS` (gateway servers) and `CHAT_ALLOWED_HOSTS` (chat UI server) hold a
  comma-separated list of exact host names. Unset means `localhost,127.0.0.1`; a set value
  replaces that default.
- Matching is exact and case-insensitive on the host part; the port is ignored. There are no
  wildcards and no "allow any" value. A malformed list stops startup.
- A request whose Host header is missing, repeated, malformed or not in the list gets 400 before
  it reaches any route, so authentication and signature checks below are unchanged.
"""

from __future__ import annotations

import ipaddress
import json
import re
from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # The chat UI server imports this module without Starlette.
    from starlette.types import ASGIApp, Receive, Scope, Send

ALLOWED_HOSTS_ENV = "GATEWAY_ALLOWED_HOSTS"
CHAT_ALLOWED_HOSTS_ENV = "CHAT_ALLOWED_HOSTS"
DEFAULT_ALLOWED_HOSTS = ("localhost", "127.0.0.1")
INVALID_HOST_BODY = json.dumps({"error": "invalid_host"}, separators=(",", ":")).encode("ascii")

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_NAME = re.compile(rf"{_LABEL}(?:\.{_LABEL})*")


def _valid_name(host: str) -> bool:
    if host.startswith("[") and host.endswith("]"):
        try:
            ipaddress.IPv6Address(host[1:-1])
        except ValueError:
            return False
        return True
    return len(host) <= 253 and _NAME.fullmatch(host) is not None


def allowed_hosts(raw: str | None, name: str = ALLOWED_HOSTS_ENV) -> frozenset[str]:
    """Parse the raw value of `name`. Callers read the variable with a literal name."""
    if raw is None:
        return frozenset(DEFAULT_ALLOWED_HOSTS)
    hosts = [item.strip().lower() for item in raw.split(",")]
    if not all(hosts) or not all(_valid_name(host) for host in hosts):
        raise SystemExit(f"{name} must be a comma-separated list of exact host names")
    return frozenset(hosts)


def host_name(header: str | None) -> str | None:
    """Return the lowercased host part of one Host header value, or None if it is malformed."""
    if not header or not header.isascii():
        return None
    value = header.lower()
    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            return None
        host, rest = value[:end + 1], value[end + 1:]
    else:
        host, sep, port = value.partition(":")
        rest = sep + port
    if rest:
        port = rest[1:]
        if not (rest.startswith(":") and port.isdecimal() and len(port) <= 5):
            return None
    return host if host and _valid_name(host) else None


def host_allowed(values: Iterable[str], allowed: frozenset[str]) -> bool:
    """True only for exactly one Host header whose host part is in `allowed`."""
    values = list(values)
    if len(values) != 1:
        return False
    host = host_name(values[0])
    return host is not None and host in allowed


class HostCheck:
    """ASGI wrapper that rejects requests whose Host header is not allowed."""

    def __init__(self, app: ASGIApp, allowed: frozenset[str]) -> None:
        self.app = app
        self.allowed = allowed

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            values = [value.decode("latin-1") for name, value in scope["headers"]
                      if name.lower() == b"host"]
            if not host_allowed(values, self.allowed):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                    return
                await send({"type": "http.response.start", "status": 400, "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(INVALID_HOST_BODY)).encode("ascii")),
                    (b"connection", b"close"),
                ]})
                await send({"type": "http.response.body", "body": INVALID_HOST_BODY})
                return
        await self.app(scope, receive, send)


def listen_port(raw: str | None, name: str, default: int) -> int:
    """Parse a listen port (1-65535) read from `name`; unset keeps `default`."""
    if raw is None:
        return default
    if raw.isascii() and raw.isdecimal() and len(raw) <= 5 and 1 <= int(raw) <= 65535:
        return int(raw)
    raise SystemExit(f"{name} must be an integer between 1 and 65535")
