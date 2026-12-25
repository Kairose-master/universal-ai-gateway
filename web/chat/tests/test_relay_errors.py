"""LIVE-P527 채팅 중계 실패의 표시와 응답 재현성."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from test_mesh_entry import chat_url  # noqa: F401


@pytest.mark.parametrize(("mode", "label", "action"), [
    ("normal", "", ""),
    ("connection-refused", "연결 거부", "노드를 시작한 뒤 다시 확인한다."),
    ("timeout", "시간 초과", "노드가 준비될 때까지 기다린 뒤 다시 확인한다."),
    ("bad-response", "응답 형식 오류", "노드의 응답 상태와 버전을 확인한다."),
])
def test_live_p527_relay_errors(chat_url, monkeypatch, tmp_path, mode, label, action):
    release = threading.Event()
    token = "q679-test-viewer"

    class Node(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/v1/audit":
                body = b'{"records":[]}'
            elif self.path == "/v1/shared/read":
                body = b'{"entries":[]}'
            elif mode == "normal":
                body = b'{"run_id":"run","taint":{}}'
            elif mode == "timeout":
                release.wait(10)
                return
            else:
                body = f'["{token}", "{tmp_path}"]'.encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        do_POST = do_GET

    with ThreadingHTTPServer(("127.0.0.1", 0), Node) as shared:
        with ThreadingHTTPServer(("127.0.0.1", 0), Node) as gateway:
            nodes = {
                name: {"host": "127.0.0.1", "port": node.server_port}
                for name, node in (("gateway", gateway), ("shared", shared))
            }
            if mode == "connection-refused":
                gateway.server_close()
            threads = []
            for node in (shared,) if mode == "connection-refused" else (shared, gateway):
                thread = threading.Thread(target=node.serve_forever, daemon=True)
                thread.start()
                threads.append((node, thread))
            try:
                (tmp_path / "topology.json").write_text(json.dumps({"nodes": nodes}))
                secret = tmp_path / "secrets.json"
                secret.touch(mode=0o600)
                secret.write_text(json.dumps({"viewer": {"token": token}}))
                monkeypatch.setenv("MESH_BUNDLE", str(tmp_path))

                expected = {"node": "gateway", "kind": mode, "label": label, "action": action}
                banner = f'<ul id="relay-errors" aria-live="polite"><li>gateway · {label} · {action}</li></ul>'
                if mode == "normal":
                    banner = '<ul id="relay-errors" aria-live="polite" hidden></ul>'
                for route in ("/api/live-state", "/api/mesh/live-state", "/api/bootstrap", "/"):
                    bodies = []
                    for _ in range(2):
                        try:
                            response = urlopen(chat_url + route, timeout=8)
                        except HTTPError as error:
                            response = error
                        with response:
                            failed_state = mode != "normal" and route.endswith("live-state")
                            assert response.code == (503 if failed_state else 200)
                            bodies.append(response.read())
                    assert bodies[0] == bodies[1]
                    assert token.encode() not in bodies[0]
                    assert str(tmp_path).encode() not in bodies[0]
                    if route == "/":
                        assert banner.encode() in bodies[0]
                    else:
                        assert json.loads(bodies[0])["relay_errors"] == ([] if mode == "normal" else [expected])
            finally:
                release.set()
                for node, thread in threads:
                    node.shutdown()
                    thread.join(timeout=5)


def test_live_p533_relay_recovery_with_reproducible_responses(monkeypatch, tmp_path):
    from contextlib import contextmanager

    from test_mesh_entry import server

    class Node(BaseHTTPRequestHandler):
        def do_GET(self):
            body = {
                "/v1/audit": b'{"records":[]}',
                "/v1/state": b'{"run_id":"q687","taint":{}}',
                "/v1/shared/read": b'{"entries":[]}',
            }[self.path]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        do_POST = do_GET

    @contextmanager
    def running(httpd):
        with httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                yield httpd
            finally:
                httpd.shutdown()
                thread.join(timeout=5)

    def read(base, path, status):
        try:
            response = urlopen(base + path, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            assert response.code == status
            return response.read()

    def replay(bundle):
        bundle.mkdir()
        monkeypatch.setenv("MESH_BUNDLE", str(bundle))
        responses = []

        with running(server.make_server(0)) as chat:
            base = f"http://127.0.0.1:{chat.server_port}"

            def check(errors, recovered):
                status = 503 if errors else 200
                raw = read(base, "/api/live-state", status)
                assert read(base, "/api/mesh/live-state", status) == raw
                bootstrap = read(base, "/api/bootstrap", 200)
                expected_errors = [
                    {"node": node, "kind": "connection-refused", "label": "연결 거부",
                     "action": "노드를 시작한 뒤 다시 확인한다."}
                    for node in errors
                ]
                for body in (raw, bootstrap):
                    data = json.loads(body)
                    assert data["relay_errors"] == expected_errors
                    assert data["recovered"] == recovered
                html = read(base, "/", 200)
                rows = [
                    f"<li>{node} · 연결 거부 · 노드를 시작한 뒤 다시 확인한다.</li>"
                    for node in errors
                ]
                if recovered:
                    rows.append(f"<li>중계 복구 · {', '.join(recovered)}</li>")
                hidden = "" if rows else " hidden"
                banner = f'<ul id="relay-errors" aria-live="polite"{hidden}>{"".join(rows)}</ul>'
                assert banner.encode() in html
                responses.append((raw, bootstrap, html))

            with running(ThreadingHTTPServer(("127.0.0.1", 0), Node)) as gateway:
                with running(ThreadingHTTPServer(("127.0.0.1", 0), Node)) as shared:
                    ports = {"gateway": gateway.server_port, "shared": shared.server_port}
                    nodes = {node: {"host": "127.0.0.1", "port": port} for node, port in ports.items()}
                    (bundle / "topology.json").write_text(json.dumps({"nodes": nodes}))
                    secret = bundle / "secrets.json"
                    secret.touch(mode=0o600)
                    secret.write_text(json.dumps({"viewer": {"token": "q687-test-viewer"}}))
                    poller = chat.relay()
                    check([], [])
                poller.poll_once()
                check(["shared"], [])
            poller.poll_once()
            check(["gateway", "shared"], [])
            with running(ThreadingHTTPServer(("127.0.0.1", ports["shared"]), Node)):
                poller.poll_once()
                check(["gateway"], ["shared"])
                with running(ThreadingHTTPServer(("127.0.0.1", ports["gateway"]), Node)):
                    poller.poll_once()
                    check([], ["gateway"])
                    poller.poll_once()
                    check([], [])
            assert poller._recovery_counts == {"shared": 1, "gateway": 1}
        return responses

    monkeypatch.setattr(server.live.RelayPoller, "start", lambda self: None)
    assert replay(tmp_path / "first") == replay(tmp_path / "second")
