"""(속성 ID 없음) LIVE-P617에 연결된 로컬 MCP 점검기 시험이다."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "mcp_conformance_check.py"
CHECK_IDS = {
    "initialize", "session_header", "tools_list", "tool_names", "tool_descriptions",
    "trailing_slash", "options", "head_healthz", "auth_401", "transport", "host_check",
}


def _run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=ROOT,
        capture_output=True, timeout=45, check=False,
    )


def _checks(run, *, alias):
    assert run.stderr == b""
    report = json.loads(run.stdout)
    assert report["alias"] is alias
    rows = report["checks"]
    checks = {row["id"]: row for row in rows}
    assert len(rows) == len(CHECK_IDS) == 11
    assert checks.keys() == CHECK_IDS
    assert all(row["status"] in {"PASS", "WARN", "FAIL"} for row in rows)
    assert run.returncode == int(any(row["status"] == "FAIL" for row in rows))
    return checks


def test_help_and_usage_error():
    help_run = _run("--help")
    assert help_run.returncode == 0
    assert b"Usage:" in help_run.stdout
    assert all(option in help_run.stdout for option in (b"--json", b"--alias", b"--help"))
    assert help_run.stderr == b""

    unknown = "/synthetic/path/argument"
    error_run = _run(unknown)
    assert error_run.returncode == 2
    assert error_run.stdout == b""
    assert b"Usage:" in error_run.stderr
    assert unknown.encode() not in error_run.stderr


@pytest.fixture(scope="module")
def default_run():
    return _run("--json")


def test_check_count_and_repeatability(default_run):
    for alias, options in ((False, ()), (True, ("--alias",))):
        first = _run("--json", *options) if alias else default_run
        second = _run("--json", *options)
        checks = _checks(first, alias=alias)
        assert (first.returncode, first.stdout, first.stderr) == (
            second.returncode, second.stdout, second.stderr,
        )
        assert checks["tools_list"]["count"] > 0
        for check_id in ("session_header", "tools_list", "tool_descriptions",
                         "head_healthz", "auth_401", "transport", "host_check"):
            assert checks[check_id]["status"] == "PASS", check_id
        if alias:
            assert checks["tool_names"]["status"] == "PASS"
            assert checks["tool_names"]["dots"] == 0


def test_output_omits_synthetic_tokens():
    tokens = [f"q770-synthetic-test-{index}" for index in range(5)]
    program = """
import json
import runpy
import secrets
import sys

values = iter(json.loads(sys.argv.pop(1)))
sys.argv.pop(0)
secrets.token_urlsafe = lambda size: next(values)
runpy.run_path(sys.argv[0], run_name="__main__")
"""
    for options in ((), ("--json",)):
        run = subprocess.run(
            [sys.executable, "-c", program, json.dumps(tokens), str(SCRIPT), "--alias", *options],
            cwd=ROOT, capture_output=True, timeout=45, check=False,
        )
        assert run.returncode == 0
        assert run.stderr == b""
        assert all(token.encode() not in run.stdout for token in tokens)
        assert str(ROOT).encode() not in run.stdout


class KnownCompatibilityDefect(AssertionError):
    """직접 관측한 호환 차이만 xfail로 표시한다."""


@pytest.mark.parametrize(("check_id", "observation"), [
    pytest.param(
        "initialize", {"status": "WARN", "http": 200, "server_version_present": False},
        marks=pytest.mark.xfail(strict=True, raises=KnownCompatibilityDefect,
                                reason="초기화 응답의 서버 버전이 비어 있다."),
    ),
    pytest.param(
        "tool_names", {"status": "FAIL", "invalid": 13, "dots": 13},
        marks=pytest.mark.xfail(strict=True, raises=KnownCompatibilityDefect,
                                reason="기본 도구 이름에 점이 있다."),
    ),
    pytest.param(
        "trailing_slash", {"status": "WARN", "canonical_http": 200, "slash_http": 404},
        marks=pytest.mark.xfail(strict=True, raises=KnownCompatibilityDefect,
                                reason="끝 슬래시를 붙인 초기화가 404로 끝난다."),
    ),
    pytest.param(
        "options", {"status": "WARN", "http": 401, "cors": False},
        marks=pytest.mark.xfail(strict=True, raises=KnownCompatibilityDefect,
                                reason="브라우저 OPTIONS 선요청에 CORS 허용 응답이 없다."),
    ),
])
def test_known_compatibility_defects(default_run, check_id, observation):
    row = _checks(default_run, alias=False)[check_id]
    if all(row[key] == value for key, value in observation.items()):
        raise KnownCompatibilityDefect(check_id)
    assert row["status"] == "PASS", row
