"""Serve the read-only memory map on loopback."""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import socket
import sys
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv6Address, ip_address
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, unquote, urlsplit


ROOT = Path(__file__).resolve().parent
_GATEWAY = str(ROOT.parents[1] / "gateway")
if _GATEWAY not in sys.path:
    sys.path.insert(0, _GATEWAY)
from gateway.host_check import INVALID_HOST_BODY, allowed_hosts, host_allowed

STATIC = ROOT / "static"
ASSETS = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/memory_map.css": ("memory_map.css", "text/css"),
    "/theme.js": ("theme.js", "text/javascript"),
    "/replay.css": ("replay.css", "text/css"),
    "/replay.js": ("replay.js", "text/javascript"),
    "/memory_map.js": ("memory_map.js", "text/javascript"),
}
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)
MESH_MAP_ALLOWED_HOSTS_ENV = "MESH_MAP_ALLOWED_HOSTS"
STATE_FIELDS = {
    "steps": list,
    "nodes": list,
    "shared_entries": list,
    "checks": dict,
    "taint": dict,
}


def canonical_state(document: object) -> bytes:
    """ETag 입력으로 쓰는 정렬한 JSON 바이트."""
    return json.dumps(
        document, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def state_etag(document: object) -> str:
    return '"' + hashlib.sha256(canonical_state(document)).hexdigest() + '"'


def _if_none_match(header: str | None, etag: str) -> bool:
    if not header:
        return False
    return any(part.strip() == etag for part in header.split(","))


_SINCE_RE = re.compile(r"0|[1-9][0-9]*")
SINCE_INVALID = "since는 0 이상의 정수여야 한다."
SINCE_RANGE = "since가 이벤트 범위를 벗어났다."
STATE_UNREADABLE = "상태 JSON을 읽을 수 없다."


def _error_sentence(sentence: str) -> bytes:
    return json.dumps({"error": sentence}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _parse_since(values: list[str]) -> int:
    if len(values) != 1 or _SINCE_RE.fullmatch(values[0]) is None:
        raise ValueError(SINCE_INVALID)
    return int(values[0])


def _event_number(item: object) -> int | None:
    if not isinstance(item, dict):
        return None
    number = item.get("step")
    if isinstance(number, bool) or not isinstance(number, int) or number < 0:
        return None
    return number


def events_after(state: dict, since: int) -> bytes | None:
    """since보다 큰 step만 담은 정렬 JSON. 마지막 번호보다 크면 None."""
    steps = state.get("steps")
    numbers: list[int] = []
    kept: list[object] = []
    if isinstance(steps, list):
        for item in steps:
            number = _event_number(item)
            if number is None:
                continue
            numbers.append(number)
            if number > since:
                kept.append(item)
    limit = max(numbers) if numbers else 0
    if since > limit:
        return None
    return canonical_state({"steps": kept})


def mesh_live():
    key = "kakao_web_mesh_live"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / "live.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[key] = module
    spec.loader.exec_module(module)
    return module


class Handler(BaseHTTPRequestHandler):
    verify_state = False

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        if not host_allowed(self.headers.get_all("Host") or [], self.server.allowed_hosts):
            self.close_connection = True
            self._json(INVALID_HOST_BODY, 400)
            return False
        return True

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        self.serve()

    def do_HEAD(self):
        self.serve(body=False)

    def serve(self, body=True):
        try:
            path = unquote(urlsplit(self.path).path)
            if path == "/api/live-state":
                self._live(body)
                return
            if path == "/api/state":
                self._state(body)
                return
            name, mime = ASSETS[path]
            file = (STATIC / name).resolve()
            if not file.is_relative_to(STATIC):
                raise ValueError("Static path outside root")
            data = file.read_bytes()
        except (KeyError, ValueError, OSError):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(data)

    def _state(self, body: bool) -> None:
        try:
            data = self.server.state_file.read_bytes()
        except OSError:
            self.send_error(404)
            return
        try:
            parsed = json.loads(data)
        except (ValueError, RecursionError):
            parsed = None
        if self.verify_state and (
            not isinstance(parsed, dict) or not all(
                isinstance(parsed.get(key), kind) for key, kind in STATE_FIELDS.items()
            )
        ):
            self._json(b'{"error":"invalid_state"}', 400)
            return
        query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        if "since" in query:
            self._state_since(parsed, query["since"], body)
            return
        etag = None
        if isinstance(parsed, dict):
            try:
                etag = state_etag(parsed)
            except (TypeError, ValueError):
                etag = None
        if etag is not None and _if_none_match(self.headers.get("If-None-Match"), etag):
            self._write_state(304, b"", etag, body)
            return
        self._write_state(200, data, etag, body)

    def _state_since(self, parsed: object, values: list[str], body: bool) -> None:
        try:
            since = _parse_since(values)
        except ValueError:
            self._json(_error_sentence(SINCE_INVALID), 400)
            return
        if not isinstance(parsed, dict):
            self._json(_error_sentence(STATE_UNREADABLE), 400)
            return
        try:
            payload = events_after(parsed, since)
        except (TypeError, ValueError):
            self._json(_error_sentence(STATE_UNREADABLE), 400)
            return
        if payload is None:
            self._json(_error_sentence(SINCE_RANGE), 400)
            return
        etag = '"' + hashlib.sha256(payload).hexdigest() + '"'
        if _if_none_match(self.headers.get("If-None-Match"), etag):
            self._write_state(304, b"", etag, body)
            return
        self._write_state(200, payload, etag, body)

    def _write_state(self, status: int, data: bytes, etag: str | None, body: bool) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", "0" if status == 304 else str(len(data)))
        if etag is not None:
            self.send_header("ETag", etag)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body and status != 304:
            self.wfile.write(data)

    def _live(self, body: bool) -> None:
        status, data = mesh_live().http_response()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(data)

    def _json(self, data: bytes, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)


class CheckHandler(Handler):
    verify_state = True

    def log_message(self, format, *args):
        pass


def check(server):
    host, port = server.server_address[:2]
    worker = Thread(target=server.serve_forever)
    worker.start()
    try:
        success = True
        for path in ("/", "/api/state"):
            try:
                with closing(HTTPConnection(host, port, timeout=5)) as connection:
                    connection.request("GET", path)
                    response = connection.getresponse()
                    status, size = response.status, len(response.read())
            except (OSError, HTTPException):
                status, size = 0, 0
            print(f"GET {path} {status:03d} {size}")
            success &= status == 200
        return 0 if success else 1
    finally:
        server.shutdown()
        worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--run", choices=("m3", "m4", "m5", "m6", "m7", "m8"))
    parser.add_argument("--state", type=Path)
    parser.add_argument("--check", action="store_true", help="루프백 HTTP 응답을 점검하고 종료한다.")
    args = parser.parse_args()
    try:
        host = ip_address("127.0.0.1" if args.host == "localhost" else args.host)
        if not host.is_loopback:
            raise ValueError
    except ValueError:
        parser.error("--host must be a loopback address")
    raw_allowed = os.environ.get(MESH_MAP_ALLOWED_HOSTS_ENV)
    allowed = allowed_hosts(raw_allowed, MESH_MAP_ALLOWED_HOSTS_ENV)
    if raw_allowed is None and host == IPv6Address("::1"):
        allowed |= {"[::1]"}

    class Server(ThreadingHTTPServer):
        address_family = socket.AF_INET6 if host.version == 6 else socket.AF_INET

    state_file = args.state or ROOT / "fixtures" / f"{args.run or 'm2'}-state.json"
    try:
        server = Server((str(host), 0 if args.check else args.port),
                        CheckHandler if args.check else Handler)
    except OSError:
        if args.check:
            parser.exit(1, "루프백 바인딩을 확인한다.\n")
        raise
    with server:
        server.state_file = state_file.resolve()
        server.allowed_hosts = allowed
        if args.check:
            return check(server)
        print(f"Listening on {server.server_address}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
