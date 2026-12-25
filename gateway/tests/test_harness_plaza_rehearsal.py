"""(속성 ID 없음) LIVE-P603에 연결된 리허설 명령의 계약을 확인한다."""

import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "scripts/harness_plaza_rehearsal.py", *args],
        cwd=ROOT, capture_output=True, timeout=240, check=False,
    )


def test_live_p603_help():
    result = run_cli("--help")
    assert result.returncode == 0
    assert b"usage:" in result.stdout.lower()
    assert b"--runs" in result.stdout and b"--json" in result.stdout


@pytest.mark.parametrize("args", [("--runs", "0"), ("--runs", "6"), ("--runs", "x"), ("--unknown",)])
def test_live_p603_usage_error(args):
    result = run_cli(*args)
    assert result.returncode == 2
    assert b"usage:" in result.stderr.lower()


def test_live_p603_rehearsal_reproducible():
    result = run_cli("--runs", "2", "--json")
    assert result.returncode == 0, result.stdout.decode()
    assert not result.stderr
    output = json.loads(result.stdout)
    assert output["ok"] is True
    assert output["reproduction"] == "재현: 일치"
    assert output["changed_steps"] == []
    first, second = output["runs"]
    assert [stage["step"] for stage in first] == [f"H-{n}" for n in range(9)]
    assert first == second
    assert all(stage["verdict"] == "통과" for stage in first)
    assert first[5]["node_http"] == [403]
    assert first[5]["reason"] == "missing_owner_signature"
    assert first[6]["node_http"] == [403, 403]
    assert first[6]["reason"] == "no_write_down"
    assert first[7]["links"] > 0

    # 고정된 출력 스키마와 값 형태로 경로, 원문, 시각 및 서명값이 없음을 확인한다.
    assert set(output) == {"ok", "runs", "changed_steps", "reproduction"}
    for stage in first:
        keys = {"step", "http", "node_http", "status", "verdict", "reason"}
        assert set(stage) == (keys | {"links"} if stage["step"] == "H-7" else keys)
        assert stage["status"] in {"blocked", "ready", "waiting_confirm", "done"}
        assert stage["reason"] in {
            "ok", "pending_owner_approval", "not_your_confirmation",
            "missing_owner_signature", "no_write_down",
        }
        assert all(type(code) is int and 100 <= code <= 599
                   for code in stage["http"] + stage["node_http"])
    assert not re.search(rb'[/\\]|\d{2}:\d{2}:\d{2}|[a-zA-Z0-9_-]{43,}', result.stdout)
