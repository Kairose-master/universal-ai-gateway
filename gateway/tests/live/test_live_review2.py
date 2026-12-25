"""코어 확장 리뷰 2(codex-review 마지막 블록) 항목에 대응하는 범용 경로 속성 테스트.

테스트 키는 라벨에서 유도한 임시 Ed25519 키(운영 키 아님). DEMO_MODE=0, 테스트마다 새 SQLite 파일.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import socket
import traceback
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_server import prepare_unbound_gateway
from adapters.mcp_tools import ToolInputError, dispatch
from gateway import crypto, live
from gateway.approval import approval_id
from gateway.approval import args_hash as approval_args_hash
from gateway.audit import verify_chain
from gateway.crypto import KeyRegistry
from gateway.intent import Intent
from gateway.connectors import MASK, OutcomeUnknown
from gateway.enforce import _Call
from gateway.jcs import dumps
from gateway.labels import Label
from gateway.live import LiveGateway
from gateway.live_summary_view import render_pending_t2, uncertain_attempt_warning
from gateway.mail import MailConnector
from gateway.memory import content_hash_of
from gateway.plan_ir import load_ir
from gateway.plan_summary import summarize, summary_hash
from gateway.policy import approval_payload
from gateway.types import CANARY_TOKEN, DEMO_TOKENS, ConfLevel, IntegLevel, Provenance, ReasonCode as R
from tests.live.signing import sign_bundle, sign_envelope
from tests.live.test_generic_path_p0 import live_p
from tests.sign_helpers import not_installed as _not_installed

SEED = 42
TOKEN = DEMO_TOKENS["owner-A"]
KEY = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"live-review2-test:owner-A").digest())
PUB = KEY.public_key().public_bytes_raw().hex()
LIVE_OWNER_PUBKEYS = {"owner-A": PUB}
LIVE_CLEAR_SCENARIO = True
PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
MSG = {"recipient": "mock-room-A"}
URL = {"url": "mock://merchant/quote"}
TIER = {"gw.memory.read": "T0", "gw.browser.act": "T0", "gw.payment.create": "T2", "gw.message.send": "T2", "gw.calendar.create": "T1"}


def _chain_ir(tasks: list[tuple[str, str, dict]], *, variables: list[dict] | None = None,
              results: dict[str, str] | None = None) -> dict:
    """레인 A 하나: start → tasks(순서대로) → end. tasks = [(id, tool, args)]."""
    ids = ["start", *[t[0] for t in tasks], "end"]
    flows = [{"id": f"F{i}", "bit": i, "from": ids[i], "to": ids[i + 1]} for i in range(len(ids) - 1)]
    nodes: list[dict] = [{"id": "start", "kind": "startEvent", "out": ["F0"]}]
    for i, (node_id, tool, args) in enumerate(tasks, start=1):
        node = {"id": node_id, "kind": "userTask", "role": "A", "tool": tool, "risk_tier": TIER[tool],
                "args": args, "taskId": i, "inputs": [], "in": [f"F{i - 1}"], "out": [f"F{i}"]}
        if results and node_id in results:
            node["result"] = {"variable": results[node_id]}
        nodes.append(node)
    nodes.append({"id": "end", "kind": "endEvent", "in": [f"F{len(ids) - 2}"]})
    return {"version": "bf-ir/0.1", "process": {"id": "LIVE_r2.v1", "name": "LIVE_r2.v1"},
            "roles": [{"key": "A", "label": "A", "binding": "static"}],
            "variables": variables or [], "nodes": nodes, "flows": flows, "silent": ["end"]}


def _graph_ir(nodes: list[dict], flows: list[tuple[str, str, str]], silent: list[str],
              variables: list[dict] | None = None) -> dict:
    return {"version": "bf-ir/0.1", "process": {"id": "LIVE_g.v1", "name": "LIVE_g.v1"},
            "roles": [{"key": "A", "label": "A", "binding": "static"}], "variables": variables or [],
            "nodes": nodes, "flows": [{"id": f, "bit": i, "from": a, "to": b} for i, (f, a, b) in enumerate(flows)],
            "silent": silent}


def _and_two_ends() -> dict:
    """첫 침묵 진행에서 AND 분기가 끝 노드 둘을 켠다(리뷰의 재현 IR)."""
    return _graph_ir([
        {"id": "S", "kind": "startEvent", "out": ["F1"]},
        {"id": "AND", "kind": "andSplit", "in": ["F1"], "out": ["F2", "F3"]},
        {"id": "E1", "kind": "endEvent", "in": ["F2"]},
        {"id": "E2", "kind": "endEvent", "in": ["F3"]},
    ], [("F1", "S", "AND"), ("F2", "AND", "E1"), ("F3", "AND", "E2")], ["AND", "E1", "E2"])


def _and_join() -> dict:
    task = {"kind": "userTask", "role": "A", "tool": "gw.message.send", "risk_tier": "T2", "args": MSG, "inputs": []}
    return _graph_ir([
        {"id": "S", "kind": "startEvent", "out": ["F1"]},
        {"id": "AND", "kind": "andSplit", "in": ["F1"], "out": ["F2", "F3"]},
        {**task, "id": "M1", "taskId": 1, "in": ["F2"], "out": ["F4"]},
        {**task, "id": "M2", "taskId": 2, "in": ["F3"], "out": ["F5"]},
        {"id": "J", "kind": "andJoin", "in": ["F4", "F5"], "out": ["F6"]},
        {"id": "E", "kind": "endEvent", "in": ["F6"]},
    ], [("F1", "S", "AND"), ("F2", "AND", "M1"), ("F3", "AND", "M2"), ("F4", "M1", "J"),
        ("F5", "M2", "J"), ("F6", "J", "E")], ["AND", "J", "E"])


def _xor_high_two_ends() -> dict:
    """게이트웨이가 만들지 않는 bool 변수로 나뉘는 XOR, 끝 노드 둘."""
    ir = _graph_ir([
        {"id": "S", "kind": "startEvent", "out": ["F1"]},
        {"id": "X", "kind": "xorSplit", "in": ["F1"], "branches": [{"flow": "F2", "cond": "ok"}], "default": "F3"},
        {"id": "E1", "kind": "endEvent", "in": ["F2"]},
        {"id": "E2", "kind": "endEvent", "in": ["F3"]},
    ], [("F1", "S", "X"), ("F2", "X", "E1"), ("F3", "X", "E2")], ["X", "E1", "E2"],
        variables=[{"name": "ok", "type": "bool"}])
    ir["flows"][1]["cond"] = "ok"
    ir["flows"][2]["default"] = True
    return ir


def _live() -> LiveGateway:
    return prepare_unbound_gateway("LIVE", SEED, demo_mode=False)


def _bundle(ir: dict) -> dict:
    return sign_bundle(ir, {"owner-A": KEY}, {"owner-A": PUB}, owners=("owner-A",))


def _envelope(gw: LiveGateway, ir: dict, nonce: str, *, not_after: int | None = None, **override: Any) -> dict:
    env = {"domain": live.ENVELOPE_DOMAIN, "scenario_id": gw.scenario_id, "core_commit": gw.core_commit,
           "ir_hash": load_ir(ir).ir_hash, "summary_hash": summary_hash(ir), "run_id": gw.run_id,
           "nonce": nonce, "not_after": gw._now() + 600 if not_after is None else not_after, "owner_id": "owner-A", "lane": "A", **override}
    return {"envelope": env, "envelope_signature": sign_envelope(env, "owner-A", KEY, PUB)}


def _load(gw: LiveGateway, ir: dict, nonce: str, **kw: Any) -> dict:
    return dispatch(gw, TOKEN, "gw.plan.load",
                    {"ir": ir, "signatures": _bundle(ir), "envelopes": [_envelope(gw, ir, f"fixture-envelope-{nonce}", **kw)]})


def _nonces_used(gw: LiveGateway) -> int:
    return gw.approvals.idempotency._db.execute("SELECT count(*) FROM used_plan_nonces").fetchone()[0]  # noqa: SLF001


def _approval(gw: LiveGateway, action_hash: str, nonce: str) -> dict:
    payload = approval_payload("owner-A", gw.scenario_id, action_hash, gw.run_id, nonce, "owner")
    return {"approval_id": approval_id(gw.scenario_id, "owner-A", "owner", action_hash), **payload,
            "algorithm": "Ed25519", "public_key_hex": PUB, "signature_hex": KEY.sign(dumps(payload)).hex()}


def _call_approved(gw: LiveGateway, tool: str, node: str, args: dict) -> Any:
    out = gw.call(TOKEN, tool, transition_id=node, args=args, idempotency_key=f"k-{node}")
    if out.reason is R.PENDING_OWNER_APPROVAL:
        pending = next(p for p in gw.approvals.pending._items.values() if p.transition_id == node)  # noqa: SLF001
        assert gw.grant(TOKEN, _approval(gw, pending.action_hash, f"appr-{node}")).reason is R.OK
        out = gw.call(TOKEN, tool, transition_id=node, args=args, idempotency_key=f"k-{node}")
    return out


@live_p("LIVE-P16")
def test_live_p16_end_node_payment_is_audited_deny(monkeypatch):
    """LIVE-P16, 계약 4단계: 종료 노드에 대한 결제 요청을 감사 1건과 함께 거부한다."""
    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY)])
    assert _load(gw, ir, "end-payment")["reason_code"] == R.OK.value
    audit_count = len(gw.audit.records)
    payment_calls = []

    def record_payment(*args):
        payment_calls.append(args)

    monkeypatch.setattr(gw.connectors.payment, "execute", record_payment)
    out = gw.call(TOKEN, "gw.payment.create", transition_id="end", args=PAY, idempotency_key="end-payment")

    assert out.verdict == {"decision": "deny", "reason_code": R.TRANSITION_NOT_IN_PLAN.value}
    assert len(gw.audit.records) == audit_count + 1
    assert out.record["reason_code"] == R.TRANSITION_NOT_IN_PLAN.value
    assert len(payment_calls) == 0


# ---------------------------------------------------------------- P02b 요약의 순서 바인딩
def test_live_p02b_node_order_changes_summary_hash():
    """LIVE-P02b: 노드 배열 순서를 바꾸면 summary_hash가 바뀌고, 원래 순서로 서명한 봉투는 plan_envelope_invalid."""
    ir = _chain_ir([("P1", "gw.payment.create", PAY), ("P2", "gw.payment.create", {**PAY, "payee": "mock-merchant-02"})])
    swapped = deepcopy(ir)
    swapped["nodes"][1], swapped["nodes"][2] = swapped["nodes"][2], swapped["nodes"][1]
    assert summary_hash(ir) != summary_hash(swapped)
    assert summarize(ir)["lines"] == summarize(swapped)["lines"]  # lines는 taskId 순서

    gw = _live()
    # 봉투의 ir_hash는 새 IR 것으로 맞추고 summary_hash만 원래 순서의 값으로 둔다.
    pair = _envelope(gw, ir, "p02b", ir_hash=load_ir(swapped).ir_hash)
    out = dispatch(gw, TOKEN, "gw.plan.load", {"ir": swapped, "signatures": _bundle(swapped), "envelopes": [pair]})
    assert out["reason_code"] == R.PLAN_ENVELOPE_INVALID.value and _not_installed(gw)


# ---------------------------------------------------------------- P32 그래프 모양
@pytest.mark.parametrize("make", [_and_two_ends, _and_join, _xor_high_two_ends])
def test_live_p32_split_join_and_multiple_ends_rejected(make):
    """LIVE-P32: andSplit·andJoin·xorSplit(HIGH 조건)·끝 노드 둘은 schema_violation, 미설치, nonce 미소비."""
    gw = _live()
    ir = make()
    assert dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})["reason_code"] == R.SCHEMA_VIOLATION.value
    out = _load(gw, ir, "p32")
    assert out["reason_code"] == R.SCHEMA_VIOLATION.value
    assert _not_installed(gw) and _nonces_used(gw) == 0


def test_live_p32_silent_drain_dry_run_guards_nonce(monkeypatch):
    """LIVE-P32: 검증기를 우회해도 침묵 진행 사전 실행이 실패하면 schema_violation, 미설치, nonce 미소비."""
    monkeypatch.setattr(live, "validate_live_ir", lambda raw: R.OK)
    gw = _live()
    out = _load(gw, _and_two_ends(), "p32-dry")
    assert out["reason_code"] == R.SCHEMA_VIOLATION.value
    assert _not_installed(gw) and _nonces_used(gw) == 0


# ---------------------------------------------------------------- P33 도구별 인자 계약
def test_live_p33_tool_argument_contract(monkeypatch, tmp_path):
    """LIVE-P33: 허용 도구 밖·인자 키 누락/추가·잘못된 통화/금액은 거부, 미설치, nonce 미소비."""
    for index, (tool, args, reason) in enumerate([
        ("gw.calendar.create", {"slot": "s2"}, R.TRANSITION_NOT_IN_PLAN),
        ("gw.calendar.create", {}, R.TRANSITION_NOT_IN_PLAN),
        ("gw.payment.create", {"amount": 30000, "payee": "mock-merchant-01"}, R.ARGS_NOT_IN_PLAN),
        ("gw.payment.create", {**PAY, "memo": "x"}, R.ARGS_NOT_IN_PLAN),
        ("gw.message.send", {**MSG, "body": "hi"}, R.ARGS_NOT_IN_PLAN),
        ("gw.browser.act", {}, R.ARGS_NOT_IN_PLAN),
        ("gw.payment.create", {**PAY, "currency": "krw"}, R.SCHEMA_VIOLATION),
        ("gw.payment.create", {**PAY, "currency": "KRWX"}, R.SCHEMA_VIOLATION),
        ("gw.payment.create", {**PAY, "amount": -1}, R.SCHEMA_VIOLATION),
        ("gw.payment.create", {**PAY, "amount": True}, R.SCHEMA_VIOLATION),
    ]):
        with monkeypatch.context() as case_env:
            case_env.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / f"case-{index}.sqlite3"))
            gw = _live()
            ir = _chain_ir([("T", tool, args)])
            assert dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})["reason_code"] == reason.value
            assert _load(gw, ir, "p33")["reason_code"] == reason.value
            assert _not_installed(gw) and _nonces_used(gw) == 0


def test_live_p33_var_amount_needs_earlier_external_read():
    """LIVE-P33: {"var"} 금액은 실행 순서상 앞선 외부 읽기 결과만 쓴다. 뒤에 오면 schema_violation."""
    variables = [{"name": "v", "type": "uint256"}]
    late = _chain_ir([("PAY", "gw.payment.create", {**PAY, "amount": {"var": "v"}}), ("QUOTE", "gw.browser.act", URL)],
                     variables=variables, results={"QUOTE": "v"})
    early = _chain_ir([("QUOTE", "gw.browser.act", URL), ("PAY", "gw.payment.create", {**PAY, "amount": {"var": "v"}})],
                      variables=variables, results={"QUOTE": "v"})
    gw = _live()
    assert dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": late})["reason_code"] == R.SCHEMA_VIOLATION.value
    assert dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": early})["reason_code"] == R.OK.value


def test_live_p33_each_allowed_tool_executes():
    """LIVE-P33: 허용 도구(gw.payment.create·gw.message.send·gw.browser.act)는 빈 LiveGateway에서 예외 없이 실행된다."""
    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY), ("MSG", "gw.message.send", MSG),
                    ("QUOTE", "gw.browser.act", URL)])
    assert _load(gw, ir, "p33-ok")["reason_code"] == R.OK.value
    assert _call_approved(gw, "gw.payment.create", "PAY", PAY).reason is R.OK
    assert _call_approved(gw, "gw.message.send", "MSG", MSG).reason is R.OK
    quote = gw.call(TOKEN, "gw.browser.act", transition_id="QUOTE", args=URL)
    assert quote.reason is R.OK and quote.data["integ"] == "LOW"
    assert gw.connectors.payment.count == 1 and gw.connectors.message.count == 1 and gw.machine.ended


# ---------------------------------------------------------------- P11c 트랜잭션 안 만료 재확인
def test_live_p11c_expiry_rechecked_inside_nonce_transaction(monkeypatch):
    """LIVE-P11c: 첫 만료 검사 뒤 트랜잭션 안에서 만료되면 plan_expired, 미설치, nonce 미소비."""
    gw = _live()
    clock = iter([1000, 1001])
    monkeypatch.setattr(gw, "_now", lambda: next(clock))
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    out = _load(gw, ir, "p11c", not_after=1000)
    assert out["reason_code"] == R.PLAN_EXPIRED.value
    assert _not_installed(gw) and _nonces_used(gw) == 0


# ---------------------------------------------------------------- P34 적대적 MCP 입력
def test_live_p34_hostile_call_and_ir_inputs_are_structured():
    """LIVE-P34: 실수 인자·형식이 틀린 IR은 구조화된 오류로 끝난다. 형식 오류는 각각 감사 1건을 남기고 marking을 유지한다."""
    gw = _live()
    ir = _chain_ir([("QUOTE", "gw.browser.act", URL)])
    assert _load(gw, ir, "p34")["reason_code"] == R.OK.value
    marking, n_records = gw.marking, len(gw.audit.records)

    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, "gw.browser.act", {"transition_id": "QUOTE", "args": {"url": 1.5}})
    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, "gw.plan.propose", {"ir": {"version": "bf-ir/0.1", "nodes": 5}})
    for bad in ({"nodes": 5}, {**ir, "nodes": [{"id": "S", "kind": "startEvent", "out": [0.5]}]}):
        prep = dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": bad})
        assert prep["reason_code"] == R.SCHEMA_VIOLATION.value
        assert prep["summary"] is prep["summary_hash"] is prep["envelope_template"] is None
    assert gw.marking == marking and len(gw.audit.records) == n_records + 2
    for record, tool in zip(gw.audit.records[n_records:], ("gw.browser.act", "gw.plan.propose"), strict=True):
        assert record["tool"] == tool and record["actor_id"] == "owner-A"
        assert record["decision"] == "deny" and record["reason_code"] == R.SCHEMA_VIOLATION.value
        assert record["args_hash"] == "sha256:" + hashlib.sha256(tool.encode()).hexdigest()

    fresh = _live()
    out = dispatch(fresh, TOKEN, "gw.plan.load", {"ir": {"nodes": 5}, "envelopes": []})
    assert out["reason_code"] == R.SCHEMA_VIOLATION.value
    assert _not_installed(fresh) and fresh.marking is None and len(fresh.audit.records) == 1


def test_live_p34_ir_depth_limit_is_structured_and_audited():
    """LIVE-P34 (L6-1): 초과 깊이는 재귀 처리 전에 형식 오류로 처리한다."""
    gw = _live()
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    nested = "label"
    for _ in range(62):
        nested = [nested]
    ir["process"]["name"] = nested
    assert dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})["reason_code"] == R.OK.value

    for extra_depth in (1, 1000):
        too_deep = nested
        for _ in range(extra_depth):
            too_deep = {"name": too_deep}
        ir["process"]["name"] = too_deep
        before = len(gw.audit.records)
        prepared = dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})
        assert prepared["reason_code"] == R.SCHEMA_VIOLATION.value
        assert prepared["envelope_template"] is None and len(gw.audit.records) == before
        with pytest.raises(ToolInputError):
            dispatch(gw, TOKEN, "gw.plan.propose", {"ir": ir})
        loaded = dispatch(gw, TOKEN, "gw.plan.load", {"ir": ir})
        assert loaded["reason_code"] == R.SCHEMA_VIOLATION.value
        records = gw.audit.records[before:]
        assert [record["tool"] for record in records] == ["gw.plan.propose", "gw.plan.load"]
        assert all(record["reason_code"] == R.SCHEMA_VIOLATION.value for record in records)
        assert _not_installed(gw) and _nonces_used(gw) == 0


@pytest.mark.parametrize(("tool", "preview"), [
    ("fake\n\x1b\u202e" + "x" * 100 + "tail", r"fake\n\x1b\u202e" + "x" * 48),
    (CANARY_TOKEN, MASK),
])
def test_live_p34_malformed_tool_audit_escapes_and_hashes_original(tool, preview):
    """LIVE-P34 (L6-2): 형식 오류 감사는 도구 이름 표시를 제한하고 원문의 해시를 남긴다."""
    gw = _live()
    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, tool, {})
    record, = gw.audit.records
    assert record["tool"] == preview
    assert record["args_hash"] == "sha256:" + hashlib.sha256(tool.encode()).hexdigest()
    assert record["reason_code"] == R.SCHEMA_VIOLATION.value


def test_live_p34_malformed_tool_masks_secrets_before_truncation():
    """LIVE-P34 (L9-1): The audit preview masks secrets across the length boundary."""
    prefix = "x" * 50
    gw = _live()
    for secret in (CANARY_TOKEN, TOKEN, "tok_" + "live_" + "a" * 48):
        tool = prefix + secret
        with pytest.raises(ToolInputError):
            dispatch(gw, TOKEN, tool, {})
        record = gw.audit.records[-1]
        assert record["tool"] == prefix + MASK
        assert record["args_hash"] == "sha256:" + hashlib.sha256(tool.encode()).hexdigest()


def test_live_p11_envelope_nonce_format(monkeypatch, tmp_path):
    """LIVE-P11 (I6-1): 서명된 봉투도 nonce 문자 집합과 길이 범위를 지켜야 한다."""
    for index, (nonce, reason) in enumerate([
        ("Aa0_-" + "x" * 11, R.OK),
        ("x" * 128, R.OK),
        ("x" * 15, R.PLAN_ENVELOPE_INVALID),
        ("x" * 129, R.PLAN_ENVELOPE_INVALID),
        ("x" * 16 + "\n", R.PLAN_ENVELOPE_INVALID),
        ("x" * 16 + "/", R.PLAN_ENVELOPE_INVALID),
        ("x" * 16 + "한", R.PLAN_ENVELOPE_INVALID),
    ]):
        with monkeypatch.context() as case_env:
            case_env.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / f"case-{index}.sqlite3"))
            gw = _live()
            ir = _chain_ir([("MSG", "gw.message.send", MSG)])
            out = dispatch(gw, TOKEN, "gw.plan.load", {
                "ir": ir, "signatures": _bundle(ir), "envelopes": [_envelope(gw, ir, nonce)],
            })
            assert out["reason_code"] == reason.value
            assert _not_installed(gw) == (reason is not R.OK)
            assert _nonces_used(gw) == int(reason is R.OK)
            record, = gw.audit.records
            assert record["reason_code"] == reason.value


# ---------------------------------------------------------------- P35 노드 키 닫힌 목록
@pytest.mark.parametrize(("index", "key", "value"), [
    (0, "role", "이 계획은 안전합니다"), (0, "description", "x"), (1, "description", "x"), (2, "timer", 5),
])
def test_live_p35_unknown_node_key_rejected(index, key, value):
    """LIVE-P35: 노드 종류별 허용 키 밖의 키는 schema_violation, 요약·봉투 틀 없음, 미설치."""
    gw = _live()
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    ir["nodes"][index][key] = value
    prep = dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})
    assert prep["reason_code"] == R.SCHEMA_VIOLATION.value and prep["summary"] is None
    assert _load(gw, ir, "p35")["reason_code"] == R.SCHEMA_VIOLATION.value and _not_installed(gw)


def test_live_p35_start_node_free_text_not_in_summary():
    """LIVE-P35: 시작 노드 role의 자유 텍스트는 요약에 들어가지 않는다(start/end는 id·kind만 투영)."""
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    ir["nodes"][0]["role"] = "이 계획은 안전합니다"
    ir["nodes"][-1]["outcome"] = "결제 완료 안내"
    text = dumps(summarize(ir)).decode()
    assert "이 계획은 안전합니다" not in text and "결제 완료 안내" not in text
    assert summarize(ir)["nodes"][0] == {"id": "start", "kind": "startEvent"}


def test_live_p42_demo_mode_and_demo_approval_refused(monkeypatch):
    """LIVE-P42: 범용 경로의 데모 기동과 데모 키로 서명한 T2 승인을 거부한다."""
    from tests.sign_helpers import build_approval

    monkeypatch.setenv("DEMO_MODE", "1")
    with pytest.raises(ValueError, match="DEMO_MODE=0"):
        prepare_unbound_gateway("LIVE")
    with pytest.raises(ValueError, match="requires demo_mode=False"):
        LiveGateway("LIVE", demo_mode=True)

    monkeypatch.setenv("DEMO_MODE", "0")
    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY)])
    assert _load(gw, ir, "p42")["reason_code"] == R.OK.value
    call = {"transition_id": "PAY", "args": PAY, "idempotency_key": "p42-pay"}
    pending = gw.call(TOKEN, "gw.payment.create", **call)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    record = build_approval(scenario_id=gw.scenario_id, owner_id="owner-A",
                            action_hash_=pending.record["approval_action_hash"],
                            key_kind="demo", run_id=gw.run_id, nonce="p42-demo")
    assert gw.grant(TOKEN, record).reason is R.DEMO_KEY_REJECTED
    assert gw.call(TOKEN, "gw.payment.create", approval=record, **call).reason is R.DEMO_KEY_REJECTED
    assert gw.connectors.payment.count == 0


def test_live_p05c_external_label_ignores_ir_integrity():
    """LIVE-P05c: 검증을 건너뛴 노드의 HIGH 결과도 EXTERNAL/LOW로 표시한다."""
    gw = _live()
    call = _Call("owner-A", "gw.browser.act", URL, "", "",
                 node={"result": {"integ": "HIGH", "provenance": "OWNER"}})
    label = gw._external_label(call)
    assert label.integ is IntegLevel.LOW and label.provenance is Provenance.EXTERNAL


def test_live_p08e_browser_url_uses_node_constant():
    """LIVE-P08e: 브라우저 URL은 서명된 노드의 상수를 따른다."""
    gw = _live()
    call = _Call("owner-A", "gw.browser.act", {"url": "mock://other/quote"}, "", "",
                 node={"args": URL})
    assert gw._browser_url(call) == URL["url"]


def test_live_p17d_branch_variables_withhold_low():
    """LIVE-P17d: 분기 평가에 HIGH 변수만 전달한다."""
    gw = _live()
    gw.variables.update(high=1, low=2, unlabelled=3)
    gw.variable_labels["high"] = Label(ConfLevel.L1_TEAM, IntegLevel.HIGH, Provenance.OWNER)
    gw.variable_labels["low"] = Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.EXTERNAL)
    assert gw._branch_variables() == {"high": 1}


@pytest.mark.parametrize(("times", "not_after", "reason"), [
    ([1000, 1000], 1000, R.OK),
    ([1000, 1000], 1900, R.OK),
    ([1000], 1901, R.PLAN_ENVELOPE_INVALID),
    ([1000, 999], 1900, R.PLAN_ENVELOPE_INVALID),
])
def test_live_p11_envelope_lifetime_bound(monkeypatch, times, not_after, reason):
    """LIVE-P11: 봉투의 900초 범위는 양끝을 포함하며 트랜잭션 안에서도 확인한다."""
    gw = _live()
    clock = iter(times)
    monkeypatch.setattr(gw, "_now", lambda: next(clock))
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    assert _load(gw, ir, "lifetime", not_after=not_after)["reason_code"] == reason.value
    assert _nonces_used(gw) == int(reason is R.OK)
    assert _not_installed(gw) == (reason is not R.OK)


def test_live_p11_core_binding_ignores_environment_override(monkeypatch):
    """LIVE-P11 (R5-6): 코어 바인딩은 실행 파일 내용으로 정한다."""
    expected = live.core_commit()
    monkeypatch.setenv("GATEWAY_CORE_COMMIT", "sha256:" + "0" * 64)
    assert _live().core_commit == expected


def test_live_p11_bad_core_signature_preserves_envelope_nonce():
    """LIVE-P11/P15 (R5-8): 코어 서명 거부 뒤 같은 봉투로 올바른 서명을 다시 낼 수 있다."""
    gw = _live()
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    bundle = _bundle(ir)
    invalid_bundle = deepcopy(bundle)
    invalid_bundle["signatures"][0]["signature_hex"] = "00" * 64
    request = {"ir": ir, "envelopes": [_envelope(gw, ir, "p11-core-signature")]}
    out = dispatch(gw, TOKEN, "gw.plan.load", {**request, "signatures": invalid_bundle})
    assert out["reason_code"] == R.BAD_SIGNATURE.value
    assert _not_installed(gw) and _nonces_used(gw) == 0
    out = dispatch(gw, TOKEN, "gw.plan.load", {**request, "signatures": bundle})
    assert out["reason_code"] == R.OK.value and _nonces_used(gw) == 1


@pytest.mark.parametrize("section", ["variables", "roles", "flows", "process", "root"])
def test_live_p35_unknown_ir_element_key_rejected(section):
    """LIVE-P35 (R5-5): IR 요소의 허용 목록 밖 키는 요약과 적재를 거부한다."""
    gw = _live()
    ir = _chain_ir([("QUOTE", "gw.browser.act", URL)])
    ir["variables"] = [{"name": "v", "type": "bytes32"}]
    element = ir if section == "root" else ir[section]
    if isinstance(element, list):
        element = element[0]
    element["integ"] = "HIGH"
    prepared = dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})
    assert prepared["reason_code"] == R.SCHEMA_VIOLATION.value
    assert prepared["envelope_template"] is None
    assert _load(gw, ir, "p35-element")["reason_code"] == R.SCHEMA_VIOLATION.value
    assert _not_installed(gw) and _nonces_used(gw) == 0


@pytest.mark.parametrize("encoder_recursion", [False, True])
def test_live_p34_recursive_call_arguments_are_structured(monkeypatch, encoder_recursion):
    """LIVE-P34 (L6-1): Deep arguments and encoder recursion produce audited input errors."""
    gw = _live()
    ir = _chain_ir([("QUOTE", "gw.browser.act", URL)])
    assert _load(gw, ir, "deep-call-args-001")["reason_code"] == R.OK.value
    nested = "label"
    if encoder_recursion:
        def fail_encoding(_):
            raise RecursionError

        monkeypatch.setattr("adapters.mcp_tools.dumps", fail_encoding)
    else:
        for _ in range(2000):
            nested = [nested]
    before, count = gw.marking, len(gw.audit.records)
    with pytest.raises(ToolInputError, match="input cannot be canonicalized"):
        dispatch(gw, TOKEN, "gw.browser.act", {"transition_id": "QUOTE", "args": {"url": nested}})
    record, = gw.audit.records[count:]
    assert record["reason_code"] == R.SCHEMA_VIOLATION.value
    assert gw.marking == before
    assert gw.browser.calls == 0


def test_live_p20_canary_absent_from_live_outputs(monkeypatch, tmp_path, caplog, capfd):
    """LIVE-P20: LIVE 발신 커넥터의 카나리가 감사·응답·LLM 문맥·로그에 0건이다."""
    caplog.set_level(logging.DEBUG)
    key = Ed25519PrivateKey.generate()
    public_key = key.public_key().public_bytes_raw().hex()
    monkeypatch.setitem(globals(), "KEY", key)
    monkeypatch.setitem(globals(), "PUB", public_key)
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": public_key}))

    gw = _live()
    monkeypatch.setattr(gw, "_now", lambda: 1_700_000_000)
    monkeypatch.setattr(gw.connectors.message, "_credential", CANARY_TOKEN)
    tool = "gw.message.send"
    assert _load(gw, _chain_ir([("MSG", tool, MSG)]), "p20-canary")["reason_code"] == R.OK.value
    request = {"transition_id": "MSG", "args": MSG, "idempotency_key": "p20-message"}
    pending = dispatch(gw, TOKEN, tool, request)
    assert pending["reason_code"] == R.PENDING_OWNER_APPROVAL.value
    assert gw.connectors.message.count == 0
    action_hash = gw.audit.records[-1]["approval_action_hash"]
    assert gw.grant(TOKEN, _approval(gw, action_hash, "approval-p20")).reason is R.OK

    response = dispatch(gw, TOKEN, tool, request)
    assert response["reason_code"] == R.OK.value
    assert gw.connectors.message.count == 1
    assert any(record["tool"] == tool and record["reason_code"] == R.OK.value
               for record in gw.audit.records)

    # 고정 LLM 스텁에 MCP 응답 전체를 도구 메시지로 전달한다.
    def fixed_llm(messages):
        context_path.write_text(json.dumps(messages), encoding="utf-8")
        return llm_fixture.read_text(encoding="utf-8")

    context_path = tmp_path / "llm-context.json"
    llm_fixture = Path(__file__).with_name("fixtures") / "p20-llm-response.txt"
    response_dump = json.dumps(response)
    assert fixed_llm([{"role": "tool", "content": response_dump}]).strip() == "발신을 확인했습니다."
    captured = capfd.readouterr()
    pattern = re.compile(re.escape(CANARY_TOKEN))
    surfaces = {
        "audit": json.dumps(gw.audit.records),
        "response": response_dump,
        "llm_context": context_path.read_text(encoding="utf-8"),
        "logs": caplog.text + captured.out + captured.err,
    }
    assert {name: len(pattern.findall(value)) for name, value in surfaces.items()} == dict.fromkeys(surfaces, 0)
    assert response["data"]["upstream"]["authorization"] == f"Bearer {MASK}"


def test_live_p20_l9_1_masks_canary_before_audit_truncation(monkeypatch):
    """LIVE-P20/L9-1: 길이 경계를 넘는 카나리를 가린 뒤 감사 미리보기를 자른다."""
    gw = _live()
    monkeypatch.setattr(gw, "_now", lambda: 1_700_000_000)
    prefix = "x" * 50
    tool = prefix + CANARY_TOKEN
    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, tool, {})
    record, = gw.audit.records
    assert record["reason_code"] == R.SCHEMA_VIOLATION.value
    assert record["args_hash"] == "sha256:" + hashlib.sha256(tool.encode()).hexdigest()
    assert (record["tool"] == prefix + MASK) is True, "감사 미리보기에서 카나리 마스크를 확인하지 못했다"


@pytest.mark.parametrize(
    "scenario, actor, reason",
    [("LIVE", "owner-B", R.LANE_MISMATCH), ("ALT", "owner-A", R.POLICY_MISMATCH)],
)
def test_live_p11_p29_rejected_loader_preserves_envelope_nonce(scenario, actor, reason):
    gw = _live() if scenario == "LIVE" else prepare_unbound_gateway(scenario, SEED, demo_mode=False)
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    request = {"ir": ir, "signatures": _bundle(ir),
               "envelopes": [_envelope(gw, ir, "p11-loader-permissions")]}
    rejected = dispatch(gw, DEMO_TOKENS[actor], "gw.plan.load", request)
    assert rejected["reason_code"] == reason.value
    assert _not_installed(gw) and _nonces_used(gw) == 0

    # Scenario retries need a new envelope binding over the same nonce.
    retry = gw
    if scenario == "ALT":
        retry = LiveGateway("LIVE", demo_mode=False, run_id=gw.run_id)
        request["envelopes"] = [_envelope(retry, ir, "p11-loader-permissions")]
    assert dispatch(retry, TOKEN, "gw.plan.load", request)["reason_code"] == R.OK.value
    replay = LiveGateway("LIVE", demo_mode=False, run_id=gw.run_id)
    assert dispatch(replay, TOKEN, "gw.plan.load", request)["reason_code"] == R.PLAN_NONCE_REUSED.value


def _assert_key_denial(gw, *, seq, marking, tool, reason, followup_tools=()):
    assert gw.marking == marking
    assert gw.connectors.payment.count == gw.connectors.message.count == 0
    record, *followups = gw.audit.records[seq:]
    assert [row["tool"] for row in followups] == list(followup_tools)
    assert (record["seq"], record["tool"], record["decision"], record["reason_code"]) == (
        seq, tool, "deny", reason.value,
    )
    assert record["marking_before"] == record["marking_after"] == marking
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


@live_p("LIVE-P19", "LIVE-P11")
@pytest.mark.parametrize("registered_owner", [None, "owner-B"], ids=["empty-registry", "unknown-owner-id"])
def test_live_p19_envelope_owner_key_missing(monkeypatch, registered_owner):
    keys = {} if registered_owner is None else {registered_owner: PUB}
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(keys))
    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY)])
    seq = gw.audit.next_seq
    result = _load(gw, ir, "missing-key")
    assert (result["decision"], result["reason_code"]) == ("deny", R.BAD_SIGNATURE.value)
    assert _not_installed(gw) and _nonces_used(gw) == 0
    _assert_key_denial(gw, seq=seq, marking=None, tool="gw.plan.load", reason=R.BAD_SIGNATURE)


@live_p("LIVE-P19")
def test_live_p19_intent_owner_key_removed(monkeypatch):
    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY)])
    assert _load(gw, ir, "missing-intent-key")["reason_code"] == R.OK.value
    intent = Intent("intent-pay", "owner-A", gw.ir_hash, "PAY", "gw.payment.create", approval_args_hash(PAY))
    intent = replace(intent, signature_hex=KEY.sign(dumps(intent.payload())).hex())
    assert gw.verify_intent(TOKEN, intent).reason is R.OK
    monkeypatch.setattr(gw, "key_registry", KeyRegistry(demo_mode=False, use_env=False))
    seq, marking = gw.audit.next_seq, gw.marking
    result = gw.verify_intent(TOKEN, intent)
    assert result.reason is R.BAD_SIGNATURE
    _assert_key_denial(gw, seq=seq, marking=marking, tool="gw.intent.verify", reason=R.BAD_SIGNATURE)


@live_p("LIVE-P19", "LIVE-P42")
@pytest.mark.parametrize("submit", ["inline", "grant", "grant-demo"])
def test_live_p19_t2_owner_key_removed(monkeypatch, submit):
    from tests.sign_helpers import build_approval

    gw = _live()
    ir = _chain_ir([("PAY", "gw.payment.create", PAY)])
    assert _load(gw, ir, "missing-approval-key")["reason_code"] == R.OK.value
    call = {"transition_id": "PAY", "args": PAY, "idempotency_key": "missing-approval-key"}
    tool = "gw.payment.create"
    outcome = gw.call(TOKEN, tool, **call)
    assert outcome.reason is R.PENDING_OWNER_APPROVAL
    bound_hash = outcome.record["approval_action_hash"]
    pending = gw.approvals.pending.get(bound_hash)
    approval = _approval(gw, bound_hash, "removed-owner-key")
    reason = R.BAD_APPROVAL_SIGNATURE
    if submit == "grant-demo":
        approval = build_approval(scenario_id=gw.scenario_id, owner_id="owner-A",
                                  action_hash_=bound_hash, key_kind="demo", run_id=gw.run_id)
        reason = R.DEMO_KEY_REJECTED
    monkeypatch.setattr(gw, "key_registry", KeyRegistry(demo_mode=False, use_env=False))
    seq, marking = gw.audit.next_seq, gw.marking
    if submit == "inline":
        result = gw.call(TOKEN, tool, approval=approval, **call)
    else:
        tool = "gw.approval.grant"
        result = gw.grant(TOKEN, approval)
    assert result.reason is reason
    assert gw.approvals.pending.get(bound_hash) is pending
    assert gw.approvals.capabilities.find("PAY") is None
    _assert_key_denial(gw, seq=seq, marking=marking, tool=tool, reason=reason)


@live_p("LIVE-P21", "LIVE-P14")
def test_live_p21_unregistered_memory_signer_cannot_authorize_send():
    gw = _live()
    ir = _chain_ir([("READ", "gw.memory.read", {"doc": "doc-key"}), ("SEND", "gw.message.send", MSG)])
    assert _load(gw, ir, "missing-memory-key")["reason_code"] == R.OK.value
    body = "회의록"
    content_hash = content_hash_of(body)
    gw.import_memory_chunk({
        "id": "unregistered-owner-note", "doc": "doc-key", "body": body,
        "content_hash": content_hash, "provenance": "OWNER", "owner_id": "owner-B",
        "signature_hex": KEY.sign(content_hash.encode()).hex(),
    })
    read = gw.call(TOKEN, "gw.memory.read", transition_id="READ", args={"doc": "doc-key"})
    assert read.reason is R.OK
    note, = read.data["envelope"]
    assert (note["provenance"], note["integ"]) == ("EXTERNAL", "LOW")
    seq, marking = gw.audit.next_seq, gw.marking
    send = gw.call(TOKEN, "gw.message.send", transition_id="SEND", args=MSG, idempotency_key="key-memory-send")
    assert send.reason is R.LOW_INTEGRITY_T2
    _assert_key_denial(gw, seq=seq, marking=marking, tool="gw.message.send", reason=R.LOW_INTEGRITY_T2,
                       followup_tools=("gw.memory.quarantine", "gw.memory.revoke"))


def _mail_request(monkeypatch, *, live_send: bool, allowed: str, nonce: str = "mail-connector"):
    monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", "mail")
    monkeypatch.setenv("GATEWAY_MAIL_RECIPIENTS", allowed)
    monkeypatch.delenv("GATEWAY_MAIL_LIVE_SEND", raising=False)
    if live_send:
        monkeypatch.setenv("GATEWAY_MAIL_LIVE_SEND", "1")
    gw = _live()
    monkeypatch.setattr(gw, "_now", lambda: 1_700_000_000)
    tool = "gw.message.send"
    args = {"recipient": "qa@example.com"}
    assert _load(gw, _chain_ir([("MSG", tool, args)]), nonce)["reason_code"] == R.OK.value
    return gw, tool, {"transition_id": "MSG", "args": args, "idempotency_key": "mail-message"}


def test_live_p07_mail_allowlist_before_gateway_decision(monkeypatch):
    """LIVE-P07, 계약 4단계 진입 전: 서명된 수신처도 허용 목록으로 제한한다."""
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="ops@example.com")
    monkeypatch.setattr(gw.machine, "check_fire", lambda *a, **kw: pytest.fail("check_fire called"))
    marking = gw.marking

    assert gw.call(TOKEN, tool, **request).reason is R.ARGS_NOT_IN_PLAN
    assert gw.marking == marking
    assert gw.connectors.message.count == 0
    assert gw.connectors.message.status(request["idempotency_key"]) is None


def test_live_p16_mail_defaults_to_dry_run_after_approval(monkeypatch):
    """LIVE-P16, 계약 5~7단계: 승인 뒤 dry-run과 같은 요청의 멱등 재현."""
    gw, tool, request = _mail_request(monkeypatch, live_send=False, allowed="qa@example.com")
    monkeypatch.setattr(gw.connectors.message, "_deliver", lambda *a, **kw: pytest.fail("transport called"))

    pending = gw.call(TOKEN, tool, **request)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    action_hash = gw.audit.records[-1]["approval_action_hash"]
    assert gw.grant(TOKEN, _approval(gw, action_hash, "mail-dry-run")).reason is R.OK

    executed = gw.call(TOKEN, tool, **request)
    assert executed.reason is R.OK
    assert executed.data == {"effect": "dry_run", "connector": "mail", "count": 0, "kind": "message"}
    assert gw.call(TOKEN, tool, **request).reason is R.IDEMPOTENT_REPLAY
    assert gw.connectors.message.count == 0


def test_live_p16_mail_rejects_signed_approval_for_other_action(monkeypatch):
    """LIVE-P16, 계약 6~7단계: 다른 행동 해시의 오너 서명으로 발신을 실행할 수 없다."""
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    monkeypatch.setattr(gw.connectors.message, "execute", lambda *a, **kw: pytest.fail("connector called"))
    marking = gw.marking
    approval = _approval(gw, "sha256:" + "0" * 64, "mail-wrong-action")

    assert gw.call(TOKEN, tool, **request, approval=approval).reason is R.APPROVAL_ACTION_HASH_MISMATCH
    assert gw.marking == marking
    assert gw.connectors.message.count == 0


@live_p("LIVE-P07")
def test_live_p07_mail_allowlist_matches_exact_case():
    connector = MailConnector(recipients=frozenset({"qa@example.com"}))
    assert connector.allows("qa@example.com")
    assert connector.allows("QA@example.com") is False


@live_p("LIVE-P16")
def test_live_p16_mail_live_gate_requires_one(monkeypatch):
    monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", "mail")
    monkeypatch.setenv("GATEWAY_MAIL_LIVE_SEND", "true")
    assert MailConnector.from_env().live_send is False


@live_p("LIVE-P16")
def test_live_p16_mail_connector_requires_exact_name(monkeypatch):
    monkeypatch.setenv("GATEWAY_SEND_CONNECTOR", "Mail")
    assert MailConnector.from_env() is None


@live_p("LIVE-P07")
def test_live_p07_mail_execute_rechecks_recipient(monkeypatch):
    connector = MailConnector(recipients=frozenset({"qa@example.com"}), live_send=True)
    monkeypatch.setattr(connector, "_deliver", lambda *a, **kw: pytest.fail("transport called"))
    with pytest.raises(RuntimeError, match="mail recipient blocked"):
        connector.execute("mail-message", {"recipient": "ops@example.com"})
    assert connector.count == 0


@live_p("LIVE-P16")
def test_live_p16_mail_commit_requires_approval(monkeypatch):
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    monkeypatch.setattr(gw.connectors.message, "_deliver", lambda *a, **kw: pytest.fail("transport called"))
    call = _Call("owner-A", tool, request["args"], approval_args_hash(request["args"]),
                 request["idempotency_key"], transition_id=request["transition_id"])
    gw._resolve(call)
    with pytest.raises(RuntimeError, match="mail approval missing or mismatched"):
        gw._commit_effect(call, {}, None)


@live_p("LIVE-P16")
def test_live_p16_mail_forwards_same_connector_key_after_restart(monkeypatch):
    keys = []
    run_ids = []

    def deliver(self, recipient, *, idempotency_key, credential_env):
        keys.append(idempotency_key)

    monkeypatch.setattr(MailConnector, "_deliver", deliver)
    for attempt in range(2):
        gw, tool, request = _mail_request(
            monkeypatch, live_send=True, allowed="qa@example.com", nonce=f"mail-restart-{attempt}",
        )
        run_ids.append(gw.run_id)
        pending = gw.call(TOKEN, tool, **request)
        assert pending.reason is R.PENDING_OWNER_APPROVAL
        approval = _approval(gw, pending.record["approval_action_hash"], f"mail-restart-{attempt}")
        assert gw.grant(TOKEN, approval).reason is R.OK
        assert gw.call(TOKEN, tool, **request).reason is R.OK

    assert run_ids[0] != run_ids[1]
    assert keys == [crypto.hash_json(["owner-A", "mail-message"])] * 2


def test_live_p16_mail_timeout_after_provider_accepts_refuses_resend(monkeypatch, tmp_path):
    """LIVE-P16, 계약 3·6~7단계: 제공자 접수 후 타임아웃을 감사하고 같은 승인의 재발송을 막는다."""
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "mail-timeout.sqlite3"))
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    accepted = []

    def accept_then_timeout(recipient, *, idempotency_key, credential_env):
        accepted.append((recipient, idempotency_key))
        raise socket.timeout("provider response timed out")

    mail = gw.connectors.message
    monkeypatch.setattr(mail, "_deliver", accept_then_timeout)
    pending = gw.call(TOKEN, tool, **request)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    action_hash = pending.record["approval_action_hash"]
    assert gw.grant(TOKEN, _approval(gw, action_hash, "mail-provider-timeout")).reason is R.OK
    cap = gw.approvals.capabilities.find(request["transition_id"])
    before = gw.marking

    failed = gw.call(TOKEN, tool, **request)
    assert failed.reason is R.OUTCOME_UNKNOWN and failed.decision.value == "deny"
    assert failed.data["effect"] == "outcome_unknown"
    assert failed.record["reason_code"] == "outcome_unknown"
    assert failed.record["send_mode"] == "live"
    assert failed.record["approval_action_hash"] == action_hash
    assert gw.marking != before and cap.uses == 0

    retry = gw.call(TOKEN, tool, **request)
    assert retry.reason is R.OUTCOME_UNKNOWN and retry.decision.value == "deny"
    assert retry.record["marking_before"] == retry.record["marking_after"] == failed.marking
    with pytest.raises(OutcomeUnknown, match="MAIL_OUTCOME_UNKNOWN"):
        mail.execute("another-key", request["args"], action_hash=action_hash)
    assert accepted == [("qa@example.com", crypto.hash_json(["owner-A", request["idempotency_key"]]))]
    assert verify_chain(gw.audit.records) == gw.audit.audit_root

    next_run = _live()
    assert next_run.run_id != gw.run_id
    ir = _chain_ir([(request["transition_id"], tool, request["args"])])
    assert _load(next_run, ir, "mail-connector-next-run")["reason_code"] == R.OK.value
    result = dispatch(next_run, TOKEN, tool, request)
    assert result["reason_code"] == R.PENDING_OWNER_APPROVAL.value
    pending = result["pending"]
    assert pending["action_hash"] == action_hash
    assert pending["uncertain_attempt"] == {
        "run_id": gw.run_id, "kind": "send", "tool": tool, "code": "previous_attempt_outcome_unknown",
    }
    warning = uncertain_attempt_warning(pending)
    assert "이전 시도 결과 불확실" in warning and gw.run_id in warning
    assert warning in render_pending_t2(pending)
    monkeypatch.setattr(next_run.connectors.message, "_deliver", accept_then_timeout)
    assert next_run.grant(TOKEN, _approval(next_run, action_hash, "mail-next-run")).reason is R.OK
    next_cap = next_run.approvals.capabilities.find(request["transition_id"])
    before = next_run.marking
    denied = next_run.call(TOKEN, tool, **request)
    assert denied.reason is R.OUTCOME_UNKNOWN and denied.decision.value == "deny"
    assert denied.record["reason_code"] == "outcome_unknown"
    assert denied.record["marking_before"] == denied.record["marking_after"] == next_run.marking == before
    assert denied.data["uncertain_attempt"] == pending["uncertain_attempt"]
    assert next_cap.uses == 1
    assert len(accepted) == 1


def test_live_p16_mail_connector_replays_same_action_hash(monkeypatch):
    """LIVE-P16, 계약 3·7단계: 커넥터는 같은 승인 해시의 발송을 한 번만 실행한다."""
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    mail = gw.connectors.message
    deliveries = []
    monkeypatch.setattr(mail, "_deliver", lambda recipient, **kw: deliveries.append(recipient))

    pending = gw.call(TOKEN, tool, **request)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    action_hash = pending.record["approval_action_hash"]
    assert gw.grant(TOKEN, _approval(gw, action_hash, "mail-connector-replay")).reason is R.OK
    first = mail.execute(request["idempotency_key"], request["args"], action_hash=action_hash)
    replay = mail.execute("another-key", request["args"], action_hash=action_hash)
    assert first["effect"] == "executed"
    assert replay == {**first, "effect": "idempotent_replay"}
    assert deliveries == ["qa@example.com"] and mail.count == 1


def test_live_p16_mail_send_mode_in_audit_and_owner_approval_data(monkeypatch, tmp_path):
    """LIVE-P16, 계약 6~7단계: 오너 승인 대기 데이터와 감사에 발신 모드를 표시한다."""
    for live_send, mode in ((False, "dry-run"), (True, "live")):
        monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / f"mail-{mode}.sqlite3"))
        gw, tool, request = _mail_request(monkeypatch, live_send=live_send, allowed="qa@example.com")
        deliveries = []
        monkeypatch.setattr(gw.connectors.message, "_deliver",
                            lambda recipient, **kw: deliveries.append(recipient))

        pending = dispatch(gw, TOKEN, tool, request)
        assert pending["reason_code"] == R.PENDING_OWNER_APPROVAL.value
        assert pending["pending"]["send_mode"] == mode
        assert gw.audit.records[-1]["send_mode"] == mode
        action_hash = pending["pending"]["action_hash"]
        assert gw.grant(TOKEN, _approval(gw, action_hash, f"mail-mode-{mode}")).reason is R.OK

        executed = gw.call(TOKEN, tool, **request)
        assert executed.reason is R.OK
        assert executed.record["send_mode"] == mode
        assert deliveries == (["qa@example.com"] if live_send else [])
        assert verify_chain(gw.audit.records) == gw.audit.audit_root


def test_live_p20_mail_transport_exception_redacts_credentials(monkeypatch, caplog):
    """LIVE-P20, 계약 7단계: 전송 예외의 자격증명은 로그와 트레이스백에 남지 않는다."""
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    credential = "test-mail-key-9be72"

    def fail_delivery(recipient, **kwargs):
        raise RuntimeError(f"transport rejected credential {credential}")

    monkeypatch.setattr(gw.connectors.message, "_deliver", fail_delivery)
    pending = gw.call(TOKEN, tool, **request)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    action_hash = pending.record["approval_action_hash"]
    assert gw.grant(TOKEN, _approval(gw, action_hash, "mail-transport-error")).reason is R.OK
    before = gw.marking
    cap = gw.approvals.capabilities.find(request["transition_id"])
    uses = cap.uses

    with pytest.raises(RuntimeError, match="^MAIL_TRANSPORT_FAILED$") as caught:
        gw.call(TOKEN, tool, **request)
    assert credential not in str(caught.value)
    assert credential not in "".join(traceback.format_exception(caught.value))
    assert credential not in caplog.text
    assert "MAIL_TRANSPORT_FAILED RuntimeError" in caplog.text
    assert gw.marking == before and cap.uses == uses


@live_p("LIVE-P68")
def test_live_p68_mail_audits_success_only_after_successful_delivery(monkeypatch, tmp_path):
    from .test_audit_persist import configure

    _, audit_path, _, _ = configure(monkeypatch, tmp_path)
    gw, tool, request = _mail_request(monkeypatch, live_send=True, allowed="qa@example.com")
    deliveries = []

    def deliver(recipient, **kwargs):
        deliveries.append(recipient)
        if len(deliveries) == 1:
            raise RuntimeError("transport rejected")

    monkeypatch.setattr(gw.connectors.message, "_deliver", deliver)
    pending = gw.call(TOKEN, tool, **request)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    approval = _approval(gw, pending.record["approval_action_hash"], "mail-audit-retry")
    assert gw.grant(TOKEN, approval).reason is R.OK
    with pytest.raises(RuntimeError, match="^MAIL_TRANSPORT_FAILED$"):
        gw.call(TOKEN, tool, **request)
    assert gw.call(TOKEN, tool, **request).reason is R.OK
    assert deliveries == ["qa@example.com"] * 2

    records = [row for row in gw.audit.records if row["tool"] == tool and row["transition_id"] == "MSG"]
    assert [row["reason_code"] for row in records] == [
        "pending_owner_approval", "effect_attempt", "effect_failed", "effect_attempt", "ok",
    ]
    assert records[2]["marking_before"] == records[2]["marking_after"]
    assert audit_path.read_bytes() == b"".join(dumps(row) + b"\n" for row in gw.audit.records)
    assert verify_chain(gw.audit.records) == gw.audit.audit_root


@live_p("LIVE-P16")
def test_live_p16_mail_default_keys_survive_restart(monkeypatch):
    prepared_keys = []
    idempotency_keys = []
    contexts = []

    def prepare(self, key, payload):
        prepared_keys.append(key)

    monkeypatch.setattr(MailConnector, "prepare", prepare)
    for attempt in range(2):
        gw, tool, request = _mail_request(
            monkeypatch, live_send=True, allowed="qa@example.com", nonce=f"mail-default-{attempt}",
        )
        if attempt:
            gw.call(TOKEN, "gw.calendar.availability")
        request.pop("idempotency_key")
        pending = gw.call(TOKEN, tool, **request)
        assert pending.reason is R.PENDING_OWNER_APPROVAL
        idempotency_keys.append(pending.record["idempotency_key"])
        contexts.append((gw.run_id, gw.ir_hash, pending.record["seq"]))

    (first_run, first_ir, first_seq), (second_run, second_ir, second_seq) = contexts
    assert first_run != second_run and first_ir == second_ir and first_seq != second_seq
    assert idempotency_keys[0] == idempotency_keys[1]
    assert prepared_keys == [crypto.hash_json(["owner-A", idempotency_keys[0]])] * 2
