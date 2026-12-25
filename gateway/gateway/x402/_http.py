"""127.0.0.1 에만 바인드하는 JSON HTTP 서버."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Mapping
from urllib.parse import urlsplit

from .codec import MAX_HEADER_BYTES

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
HeaderMap = Mapping[str, str]
Handler = Callable[[str, str, HeaderMap, bytes], tuple[int, dict[str, str], bytes]]

INVALID_BODY = b'{"error":"invalid payment","mock":true}'
SERVER_BODY = b'{"error":"server error","mock":true}'


def require_loopback_url(url: str) -> str:
    """http(s) 루프백 URL만 통과시킨다. 다른 호스트는 ValueError다."""
    if type(url) is not str or url == "":
        raise ValueError("url must be a loopback http url")
    parts = urlsplit(url)
    host = parts.hostname
    if parts.scheme not in {"http", "https"} or host is None or host.lower() not in _LOOPBACK_HOSTS:
        raise ValueError("url must be a loopback http url")
    if parts.username is not None or parts.password is not None:
        raise ValueError("url must be a loopback http url")
    return url


class LoopbackSite:
    """요청 처리 함수를 127.0.0.1 소켓에 붙인다."""

    def __init__(self, handler: Handler, host: str = "127.0.0.1", port: int = 0) -> None:
        if host != "127.0.0.1":
            raise ValueError("bind address must be 127.0.0.1")
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError("port out of range")
        self._handler = handler
        self._host = host
        self._port = port
        self._httpd = None
        self._thread: threading.Thread | None = None
        self.base_url = ""

    def start(self) -> str:
        if self._httpd is not None:
            raise ValueError("server is already running")
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        handler = self._handler

        class _Server(ThreadingHTTPServer):
            allow_reuse_address = True
            daemon_threads = True

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            server_version = "x402-mock"

            def log_message(self, fmt: str, *args: object) -> None:
                return

            def _dispatch(self) -> None:
                try:
                    length_text = self.headers.get("Content-Length", "0")
                    if (
                        length_text is None
                        or not length_text.isascii()
                        or not length_text.isdigit()
                        or len(length_text) > 8
                    ):
                        raise ValueError("content length rejected")
                    length = int(length_text)
                    if length > MAX_HEADER_BYTES:
                        raise ValueError("body exceeds 16KiB")
                    body = self.rfile.read(length) if length else b""
                    path = urlsplit(self.path).path
                    status, extra, payload = handler(self.command, path, self.headers, body)
                except ValueError:
                    status, extra, payload = 400, {}, INVALID_BODY
                except Exception:
                    status, extra, payload = 500, {}, SERVER_BODY
                self.send_response(status)
                for name, value in extra.items():
                    self.send_header(name, value)
                if not any(name.lower() == "content-type" for name in extra):
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self) -> None:  # noqa: N802
                self._dispatch()

            def do_POST(self) -> None:  # noqa: N802
                self._dispatch()

        httpd = _Server((self._host, self._port), _Handler)
        bound_host = httpd.server_address[0]
        bound_port = httpd.server_address[1]
        if bound_host != "127.0.0.1":
            httpd.server_close()
            raise ValueError("bind address must be 127.0.0.1")
        self._httpd = httpd
        self.base_url = f"http://127.0.0.1:{bound_port}"
        self._thread = threading.Thread(target=httpd.serve_forever, name="x402-mock", daemon=True)
        self._thread.start()
        return self.base_url

    def close(self) -> None:
        httpd = self._httpd
        thread = self._thread
        self._httpd = None
        self._thread = None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if thread is not None:
            thread.join(timeout=5)

    def __enter__(self) -> LoopbackSite:
        self.start()
        return self

    def __exit__(self, *exc: object) -> bool:
        self.close()
        return False
