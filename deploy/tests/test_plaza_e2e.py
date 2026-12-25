"""(속성 ID 없음) LIVE-P590의 루프백 빌더 광장 경계를 확인한다."""

import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx

from deploy.local_support import write_token_table
from deploy.smoke_local import EXPECTED_V3
from mesh.tests.test_harness_integration import (
    assert_no_private_text,
    exercise_plaza,
    reset_plaza,
)
from web.harness.api import STATIC

# 초기화 전 실행을 보관해 빌더 종료 시 이 시험의 노드 PID를 회수한다.
_SERVER = """
import socket
import sys

import uvicorn

from deploy.builder_app import build_app
from gateway.host_check import HostCheck, allowed_hosts

builder = build_app()
guarded = HostCheck(builder, allowed_hosts(None))
previous_runs = []

async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] == "/plaza/api/reset":
        if builder._plaza_store is not None:
            previous_runs.append(builder._plaza_store._run)
    await guarded(scope, receive, send)

class Server(uvicorn.Server):
    def handle_exit(self, sig, frame):
        self.should_exit = True

with socket.socket(fileno=int(sys.argv[1])) as listener:
    config = uvicorn.Config(app, lifespan="on", access_log=False)
    server = Server(config)
    try:
        server.run(sockets=[listener])
    finally:
        if builder._plaza_store is not None:
            previous_runs.append(builder._plaza_store._run)
        for run in previous_runs:
            run.close()
"""


@contextmanager
def loopback_builder(directory, surface):
    directory.mkdir()
    token_table = directory / "tokens.json"
    write_token_table(token_table)
    # 실제 노드 기동 잠금은 임시 디렉터리를 기준으로 공유한다.
    inherited = ("PATH", "LANG", "PYTHONPATH", "TMPDIR", "TEMP", "TMP")
    env = {
        **{name: os.environ[name] for name in inherited if name in os.environ},
        "DEMO_MODE": "1",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": str(token_table),
        "GATEWAY_SQLITE_PATH": str(directory / "gateway.sqlite3"),
        "BUILDER_SURFACE": surface,
    }
    log = directory / "builder.log"
    with socket.socket() as listener, log.open("wb") as output:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        fd = listener.fileno()
        process = subprocess.Popen(
            [sys.executable, "-c", _SERVER, str(fd)],
            env=env,
            pass_fds=(fd,),
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        listener.close()
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", timeout=60, trust_env=False,
            ) as client:
                deadline = time.monotonic() + 30
                while process.poll() is None and time.monotonic() < deadline:
                    try:
                        if client.get("/healthz", timeout=0.5).status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.05)
                else:
                    raise AssertionError(f"빌더 기동 실패: {log.read_text()}")
                yield client
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                raise
        assert process.returncode == 0, log.read_text()
        assert_no_private_text(log.read_bytes())


def get_ok(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert_no_private_text(response.content)
    return response


def test_live_p590_plaza_e2e(tmp_path, subtests, pytestconfig):
    with loopback_builder(tmp_path / "demo", "demo") as client:
        assert get_ok(client, "/healthz").json() == {"ok": True, "mode": "demo-fixed"}
        assert get_ok(client, "/demo/health").json() == {"ok": True, "demo_mode": True}
        approval = get_ok(client, "/demo/approval")
        assert approval.headers["content-type"].startswith("text/html")
        approval_page = approval.content
        for scenario, root in EXPECTED_V3.items():
            response = client.post("/demo/run", json={"scenario": scenario, "seed": 42})
            assert response.status_code == 200
            assert_no_private_text(response.content)
            demo = response.json()
            assert demo["pass"] is True and demo["audit_root"] == root
            assert get_ok(client, "/demo/state").json() == demo["state"]

        for route, name, media_type in (
            ("/plaza/", "index.html", "text/html"),
            ("/plaza/static/harness.js", "harness.js", "text/javascript"),
            ("/plaza/static/harness.css", "harness.css", "text/css"),
        ):
            response = get_ok(client, route)
            assert response.headers["content-type"].startswith(media_type)
            assert response.content == (STATIC / name).read_bytes()

        def request(method, path, body):
            response = client.request(method, path, content=body)
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("application/json")
            assert_no_private_text(response.content)
            return response.json()

        audit, initial = exercise_plaza(request)
        reset_plaza(request, initial)
        assert get_ok(client, "/healthz").json() == {"ok": True, "mode": "demo-fixed"}
        assert get_ok(client, "/demo/health").json() == {"ok": True, "demo_mode": True}
        assert get_ok(client, "/demo/state").json() == demo["state"]
        assert get_ok(client, "/demo/approval").content == approval_page

    with loopback_builder(tmp_path / "mcp", "mcp") as client:
        assert get_ok(client, "/healthz").json() == {"ok": True, "mode": "demo-fixed"}
        for method, path in (
            ("GET", "/plaza/"),
            ("GET", "/plaza/static/harness.js"),
            ("GET", "/plaza/static/harness.css"),
            ("GET", "/plaza/api/state"),
            ("POST", "/plaza/api/attach"),
            ("POST", "/plaza/api/advance"),
            ("POST", "/plaza/api/confirm"),
            ("GET", "/plaza/api/audit"),
            ("POST", "/plaza/api/reset"),
        ):
            response = client.request(method, path)
            assert response.status_code == 404
            assert response.json() == {"error": "not_found"}
    assert audit["summary"]["ok"] is True
