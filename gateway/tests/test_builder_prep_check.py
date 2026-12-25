"""(속성 ID 없음) 빌더 배포 준비 점검의 명령과 출력 계약을 확인한다."""

import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]


def invoke(*args, env=None):
    return subprocess.run(
        [sys.executable, "scripts/builder_prep_check.py", *args],
        cwd=ROOT, env=env, capture_output=True, timeout=90,
    )


def test_builder_prep_help_and_usage_error():
    help_result = invoke("--help")
    assert help_result.returncode == 0
    assert help_result.stdout.startswith(b"Usage: ")
    assert b"--json" in help_result.stdout
    assert help_result.stderr == b""

    invalid = b"unexpected-q761-argument"
    error_result = invoke(invalid.decode())
    assert error_result.returncode == 2
    assert error_result.stdout == b""
    assert error_result.stderr.startswith(b"Usage: ")
    assert invalid not in error_result.stderr


def test_builder_prep_reproducible_output():
    sentinels = {
        "GATEWAY_CONNECTION_TOKEN": "q761-inherited-token-sentinel",
        "GATEWAY_SQLITE_PATH": "/q761-inherited-sqlite-sentinel",
        "BUILDER_PORT": "q761-inherited-port-sentinel",
        "HTTP_PROXY": "http://q761-inherited-proxy-sentinel.invalid:1",
    }
    env = {**os.environ, **sentinels}
    first = invoke("--json", env=env)
    second = invoke("--json", env=env)
    assert first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == b""
    assert first.stdout == second.stdout
    for value in sentinels.values():
        assert value.encode() not in first.stdout
    assert str(ROOT).encode() not in first.stdout
    report = json.loads(first.stdout)
    assert report["ok"] is True
    assert report["summary"] == {"passed": 12, "failed": 0}
    assert [check["name"] for check in report["checks"]] == [
        "environment", "startup", "demo-start", "demo-health",
        "demo-endpoints", "demo-replay", "demo-stop", "mcp-start",
        "mcp-health", "mcp-endpoints", "mcp-initialize", "mcp-stop",
    ]
    assert all(check["ok"] is True for check in report["checks"])
