"""LIVE-P573 하네스 API 계약과 루프백 응답을 확인한다."""

import json
import os
import subprocess
import sys
from contextlib import closing
from http.client import HTTPConnection
from threading import Thread
from types import ModuleType

import pytest

from web.harness import api, server


def test_live_p573_routes_and_reproducibility(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "STATIC", tmp_path)
    store = server.MockStore()
    assert api.handle("GET", "/plaza/", b"", store)[2] == api.INDEX_FALLBACK
    assert api.handle("GET", "/plaza/static/harness.js", b"", store)[0] == 404
    (tmp_path / "index.html").write_bytes(b"<title>Plaza</title>")
    (tmp_path / "harness.js").write_bytes(b"void 0;\n")
    for path, content, mime in (
        ("/plaza/", b"<title>Plaza</title>", "text/html"),
        ("/plaza/static/harness.js", b"void 0;\n", "text/javascript"),
    ):
        status, headers, data = api.handle("GET", path, b"", store)
        assert (status, data) == (200, content)
        assert headers["Content-Type"] == f"{mime}; charset=utf-8"

    def trace():
        results = []
        for method, route, body in (
            ("GET", "state", b""),
            ("POST", "attach", b'{"owner":"owner-A","adapter":"mock"}'),
            ("POST", "advance", b""),
            ("POST", "confirm", b'{"owner":"owner-B"}'),
            ("GET", "audit", b""),
            ("POST", "reset", b"{}"),
        ):
            status, headers, data = api.handle(method, f"/plaza/api/{route}", body, store)
            assert status == 200
            assert headers["Content-Type"] == "application/json; charset=utf-8"
            assert int(headers["Content-Length"]) == len(data)
            assert json.dumps(
                json.loads(data), ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8") == data
            results.append(data)
        return results

    first = trace()
    assert first == trace()
    state, attached, advanced, confirmed, audit, reset = map(json.loads, first)
    assert state["seed"] == 42 and state["attached"] == {}
    assert attached["owner"] == "owner-A" and attached["adapter"] == "mock"
    assert advanced == {"steps": [], "status": "blocked"}
    assert confirmed == {"ok": False, "reason": "not_your_confirmation"}
    assert audit == {"rows": [], "summary": {"links": 0, "nodes": {}, "ok": False, "rows": 0}}
    assert reset == state


@pytest.mark.parametrize(
    ("method", "path", "body", "expected", "allow"),
    [
        ("POST", "/plaza/api/attach", b"{", 400, None),
        ("POST", "/plaza/api/attach", b"", 400, None),
        ("POST", "/plaza/api/confirm", b'{"owner":2}', 400, None),
        ("POST", "/plaza/api/advance", b'{"x":NaN}', 400, None),
        ("POST", "/plaza/api/reset", b"\xff", 400, None),
        ("GET", "/plaza/missing", b"", 404, None),
        ("GET", "/plaza/static/%2e%2e/api.py", b"", 404, None),
        ("GET", "/plaza/api/reset", b"", 405, "POST"),
        ("PUT", "/plaza/", b"", 405, "GET"),
        ("POST", "/plaza/api/advance", b" " * 4097, 413, None),
        ("POST", "/plaza/api/advance", b"{}" + b" " * 4094, 200, None),
    ],
)
def test_live_p573_validation(method, path, body, expected, allow):
    store = server.MockStore()
    before = store.state()
    status, headers, _ = api.handle(method, path, body, store)
    assert (status, headers.get("Allow")) == (expected, allow)
    assert store.state() == before


def test_live_p573_http_boundary(monkeypatch):
    monkeypatch.delenv(server.HOSTS_ENV, raising=False)
    with server.Server(0, server.MockStore()) as httpd:
        assert httpd.server_address[0] == "127.0.0.1"
        worker = Thread(target=httpd.serve_forever)
        worker.start()
        try:
            for method, hosts, length, expected in (
                ("GET", (), None, 400),
                ("GET", ("localhost", "127.0.0.1"), None, 400),
                ("GET", ("localhost:bad",), None, 400),
                ("GET", ("outside.invalid",), None, 400),
                ("GET", ("LOCALHOST:1234",), None, 200),
                ("PATCH", ("localhost",), None, 405),
                ("POST", ("localhost",), "4097", 413),
                ("POST", ("localhost",), "-1", 400),
            ):
                with closing(HTTPConnection(server.HOST, httpd.server_port, timeout=5)) as conn:
                    conn.putrequest(method, server.STATE_PATH, skip_host=True)
                    for host in hosts:
                        conn.putheader("Host", host)
                    if length is not None:
                        conn.putheader("Content-Length", length)
                    conn.endheaders()
                    result = conn.getresponse()
                    assert result.status == expected
                    data = result.read()
                    assert len(data) == int(result.getheader("Content-Length"))
                    if expected == 400 and length is None:
                        assert data == b'{"error":"invalid_host"}'
                    if expected == 405:
                        assert result.getheader("Allow") == "GET"
        finally:
            httpd.shutdown()
            worker.join()


def test_live_p573_check_exit_codes():
    args = [sys.executable, "-m", "web.harness.server", "--mock", "--check"]
    accepted = {**os.environ, server.HOSTS_ENV: server.HOST}
    rejected = {**os.environ, server.HOSTS_ENV: "outside.invalid"}
    success = subprocess.run(args, env=accepted, capture_output=True, timeout=10)
    repeat = subprocess.run(args, env=accepted, capture_output=True, timeout=10)
    failure = subprocess.run(args, env=rejected, capture_output=True, timeout=10)
    assert success.returncode == repeat.returncode == 0
    _, _, state = api.handle("GET", server.STATE_PATH, b"", server.MockStore())
    assert success.stdout == repeat.stdout == f"GET {server.STATE_PATH} 200 {len(state)}\n".encode()
    assert failure.returncode == 1
    assert failure.stdout == b"GET /plaza/api/state 400 24\n"
    assert success.stderr == repeat.stderr == failure.stderr == b""


def test_live_p573_run_store_delegation(monkeypatch, tmp_path):
    class ContractRun:
        def __init__(self, workdir, seed, owners):
            assert (seed, owners) == (42, 3)
            self.workdir = workdir
            self.mock = server.MockStore()

        def state(self):
            return self.mock.state()

        def attach(self, owner, adapter):
            return self.mock.attach(owner, adapter)

        def advance(self):
            return {"steps": [{"n": 1, "status": "blocked"}], "reason": "no_write_down"}

        def confirm(self, owner):
            return self.mock.confirm(owner)

        def audit_dir(self):
            return self.workdir / "audit"

    def audit_rows(directory):
        assert directory.parent.is_dir() and directory.name == "audit"
        return [{"decision": "deny", "reason": "missing_owner_signature"}]

    core = ModuleType("mesh.harness_plaza")
    core.HarnessPlazaRun = ContractRun
    audit = ModuleType("mesh.harness_audit")
    audit.rows = audit_rows
    audit.summary = lambda directory: {"ok": True, "links": 0, "nodes": {}, "rows": len(audit_rows(directory))}
    monkeypatch.setitem(sys.modules, core.__name__, core)
    monkeypatch.setitem(sys.modules, audit.__name__, audit)

    store = api.RunStore(tmp_path)
    initial = store.state()
    store.attach("owner-A", "mock")
    status, _, data = api.handle("POST", "/plaza/api/advance", b"", store)
    assert status == 200 and json.loads(data)["reason"] == "no_write_down"
    status, _, data = api.handle("POST", "/plaza/api/confirm", b'{"owner":"owner-B"}', store)
    assert status == 200 and json.loads(data) == {"ok": False, "reason": "not_your_confirmation"}
    status, _, data = api.handle("GET", "/plaza/api/audit", b"", store)
    assert status == 200
    assert json.loads(data) == {
        "rows": [{"decision": "deny", "reason": "missing_owner_signature"}],
        "summary": {"ok": True, "links": 0, "nodes": {}, "rows": 1},
    }
    assert store.reset() == initial
    assert not (tmp_path / "run-0").exists()
