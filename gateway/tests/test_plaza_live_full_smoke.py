"""LIVE-P653 광장 실제 AI 전체 스모크의 보고 계약."""

from pathlib import Path
import re
import subprocess
import sys
from threading import Thread
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts import fake_openai_server as fake
from scripts import plaza_live_full_smoke as smoke

SCRIPT = ROOT / "scripts/plaza_live_full_smoke.py"


@pytest.fixture
def provider(monkeypatch):
    token = uuid4().hex
    monkeypatch.setenv(fake.KEY_ENV, token)
    monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0")
    monkeypatch.delenv("HARNESS_ALLOWED_HOSTS", raising=False)
    with fake.Server(0, "none", 0, 42, token) as server:
        assert server.server_address[0] == "127.0.0.1"
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield token
        finally:
            server.shutdown()
            worker.join()


def invoke(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, capture_output=True, text=True, timeout=90, check=False,
    )


def table_rows(output):
    return [line for line in output.splitlines() if re.match(r"^\| \d+ \|", line)]


def test_live_p653_full_table(provider, tmp_path):
    path = tmp_path / "report.md"
    result = invoke("--models", "primary,fallback", "--step-timeout", "2", "--out", str(path))
    rows = table_rows(result.stdout)
    assert result.stderr == ""
    assert result.returncode == 0
    assert result.stdout == path.read_text(encoding="utf-8")
    assert fake.NOTICE in result.stdout
    assert [int(row.split("|")[1]) for row in rows] == list(range(1, 20))
    assert all(re.search(r"\| 일치 \| .* \| 1 \| \d+\.\d{3} \|$", row) for row in rows)
    assert [int(row.split("|")[1]) for row in rows if " | 거부 " in row] == [15, 17, 18, 19]
    assert provider not in result.stdout


def test_live_p653_missing_key(monkeypatch):
    monkeypatch.delenv(fake.KEY_ENV, raising=False)
    result = invoke()
    assert (result.returncode, result.stdout, result.stderr) == (3, "", smoke.UNAVAILABLE + "\n")


def test_live_p653_masking(provider):
    shaped = ("sk" + "-") + uuid4().hex
    bearer = "Bearer " + uuid4().hex
    label = f"{provider} {shaped} {bearer}"
    labels = {1: label}
    results = {1: {"decision": "allow", "reason_code": "", "live_ai_attempts": {"count": 1}}}
    _, output = smoke.report(labels, results, {1: 0.1}, {}, provider)
    assert all(value not in output for value in (provider, shaped, bearer))
    assert output.count("[마스킹]") == 3
    invalid = invoke("--step-timeout", shaped)
    assert invalid.returncode == 2
    assert shaped not in invalid.stdout + invalid.stderr


def test_live_p653_loopback():
    with smoke.local_harness() as (base, _):
        assert base.startswith("http://127.0.0.1:")
        port = int(base.rsplit(":", 1)[-1])
        listeners = Path("/proc/net/tcp").read_text().splitlines()[1:]
        bound = [
            entry.split()[1].split(":")[0]
            for entry in listeners
            if entry.split()[3] == "0A" and int(entry.split()[1].split(":")[1], 16) == port
        ]
        assert bound == ["0100007F"]


def test_live_p653_provider_failure_continues(provider, monkeypatch):
    original = fake.response_for

    def fail_stage(fault, request, seed, key):
        if " 16단계" in request["messages"][0]["content"]:
            return 503, fake.SERVER_ERROR
        return original(fault, request, seed, key)

    monkeypatch.setattr(fake, "response_for", fail_stage)
    result = invoke("--models", "primary,fallback", "--step-timeout", "2")
    rows = table_rows(result.stdout)
    assert result.returncode == 1
    assert result.stderr == ""
    assert len(rows) == 19
    assert " | 확인 불가 | 실패(제공자 오류) | 4 | " in rows[15]
    assert "missing_step_prerequisite" in rows[16]
    assert "거부 (not_owner)" in rows[-1]


def test_live_p653_unexpected_allow():
    labels = {15: "서명 누락"}
    results = {15: {"decision": "allow", "reason_code": "", "live_ai_attempts": {"count": 1}}}
    code, output = smoke.report(labels, results, {15: 0.1}, {}, uuid4().hex)
    assert code == 4
    assert " | 허용 | " in output
