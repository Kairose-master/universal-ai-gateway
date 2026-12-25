"""LIVE-P548: endpoint_check --extra 행."""

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from deploy.tests.test_endpoint_check import ROOT, builder_url  # noqa: F401


DEMO_ROWS = [
    ("GET", "/healthz", 200),
    ("HEAD", "/healthz", 200),
    ("POST", "/demo/run", 200),
    ("GET", "/demo/state", 200),
    ("GET", "/demo/health", 200),
    ("GET", "/demo/approval", 200),
    ("GET", "/health", 404),
    ("POST", "/mcp", 404),
    ("GET", "/admin", 404),
    ("GET", "/docs", 404),
    ("GET", "/healthz", 400),
]
MCP_ROWS = [
    ("GET", "/healthz", 200),
    ("HEAD", "/healthz", 200),
    ("GET", "/health", 200),
    ("POST", "/mcp", 401),
    ("POST", "/demo/run", 404),
    ("GET", "/demo/state", 404),
    ("GET", "/demo/health", 404),
    ("GET", "/demo/approval", 404),
    ("GET", "/admin", 404),
    ("GET", "/docs", 404),
    ("GET", "/healthz", 400),
]
DEMO_EXTRA = [
    ("GET", "/missing", 404),
    ("GET", "/demo/run", 405),
    ("POST", "/demo/run", 400),
]
MCP_EXTRA = [
    ("GET", "/missing", 404),
    ("POST", "/health", 404),
    ("PUT", "/mcp", 401),
]


def run_check(base, surface, *options):
    result = subprocess.run(
        [sys.executable, "-B", "deploy/endpoint_check.py", "--base", base,
         "--surface", surface, *options],
        cwd=ROOT, capture_output=True, timeout=30, env={"PATH": os.defpath},
    )
    assert result.stderr == b""
    return result


def row_name(method, path, status):
    return f"{method} {path} ({status})"


def listed(report):
    return [
        (check["method"], check["path"], check["expected_status"])
        for check in report["checks"]
    ]


@pytest.mark.parametrize(("surface", "rows", "extra_rows"), [
    ("demo", DEMO_ROWS, DEMO_EXTRA),
    ("mcp", MCP_ROWS, MCP_EXTRA),
])
def test_live_p548_extra_rows_follow_measured_codes(builder_url, surface, rows, extra_rows):
    """LIVE-P548: 추가 행의 이름·기대 코드와 옵션 생략 시 기존 출력을 확인한다."""
    base = builder_url(surface)
    plain = run_check(base, surface)
    plain_again = run_check(base, surface)
    extra = run_check(base, surface, "--extra")
    first = run_check(base, surface, "--extra", "--json")
    second = run_check(base, surface, "--extra", "--json")

    assert plain.returncode == plain_again.returncode == extra.returncode == 0
    assert first.returncode == second.returncode == 0
    assert plain.stdout == plain_again.stdout
    assert first.stdout == second.stdout

    plain_report = json.loads(plain.stdout)
    extra_report = json.loads(extra.stdout)
    assert listed(plain_report) == rows
    assert listed(extra_report) == rows + extra_rows
    assert extra_report["checks"][:len(rows)] == plain_report["checks"]
    assert all(check["ok"] is True and check["status"] == check["expected_status"]
               for check in extra_report["checks"])
    assert all(set(check) == {"method", "path", "expected_status", "status", "length", "ok"}
               for check in extra_report["checks"])
    assert "/missing" not in plain.stdout.decode()

    report = json.loads(first.stdout)
    names = [row_name(*row) for row in rows + extra_rows]
    assert [check["name"] for check in report["checks"]] == names
    assert len(set(names)) == len(names)
    fields = {"method", "path", "expected_status", "status", "ok"}
    for check, raw in zip(report["checks"], extra_report["checks"]):
        assert set(check) == fields | {"name"}
        assert {field: check[field] for field in fields} == {field: raw[field] for field in fields}
    assert report == {
        "ok": True, "surface": surface, "checks": report["checks"],
        "summary": {"passed": len(names), "failed": 0},
    }


@pytest.mark.parametrize(("surface", "extra_rows"), [
    ("demo", DEMO_EXTRA),
    ("mcp", MCP_EXTRA),
])
def test_live_p548_mismatch_exits_1(surface, extra_rows):
    """LIVE-P548: 추가 행의 응답이 기대와 다르면 종료 코드 1을 반환한다."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def respond(self):
            length = self.headers.get("Content-Length")
            if length and length != "0":
                self.rfile.read(int(length))
            body = b'{"error":"stub"}'
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = respond

        def log_message(self, format, *args):
            return

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            plain = run_check(base, surface)
            extra = run_check(base, surface, "--extra")
            rendered = run_check(base, surface, "--extra", "--json")
        finally:
            server.shutdown()
            worker.join()

    assert plain.returncode == extra.returncode == rendered.returncode == 1
    plain_report = json.loads(plain.stdout)
    extra_report = json.loads(extra.stdout)
    report = json.loads(rendered.stdout)
    assert len(plain_report["checks"]) == 11
    assert all(check["path"] != "/missing" for check in plain_report["checks"])
    assert listed(extra_report)[-3:] == extra_rows
    assert [check["status"] for check in extra_report["checks"][-3:]] == [500, 500, 500]
    assert all(check["ok"] is False for check in extra_report["checks"][-3:])
    assert [check["name"] for check in report["checks"][-3:]] == [row_name(*row) for row in extra_rows]
    assert report["ok"] is False
    assert report["summary"]["failed"] == sum(not check["ok"] for check in report["checks"])
    assert report["summary"]["failed"] >= 3
