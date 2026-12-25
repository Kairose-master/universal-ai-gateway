import subprocess
import sys
from pathlib import Path

VIEW = Path(__file__).resolve().parents[1]


def test_live_p541_check_flag(tmp_path, monkeypatch):
    """LIVE-P541."""
    monkeypatch.delenv("MESH_MAP_ALLOWED_HOSTS", raising=False)
    state = tmp_path / "state.json"
    data = (VIEW / "fixtures" / "m2-state.json").read_bytes()
    state.write_bytes(data)
    command = [sys.executable, str(VIEW / "server.py"), "--check", "--state", str(state)]

    first, second = [subprocess.run(command, capture_output=True, timeout=15) for _ in range(2)]
    assert first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == b""
    html_size = len((VIEW / "static" / "index.html").read_bytes())
    assert first.stdout == second.stdout == f"GET / 200 {html_size}\nGET /api/state 200 {len(data)}\n".encode()

    for invalid in ("{", "{}"):
        state.write_text(invalid, encoding="utf-8")
        bad = subprocess.run(command, capture_output=True, timeout=15)
        assert bad.returncode == 1
        assert bad.stdout == f"GET / 200 {html_size}\nGET /api/state 400 25\n".encode()
        assert bad.stderr == b""
