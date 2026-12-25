"""HTTP transport and local server setup for live QA reproduction."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def request_json(method: str, url: str, body: bytes | None = None, timeout: int = 60):
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read()
            return res.status, raw, json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        parsed = None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = {"_unparsed": raw.decode("utf-8", errors="replace")}
        return exc.code, raw, parsed
    except urllib.error.URLError as exc:
        return None, b"", {"_error": str(exc)}


def health_ok(base: str) -> bool:
    status, _, doc = request_json("GET", base.rstrip("/") + "/demo/health", timeout=3)
    return status == 200 and isinstance(doc, dict) and doc.get("ok") is True


def _local_port(base: str) -> int:
    parsed = urlparse(base)
    if parsed.port:
        return parsed.port
    return 80 if parsed.scheme == "http" else 443


def _port_in_use(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def _port_8000_in_use() -> bool:
    return _port_in_use(8000)


def _env_with_local_secrets(secrets_dir: Path | None) -> dict:
    """Copy process env and, if missing, load the connection-token path. Values are not logged.

    v3 servers must start with DEMO_MODE and GATEWAY_CONNECTION_TOKEN only.
    GATEWAY_SERVER_SECRET is removed if present so a fallback start cannot reintroduce it.
    """
    env = dict(os.environ)
    env["DEMO_MODE"] = "1"
    env.pop("GATEWAY_SERVER_SECRET", None)
    if not env.get("GATEWAY_CONNECTION_TOKEN") and secrets_dir is not None:
        tokens_file = secrets_dir / "tokens.json"
        if tokens_file.is_file():
            env["GATEWAY_CONNECTION_TOKEN"] = str(tokens_file)
    return env


def ensure_local_server(
    base: str, *, gateway_dir: Path, runs_dir: Path, secrets_dir: Path | None
) -> dict:
    info = {"already_up": False, "started": False, "error": None, "port": None, "port_in_use": False, "port_8000_in_use": _port_8000_in_use()}
    if any(tok in base.lower() for tok in ("testnet", "mainnet", "stripe", "smtp")):
        info["error"] = "Refusing suspicious base URL"
        return info
    if "127.0.0.1" not in base and "localhost" not in base:
        info["error"] = "Refusing to start or call a non-local URL"
        return info
    port = _local_port(base)
    info["port"] = port
    info["port_in_use"] = _port_in_use(port)
    info["port_8000_in_use"] = _port_8000_in_use()
    if health_ok(base):
        info["already_up"] = True
        return info
    # Do not kill or replace a process already bound to the target port (or 8000).
    if _port_in_use(port):
        info["error"] = "Port %s is in use but /demo/health is not ready; not replacing the existing process" % port
        return info
    venv_uvicorn = gateway_dir / ".venv/bin/uvicorn"
    if not venv_uvicorn.exists():
        info["error"] = "uvicorn not found and server is down"
        return info
    log_path = runs_dir / "uvicorn-qa-start.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as logf:
        subprocess.Popen(
            [str(venv_uvicorn), "gateway.api:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=str(gateway_dir),
            env=_env_with_local_secrets(secrets_dir),
            stdout=logf,
            stderr=logf,
            start_new_session=True,
        )
    for _ in range(40):
        time.sleep(0.25)
        if health_ok(base):
            info["started"] = True
            return info
    info["error"] = "Started uvicorn but /demo/health did not become ready"
    return info


def post_raw(base: str, data: bytes, extra_headers: dict | None = None, timeout: int = 30):
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(base.rstrip("/") + "/demo/run", data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except urllib.error.URLError as exc:
        return None, str(exc).encode()


def body_limit_checks(base: str, official: bytes) -> dict:
    pad1024 = official[:-1] + (b" " * (1024 - len(official))) + b"}"
    if len(pad1024) != 1024:
        pad1024 = (b"{" + b" " * 1022 + b"}") if 1024 >= 2 else b"{}"
        # keep a 1024-byte JSON object; official request plus spaces before closing brace
        if len(official) < 1024:
            pad1024 = official[:-1] + (b" " * (1023 - len(official))) + b"}"
    pad1025 = pad1024 + b" "
    assert len(pad1024) == 1024, len(pad1024)
    assert len(pad1025) == 1025, len(pad1025)
    s1024, raw1024 = post_raw(base, pad1024)
    s1025, raw1025 = post_raw(base, pad1025)
    # content-length only, 1025 advertised
    s_cl, raw_cl = post_raw(base, official, extra_headers={"Content-Length": "1025"})
    return {
        "official_bytes": len(official),
        "bytes_1024": {"len": 1024, "http_status": s1024, "is_413": s1024 == 413, "body": _safe_limit_body(raw1024)},
        "bytes_1025": {"len": 1025, "http_status": s1025, "is_413": s1025 == 413, "body": _safe_limit_body(raw1025)},
        "content_length_1025_official_body": {"http_status": s_cl, "is_413": s_cl == 413, "body": _safe_limit_body(raw_cl)},
        "ok": s1024 != 413 and s1025 == 413,
    }


def _safe_limit_body(raw: bytes) -> object:
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        text = raw.decode("utf-8", errors="replace")
        return {"unparsed_len": len(text)}


def rapid_bytes_check(request_json, base: str, scenario: str, *, seed: int, n: int = 20) -> dict:
    hashes = []
    statuses = []
    for _ in range(n):
        status, raw, _doc = request_json("POST", base.rstrip("/") + "/demo/run", {"scenario": scenario, "seed": seed}, timeout=60)
        statuses.append(status)
        hashes.append("sha256:" + hashlib.sha256(raw or b"").hexdigest())
    return {
        "n": n,
        "all_200": set(statuses) == {200},
        "raw_bytes_identical": len(set(hashes)) == 1,
        "raw_sha256": hashes[0] if len(set(hashes)) == 1 else sorted(set(hashes)),
        "statuses": sorted(set(statuses)),
    }
