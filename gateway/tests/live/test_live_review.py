"""코어 확장 리뷰 1(core-extension-review-1) 항목에 대응하는 범용 경로 속성 테스트.

테스트 키는 라벨에서 유도한 임시 Ed25519 키(운영 키 아님). DEMO_MODE=0, 테스트마다 새 SQLite 파일.
"""

from __future__ import annotations

import hashlib
import json
import time
from copy import deepcopy
from pathlib import Path
from typing import Any

import anyio
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_server import connect, gateway_from_env, prepare_gateway, prepare_unbound_gateway
from adapters.mcp_tools import ToolInputError, dispatch
from gateway.demo import S1_IR, S3_IR
from gateway.enforce import Gateway
from gateway.jcs import dumps
from gateway.live import LiveGateway
from gateway.plan_ir import load_ir
from gateway.types import DEMO_TOKENS, ReasonCode as R
from tests import sign_helpers

SEED = 42
IR_PATH = Path(__file__).parent / "fixtures" / "ir" / "live-pay-ext.json"
OWNERS = ("owner-A", "owner-B", "owner-C")


def _key(owner: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"live-review-test:{owner}".encode()).digest())


KEYS = {o: _key(o) for o in OWNERS}
PUBS = {o: k.public_key().public_bytes_raw().hex() for o, k in KEYS.items()}


@pytest.fixture(autouse=True)
def _live_env(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(PUBS))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    monkeypatch.delenv("GATEWAY_SCENARIO", raising=False)


def _ir(process_id: str = "LIVE_pay_ext.v1") -> dict:
    """레인 A 하나: QUOTE(외부 읽기) → PAY → MSG."""
    ir = json.loads(IR_PATH.read_text("utf-8"))
    ir["process"] = {"id": process_id, "name": process_id}
    return ir


def _bundle(ir: dict, keys: dict[str, Ed25519PrivateKey] = KEYS, pubs: dict[str, str] = PUBS) -> dict:
    plan = load_ir(ir)
    return {"algorithm": "Ed25519", "ir_hash": plan.ir_hash, "signatures": [
        {"lane": lane, "owner_id": "owner-" + lane, "public_key_hex": pubs["owner-" + lane],
         "signature_hex": keys["owner-" + lane].sign(plan.ir_hash.encode()).hex()}
        for lane in plan.owner_lanes]}


def _envelope(gw: LiveGateway, ir: dict, lane: str, nonce: str, *, owner: str | None = None,
              keys: dict[str, Ed25519PrivateKey] = KEYS, pubs: dict[str, str] = PUBS) -> dict:
    # 검증에 실패한 IR이면 prepare의 봉투 틀은 null이다. 그런 IR은 봉투 검사 전에 거부된다.
    template = dispatch(gw, DEMO_TOKENS["owner-A"], "gw.plan.prepare", {"ir": ir})["envelope_template"] or {}
    owner = owner or "owner-" + lane
    env = {**template, "nonce": f"envelope-fixture-{nonce}", "not_after": int(time.time()) + 600, "owner_id": owner, "lane": lane}
    sig = {"owner_id": owner, "public_key_hex": pubs[owner], "signature_hex": keys[owner].sign(dumps(env)).hex()}
    return {"envelope": env, "envelope_signature": sig}


def _load(gw: LiveGateway, token: str, ir: dict, nonce: str, **extra: Any) -> dict:
    args = {"ir": ir, "signatures": _bundle(ir), "envelopes": [_envelope(gw, ir, "A", nonce)], **extra}
    return dispatch(gw, token, "gw.plan.load", args)


def _frozen(gw: Gateway) -> Any:
    s = gw.state()
    return deepcopy((s["marking"], s["counters"], s["memory"]))


def _not_installed(gw: Gateway) -> bool:
    return gw.ir is None and gw.machine is None


def _live() -> LiveGateway:
    return prepare_unbound_gateway("LIVE", SEED, demo_mode=False)


def test_live_p26_unbound_requires_demo_mode_zero(monkeypatch):
    """LIVE-P26 (R5-1): 오너 승인 경로는 DEMO_MODE=0에서만 열린다."""
    for mode, override in [
        ("1", None), ("1", False), (None, False), ("", False), (" 0 ", False), ("0", True),
    ]:
        with monkeypatch.context() as case_env:
            if mode is None:
                case_env.delenv("DEMO_MODE")
            else:
                case_env.setenv("DEMO_MODE", mode)
            with pytest.raises((ValueError, RuntimeError), match="DEMO_MODE"):
                prepare_unbound_gateway("LIVE", SEED, demo_mode=override)


def test_live_p26_unbound_rejects_official_and_malformed_ids():
    """LIVE-P26 (R3/H-1/M-2): prepare_unbound_gateway는 정규화 후 S1~S3, 빈 값, 형식 밖 id를 ValueError로 거부한다."""
    for bad in ["S1", "s1", " S2 ", "S3\n", "", " \t\n", "LIVE_X", "a" * 17]:
        with pytest.raises(ValueError):
            prepare_unbound_gateway(bad, SEED, demo_mode=False)


def test_live_p26_gateway_from_env_official_ids_take_prepare_gateway(monkeypatch, tmp_path):
    """LIVE-P26 (R3/H-1/M-2): GATEWAY_SCENARIO가 없거나 비었거나 S1~S3(정규화)이면 공식 픽스처 계획을 적재한 게이트웨이."""
    for index, (value, official, rel) in enumerate([
        (None, "S1", S1_IR), ("", "S1", S1_IR), (" \t\n", "S1", S1_IR), ("S1", "S1", S1_IR), (" s3 ", "S3", S3_IR),
    ]):
        with monkeypatch.context() as case_env:
            case_env.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / f"case-{index}.sqlite3"))
            case_env.setenv("DEMO_MODE", "1")
            case_env.delenv("GATEWAY_OWNER_PUBKEYS")
            if value is not None:
                case_env.setenv("GATEWAY_SCENARIO", value)
            gw = gateway_from_env()
            assert type(gw) is Gateway and gw.scenario_id == official
            assert gw.ir is not None and gw.ir.ir_hash == load_ir(sign_helpers.OFFICIAL_FIXTURES / rel).ir_hash


def test_live_p26_gateway_from_env_live_is_unbound(monkeypatch):
    """LIVE-P26 (R3/H-1): GATEWAY_SCENARIO=LIVE면 계획 없는 LiveGateway."""
    monkeypatch.setenv("GATEWAY_SCENARIO", "LIVE")
    gw = gateway_from_env()
    assert isinstance(gw, LiveGateway) and gw.scenario_id == "LIVE" and _not_installed(gw)


@pytest.mark.parametrize("official", ["S1", "S2", "S3"])
def test_live_p27_official_process_id_on_live_gateway_policy_mismatch(official):
    """LIVE-P27 (R4): 봉투·서명이 유효해도 process.id가 S1_/S2_/S3_이면 policy_mismatch, 미설치."""
    gw = _live()
    out = _load(gw, DEMO_TOKENS["owner-A"], _ir(f"{official}_x.v1"), "p27")
    assert out["reason_code"] == R.POLICY_MISMATCH.value
    assert _not_installed(gw)


def test_live_p28_official_listing_hides_live_tools_and_dispatch_leaves_no_audit(monkeypatch):
    """LIVE-P28 (R7/M-1): 공식 게이트웨이 목록에 gw.plan.load·prepare가 없고, 호출은 ToolInputError·감사 불변."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS")
    gw = prepare_gateway("S1", SEED, demo_mode=True)

    async def names() -> set[str]:
        async with connect(gw, DEMO_TOKENS["owner-A"]) as client:
            return {t.name for t in (await client.list_tools()).tools}

    listed = anyio.run(names)
    assert len(listed) == 13
    assert "gw.plan.propose" in listed and not {"gw.plan.load", "gw.plan.prepare"} & listed
    root, n_records = gw.audit.audit_root, len(gw.audit.records)
    for tool in ("gw.plan.load", "gw.plan.prepare"):
        with pytest.raises(ToolInputError):
            dispatch(gw, DEMO_TOKENS["owner-A"], tool, {"ir": _ir()})
    with pytest.raises(ToolInputError):
        dispatch(gw, DEMO_TOKENS["owner-A"], "gw.calendar.availability", {"args": "invalid"})
    assert gw.audit.audit_root == root and len(gw.audit.records) == n_records


def test_live_p28_second_load_on_live_gateway_keeps_first_plan():
    """LIVE-P28 (R7): 같은 LiveGateway의 두 번째 gw.plan.load는 plan_already_loaded, 첫 계획과 머신 유지."""
    gw = _live()
    assert _load(gw, DEMO_TOKENS["owner-A"], _ir(), "p28-first")["reason_code"] == "ok"
    first_hash, machine = gw.ir.ir_hash, gw.machine
    out = _load(gw, DEMO_TOKENS["owner-A"], _ir("LIVE_other.v1"), "p28-second")
    assert out["reason_code"] == R.PLAN_ALREADY_LOADED.value
    assert gw.ir.ir_hash == first_hash and gw.machine is machine


def test_live_p29_body_owner_claim_does_not_change_identity():
    """LIVE-P29 (R6): 본문 owner 주장은 신원을 바꾸지 않는다. 레인 없는 오너 토큰(owner-C)은 lane_mismatch, 미설치."""
    gw = _live()
    before, n_records = _frozen(gw), len(gw.audit.records)
    out = _load(gw, DEMO_TOKENS["owner-C"], _ir(), "p29-c", owner="owner-A")
    assert out["reason_code"] == R.LANE_MISMATCH.value and _not_installed(gw)
    assert _frozen(gw) == before and len(gw.audit.records) == n_records + 1
    assert gw.audit.records[-1]["actor_id"] == gw.audit.records[-1]["owner_id"] == "owner-C"

    gw = _live()
    out = _load(gw, DEMO_TOKENS["orchestrator"], _ir(), "p29-orch", owner="owner-A")
    assert out["reason_code"] == "ok"
    load_record = next(r for r in gw.audit.records if r["tool"] == "gw.plan.load")
    assert load_record["actor_id"] == load_record["owner_id"] == "orchestrator"


def test_live_p30_propose_installs_no_machine():
    """LIVE-P30 (R8): LiveGateway에서 gw.plan.propose는 머신을 설치하지 않고, 이어진 미서명 적재도 실패한다."""
    gw = _live()
    ir = _ir()
    dispatch(gw, DEMO_TOKENS["owner-A"], "gw.plan.propose", {"ir": ir})
    assert _not_installed(gw)
    out = dispatch(gw, DEMO_TOKENS["owner-A"], "gw.plan.load",
                   {"ir": ir, "envelopes": [_envelope(gw, ir, "A", "p30")]})
    assert out["reason_code"] != "ok" and _not_installed(gw)


def test_live_p31_role_key_outside_token_lanes_rejected():
    """LIVE-P31 (M-4): A/B/C(·Gateway) 밖 역할 키 "Z"는 lane_mismatch, 미설치."""
    gw = _live()
    ir = _ir()
    ir["roles"] = [{"key": "Z", "label": "Z", "binding": "static"}]
    for node in ir["nodes"]:
        if "role" in node:
            node["role"] = "Z"
    keys = {"owner-Z": KEYS["owner-A"]}
    pubs = {"owner-Z": PUBS["owner-A"]}
    out = dispatch(gw, DEMO_TOKENS["orchestrator"], "gw.plan.load", {
        "ir": ir, "signatures": _bundle(ir, keys, pubs),
        "envelopes": [_envelope(gw, ir, "Z", "p31-z", keys=keys, pubs=pubs)]})
    assert out["reason_code"] == R.LANE_MISMATCH.value and _not_installed(gw)


def test_live_p31_envelope_owner_must_be_owner_plus_lane():
    """LIVE-P31 (M-4): 봉투 owner_id가 "owner-"+lane이 아니면(레인 A에 owner-B 서명) plan_envelope_invalid, 미설치."""
    gw = _live()
    ir = _ir()
    out = dispatch(gw, DEMO_TOKENS["owner-A"], "gw.plan.load", {
        "ir": ir, "signatures": _bundle(ir), "envelopes": [_envelope(gw, ir, "A", "p31-b", owner="owner-B")]})
    assert out["reason_code"] == R.PLAN_ENVELOPE_INVALID.value and _not_installed(gw)


def test_live_p15_demo_key_rejected_when_demo_mode_off(monkeypatch):
    """LIVE-P15 (R5): demo_mode=False면 데모 키로 서명한 코어 서명·봉투는 GATEWAY_OWNER_PUBKEYS에 있어도 미설치."""
    secret = json.loads((sign_helpers.TEST_FIXTURES / ".signing-keys" / "owner-A.json").read_text("utf-8"))
    demo_key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(secret["private_key_hex"]))
    demo_pub = secret["public_key_hex"]
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": demo_pub}))
    gw = _live()
    ir = _ir()
    keys, pubs = {"owner-A": demo_key}, {"owner-A": demo_pub}
    out = dispatch(gw, DEMO_TOKENS["owner-A"], "gw.plan.load", {
        "ir": ir, "signatures": _bundle(ir, keys, pubs),
        "envelopes": [_envelope(gw, ir, "A", "p15-demo", keys=keys, pubs=pubs)]})
    assert out["reason_code"] != "ok" and _not_installed(gw)


def test_live_p26_gateway_from_env_only_literal_live_is_unbound(monkeypatch):
    """LIVE-P26 (R3/H-1): 범용 경로는 GATEWAY_SCENARIO=LIVE일 때만 열린다. 그 밖의 비공식 값은 기동 거부."""
    for value in ["S4", "live", "LIVE2", " LIVE", "LIVE ", "\tLIVE\n"]:
        with monkeypatch.context() as case_env:
            case_env.setenv("GATEWAY_SCENARIO", value)
            with pytest.raises(ValueError):
                gateway_from_env()
