"""B3 공동 구매 분담 정산. P300, P301, P302, P303.

합성 키와 고정 시각을 쓴다. 같은 시드의 감사 루트 비교는 P302 한 건이다.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.scenario_b3_copurchase import PERSONAL_LIMITS, run_b3

CLI = Path(__file__).resolve().parents[1] / "scripts/scenario_b3_copurchase.py"
SEED = 42


def _step(result: dict, step_id: str) -> dict:
    found = [step for step in result["steps"] if step["step_id"] == step_id]
    assert len(found) == 1
    return found[0]


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = {name: value for name, value in os.environ.items()
           if not name.startswith("GATEWAY_") and name != "DEMO_MODE"}
    env["PYTHONHASHSEED"] = "42"
    return subprocess.run(
        [sys.executable, str(CLI), *args], cwd=CLI.parents[1], env=env,
        capture_output=True, text=True, encoding="utf-8", timeout=60, check=False,
    )


def test_p300_partial_release_is_unsigned_and_unpaid():
    """P300: 레인 A·B만 서명한 release는 unsigned_plan이고 그때 결제 건수는 0이다."""
    result = run_b3(SEED)
    step = _step(result, "b3.partial_release")
    assert step["decision"] == "deny"
    assert step["reason_code"] == "unsigned_plan"
    assert step["payment_count"] == 0


def test_p301_full_signature_pays_the_share_total_once():
    """P301: 세 레인이 서명한 뒤 모의 결제는 1건이고 금액은 분담 합계와 같은 정수 KRW이다."""
    result = run_b3(SEED)
    plan = result["plan"]
    assert result["pass"] is True
    assert set(plan["shares"]) == {"A", "B", "C"}
    assert isinstance(plan["item"], str) and plan["item"]
    assert plan["currency"] == "KRW"
    assert type(plan["total"]) is int
    assert plan["total"] == sum(plan["shares"].values())
    assert result["payment_count"] == 1
    assert type(result["payment_amount"]) is int
    assert result["payment_amount"] == plan["total"]
    paid = _step(result, "b3.payment")
    replay = _step(result, "b3.payment_retry")
    assert paid["reason_code"] == "ok"
    assert paid["decision"] == "allow"
    assert paid["payment_count"] == 1
    assert paid["amount"] == plan["total"]
    assert replay["reason_code"] == "idempotent_replay"
    assert replay["payment_count"] == 1


def test_p302_same_seed_repeats_the_audit_root():
    """P302: 같은 시드로 두 번 실행하면 감사 루트가 같다."""
    first = run_b3(SEED)
    second = run_b3(SEED)
    assert first["audit_root"] == second["audit_root"]
    assert first["audit_root"].startswith("sha256:")


def test_p303_personal_limit_strings_are_absent():
    """P303: 개인 한도 문자열은 공개 출력, 감사 요약, 결과 JSON에 0건이다."""
    limits = tuple(PERSONAL_LIMITS[lane] for lane in ("A", "B", "C"))
    assert len(limits) == 3 and len(set(limits)) == 3
    assert all(isinstance(limit, str) and len(limit) >= 8 for limit in limits)
    text = _cli("--seed", str(SEED))
    document = _cli("--json", "--seed", str(SEED))
    assert text.returncode == 0, text.stdout + text.stderr
    assert document.returncode == 0, document.stdout + document.stderr
    result = json.loads(document.stdout)
    summary = json.dumps(result["audit_summary"], ensure_ascii=False, sort_keys=True)
    plan_summary = json.dumps(result["plan_summary"], ensure_ascii=False, sort_keys=True)
    blobs = (text.stdout, text.stderr, document.stdout, document.stderr, summary, plan_summary)
    assert sum(blob.count(limit) for blob in blobs for limit in limits) == 0
    assert result["personal_limit_exposures"] == 0
