import json
import subprocess
import sys

from .test_host_network import recording  # noqa: F401
from .test_view import VIEW, server


def test_live_p541_check_flag(tmp_path, monkeypatch, recording):
    """LIVE-P541."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    result = tmp_path / "result.json"
    result.write_text(json.dumps(recording), encoding="utf-8")
    command = [sys.executable, str(VIEW / "server.py"), "--check", "--result", str(result)]

    first, second = [subprocess.run(command, capture_output=True, timeout=15) for _ in range(2)]
    assert first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == b""
    size = len(server.render(result))
    assert first.stdout == second.stdout == f"GET / 200 {size}\n".encode()

    result.write_text("{", encoding="utf-8")
    bad = subprocess.run(command, capture_output=True, timeout=15)
    assert bad.returncode == 1
    assert bad.stdout == b""
    assert bad.stderr == "실행 기록 또는 루프백 바인딩을 확인한다.\n".encode()
