"""LIVE-P539의 SDK 예제 명령줄 계약을 확인한다."""

import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SCRIPTS = sorted(EXAMPLES.glob("*.py"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda script: script.name)
def test_live_p539_example_help(script, tmp_path):
    result = subprocess.run(
        [sys.executable, "-S", str(script), "--help"],
        cwd=tmp_path,
        env={"HOME": str(tmp_path), "LANG": "C.UTF-8"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )

    assert result.returncode == 0
    assert result.stdout.startswith(f"Usage: python {script.name}\n")
    assert result.stderr == ""
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda script: script.name)
def test_live_p539_example_without_server_or_keys(script, tmp_path):
    result = subprocess.run(
        [sys.executable, "-B", str(script)],
        cwd=tmp_path,
        env={"HOME": str(tmp_path), "LANG": "C.UTF-8"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )

    if script.name == "mcp_stdio_server.py":
        assert result.returncode != 0
        assert result.stdout == ""
        assert result.stderr.splitlines() == [
            "표준 입력이 닫힐 때까지 MCP 요청을 받지 못했다.",
            "조치로 MCP 클라이언트에 이 서버 명령을 등록한 뒤 연결한다.",
        ]
    else:
        assert result.returncode == 0
        assert result.stderr == ""
        assert '"decision":"pending"' in result.stdout
