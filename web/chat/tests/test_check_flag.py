"""LIVE-P543 채팅 서버 자체 점검의 결과와 재현성을 확인한다."""

import os
import re
import socket
import subprocess
import sys
from pathlib import Path

_SERVER = Path(__file__).resolve().parents[1] / "server.py"


def _check(**settings):
    env = os.environ.copy()
    for key in ("CHAT_PORT", "CHAT_ALLOWED_HOSTS", "MESH_BUNDLE"):
        env.pop(key, None)
    env.update(settings)
    return subprocess.run(
        [sys.executable, str(_SERVER), "--check"],
        env=env,
        capture_output=True,
        timeout=15,
    )


def test_live_p543_check_output_is_reproducible():
    first = _check()
    second = _check()

    assert first.returncode == second.returncode == 0
    assert re.fullmatch(
        rb"GET / 200 [1-9][0-9]* bytes\nGET /api/health 200 11 bytes\n",
        first.stdout,
    )
    assert first.stdout == second.stdout
    assert first.stderr == second.stderr == b""


def test_live_p543_check_fails_for_non_200():
    result = _check(CHAT_ALLOWED_HOSTS="chat.example")

    assert result.returncode == 1
    assert result.stdout == b"GET / 400 24 bytes\nGET /api/health 400 24 bytes\n"
    assert result.stderr == b""


def test_live_p543_check_fails_for_occupied_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        result = _check(CHAT_PORT=str(listener.getsockname()[1]))

    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr == "--check: 포트 사용 중\n".encode()
