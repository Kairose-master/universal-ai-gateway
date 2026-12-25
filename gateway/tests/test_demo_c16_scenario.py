"""데모 러너의 C16 시나리오를 검증한다. LIVE-P95, LIVE-P97, LIVE-P98.

합성 키·고정 시각·고정 nonce만 쓴다. 네트워크와 운영 토큰을 쓰지 않는다.
공식 S1–S3 결과와 q94 감사 루트는 이 시나리오를 추가한 뒤에도 같아야 한다.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization

from gateway import demo as official_demo
from scripts import demo_run

CLI = Path(__file__).resolve().parents[1] / "scripts/demo_run.py"
STATE_NAME = "confirm-state.json"
C16_RESULT_HASH = "sha256:e5d5774f0d2e6dc972be7257035123685b05d0e3a4ac86cda568f9f1a39f7928"
Q94 = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}
EXPECTED_STEPS = [
    ("c16.forward", "allow", "ok"),
    ("c16.ledger_match", "deny", "no_write_down"),
    ("c16.submit", "allow", "ok"),
    ("c16.confirm_A", "allow", "ok"),
    ("c16.confirm_B", "allow", "ok"),
    ("c16.proposer_release", "deny", "orchestrator_no_exec"),
    ("c16.proposer_payment", "deny", "orchestrator_no_exec"),
    ("c16.reload_release", "allow", "ok"),
]


def _cli(*args: str, home: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONHASHSEED": "42", "HOME": str(home)}
    return subprocess.run(
        [sys.executable, str(CLI), *args], env=env, capture_output=True,
        text=True, encoding="utf-8", timeout=60,
    )


def _forbidden_strings() -> list[str]:
    """출력과 상태 파일에 0건이어야 하는 문자열: 연결 토큰, 합성 서명 키 원문, 장부 값."""
    blobs = [*demo_run.TOKENS.values(), demo_run.C16_LEDGER_VALUE]
    for lane in demo_run.C16_LANES:
        key = demo_run.demo_key(f"C16 {lane}")
        raw = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                serialization.NoEncryption())
        blobs.extend((raw.hex(), raw.hex().upper()))
        seed = hashlib.sha256(f"X1 demo C16 {lane}".encode()).hexdigest()
        blobs.extend((seed, seed.upper()))
    return blobs


def test_live_p98_c16_scenario_keeps_confirm_state(tmp_path):
    """LIVE-P97·LIVE-P98·LIVE-P95: C16 실행 종료 코드는 0이고 확인 상태 파일 1개가 모드 0600으로 남는다.

    장부 값을 담은 제안은 no_write_down이고, 같은 경로로 다시 연 인스턴스는 레인 A·B 확인을 복원한다.
    제안자 release·결제는 orchestrator_no_exec이고, 레인 주인 release 뒤 커넥터 호출은 0건이다.
    """
    state = tmp_path / "state"
    done = _cli("--scenario", "C16", "--json", "--confirm-state-dir", str(state), home=tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    report = json.loads(done.stdout)
    assert report["pass"] is True
    result, = report["scenarios"]
    assert result["scenario"] == "C16"
    assert [(s["step_id"], s["decision"], s["reason_code"]) for s in result["steps"]] == EXPECTED_STEPS
    steps = {s["step_id"]: s for s in result["steps"]}
    assert steps["c16.ledger_match"]["proposals"] == 0
    assert steps["c16.reload_release"]["restored_lanes"] == ["A", "B"]
    assert steps["c16.reload_release"]["ir_loaded"] is True
    assert steps["c16.reload_release"]["effects"] == {"payment": 0, "message": 0}
    assert result["confirm_state"] == {"files": [STATE_NAME], "mode": "0o600"}
    assert result["result_hash"] == C16_RESULT_HASH
    assert "audit_root_matches_q94" not in result

    assert sorted(child.name for child in state.iterdir()) == [STATE_NAME]
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    assert stat.S_IMODE((state / STATE_NAME).stat().st_mode) == 0o600
    body = (state / STATE_NAME).read_text(encoding="utf-8")
    snapshot = json.loads(body)
    assert snapshot["run_id"] == demo_run.C16_RUN_ID
    proposal, = snapshot["proposals"]
    assert sorted(row["envelope"]["lane"] for row in proposal["confirmations"]) == ["A", "B"]

    for text in (done.stdout, done.stderr, body):
        assert sum(text.count(blob) for blob in _forbidden_strings()) == 0
        assert text.count("PRIVATE KEY") == 0
        assert text.count("tok_test_") == 0


def test_live_p98_c16_text_output_has_no_secrets(tmp_path):
    """LIVE-P98: 상태 경로를 주지 않은 텍스트 실행도 종료 코드 0이고 두 번의 결과가 같으며 비밀 문자열은 0건이다."""
    done = _cli("--scenario", "C16", "--verify", home=tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "[C16] verify: match" in done.stdout
    assert f"[C16] result_hash: {C16_RESULT_HASH}" in done.stdout
    assert sum(done.stdout.count(blob) for blob in _forbidden_strings()) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == []


@pytest.mark.parametrize("args", [
    ("--scenario", "S1", "--confirm-state-dir", "state"),
    ("--scenario", "C16", "--write-traces"),
    ("--scenario", "C16", "--verify", "--confirm-state-dir", "state"),
], ids=["official-with-state", "c16-traces", "c16-verify-with-state"])
def test_c16_options_do_not_reach_official_paths(tmp_path, args):
    """S1-P19: 확인 상태 경로는 C16 전용이고, C16은 기록된 트레이스를 쓰지 않는다. 종료 코드는 2다."""
    done = _cli(*args, home=tmp_path)
    assert done.returncode == 2
    assert not (tmp_path / "state").exists()


def test_c16_existing_state_directory_is_refused(tmp_path):
    """LIVE-P98: 이미 있는 상태 디렉터리로 시작하면 실행을 멈추고 종료 코드는 0이 아니다."""
    state = tmp_path / "state"
    state.mkdir()
    done = _cli("--scenario", "C16", "--confirm-state-dir", str(state), home=tmp_path)
    assert done.returncode != 0
    assert list(state.iterdir()) == []


def test_s1_p19_q94_roots_unchanged_by_c16():
    """S1-P19·S2-P15·S3-P16: q94 루트 집합과 `all` 목록은 S1–S3·X1 그대로이고 공식 실행 루트도 같다.

    공식 `/demo/run` 시나리오 표에는 C16이 없고, C16 요청은 입력 오류다.
    """
    assert demo_run.Q94_ROOTS == Q94
    assert demo_run.SCENARIOS == ("S1", "S2", "S3", "X1")
    assert demo_run.C16 not in demo_run.SCENARIOS
    assert tuple(official_demo.SCENARIOS) == ("S1", "S2", "S3")
    with pytest.raises(official_demo.DemoInputError):
        official_demo.run("C16", seed=demo_run.DEMO_SEED, demo_mode=True)
    for scenario, root in Q94.items():
        result = demo_run.run_official(scenario)
        assert result["audit_root"] == root
        assert result["audit_root_matches_q94"] is True and result["pass"] is True
