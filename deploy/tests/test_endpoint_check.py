import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from deploy.endpoint_check import valid_demo_state, valid_mcp_denial
from deploy.local_support import write_token_table
from deploy.smoke_local import EXPECTED_V3


ROOT = Path(__file__).resolve().parents[2]
SERVE = """
import sys

import uvicorn

from deploy.builder_app import build_app
from gateway.host_check import HostCheck, allowed_hosts

app = build_app()
if sys.argv[2]:
    app.paths = app.paths - {sys.argv[2]}
uvicorn.run(HostCheck(app, allowed_hosts(None)), fd=int(sys.argv[1]), lifespan="on")
"""


@pytest.fixture
def builder_url(tmp_path):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)

    def start(surface, missing=""):
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": str(ROOT / "gateway"),
            "DEMO_MODE": "1",
            "BUILDER_SURFACE": surface,
            "GATEWAY_SCENARIO": "S1",
            "GATEWAY_CONNECTION_TOKEN": str(token_path),
            "GATEWAY_SQLITE_PATH": str(tmp_path / "gateway.sqlite3"),
        }
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            base = f"http://127.0.0.1:{listener.getsockname()[1]}"
            fd = listener.fileno()
            process = subprocess.Popen(
                [sys.executable, "-B", "-c", SERVE, str(fd), missing],
                cwd=ROOT, env=env, pass_fds=(fd,),
            )
        processes.append(process)

        deadline = time.monotonic() + 20
        with httpx.Client(base_url=base, trust_env=False, timeout=1) as client:
            while process.poll() is None and time.monotonic() < deadline:
                try:
                    if client.get("/healthz").status_code == 200:
                        return base
                except httpx.TransportError:
                    pass
                time.sleep(0.05)
        pytest.fail(f"빌더 기동 확인 실패. 종료 코드 {process.poll()}")

    processes = []
    try:
        yield start
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def run_check(base, surface):
    result = subprocess.run(
        [sys.executable, "-B", "deploy/endpoint_check.py", "--base", base, "--surface", surface],
        cwd=ROOT, capture_output=True, text=True, timeout=20,
        env={"PATH": os.defpath, "HTTP_PROXY": "http://127.0.0.1:0"},
    )
    assert result.stderr == ""
    assert len(result.stdout.splitlines()) == 1
    assert "invalid_host" not in result.stdout
    report = json.loads(result.stdout)
    checks = {(c["method"], c["path"], c["expected_status"]): c for c in report["checks"]}
    assert all(set(c) == {"method", "path", "expected_status", "status", "length", "ok"}
               for c in report["checks"])
    return result.returncode, report["ok"], checks


@pytest.mark.parametrize(("surface", "routes"), [
    ("mcp", {("GET", "/health", 200), ("POST", "/mcp", 401)}),
    ("demo", {("POST", "/demo/run", 200), ("GET", "/demo/state", 200),
              ("GET", "/demo/health", 200), ("GET", "/demo/approval", 200)}),
])
def test_live_p390_p391_p392_p393_matching_surface_passes(builder_url, surface, routes):
    code, ok, checks = run_check(builder_url(surface), surface)
    assert code == 0 and ok is True
    assert routes <= checks.keys()
    assert checks["GET", "/healthz", 200]["length"] > 0
    assert checks["HEAD", "/healthz", 200]["length"] == 0
    assert checks["GET", "/healthz", 400]["length"] > 0
    for path in ("/admin", "/docs"):
        assert checks["GET", path, 404]["status"] == 404
    opposite = "/demo/health" if surface == "mcp" else "/health"
    assert checks["GET", opposite, 404]["status"] == 404
    assert all(check["ok"] is True for check in checks.values())


def test_live_p394_missing_route_fails(builder_url):
    code, ok, checks = run_check(builder_url("demo", missing="/demo/health"), "demo")
    assert code == 1 and ok is False
    assert [key for key, check in checks.items() if not check["ok"]] == [
        ("GET", "/demo/health", 200),
    ]
    assert checks["GET", "/demo/health", 200]["status"] == 404


def test_live_p395_same_seed_repeats_audit_root(builder_url):
    base = builder_url("demo")
    roots = []
    with httpx.Client(base_url=base, trust_env=False, timeout=5) as client:
        for _ in range(2):
            response = client.post("/demo/run", json={"scenario": "S1", "seed": 42},
                                   headers={"X-Demo-Read-Only": "1"})
            assert response.status_code == 200
            roots.append(response.json()["audit_root"])
    assert roots[0] == roots[1] == EXPECTED_V3["S1"]


@pytest.mark.parametrize("surface", ["demo", "mcp"])
def test_live_p522_builder_response_matrix(builder_url, surface):
    """한 서버에서 각 경로와 메서드 조합의 응답 계약과 본문 재현성을 확인한다."""
    base = httpx.URL(builder_url(surface))
    methods = ("GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS")
    paths = (
        "/healthz", "/health", "/mcp", "/demo/run", "/demo/health",
        "/demo/state", "/demo/approval", "/admin", "/docs",
    )
    demo_methods = {
        "/demo/run": "POST",
        "/demo/health": "GET",
        "/demo/state": "GET",
        "/demo/approval": "GET",
    }

    def exchange(method, path):
        request = httpx.Request(method, base.copy_with(path=path), headers={"Connection": "close"})
        if method == "POST":
            payload = {"scenario": "S1", "seed": 42} if path == "/demo/run" else {}
            request = httpx.Request(
                method, request.url, json=payload,
                headers={"Connection": "close", "X-Demo-Read-Only": "1"},
            )
        start = f"{method} {path} HTTP/1.1".encode("ascii")
        lines = [start, *(name + b": " + value for name, value in request.headers.raw)]
        with socket.create_connection((base.host, base.port), timeout=5) as connection:
            connection.sendall(b"\r\n".join(lines) + b"\r\n\r\n" + request.content)
            with connection.makefile("rb") as response:
                raw = response.read()
        header, body = raw.split(b"\r\n\r\n", 1)
        status, *fields = header.split(b"\r\n")
        headers = [tuple(field.split(b": ", 1)) for field in fields]
        return httpx.Response(int(status.split()[1]), headers=headers, content=body)

    def comparable_headers(response):
        return sorted((name, value) for name, value in response.headers.multi_items() if name != "date")

    for path in paths:
        responses = {}
        for method in methods:
            response = exchange(method, path)
            repeated = exchange(method, path)
            cell = (surface, method, path)
            assert response.status_code == repeated.status_code, cell
            assert comparable_headers(response) == comparable_headers(repeated), cell
            assert response.content == repeated.content, cell
            responses[method] = response

            if method == "HEAD":
                get = responses["GET"]
                assert response.status_code == get.status_code, cell
                assert comparable_headers(response) == comparable_headers(get), cell
                assert response.content == b"", cell
                assert response.headers["content-length"] == str(len(get.content)), cell
                continue

            assert response.headers["content-length"] == str(len(response.content)), cell
            if surface == "demo" and path == "/demo/approval" and method == "GET":
                assert response.status_code == 200, cell
                assert response.headers["content-type"] == "text/html; charset=utf-8", cell
                assert response.content.lower().startswith(b"<!doctype html>"), cell
                assert "<title>S3 승인 대기</title>".encode() in response.content, cell
                continue

            assert response.headers["content-type"] == "application/json", cell
            if path == "/healthz" and method == "GET":
                assert response.status_code == 200, cell
                assert response.content == b'{"ok":true,"mode":"demo-fixed"}', cell
            elif surface == "mcp" and path == "/health" and method == "GET":
                assert response.status_code == 200 and response.json() == {"ok": True}, cell
            elif surface == "mcp" and path == "/mcp":
                assert response.status_code == 401 and valid_mcp_denial(response), cell
            elif surface == "demo" and path in demo_methods:
                if method != demo_methods[path]:
                    assert response.status_code == 405, cell
                    assert response.json() == {"error": "method_not_allowed"}, cell
                    assert response.headers["allow"] == (
                        "POST" if path == "/demo/run" else "GET, HEAD"
                    ), cell
                    continue

                assert response.status_code == 200, cell
                if path == "/demo/run":
                    body = response.json()
                    assert body["scenario"] == "S1" and body["pass"] is True, cell
                    assert body["audit_root"] == EXPECTED_V3["S1"], cell
                    assert isinstance(body["state"], dict), cell
                elif path == "/demo/state":
                    assert valid_demo_state(response), cell
                else:
                    assert response.json() == {"ok": True, "demo_mode": True}, cell
            else:
                assert response.status_code == 404, cell
                assert response.json() == {"error": "not_found"}, cell


def test_live_p768_public_http_is_rejected(monkeypatch, capsys):
    """LIVE-P768. 외부 평문 주소는 연결 시도 전에 종료 코드 2를 반환한다."""
    from deploy import endpoint_check

    def unexpected_client(**kwargs):
        pytest.fail("HTTP 연결을 열었다.")

    monkeypatch.setattr(sys, "argv", ["endpoint_check", "--base", "http://192.0.2.1"])
    monkeypatch.setattr(endpoint_check.httpx, "Client", unexpected_client)
    assert endpoint_check.main() == 2
    assert capsys.readouterr().err == "루프백 이외의 주소는 HTTPS가 필요하다.\n"
