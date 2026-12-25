"""LIVE-P128 채팅 헤더와 읽기 전용 메모리 지도."""

import json
import threading
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from test_screen import _CardParser, _cards, _FORBIDDEN_TAGS, server, view
from web.mesh.server import CSP


STATIC_ROUTES = {
    "/mesh/": "index.html",
    "/mesh/index.html": "index.html",
    "/mesh/memory_map.css": "memory_map.css",
    "/mesh/memory_map.js": "memory_map.js",
    "/memory_map.css": "memory_map.css",
    "/memory_map.js": "memory_map.js",
}
STATE_ROUTES = ("/api/mesh/state", "/api/state")


@pytest.fixture
def chat_url():
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        try:
            yield f"http://{host}:{port}"
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def assert_mesh_headers(response):
    assert response.headers["Content-Security-Policy"] == CSP
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_live_p128_serves_mesh_assets_and_state_verbatim(chat_url, monkeypatch, tmp_path):
    state_file = tmp_path / "state.json"
    state = ' { "run_id": "메모리 지도" }\n'.encode()
    state_file.write_bytes(state)
    monkeypatch.setenv("GATEWAY_MESH_STATE", str(state_file))

    for route, name in STATIC_ROUTES.items():
        with urlopen(chat_url + route, timeout=5) as response:
            assert response.status == 200
            assert_mesh_headers(response)
            assert response.headers["Content-Type"] == {
                "html": "text/html", "css": "text/css", "js": "text/javascript",
            }[name.rsplit(".", 1)[1]] + "; charset=utf-8"
            assert response.read() == (server.MESH_STATIC / name).read_bytes()

    for route in STATE_ROUTES:
        with urlopen(chat_url + route, timeout=5) as response:
            assert response.status == 200
            assert_mesh_headers(response)
            assert response.headers.get_content_type() == "application/json"
            assert response.read() == state


def test_live_p128_state_default_order(chat_url, monkeypatch, tmp_path):
    monkeypatch.delenv("GATEWAY_MESH_STATE", raising=False)
    monkeypatch.setattr(server, "MESH", tmp_path)
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    for run in ("m1", "m2"):
        state = json.dumps({"run_id": run}).encode()
        (fixtures / f"{run}-state.json").write_bytes(state)
        with urlopen(chat_url + "/api/mesh/state", timeout=5) as response:
            assert response.read() == state


def test_live_p128_missing_state_and_static_traversal(chat_url, monkeypatch, tmp_path):
    monkeypatch.setenv("GATEWAY_MESH_STATE", str(tmp_path / "missing.json"))
    for route in (*STATE_ROUTES, "/mesh/../server.py", "/mesh/%2e%2e%2fserver.py"):
        with pytest.raises(HTTPError) as error:
            urlopen(chat_url + route, timeout=5)
        with error.value as response:
            assert response.code == 404
            assert_mesh_headers(response)
            assert response.headers.get_content_type() == "application/json"
            assert json.load(response) == {"error": "not found"}


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "HEAD", "PATCH", "OPTIONS"])
def test_live_p128_mesh_routes_accept_only_get(chat_url, method):
    for route in (*STATIC_ROUTES, *STATE_ROUTES):
        request = Request(chat_url + route, method=method, data=b"{}" if method != "HEAD" else None)
        with pytest.raises(HTTPError) as error:
            urlopen(request, timeout=5)
        with error.value as response:
            assert response.code == 405
            assert response.headers["Allow"] == "GET"
            assert_mesh_headers(response)
            if method == "HEAD":
                assert response.read() == b""


def test_live_p128_entry_stays_in_thread_header(chat_url):
    class EntryParser(HTMLParser):
        in_header = False

        def __init__(self):
            super().__init__()
            self.entries = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "header":
                self.in_header = attrs.get("class") == "thread-bar"
            if tag == "a" and attrs.get("href") == "/mesh/":
                self.entries.append((self.in_header, attrs.get("target")))

        def handle_endtag(self, tag):
            if tag == "header":
                self.in_header = False

    parser = EntryParser()
    with urlopen(chat_url + "/index.html", timeout=5) as response:
        html = response.read().decode()
    parser.feed(html)
    assert parser.entries == [(True, None)]
    assert 'href="/mesh/">메모리 지도</a>' in html

    for scenario in view.SCENARIOS:
        screen = view.screen_for(scenario)
        fragments = [card["html"] for card in _cards(screen)]
        for panel in (screen["panel"], screen["end_panel"]):
            if panel.get("memory"):
                fragments.append(panel["memory"]["html"])
        for fragment in fragments:
            card_parser = _CardParser()
            card_parser.feed(fragment)
            assert not _FORBIDDEN_TAGS.intersection(card_parser.tags)
