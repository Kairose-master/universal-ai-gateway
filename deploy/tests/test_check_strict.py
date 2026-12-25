import socket
import subprocess
import sys
from pathlib import Path

import pytest

from deploy.local_support import write_token_table


DEPLOY = Path(__file__).resolve().parents[1]
MISSING = (
    "토큰 표 파일을 찾을 수 없다.\n"
    "GATEWAY_CONNECTION_TOKEN에 접근 가능한 토큰 표 파일 경로를 지정한다.\n"
).encode()
PERMISSIONS = (
    "토큰 표 파일에 소유자 외 읽기·쓰기 권한이 설정되어 있다.\n"
    "토큰 표 파일에 chmod 600을 적용한다.\n"
).encode()


@pytest.mark.parametrize(
    ("script", "success_stdout"),
    [
        ("env_check.py", b""),
        ("startup_check.py", b"OK python\nOK imports\nOK data_directory\nOK port\n"),
    ],
)
@pytest.mark.parametrize(
    ("strict", "mode", "expected_code", "expected_stderr"),
    [
        (False, None, 0, b""),
        (True, 0o600, 0, b""),
        (True, None, 1, MISSING),
        (True, 0o644, 1, PERMISSIONS),
    ],
    ids=["default", "strict-valid", "strict-missing", "strict-permissions"],
)
def test_live_p535_check_strict(
    tmp_path, script, success_stdout, strict, mode, expected_code, expected_stderr
):
    token_table = tmp_path / "tokens.json"
    if mode is not None:
        write_token_table(token_table)
        token_table.chmod(mode)

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    command = [sys.executable, "-B", str(DEPLOY / script)]
    if strict:
        command.append("--strict")
    environ = {
        "DEMO_MODE": "1",
        "GATEWAY_CONNECTION_TOKEN": str(token_table),
        "GATEWAY_SQLITE_PATH": str(tmp_path / "gateway.sqlite3"),
        "BUILDER_PORT": str(port),
        "PYTHONIOENCODING": "utf-8",
    }
    expected_stdout = success_stdout if expected_code == 0 else b""
    for _ in range(2):
        result = subprocess.run(command, env=environ, capture_output=True, timeout=30)
        assert (result.returncode, result.stdout, result.stderr) == (
            expected_code,
            expected_stdout,
            expected_stderr,
        )
