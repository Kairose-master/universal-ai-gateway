"""LIVE-P591: endpoint_check --plaza 행."""

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import httpx

from deploy.endpoint_check import PLAZA_STATE_KEYS, check_endpoints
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
DEMO_EXTRA = [
    ("GET", "/missing", 404),
    ("GET", "/demo/run", 405),
    ("POST", "/demo/run", 400),
]
PLAZA_ROWS = [
    ("GET", "/plaza/", 200),
    ("GET", "/plaza/api/state", 200),
    ("POST", "/plaza/api/attach", 400),
    ("GET", "/plaza/nope", 404),
]
STATE_KEYS = {"attached", "done", "next", "owners", "run_id", "seed", "steps"}


def run_check(base, surface, *options):
    result = subprocess.run(
        [sys.executable, "-B", "deploy/endpoint_check.py", "--base", base,
         "--surface", surface, *options],
        cwd=ROOT, capture_output=True, timeout=60, env={"PATH": os.defpath},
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


def plaza_transport(state_body: bytes):
    def handler(request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        if method == "GET" and path == "/plaza/":
            return httpx.Response(200, content=b"<!doctype html><p></p>",
                                  headers={"Content-Type": "text/html"})
        if method == "GET" and path == "/plaza/api/state":
            return httpx.Response(200, content=state_body,
                                  headers={"Content-Type": "application/json"})
        if method == "POST" and path == "/plaza/api/attach":
            return httpx.Response(400, content=b'{"error":"invalid_json"}',
                                  headers={"Content-Type": "application/json"})
        if method == "GET" and path == "/plaza/nope":
            return httpx.Response(404, content=b'{"error":"not_found"}',
                                  headers={"Content-Type": "application/json"})
        return httpx.Response(500, content=b'{"error":"stub"}',
                              headers={"Content-Type": "application/json"})

    return httpx.MockTransport(handler)


def test_live_p591_plaza_rows(builder_url):
    """LIVE-P591: 데모 광장 행, JSON 반복, 옵션 생략과 MCP의 기존 출력을 확인한다."""
    assert PLAZA_STATE_KEYS == STATE_KEYS
    demo = builder_url("demo")
    mcp = builder_url("mcp")

    plain = run_check(demo, "demo")
    plain_again = run_check(demo, "demo")
    plaza = run_check(demo, "demo", "--plaza")
    both = run_check(demo, "demo", "--extra", "--plaza")
    first = run_check(demo, "demo", "--plaza", "--json")
    second = run_check(demo, "demo", "--plaza", "--json")
    mcp_plain = run_check(mcp, "mcp")
    mcp_plaza = run_check(mcp, "mcp", "--plaza")
    mcp_json = run_check(mcp, "mcp", "--json")
    mcp_plaza_json = run_check(mcp, "mcp", "--plaza", "--json")

    assert plain.returncode == plain_again.returncode == plaza.returncode == both.returncode == 0
    assert first.returncode == second.returncode == 0
    assert plain.stdout == plain_again.stdout
    assert first.stdout == second.stdout
    assert mcp_plain.returncode == mcp_plaza.returncode == 0
    assert mcp_plain.stdout == mcp_plaza.stdout
    assert mcp_json.stdout == mcp_plaza_json.stdout
    assert b"/plaza" not in plain.stdout
    assert b"/plaza" not in mcp_plaza.stdout

    plain_report = json.loads(plain.stdout)
    plaza_report = json.loads(plaza.stdout)
    both_report = json.loads(both.stdout)
    assert listed(plain_report) == DEMO_ROWS
    assert listed(plaza_report) == DEMO_ROWS + PLAZA_ROWS
    assert listed(both_report) == DEMO_ROWS + DEMO_EXTRA + PLAZA_ROWS
    assert plaza_report["checks"][:len(DEMO_ROWS)] == plain_report["checks"]
    assert all(check["ok"] is True and check["status"] == check["expected_status"]
               for check in plaza_report["checks"])
    assert all(set(check) == {"method", "path", "expected_status", "status", "length", "ok"}
               for check in plaza_report["checks"])

    report = json.loads(first.stdout)
    names = [row_name(*row) for row in DEMO_ROWS + PLAZA_ROWS]
    assert [check["name"] for check in report["checks"]] == names
    assert len(set(names)) == len(names)
    fields = {"method", "path", "expected_status", "status", "ok"}
    for check, raw in zip(report["checks"], plaza_report["checks"]):
        assert set(check) == fields | {"name"}
        assert {field: check[field] for field in fields} == {field: raw[field] for field in fields}
    assert report == {
        "ok": True, "surface": "demo", "checks": report["checks"],
        "summary": {"passed": len(names), "failed": 0},
    }

    with httpx.Client(base_url=demo, trust_env=False, timeout=10) as client:
        page = client.get("/plaza/")
        state = client.get("/plaza/api/state")
        broken = client.post("/plaza/api/attach", content=b"{",
                             headers={"Content-Type": "application/json"})
        missing = client.get("/plaza/nope")
    assert page.status_code == 200 and page.content.lower().startswith(b"<!doctype html>")
    assert state.status_code == 200 and set(state.json()) == STATE_KEYS
    assert (broken.status_code, broken.json()) == (400, {"error": "invalid_json"})
    assert (missing.status_code, missing.json()) == (404, {"error": "not_found"})

    good_body = json.dumps({key: None for key in sorted(STATE_KEYS)}).encode()
    with httpx.Client(transport=plaza_transport(good_body), base_url="http://127.0.0.1") as client:
        good = check_endpoints(client, "demo", plaza=True)
    with httpx.Client(transport=plaza_transport(b'{"done":false}'), base_url="http://127.0.0.1") as client:
        short = check_endpoints(client, "demo", plaza=True)
    good_rows = {(check["method"], check["path"]): check for check in good}
    short_rows = {(check["method"], check["path"]): check for check in short}
    assert good_rows["GET", "/plaza/api/state"]["ok"] is True
    assert short_rows["GET", "/plaza/api/state"]["status"] == 200
    assert short_rows["GET", "/plaza/api/state"]["ok"] is False
    for key in (("GET", "/plaza/"), ("POST", "/plaza/api/attach"), ("GET", "/plaza/nope")):
        assert good_rows[key]["ok"] is True
        assert short_rows[key]["ok"] is True
    assert listed({"checks": good}) == DEMO_ROWS + PLAZA_ROWS
    with httpx.Client(transport=plaza_transport(good_body), base_url="http://127.0.0.1") as client:
        mcp_same = check_endpoints(client, "mcp", plaza=True)
    assert all(not check["path"].startswith("/plaza") for check in mcp_same)


def test_live_p591_mismatch_exits_1():
    """LIVE-P591: 광장 행의 응답이 기대와 다르면 종료 코드 1을 반환한다."""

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
            plain = run_check(base, "demo")
            plaza = run_check(base, "demo", "--plaza")
            rendered = run_check(base, "demo", "--plaza", "--json")
            mcp_plain = run_check(base, "mcp")
            mcp_plaza = run_check(base, "mcp", "--plaza")
        finally:
            server.shutdown()
            worker.join()

    assert plain.returncode == plaza.returncode == rendered.returncode == 1
    assert mcp_plain.returncode == mcp_plaza.returncode == 1
    assert mcp_plain.stdout == mcp_plaza.stdout
    plain_report = json.loads(plain.stdout)
    plaza_report = json.loads(plaza.stdout)
    report = json.loads(rendered.stdout)
    assert len(plain_report["checks"]) == 11
    assert all(not str(check["path"]).startswith("/plaza") for check in plain_report["checks"])
    assert listed(plaza_report)[-4:] == PLAZA_ROWS
    assert [check["status"] for check in plaza_report["checks"][-4:]] == [500, 500, 500, 500]
    assert all(check["ok"] is False for check in plaza_report["checks"][-4:])
    assert [check["name"] for check in report["checks"][-4:]] == [row_name(*row) for row in PLAZA_ROWS]
    assert report["ok"] is False
    assert report["summary"]["failed"] == sum(not check["ok"] for check in report["checks"])
    assert report["summary"]["failed"] >= 4
