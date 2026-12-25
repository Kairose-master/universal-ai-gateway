import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import ProxyHandler, build_opener

import pytest

from deploy.local_support import write_token_table


@pytest.mark.parametrize(("surface", "endpoints"), [("mcp", 3), ("demo", 5)])
def test_live_p536_builder_ready_log(tmp_path, surface, endpoints):
    root = Path(__file__).resolve().parents[2]
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    tokens = json.loads(token_path.read_text(encoding="utf-8"))
    sqlite_path = tmp_path / "gateway.sqlite3"
    env_marker = "synthetic-builder-environment-marker"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    env = {
        "PYTHONPATH": str(root / "gateway"),
        "DEMO_MODE": "1",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": str(token_path),
        "GATEWAY_SQLITE_PATH": str(sqlite_path),
        "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
        "BUILDER_MCP_SERVER_NAME": env_marker,
        "BUILDER_SURFACE": surface,
        "BUILDER_PORT": str(port),
    }
    stdout_path = tmp_path / "stdout.log"
    stderr_path = tmp_path / "stderr.log"
    with stdout_path.open("w") as stdout, stderr_path.open("w") as stderr:
        process = subprocess.Popen(
            [sys.executable, "-m", "deploy.builder_app"],
            cwd=root,
            env=env,
            stdout=stdout,
            stderr=stderr,
            text=True,
        )
        try:
            deadline = time.monotonic() + 30
            while "builder-ready" not in stdout_path.read_text(encoding="utf-8"):
                assert process.poll() is None, stderr_path.read_text(encoding="utf-8")
                assert time.monotonic() < deadline, "builder-ready 로그 대기 시간이 지났다."
                time.sleep(0.05)

            opener = build_opener(ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/healthz", timeout=2) as response:
                assert response.status == 200
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

    stdout = stdout_path.read_text(encoding="utf-8")
    stderr = stderr_path.read_text(encoding="utf-8")
    ready_lines = [line for line in stdout.splitlines() if "builder-ready" in line]
    assert ready_lines == [f"builder-ready mode=demo port={port} endpoints={endpoints}"]
    assert "builder-ready" not in stderr
    for value in (*tokens.values(), str(token_path), str(sqlite_path), env_marker):
        assert value not in stdout + stderr
