"""M8 모의 카카오 채널의 수신, 연결 범위, 감사 루트를 검사한다."""

import json
import subprocess
import sys
from pathlib import Path

from mesh.scenarios import b5_notice


def test_live_p341_p342_p344_p345_kakao_notice(tmp_path: Path, monkeypatch) -> None:
    """LIVE-P341, LIVE-P342, LIVE-P344, LIVE-P345."""
    gateway_script = tmp_path / "observe_notice.py"
    gateway_script.write_text(
        f"""
import runpy
import sys
from unittest.mock import patch

import httpx

connections = []
requests = []
client_send = httpx.Client.send

def observe(event, args):
    if event == "socket.connect":
        host, port = args[1]
        assert host == "127.0.0.1" and port > 0
        connections.append((host, port))

def record(client, request, *args, **kwargs):
    response = client_send(client, request, *args, **kwargs)
    assert request.url.path == "/v1/channel/messages"
    assert request.headers["Authorization"].startswith("Bearer ")
    count = len(response.json()["messages"]) if request.method == "GET" else None
    requests.append((request.method, count))
    return response

sys.addaudithook(observe)
scenario = runpy.run_path({str(b5_notice.NOTICE_SCRIPT)!r})
assert "gateway.kakao_mock.server" not in sys.modules
with patch.object(httpx.Client, "send", record):
    status = scenario["main"]()
assert "gateway.kakao_mock.server" in sys.modules
assert len(set(connections)) == 1
assert requests == [("GET", 0), ("GET", 0), ("GET", 0), ("POST", None), ("GET", 1)]
raise SystemExit(status)
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(b5_notice, "NOTICE_SCRIPT", gateway_script)
    roots = []
    for name in ("first", "second"):
        run_dir = tmp_path / name
        assert b5_notice.main(["--dir", str(run_dir), "--channel", "mock-kakao"]) == 0
        doc = json.loads((run_dir / "mesh-run-m8-kakao.json").read_bytes())
        assert not (run_dir / "mesh-run-m8.json").exists()
        assert doc["gateway"]["channel"] == "mock-kakao"
        assert doc["checks"]["kakao_mock_calls"] == 1
        assert doc["checks"]["live_sends"] == 0
        message, = doc["gateway"]["kakao_messages"]
        entry, = doc["shared_entries"]
        assert entry["key"] == b5_notice.KEY
        assert message["text"] == entry["text"]
        assert message["room"] == doc["gateway"]["allowed_room"]
        assert [(step["reason_code"], step["message_count"]) for step in doc["steps"][4:7]] == [
            ("args_not_in_plan", 0),
            ("body_mismatch", 0),
            ("pending_owner_approval", 0),
        ]
        roots.append((
            [(node["id"], node["audit_root"]) for node in doc["nodes"]],
            doc["checks"]["gateway_audit_root"],
        ))
    assert roots[0] == roots[1]


def test_live_p343_rejects_non_loopback_before_bind() -> None:
    """LIVE-P343."""
    program = """
import runpy
import sys

def observe(event, args):
    assert event != "socket.bind", args[1]

sys.addaudithook(observe)
scenario = runpy.run_path(sys.argv[1])
try:
    with scenario["_kakao_channel"]("0.0.0.0"):
        raise AssertionError("server started")
except ValueError as exc:
    assert str(exc) == "bind host must be 127.0.0.1"
"""
    subprocess.run(
        [sys.executable, "-c", program, str(b5_notice.NOTICE_SCRIPT)],
        cwd=b5_notice.REPO, env=b5_notice.child_env(), timeout=30, check=True,
    )
