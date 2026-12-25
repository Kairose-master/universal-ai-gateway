"""LIVE-P492 목록 밖 Host에 대한 응답 계약을 확인한다."""

from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import uvicorn
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
HEADERS = {"Host": "builder-endpoint-check.invalid"}
REQUEST_PATH = "/healthz"


def _request_http(server):
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        connection = HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", REQUEST_PATH, headers=HEADERS)
            with connection.getresponse() as response:
                return response.status, response.read(), response.getheader("Content-Type", "")
        finally:
            connection.close()
    finally:
        server.shutdown()
        thread.join()


def test_live_p492_host_reject_contract(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.syspath_prepend(str(ROOT / "gateway"))
    monkeypatch.syspath_prepend(str(ROOT / "web" / "chat"))
    from deploy import builder_app
    from deploy.local_support import write_token_table
    from gateway import types
    from web.chat import server as chat
    from web.mesh import server as mesh
    from web.x402view import server as x402view

    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", str(token_path))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("GATEWAY_ALLOWED_HOSTS", "localhost")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("BUILDER_SURFACE", "mcp")
    for name in (
        "GATEWAY_OWNER_PUBKEYS", "GATEWAY_EXTERNAL_TOOLS", "GATEWAY_AUDIT_PATH",
        "GATEWAY_BROWSER",
        "BUILDER_PORT", "BUILDER_MAX_BODY_BYTES", "BUILDER_REQUEST_TIMEOUT_SECONDS",
        "BUILDER_MCP_SERVER_NAME", "BUILDER_TOOL_NAME_ALIAS",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(types, "_connection_tokens", None)
    monkeypatch.setattr(types, "_token_to_owner", None)

    responses = []

    def request_asgi(app, **kwargs):
        with TestClient(app) as client:
            responses.append(client.get(REQUEST_PATH, headers=HEADERS))

    monkeypatch.setattr(uvicorn, "run", request_asgi)
    builder_app.main()

    (response,) = responses
    results = {
        "builder": (response.status_code, response.content, response.headers["content-type"]),
    }

    allowed = frozenset({"localhost"})
    with chat.make_server(0, host="127.0.0.1", allowed=allowed) as server:
        results["web/chat"] = _request_http(server)
    with ThreadingHTTPServer(("127.0.0.1", 0), mesh.Handler) as server:
        server.allowed_hosts = allowed
        results["web/mesh"] = _request_http(server)
    with ThreadingHTTPServer(("127.0.0.1", 0), x402view.Handler) as server:
        server.accepted_hosts = allowed
        results["web/x402view"] = _request_http(server)

    # 빌더는 charset 매개변수를 생략하고 채팅·지도·x402view는 charset=utf-8을 붙인다.
    for name, (status, body, content_type) in results.items():
        media_type = content_type.split(";", 1)[0].strip()
        assert (status, body, media_type) == (
            400, b'{"error":"invalid_host"}', "application/json"
        ), name
