import json
import os
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from deploy.tests.test_endpoint_check import ROOT, builder_url, run_check  # noqa: F401


@pytest.mark.parametrize(("surface", "expected_checks"), [
    ("demo", [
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
    ]),
    ("mcp", [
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
    ]),
])
def test_surface_checks_and_exit_codes(builder_url, surface, expected_checks):
    def run(base):
        result = subprocess.run(
            [sys.executable, "-B", "deploy/endpoint_check.py", "--base", base, "--surface", surface],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
            env={"PATH": os.defpath},
        )
        assert result.stderr == ""
        report = json.loads(result.stdout)
        assert report["surface"] == surface
        assert [
            (check["method"], check["path"], check["expected_status"])
            for check in report["checks"]
        ] == expected_checks
        return result.returncode, report

    code, report = run(builder_url(surface))
    assert code == 0
    assert report["ok"] is True
    assert all(check["ok"] is True for check in report["checks"])

    # 포트를 점유한 채 listen을 호출하지 않아 연결 거부를 재현한다.
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        code, report = run(f"http://127.0.0.1:{reserved.getsockname()[1]}")
    assert code == 1
    assert report["ok"] is False
    assert all(check["ok"] is False and check["status"] is None
               for check in report["checks"])


@pytest.mark.parametrize(("body", "content_type"), [
    (b'{"error":"other_denial"}', "application/json"),
    (b'{"error":"invalid_host"}', "text/plain"),
])
def test_live_p470_invalid_host_response_fails(body, content_type):
    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            response_type = "application/json"
            if self.headers["Host"] == "builder-endpoint-check.invalid":
                status, response_body, response_type = 400, body, content_type
            elif self.path == "/healthz":
                status, response_body = 200, b'{"ok":true,"mode":"demo-fixed"}'
            elif self.path == "/health":
                status, response_body = 200, b'{"ok":true}'
            elif self.path == "/mcp":
                status = 401
                response_body = (
                    b'{"jsonrpc":"2.0","id":null,'
                    b'"error":{"code":-32001,"message":"authentication_failed"}}'
                )
            else:
                status, response_body = 404, b'{"error":"not_found"}'
            self.send_response(status)
            self.send_header("Content-Type", response_type)
            self.send_header("Content-Length", str(len(response_body)))
            if status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(response_body)

        do_GET = do_HEAD = do_POST = respond

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            code, ok, checks = run_check(f"http://127.0.0.1:{server.server_port}", "mcp")
        finally:
            server.shutdown()
            worker.join()

    assert code == 1 and ok is False
    assert [key for key, check in checks.items() if not check["ok"]] == [
        ("GET", "/healthz", 400),
    ]
    assert checks["GET", "/healthz", 400]["status"] == 400
