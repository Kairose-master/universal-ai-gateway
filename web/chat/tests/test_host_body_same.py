"""LIVE-P370 게이트웨이, 채팅, 지도의 Host 거절 본문을 비교한다."""

import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from fastapi.testclient import TestClient

from test_screen import server
from gateway import types as gateway_types
from web.mesh.server import Handler as MapHandler


def _get(httpd, headers):
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        connection = HTTPConnection(*httpd.server_address, timeout=5)
        try:
            connection.request("GET", "/", headers=headers)
            with connection.getresponse() as response:
                return response.status, response.read()
        finally:
            connection.close()
    finally:
        httpd.shutdown()
        thread.join()


def test_live_p370_host_rejection_body_matches_across_servers(monkeypatch, tmp_path):
    tokens = {actor: f"q509-test-{actor}" for actor in gateway_types.REQUIRED_TOKEN_ACTORS}
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", json.dumps(tokens))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setattr(gateway_types, "_connection_tokens", None)
    monkeypatch.setattr(gateway_types, "_token_to_owner", None)
    from gateway.api import served_app

    monkeypatch.setenv("GATEWAY_ALLOWED_HOSTS", "localhost")
    allowed = frozenset({"localhost"})
    headers = {"Host": "unlisted.example"}
    expected = (400, b'{"error":"invalid_host"}')

    with TestClient(served_app()) as client:
        response = client.get("/", headers=headers)
        assert (response.status_code, response.content) == expected

    with server.make_server(0, allowed=allowed) as chat:
        assert _get(chat, headers) == expected

    with ThreadingHTTPServer(("127.0.0.1", 0), MapHandler) as memory_map:
        memory_map.allowed_hosts = allowed
        assert _get(memory_map, headers) == expected
