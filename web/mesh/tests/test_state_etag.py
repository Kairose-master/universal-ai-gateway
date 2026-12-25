"""LIVE-P565. 상태 경로의 ETag, since, 폴러의 304."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import threading
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


REPO = Path(__file__).resolve().parents[3]
MESH = Path(__file__).resolve().parents[1]
STATE = MESH / "fixtures" / "m2-state.json"
sys.path[:0] = [str(REPO / "gateway"), str(REPO)]

_spec = importlib.util.spec_from_file_location("mesh_live_state_etag", MESH / "live.py")
assert _spec is not None and _spec.loader is not None
mesh_live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mesh_live)

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)
_HTML_404 = """<!DOCTYPE HTML>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Error response</title>
    </head>
    <body>
        <h1>Error response</h1>
        <p>Error code: 404</p>
        <p>Message: Not Found.</p>
        <p>Error code explanation: 404 - Nothing matches the given URI.</p>
    </body>
</html>
"""
_HTML_501 = """<!DOCTYPE HTML>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Error response</title>
    </head>
    <body>
        <h1>Error response</h1>
        <p>Error code: 501</p>
        <p>Message: Unsupported method ('POST').</p>
        <p>Error code explanation: 501 - Server does not support this operation.</p>
    </body>
</html>
"""


def _canonical(document: object) -> bytes:
    return json.dumps(
        document, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def _etag(document: object) -> str:
    return '"' + hashlib.sha256(_canonical(document)).hexdigest() + '"'


def _start(state: Path) -> tuple[subprocess.Popen, int]:
    env = os.environ.copy()
    env.pop("MESH_MAP_ALLOWED_HOSTS", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [sys.executable, str(MESH / "server.py"), "--host", "127.0.0.1", "--port", "0",
         "--state", str(state)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
    )
    assert proc.stdout is not None
    line = proc.stdout.readline()
    if not line:
        err = proc.stderr.read() if proc.stderr is not None else ""
        proc.kill()
        raise AssertionError(err or "server did not listen")
    return proc, ast.literal_eval(line.removeprefix("Listening on ").strip())[1]


def _stop(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=5)


def _request(port: int, method: str, path: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes]:
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        payload = response.read()
        got = {key.lower(): value for key, value in response.getheaders()}
        return response.status, got, payload
    finally:
        connection.close()


def _steps_after(document: dict, since: int) -> list[dict]:
    return [
        item for item in document["steps"]
        if isinstance(item, dict) and isinstance(item.get("step"), int)
        and not isinstance(item.get("step"), bool) and item["step"] > since
    ]


def test_live_p565_state_etag(tmp_path: Path):
    """LIVE-P565."""
    state = tmp_path / "state.json"
    original = STATE.read_bytes()
    state.write_bytes(original)
    document = json.loads(original)
    proc, port = _start(state)
    try:
        status, headers, body = _request(port, "GET", "/api/state")
        assert status == 200
        assert body == original
        assert headers["etag"] == _etag(document)
        assert headers["cache-control"] == "no-store"
        assert headers["content-type"] == "application/json; charset=utf-8"
        assert headers["content-security-policy"] == CSP
        assert headers["x-content-type-options"] == "nosniff"

        again_status, again_headers, again_body = _request(port, "GET", "/api/state")
        assert (again_status, again_body, again_headers["etag"]) == (200, original, headers["etag"])

        os.utime(state, (1_700_000_000, 1_700_000_000))
        timed, timed_headers, timed_body = _request(port, "GET", "/api/state")
        assert (timed, timed_body, timed_headers["etag"]) == (200, original, headers["etag"])

        status, matched, empty = _request(port, "GET", "/api/state", {"If-None-Match": headers["etag"]})
        assert status == 304
        assert empty == b""
        assert matched["content-length"] == "0"
        assert matched["etag"] == headers["etag"]
        listed, listed_headers, listed_body = _request(
            port, "GET", "/api/state", {"If-None-Match": f'"missing", {headers["etag"]}'},
        )
        assert (listed, listed_body, listed_headers["etag"]) == (304, b"", headers["etag"])

        head, head_headers, head_body = _request(port, "HEAD", "/api/state")
        assert head == 200
        assert head_body == b""
        assert head_headers["content-length"] == str(len(original))
        assert head_headers["etag"] == headers["etag"]
        head_match, _, head_empty = _request(port, "HEAD", "/api/state", {"If-None-Match": headers["etag"]})
        assert head_match == 304
        assert head_empty == b""

        query, _, query_body = _request(port, "GET", "/api/state?step=5")
        assert query == 200
        assert query_body == original

        kept = _steps_after(document, 17)
        assert [item["step"] for item in kept] == [18]
        status, since_headers, since_body = _request(port, "GET", "/api/state?since=17")
        assert status == 200
        assert since_body == _canonical({"steps": kept})
        assert json.loads(since_body)["steps"] == kept
        assert since_headers["etag"] == '"' + hashlib.sha256(since_body).hexdigest() + '"'
        other, _, other_body = _request(port, "GET", "/api/state?step=5&since=17")
        assert other == 200
        assert other_body == since_body
        not_modified, _, not_modified_body = _request(
            port, "GET", "/api/state?since=17", {"If-None-Match": since_headers["etag"]},
        )
        assert not_modified == 304
        assert not_modified_body == b""

        caught_up, _, caught_body = _request(port, "GET", "/api/state?since=18")
        assert caught_up == 200
        assert caught_body == _canonical({"steps": []})
        full, _, full_body = _request(port, "GET", "/api/state?since=0")
        assert full == 200
        assert [item["step"] for item in json.loads(full_body)["steps"]] == list(range(1, 19))

        for path in ("/api/state?since=abc", "/api/state?since=-1", "/api/state?since=",
                     "/api/state?since=01", "/api/state?since=1.5", "/api/state?since=1&since=2"):
            status, _, payload = _request(port, "GET", path)
            assert status == 400
            assert payload == '{"error":"since는 0 이상의 정수여야 한다."}'.encode()
        status, _, payload = _request(port, "GET", "/api/state?since=19")
        assert status == 400
        assert payload == '{"error":"since가 이벤트 범위를 벗어났다."}'.encode()

        spaced = json.dumps(document, ensure_ascii=False, indent=2).encode() + b"\n"
        assert spaced != original
        state.write_bytes(spaced)
        status, spaced_headers, spaced_body = _request(port, "GET", "/api/state")
        assert status == 200
        assert spaced_body == spaced
        assert spaced_headers["etag"] == headers["etag"]

        changed = json.loads(spaced)
        changed["seed"] = 43
        mutated = json.dumps(changed, ensure_ascii=False, indent=2).encode() + b"\n"
        state.write_bytes(mutated)
        status, changed_headers, changed_body = _request(port, "GET", "/api/state")
        assert status == 200
        assert changed_body == mutated
        assert changed_headers["etag"] == _etag(changed)
        assert changed_headers["etag"] != headers["etag"]
        stale, _, stale_body = _request(port, "GET", "/api/state", {"If-None-Match": headers["etag"]})
        assert stale == 200
        assert stale_body == mutated
        fresh, _, fresh_body = _request(
            port, "GET", "/api/state", {"If-None-Match": changed_headers["etag"]},
        )
        assert fresh == 304
        assert fresh_body == b""

        missing, _, missing_body = _request(port, "GET", "/no-such")
        assert missing == 404
        assert missing_body == _HTML_404.encode()
        denied, _, denied_body = _request(port, "POST", "/api/state")
        assert denied == 501
        assert denied_body == _HTML_501.encode()
        rejected, _, rejected_body = _request(port, "GET", "/api/state", {"Host": "evil.example"})
        assert rejected == 400
        assert rejected_body == b'{"error":"invalid_host"}'
    finally:
        _stop(proc)


def _bundle(root: Path, port: int) -> None:
    topo = {
        "version": 1, "run_id": "m1", "seed": 42,
        "nodes": {
            "gateway": {"kind": "gateway", "machine": "hub", "host": "127.0.0.1",
                        "port": port, "scheme": "http"},
            "shared": {"kind": "shared", "machine": "hub", "host": "127.0.0.1",
                       "port": port, "scheme": "http"},
            "private-A": {"kind": "private", "machine": "A", "owner": "owner-A",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
            "private-B": {"kind": "private", "machine": "B", "owner": "owner-B",
                          "host": "127.0.0.1", "port": 1, "scheme": "http"},
        },
    }
    (root / "viewer").mkdir(parents=True)
    (root / "topology.json").write_text(json.dumps(topo), encoding="utf-8")
    secret = root / "viewer" / "secrets.json"
    fd = os.open(secret, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, 0o600)
    try:
        os.write(fd, json.dumps({"viewer": {"token": "viewer-token-q724"}}).encode())
    finally:
        os.close(fd)


def _node(routes: dict, mode: dict, seen: list) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def do_GET(self) -> None:  # noqa: N802
            self._reply()

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            self._reply()

        def _reply(self) -> None:
            path = urlsplit(self.path).path
            seen.append((path, self.headers.get("If-None-Match")))
            if path == "/v1/state" and mode["state"] == "down":
                raw = b'{"error":"down"}'
                self.send_response(500)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if mode["state"] == "bare-304":
                self.send_response(304)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            payload = routes[path]
            raw = _canonical(payload)
            etag = '"' + hashlib.sha256(raw).hexdigest() + '"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("ETag", etag)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _poll_sequence(tmp_path: Path, name: str) -> list[bytes]:
    routes = {
        "/v1/state": {"run_id": "m1", "taint": {"owner-A": {"conf": "L1_TEAM", "integ": "HIGH"}}},
        "/v1/shared/read": {"entries": []},
        "/v1/audit": {"records": []},
    }
    mode = {"state": "ok"}
    seen: list[tuple[str, str | None]] = []
    server = _node(routes, mode, seen)
    try:
        bundle = tmp_path / name
        _bundle(bundle, server.server_address[1])
        poller = mesh_live.LivePoller(bundle, sleep=lambda _seconds: None)
        first = poller.poll_once()
        assert first.get("stale_nodes") == []
        assert all(header is None for _path, header in seen)
        seen.clear()
        second = poller.poll_once()
        assert second == first
        assert seen
        assert all(header for _path, header in seen)
        assert ("/v1/state", poller._etags[("gateway", "GET", "/v1/state")]) in seen
        routes["/v1/state"] = {
            "run_id": "m1",
            "taint": {"owner-A": {"conf": "L3_PRIVATE", "integ": "HIGH"}},
        }
        third = poller.poll_once()
        assert third != first
        assert third["taint"]["owner-A"]["conf"] == "L3_PRIVATE"
        assert third["stale_nodes"] == []
        mode["state"] = "down"
        fourth = poller.poll_once()
        assert fourth["stale_nodes"] == [{
            "node": "gateway", "failures": 1, "last_step": len(third["steps"]),
        }]
        rest = dict(fourth)
        previous = dict(third)
        assert rest.pop("stale_nodes") != previous.pop("stale_nodes")
        assert rest == previous
        mode["state"] = "bare-304"
        bare = mesh_live.LivePoller(bundle, sleep=lambda _seconds: None)
        unavailable = bare.poll_once()
        assert unavailable == {"error": "live unavailable"}
        return [mesh_live._dumps(item) for item in (first, second, third, fourth, unavailable)]
    finally:
        server.shutdown()


def test_live_p565_poller_keeps_state_on_not_modified(tmp_path: Path):
    """LIVE-P565."""
    assert _poll_sequence(tmp_path, "first") == _poll_sequence(tmp_path, "second")
