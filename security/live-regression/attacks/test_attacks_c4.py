"""C4 읽기·쓰기 세션 분리 설계 검토용 시험(Kakao_보안검증, 2026-12-02).

실행: 이 파일을 gateway/tests/live/ 에 복사한 뒤 돌린다.
  python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks_c4.py

열린 조건은 F-R2 형식이다. 재현 시험은 수정 전 동작을 고정하고, 기대 시험은
xfail(strict=True, raises=AssertionError)을 단 뒤 올바른 수정에서 XPASS가 나게 한다.
이미 구현된 속성의 시험(a2~a12, b1)은 기대를 바로 단언한다.
"""
import copy
import threading

import pytest

from gateway.live_summary_view import render_plan_summary
from gateway.plan_summary import summarize, task_line
from gateway.types import IntegLevel, ReasonCode as R

from .test_generic_path_p0 import (
    PAY, OWNER_KEY, OWNER_PUB, _core_bundle, _envelope, _gw, _ir, LIVE_OWNER_PUBKEYS, _load,  # noqa: F401
    _owner_approval, _pay_with_owner_approval, _signed_load, _tok,
)
from .test_c4_session_split import QUOTE_ARGS, SPLIT_IR


def _split_const_pay():
    ir = _ir(SPLIT_IR)
    next(n for n in ir["nodes"] if n["id"] == "PAY")["args"] = dict(PAY)
    return ir


def test_a1_html_signing_view_shows_session_and_warning():
    """C1 기대(수정 후). 서명 HTML의 단계 행에 세션 배지가 있고, 분리 IR이면 완화 경고가 보인다."""
    ir = _ir(SPLIT_IR)
    html = render_plan_summary(ir)
    assert "세션 read" in html and "세션 write" in html
    assert "읽기 세션이 읽은 외부 값은 쓰기 세션 판정에 반영되지 않습니다" in html
    assert "읽기 뒤 상수 인자 T2가 오너 승인으로 실행될 수 있습니다" in html
    rows = [r for r in summarize(ir)["nodes"] if r["kind"] == "userTask"]
    assert any("세션 read" in task_line(r) for r in rows)


def test_a2_downgrade_by_stripping_session_needs_new_signature():
    ir = _split_const_pay()
    stripped = copy.deepcopy(ir)
    for n in stripped["nodes"]:
        n.pop("session", None)
    gw = _gw()
    env, sig = _envelope(gw, ir)                    # 분리 IR의 봉투
    assert _load(gw, stripped, _core_bundle(ir), env, sig) in (R.PLAN_ENVELOPE_INVALID.value, R.BAD_SIGNATURE.value)
    gw = _gw()
    env2, sig2 = _envelope(gw, stripped)            # 봉투만 새로, 코어 서명은 분리 IR 것
    assert _load(gw, stripped, _core_bundle(ir), env2, sig2) == R.BAD_SIGNATURE.value
    assert gw.ir is None


def test_a3_flip_session_in_signed_ir_rejected():
    ir = _split_const_pay()
    flipped = copy.deepcopy(ir)
    next(n for n in flipped["nodes"] if n["id"] == "PAY")["session"] = "read"
    gw = _gw()
    env, sig = _envelope(gw, ir)
    assert _load(gw, flipped, _core_bundle(ir), env, sig) == R.SCHEMA_VIOLATION.value
    t0flip = copy.deepcopy(ir)
    next(n for n in t0flip["nodes"] if n["id"] == "QUOTE")["session"] = "write"
    gw = _gw()
    env, sig = _envelope(gw, ir)
    assert _load(gw, t0flip, _core_bundle(ir), env, sig) == R.SCHEMA_VIOLATION.value


@pytest.mark.parametrize("val", [None, ["read"], {"a": 1}, True, "READ", "read ", "rea\u200bd"])
def test_a4_odd_session_values_are_schema_violation(val):
    from gateway.live_plan import validate_live_ir
    ir = _split_const_pay()
    next(n for n in ir["nodes"] if n["id"] == "QUOTE")["session"] = val
    assert validate_live_ir(ir) is R.SCHEMA_VIOLATION


def test_a5_proposal_integ_is_not_consumed_by_load():
    """P61-3의 합산 taint는 proposals에 기록만 된다. 적재 경로는 읽지 않는다."""
    import pathlib, re
    root = pathlib.Path(__file__).resolve().parents[2] / "gateway"
    users = [p.name for p in root.glob("*.py") if re.search(r"\.proposals\b", p.read_text("utf-8"))]
    assert sorted(users) == ["enforce.py"]
    src = (root / "enforce.py").read_text("utf-8")
    assert len(re.findall(r"\.proposals\b", src)) == 2     # 선언 1 + 기록 1, 읽는 줄 0


def test_a6_audit_hides_read_taint_on_write_calls():
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    assert _pay_with_owner_approval(gw).reason is R.OK
    rows = [(r["tool"], r["reason_code"], (r["session_taint"] or {}).get("integ")) for r in gw.audit.records
            if r["tool"] in ("gw.browser.act", "gw.payment.create")]
    print(rows)
    assert rows[0] == ("gw.browser.act", "ok", "LOW")
    assert all(r[2] == "HIGH" for r in rows[1:])             # 쓰기 호출 감사에는 읽기 LOW가 보이지 않는다
    assert "session" not in gw.audit.records[0]


def test_a6_audit_write_records_carry_session_field():
    """F3 기대(수정 후). 쓰기 호출의 성공 감사에 session=write가 있고, 그 밖의 레코드에는 필드가 없다."""
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    assert _pay_with_owner_approval(gw).reason is R.OK
    pay_rows = [r for r in gw.audit.records if r["tool"] == "gw.payment.create"]
    assert pay_rows and all(r.get("session") == "write" for r in pay_rows)
    assert all("session" not in r for r in gw.audit.records if r["tool"] != "gw.payment.create")


def test_a7_scope_reset_after_connector_exception():
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    first = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    assert first.reason is R.PENDING_OWNER_APPROVAL
    pending = next(iter(gw.approvals.pending._items.values()))
    assert gw.grant(_tok(), _owner_approval(gw, pending.action_hash)).reason is R.OK
    gw.connectors.payment.execute = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    with pytest.raises(RuntimeError):
        gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k-pay")
    assert gw._scope is None
    # 예외 뒤 승인 제출·제안은 합산 taint를 본다
    assert gw.actor_taint("owner-A").integ is IntegLevel.LOW
    assert gw.propose_plan(_tok(), _split_const_pay()).data["integ"] == "LOW"


def test_a8_idempotency_key_shared_across_sessions_conflicts():
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS,
                   idempotency_key="K").reason is R.OK
    out = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="K")
    assert out.reason is R.IDEMPOTENCY_CONFLICT
    assert out.data in (None, {}) or "amount" not in out.data


def test_a9_threads_do_not_leak_scope():
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    errs = []

    def hammer(tool, tid, args):
        for i in range(30):
            try:
                gw.call(_tok(), tool, transition_id=tid, args=args, idempotency_key=f"{tid}-{i}")
            except Exception as exc:  # noqa: BLE001
                errs.append(exc)
    ts = [threading.Thread(target=hammer, args=("gw.browser.act", "QUOTE", QUOTE_ARGS)),
          threading.Thread(target=hammer, args=("gw.payment.create", "PAY", PAY)),
          threading.Thread(target=hammer, args=("gw.message.send", "MSG", {"recipient": "mock-room-A"}))]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errs and gw._scope is None
    assert gw.session_taint("owner-A", "write").integ is IntegLevel.HIGH
    assert "owner-A" not in gw.taints or gw.taints["owner-A"].integ is IntegLevel.HIGH  # 분리 런에서 단일 taint는 쓰이지 않는다


def test_a10_unresolved_node_uses_single_taint_and_denies():
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    for tid in ("NOPE", None):
        out = gw.call(_tok(), "gw.payment.create", transition_id=tid, args=PAY, idempotency_key=f"x-{tid}")
        assert out.reason in (R.TRANSITION_NOT_IN_PLAN, R.PENDING_OWNER_APPROVAL, R.LANE_MISMATCH,
                              R.TRANSITION_NOT_ENABLED, R.ARGS_NOT_IN_PLAN), (tid, out.reason)
    assert gw.connectors.payment.count == 0


def test_a11_constant_t2_after_read_passes_with_owner_approval_only():
    """설계가 의도한 완화. 읽기 LOW 뒤에도 상수 T2가 오너 승인으로 실행된다. 승인 없이는 실행되지 않는다."""
    gw = _gw()
    assert _signed_load(gw, _split_const_pay()) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    first = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k")
    assert first.reason is R.PENDING_OWNER_APPROVAL and gw.connectors.payment.count == 0


def test_a12_downgraded_ir_keeps_low_integrity_t2():
    """session을 뺀 IR을 오너가 새로 서명하면(= 다운그레이드) 기존 단일 경로 판정이 그대로다."""
    ir = _split_const_pay()
    for n in ir["nodes"]:
        n.pop("session", None)
    gw = _gw()
    assert _signed_load(gw, ir) == R.OK.value
    assert gw.call(_tok(), "gw.browser.act", transition_id="QUOTE", args=QUOTE_ARGS).reason is R.OK
    assert gw.session_taints == {}
    out = gw.call(_tok(), "gw.payment.create", transition_id="PAY", args=PAY, idempotency_key="k")
    assert out.reason is R.LOW_INTEGRITY_T2 and gw.connectors.payment.count == 0
    msg = gw.call(_tok(), "gw.message.send", transition_id="MSG", args={"recipient": "mock-room-A"},
                  idempotency_key="m")
    assert msg.reason in (R.LOW_INTEGRITY_T2, R.TRANSITION_NOT_ENABLED)


@pytest.mark.parametrize("tid", ["start", "end"])
def test_b1_non_task_transition_id_with_pay_tool(tid):
    gw = _gw()
    ir = _ir(SPLIT_IR)
    assert _signed_load(gw, ir) == R.OK.value
    n = len(gw.audit.records)
    out = gw.call(_tok(), "gw.payment.create", transition_id=tid, args=PAY, idempotency_key="z")
    assert out.reason is R.TRANSITION_NOT_IN_PLAN         # N1(4088022): 감사된 거부
    assert len(gw.audit.records) == n + 1 and gw._scope is None and gw.connectors.payment.count == 0
