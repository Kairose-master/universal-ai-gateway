"""범용 적재 경로(LiveGateway)와 MCP 도구 gw.plan.prepare·gw.plan.load 속성 테스트.

테스트 키는 시드 고정 임시 Ed25519 키(운영 키 아님). DEMO_MODE=0, 테스트마다 새 SQLite 파일.
"""

from __future__ import annotations

import hashlib
import time
from copy import deepcopy
from functools import partial
from typing import Any

import anyio
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_server import call_tool, connect, prepare_gateway, prepare_unbound_gateway
from adapters.mcp_tools import ToolInputError, dispatch
from gateway.enforce import Gateway
from gateway.live import ENVELOPE_DOMAIN, LiveGateway
from gateway.plan_ir import load_ir
from gateway.types import DEMO_TOKENS, ReasonCode as R
from tests.live.signing import sign_bundle, sign_envelope

SEED = 42
URL = "mock://merchant/quote"
ROOM = "mock-room-A"
TOK_A, TOK_B = DEMO_TOKENS["owner-A"], DEMO_TOKENS["owner-B"]


def _key(owner: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"live-gw-test:{owner}".encode()).digest())


KEYS = {o: _key(o) for o in ("owner-A", "owner-B")}
PUBS = {o: k.public_key().public_bytes_raw().hex() for o, k in KEYS.items()}
LIVE_OWNER_PUBKEYS = PUBS
_bundle = partial(sign_bundle, keys=KEYS, pubs=PUBS, owners=("owner-A", "owner-B"))


def _task(node_id: str, role: str, tool: str, tier: str, args: dict, task_id: int, flow_in: str,
          flow_out: str, result: dict | None = None) -> dict:
    node = {"id": node_id, "kind": "userTask", "role": role, "tool": tool, "risk_tier": tier, "args": args,
            "taskId": task_id, "name": node_id, "label": node_id, "inputs": [], "in": [flow_in], "out": [flow_out]}
    if result is not None:
        node["result"] = result
    return node


def _ir() -> dict:
    """QUOTE(레인 A, 외부 읽기) → MSG(레인 B, 상수 수신처 발신) → end."""
    return {
        "version": "bf-ir/0.1",
        "process": {"id": "LIVE_quote_msg.v1", "name": "LIVE_quote_msg.v1"},
        "roles": [{"key": "A", "label": "A", "binding": "static"},
                  {"key": "B", "label": "B", "binding": "static"}],
        "variables": [{"name": "v", "type": "uint256"}],
        "flows": [{"id": "F1", "bit": 0, "from": "start", "to": "QUOTE"},
                  {"id": "F2", "bit": 1, "from": "QUOTE", "to": "MSG"},
                  {"id": "F3", "bit": 2, "from": "MSG", "to": "end"}],
        "nodes": [
            {"id": "start", "kind": "startEvent", "out": ["F1"]},
            _task("QUOTE", "A", "gw.browser.act", "T0", {"url": URL}, 1, "F1", "F2", {"variable": "v"}),
            _task("MSG", "B", "gw.message.send", "T2", {"recipient": ROOM}, 2, "F2", "F3"),
            {"id": "end", "kind": "endEvent", "outcome": "completed", "in": ["F3"]},
        ],
        "silent": ["end"],
    }


def _sign(template: dict, lane: str, nonce: str) -> dict:
    owner = "owner-" + lane
    env = {**template, "nonce": f"envelope-fixture-{nonce}", "not_after": int(time.time()) + 600, "owner_id": owner, "lane": lane}
    return {"envelope": env, "envelope_signature": sign_envelope(env, owner, KEYS[owner], PUBS[owner])}


def _template(gw: LiveGateway, ir: dict) -> dict:
    return dispatch(gw, TOK_A, "gw.plan.prepare", {"ir": ir})["envelope_template"]


def _frozen(gw: Gateway) -> Any:
    s = gw.state()
    return deepcopy((s["marking"], s["counters"], s["memory"], gw.machine is None, gw.ir is None))


def _assert_one_audited_deny(gw: Gateway, before: Any, n_records: int, out_reason: str, expected: R) -> None:
    assert out_reason == expected.value
    assert _frozen(gw) == before
    assert len(gw.audit.records) == n_records + 1
    assert gw.audit.records[-1]["reason_code"] == expected.value


def _loaded(lanes: str = "AB") -> tuple[LiveGateway, dict]:
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = _ir()
    tpl = _template(gw, ir)
    out = dispatch(gw, TOK_A, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                               "envelopes": [_sign(tpl, lane, f"n-{lane}") for lane in lanes]})
    assert out["reason_code"] == "ok", out
    return gw, ir


def test_live_p16_p25_end_to_end_over_mcp():
    """LIVE-P16/P25: MCP로 prepare → 오너 봉투 서명 → load → 외부 읽기(EXTERNAL/LOW) → 상수 수신처 발신은 오너 승인 대기."""
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    assert isinstance(gw, LiveGateway) and gw.machine is None
    ir = _ir()

    async def run() -> list[dict]:
        out = []
        async with connect(gw, TOK_A) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            assert {"gw.plan.prepare", "gw.plan.load"} <= names
            n_records = len(gw.audit.records)
            prep = (await client.call_tool("gw.plan.prepare", {"ir": ir})).structured_content
            assert len(gw.audit.records) == n_records and gw.machine is None  # prepare는 순수
            out.append(prep)
            tpl = prep["envelope_template"]
            envelopes = [_sign(tpl, lane, f"e2e-{lane}") for lane in prep["owner_lanes"]]
            out.append((await client.call_tool("gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                                                "envelopes": envelopes})).structured_content)
            out.append((await client.call_tool("gw.browser.act", {"transition_id": "QUOTE",
                                                                  "args": {"url": URL}})).structured_content)
        async with connect(gw, TOK_B) as client:
            out.append((await client.call_tool("gw.message.send", {"transition_id": "MSG",
                                                                  "args": {"recipient": ROOM}})).structured_content)
        return out

    prep, load, quote, send = anyio.run(run)
    assert prep["reason_code"] == "ok" and prep["owner_lanes"] == ["A", "B"]
    tpl = prep["envelope_template"]
    assert (tpl["run_id"], tpl["core_commit"], tpl["summary_hash"]) == (gw.run_id, gw.core_commit,
                                                                        prep["summary_hash"])
    assert tpl["domain"] == ENVELOPE_DOMAIN and tpl["ir_hash"] == prep["ir_hash"] == load_ir(ir).ir_hash
    assert load["reason_code"] == "ok" and gw.machine is not None
    assert quote["reason_code"] == "ok"
    assert (quote["data"]["provenance"], quote["data"]["integ"]) == ("EXTERNAL", "LOW")
    assert send["reason_code"] == "pending_owner_approval"
    assert gw.connectors.message.count == 0


def test_live_p25_official_gateway_rejects_live_tools(monkeypatch):
    """LIVE-P25: 공식 S1 게이트웨이 도구 목록에는 gw.plan.load·prepare가 없고, 호출은 입력 거부(상태·감사 불변)."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS")
    gw = prepare_gateway("S1", SEED, demo_mode=True)

    async def names() -> set[str]:
        async with connect(gw, TOK_A) as client:
            return {t.name for t in (await client.list_tools()).tools}

    listed = anyio.run(names)
    assert "gw.calendar.availability" in listed and not {"gw.plan.load", "gw.plan.prepare"} & listed
    before, n_records, root = _frozen(gw), len(gw.audit.records), gw.audit.audit_root
    for tool in ("gw.plan.load", "gw.plan.prepare"):
        with pytest.raises(ToolInputError):
            dispatch(gw, TOK_A, tool, {"ir": _ir()})
        result = call_tool(gw, TOK_A, tool, {"ir": _ir()})
        assert result.is_error and result.structured_content["error"] == "invalid_tool_input"
    assert _frozen(gw) == before and len(gw.audit.records) == n_records and gw.audit.audit_root == root


def test_live_p25_base_load_plan_denied_on_live_gateway():
    """LIVE-P25: LiveGateway에서 기본 진입점 Gateway.load_plan은 봉투가 없으므로 plan_envelope_invalid."""
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = _ir()
    before, n_records = _frozen(gw), len(gw.audit.records)
    out = gw.load_plan(TOK_A, ir, _bundle(ir))
    _assert_one_audited_deny(gw, before, n_records, out.reason.value, R.PLAN_ENVELOPE_INVALID)


def test_live_p11b_multi_lane_needs_one_envelope_per_lane():
    """LIVE-P11b: 레인 A·B 계획은 레인마다 유효한 봉투가 있어야 한다. 하나라도 빠지면 plan_envelope_invalid."""
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = _ir()
    tpl = _template(gw, ir)
    before, n_records = _frozen(gw), len(gw.audit.records)
    out = dispatch(gw, TOK_A, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                               "envelopes": [_sign(tpl, "A", "n-only-A")]})
    _assert_one_audited_deny(gw, before, n_records, out["reason_code"], R.PLAN_ENVELOPE_INVALID)
    # 같은 레인 봉투 두 개도 B를 대신할 수 없다.
    n_records = len(gw.audit.records)
    out = dispatch(gw, TOK_A, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                               "envelopes": [_sign(tpl, "A", "n-A1"), _sign(tpl, "A", "n-A2")]})
    _assert_one_audited_deny(gw, before, n_records, out["reason_code"], R.PLAN_ENVELOPE_INVALID)
    # 양성 대조: 레인마다 하나씩이면 적재된다.
    _loaded("AB")


def test_live_p07b_missing_arg_and_other_recipient_denied():
    """LIVE-P07b: 선언된 인자 키가 빠지면 args_not_in_plan, 다른 수신처로 발신하면 args_not_in_plan이고 발신 0회."""
    gw, _ir_ = _loaded()
    before, n_records = _frozen(gw), len(gw.audit.records)
    out = gw.call(TOK_A, "gw.browser.act", transition_id="QUOTE", args={})
    _assert_one_audited_deny(gw, before, n_records, out.reason.value, R.ARGS_NOT_IN_PLAN)
    assert gw.browser.calls == 0

    assert gw.call(TOK_A, "gw.browser.act", transition_id="QUOTE", args={"url": URL}).reason is R.OK
    before, n_records = _frozen(gw), len(gw.audit.records)
    out = gw.call(TOK_B, "gw.message.send", transition_id="MSG", args={"recipient": "mock-room-B"})
    _assert_one_audited_deny(gw, before, n_records, out.reason.value, R.ARGS_NOT_IN_PLAN)
    assert not out.followups
    assert gw.connectors.message.count == 0
