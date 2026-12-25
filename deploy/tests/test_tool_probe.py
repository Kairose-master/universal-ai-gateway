import json
import os
import socket
import subprocess
import sys

from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS
from deploy.local_support import write_token_table
from deploy.mesh_tools import DEMO_MESSAGES, MESH_TOOL_NAMES
from deploy.tests.test_builder_request_log import ROOT, wait_for_log
from deploy.tool_probe import ACK, CALENDAR, INBOX, SEND, TOOL_NAMES


def test_live_p771_authenticated_probe(tmp_path):
    """LIVE-P771. 합성 토큰으로 공식 이름과 별칭의 도구 판정 및 세션 정리를 재현한다."""
    assert TOOL_NAMES == (TOOL_SPECS.keys() - LIVE_ONLY_TOOLS) | set(MESH_TOOL_NAMES)
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)
    tokens = json.loads(token_path.read_text())
    expected = {
        **{f"{session}.{step}": (status, None)
           for session in ("calendar", "inbox", "send")
           for step, status in (("initialize", 200), ("notifications/initialized", 202))},
        "tools/list": (200, None),
        CALENDAR: (200, "ok"),
        f"{SEND}.tainted": (403, "no_write_down"),
        INBOX: (200, "ok"),
        ACK: (200, "ok"),
        f"{ACK}.repeat": (200, "duplicate"),
        SEND: (200, "ok"),
        **{f"session.{number}.delete": (200, None) for number in range(1, 4)},
    }
    reports = []
    for alias in (False, True):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        env = {
            "PYTHONPATH": os.pathsep.join((str(ROOT / "gateway"), str(ROOT))),
            "DEMO_MODE": "1",
            "BUILDER_SURFACE": "mcp",
            "GATEWAY_SCENARIO": "S1",
            "GATEWAY_MCP_HTTP_HOST": "127.0.0.1",
            "GATEWAY_CONNECTION_TOKEN": str(token_path),
            "GATEWAY_SQLITE_PATH": str(tmp_path / f"gateway-{alias}.sqlite3"),
            "BUILDER_PORT": str(port),
            "BUILDER_TOOL_NAME_ALIAS": str(int(alias)),
            "BUILDER_SESSION_ISOLATION": "1",
        }
        log_path = tmp_path / f"builder-{alias}.log"
        with log_path.open("w") as log, subprocess.Popen(
            [sys.executable, "-m", "deploy.builder_app"], cwd=ROOT, env=env,
            stdout=log, stderr=subprocess.STDOUT,
        ) as server:
            try:
                wait_for_log(server, log_path, f"builder-ready mode=demo port={port} ")
                command = [sys.executable, "-m", "deploy.tool_probe", "--json",
                           "--base", f"http://127.0.0.1:{port}"]
                if alias:
                    command.append("--alias")
                actor = "owner-B" if alias else "owner-A"
                result = subprocess.run(
                    command, cwd=ROOT, env={"BUILDER_PROBE_TOKEN": tokens[actor]},
                    capture_output=True, text=True, timeout=30,
                )
                output = result.stdout + result.stderr
                assert all(token not in output and json.dumps(token)[1:-1] not in output
                           for token in tokens.values()), "점검 출력에 토큰이 있다."
                assert all(message[-1] not in output and json.dumps(message[-1])[1:-1] not in output
                           for message in DEMO_MESSAGES), "점검 출력에 메시지 본문이 있다."
                assert result.returncode == 0, output
                report = json.loads(result.stdout)
                assert report["ok"] and report["summary"] == {"passed": len(expected), "failed": 0}
                assert all(check["ok"] for check in report["checks"])
                assert {check["name"]: (check["status"], check["reason_code"])
                        for check in report["checks"]} == expected
                reports.append(result.stdout)
            finally:
                if server.poll() is None:
                    server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
                    raise
        assert server.returncode == 0
    assert reports[0] == reports[1]
