"""Docker image entrypoint: run uvicorn after checking GATEWAY_WEB_WORKERS.

GATEWAY_HOST/GATEWAY_PORT (default 0.0.0.0/8000) set the listener; the app is served behind
the GATEWAY_ALLOWED_HOSTS Host allow list.
"""

from __future__ import annotations

import os
import sys

from .host_check import allowed_hosts, listen_port

_MAX_WORKERS = 32


def worker_count(raw: str | None = None) -> int:
    value = (os.environ.get("GATEWAY_WEB_WORKERS") if raw is None else raw) or "1"
    value = str(value).strip()
    if not value.isdigit() or int(value) < 1 or int(value) > _MAX_WORKERS:
        raise SystemExit("GATEWAY_WEB_WORKERS must be an integer from 1 to 32")
    return int(value)


def main() -> None:
    count = worker_count()
    host = os.environ.get("GATEWAY_HOST") or "0.0.0.0"
    port = listen_port(os.environ.get("GATEWAY_PORT"), "GATEWAY_PORT", 8000)
    allowed_hosts(os.environ.get("GATEWAY_ALLOWED_HOSTS"))  # Reject a malformed list before exec.
    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "--factory",
            "gateway.api:served_app",
            "--host", host,
            "--port", str(port),
            "--workers", str(count),
        ],
    )


if __name__ == "__main__":
    main()
