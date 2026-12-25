import http.client
import json
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from deploy.local_support import write_token_table


ROOT = Path(__file__).resolve().parents[2]


def wait_for_log(process, path, marker):
    deadline = time.monotonic() + 20
    while marker not in path.read_text(encoding="utf-8"):
        assert process.poll() is None, f"빌더가 먼저 종료됐다. 코드 {process.returncode}"
        assert time.monotonic() < deadline, f"로그 대기 시간이 지났다. {marker}"
        time.sleep(0.02)


@pytest.mark.parametrize(("setting", "stop_signal"), [
    ("1", signal.SIGTERM),
    (None, signal.SIGINT),
    ("0", signal.SIGTERM),
], ids=["enabled", "default", "disabled"])
def test_live_p551_builder_request_log(tmp_path, setting, stop_signal):
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    tokens = json.loads(token_path.read_text(encoding="utf-8"))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    env = {
        "PYTHONPATH": str(ROOT / "gateway"),
        "DEMO_MODE": "1",
        "BUILDER_SURFACE": "demo",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": str(token_path),
        "GATEWAY_SQLITE_PATH": str(tmp_path / "state.sqlite3"),
        "BUILDER_PORT": str(port),
    }
    if setting is not None:
        env["BUILDER_REQUEST_LOG"] = setting

    stdout, stderr = tmp_path / "stdout.log", tmp_path / "stderr.log"
    expected_logs = []

    def expect_log(method, path, status, body):
        expected_logs.append(dict(method=method, path=path, status=status, response_bytes=len(body)))

    with stdout.open("w") as out, stderr.open("w") as err, subprocess.Popen(
        [sys.executable, "-m", "deploy.builder_app"], cwd=ROOT, env=env, stdout=out, stderr=err,
    ) as process:
        try:
            ready = f"builder-ready mode=demo port={port} endpoints=5"
            wait_for_log(process, stdout, ready + "\n")
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False) as client:
                response = client.get(
                    "/healthz", params={"token": tokens["owner-A"]},
                    headers={"Authorization": f"Bearer {tokens['owner-B']}"},
                )
                assert response.status_code == 200
                expect_log("GET", "/healthz", 200, response.content)

                response = client.get("/" + tokens["owner-C"])
                assert response.status_code == 404
                expect_log("GET", "<unknown>", 404, response.content)

                response = client.head("/healthz", headers={"Host": "invalid.example"})
                assert response.status_code == 400 and not response.content
                expect_log("HEAD", "/healthz", 400, response.content)

                payload = ('{"token":"' + tokens["orchestrator"]).encode()
                with socket.create_connection(("127.0.0.1", port), timeout=10) as pending:
                    headers = (
                        "POST /demo/run HTTP/1.1\r\nHost: localhost\r\n"
                        f"Content-Length: {len(payload)}\r\nExpect: 100-continue\r\n\r\n"
                    )
                    pending.sendall(headers.encode())
                    with pending.makefile("rb") as interim:
                        assert interim.readline().split()[1] == b"100"
                        assert interim.readline() == b"\r\n"
                    pending.sendall(payload[:1])

                    process.send_signal(stop_signal)
                    wait_for_log(process, stderr, "Waiting for connections to close")
                    assert "builder-stop" not in stdout.read_text(encoding="utf-8")
                    pending.sendall(payload[1:])
                    with http.client.HTTPResponse(pending) as response:
                        response.begin()
                        body = response.read()
                        assert response.status == 400 and json.loads(body) == {"error": "body must be JSON"}
                        expect_log("POST", "/demo/run", 400, body)

            assert process.wait(timeout=10) == 0
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    output = stdout.read_text(encoding="utf-8")
    first, *requests, last = output.splitlines()
    assert first == ready
    assert last == "builder-stop"
    assert [json.loads(line) for line in requests] == (expected_logs if setting == "1" else [])
    combined = output + stderr.read_text(encoding="utf-8")
    assert all(token not in combined for token in tokens.values())
