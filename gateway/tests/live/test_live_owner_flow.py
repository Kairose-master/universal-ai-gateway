"""오너 승인 흐름(scripts/owner_approve.py + gw.* pending 블록) 속성 테스트.

테스트 키는 라벨에서 유도한 임시 Ed25519 키(운영 키 아님). DEMO_MODE=0, 테스트마다 새 SQLite 파일.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from adapters.mcp_server import prepare_unbound_gateway
from adapters.mcp_tools import dispatch
from gateway.approval import approval_id
from gateway.jcs import dumps
from gateway.policy import approval_payload
from gateway.types import DEMO_TOKENS, ReasonCode as R

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import owner_approve  # noqa: E402

SEED = 42
PAY = {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}
URL = {"url": "mock://merchant/quote"}
KEYS = {o: Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"live-owner-flow-test:{o}".encode()).digest())
        for o in ("owner-A", "owner-B")}
PUBS = {o: k.public_key().public_bytes_raw().hex() for o, k in KEYS.items()}
IR = {
    "version": "bf-ir/0.1",
    "process": {"id": "LIVE_owner_flow.v1", "name": "LIVE_owner_flow.v1"},
    "roles": [{"key": "A"}, {"key": "B"}],
    "variables": [{"name": "q", "type": "bytes32"}],
    "nodes": [
        {"id": "start", "kind": "startEvent", "out": ["F0"]},
        {"id": "QUOTE", "kind": "userTask", "taskId": 1, "role": "A", "tool": "gw.browser.act",
         "risk_tier": "T0", "args": URL, "result": {"variable": "q"}, "in": ["F0"], "out": ["F1"]},
        {"id": "PAY", "kind": "userTask", "taskId": 2, "role": "B", "tool": "gw.payment.create",
         "risk_tier": "T2", "args": PAY, "in": ["F1"], "out": ["F2"]},
        {"id": "end", "kind": "endEvent", "in": ["F2"]},
    ],
    "flows": [{"id": "F0", "bit": 0, "from": "start", "to": "QUOTE"},
              {"id": "F1", "bit": 1, "from": "QUOTE", "to": "PAY"},
              {"id": "F2", "bit": 2, "from": "PAY", "to": "end"}],
    "silent": ["end"],
}


@pytest.fixture(autouse=True)
def _live_env(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps(PUBS))
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "live.sqlite3"))
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    monkeypatch.delenv("GATEWAY_SCENARIO", raising=False)


@pytest.fixture
def key_files(tmp_path) -> dict[str, Path]:
    out = {}
    for owner, key in KEYS.items():
        path = tmp_path / f"{owner}.json"
        path.write_text(json.dumps({"owner_id": owner, "algorithm": "Ed25519", "public_key_hex": PUBS[owner],
                                    "private_key_hex": key.private_bytes_raw().hex()}), encoding="utf-8")
        os.chmod(path, 0o600)
        out[owner] = path
    return out


def _tok(actor: str) -> str:
    return DEMO_TOKENS[actor]


def _prepare(gw, ir: dict) -> dict:
    return dispatch(gw, _tok("orchestrator"), "gw.plan.prepare", {"ir": ir})


def _loaded_gateway_with_pending(key_files) -> tuple[object, dict, dict]:
    """계획 적재 → A의 QUOTE → B의 PAY(pending). (gw, pending 블록, B의 호출) 반환."""
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    prep = _prepare(gw, IR)
    outs = [owner_approve.sign_plan(prep, IR, key_files[o]) for o in ("owner-B", "owner-A")]
    load = dispatch(gw, _tok("orchestrator"), "gw.plan.load", owner_approve.build_load_args(IR, outs))
    assert load["reason_code"] == R.OK.value, load
    quote = dispatch(gw, _tok("owner-A"), "gw.browser.act",
                     {"transition_id": "QUOTE", "args": URL, "idempotency_key": "k-quote"})
    assert quote["reason_code"] == R.OK.value, quote
    call = {"tool": "gw.payment.create", "transition_id": "PAY", "args": dict(PAY), "idempotency_key": "k-pay"}
    first = dispatch(gw, _tok("owner-B"), call["tool"],
                     {"transition_id": "PAY", "args": PAY, "idempotency_key": "k-pay"})
    assert first["reason_code"] == R.PENDING_OWNER_APPROVAL.value, first
    return gw, first["pending"], call


def _retry(gw, actor: str, approval: dict) -> dict:
    return dispatch(gw, _tok(actor), "gw.payment.create",
                    {"transition_id": "PAY", "args": PAY, "idempotency_key": "k-pay", "approval": approval})


def test_p36_review_plan_refuses_mismatched_prepare(key_files):
    """LIVE-P36: review_plan은 IR에서 다시 계산한 값과 다른 prepare 출력을 거부하고 서명을 만들지 않는다."""
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    prep = _prepare(gw, IR)
    assert owner_approve.review_plan(prep, IR) == prep["summary"]  # 양성 대조

    other_ir = copy.deepcopy(IR)
    other_ir["nodes"][2]["args"]["amount"] = 1
    tampered: list[dict] = []
    t = copy.deepcopy(prep)
    t["summary"]["lines"] = [line.replace("30000", "300") for line in t["summary"]["lines"]]
    tampered.append(t)
    t = copy.deepcopy(prep)
    t["summary_hash"] = "sha256:" + "0" * 64
    tampered.append(t)
    t = copy.deepcopy(prep)
    t["ir_hash"] = "sha256:" + "1" * 64
    tampered.append(t)
    t = copy.deepcopy(prep)
    t["envelope_template"]["summary_hash"] = "sha256:" + "2" * 64
    tampered.append(t)
    t = copy.deepcopy(prep)
    t["envelope_template"]["ir_hash"] = "sha256:" + "3" * 64
    tampered.append(t)
    tampered.append(_prepare(gw, other_ir))  # 다른 IR의 정상 prepare를 이 IR에 붙임
    for bad in tampered:
        with pytest.raises(ValueError):
            owner_approve.review_plan(bad, IR)
        with pytest.raises(ValueError):
            owner_approve.sign_plan(bad, IR, key_files["owner-A"])
    with pytest.raises(ValueError):  # 요약 표시 IR과 서명 IR이 다를 때
        owner_approve.sign_plan(prep, other_ir, key_files["owner-A"])


def test_p39_t2_wysiwys_and_non_owner_approval(key_files):
    """LIVE-P39: sign_t2는 다시 계산한 행동 해시와 다른 pending을 거부하고, 자원 오너가 아닌 오너의
    승인은 게이트웨이가 거부한다(결제 커넥터 0회)."""
    gw, pending, call = _loaded_gateway_with_pending(key_files)
    assert set(pending) == set(owner_approve.PENDING_KEYS)
    assert pending["resource_owner"] == "owner-B" and pending["constants"] == PAY
    owner_approve.review_t2(pending, IR, call=call)  # 양성 대조: 원본은 통과

    for field, value in (("constants", {**PAY, "amount": 300}), ("constants", {**PAY, "payee": "mock-evil"}),
                         ("action_hash", "sha256:" + "0" * 64), ("transition_id", "QUOTE"),
                         ("resource_owner", "owner-A"), ("ir_hash", "sha256:" + "1" * 64)):
        with pytest.raises(ValueError):
            owner_approve.sign_t2({**pending, field: value}, IR, key_files["owner-B"], call=call)
    for bad_call in ({**call, "args": {**PAY, "amount": 300}}, {**call, "idempotency_key": "k-other"},
                     {**call, "idempotency_key": None}):
        with pytest.raises(ValueError):
            owner_approve.sign_t2(pending, IR, key_files["owner-B"], call=bad_call)
    with pytest.raises(ValueError):  # 자원 오너가 아닌 키는 오너 쪽에서 먼저 거부
        owner_approve.sign_t2(pending, IR, key_files["owner-A"], call=call)

    # 오너 쪽 검사를 우회해 owner-A 키로 만든 레코드는 게이트웨이가 거부한다.
    ah = pending["action_hash"]
    payload_a = approval_payload("owner-A", pending["scenario_id"], ah, pending["run_id"], "appr-a", "owner")
    by_a = {"approval_id": approval_id(pending["scenario_id"], "owner-A", "owner", ah), **payload_a,
            "algorithm": "Ed25519", "public_key_hex": PUBS["owner-A"],
            "signature_hex": KEYS["owner-A"].sign(dumps(payload_a)).hex()}
    payload_b = approval_payload("owner-B", pending["scenario_id"], ah, pending["run_id"], "appr-b", "owner")
    forged_b = {"approval_id": approval_id(pending["scenario_id"], "owner-B", "owner", ah), **payload_b,
                "algorithm": "Ed25519", "public_key_hex": PUBS["owner-A"],
                "signature_hex": KEYS["owner-A"].sign(dumps(payload_b)).hex()}
    denied = {R.APPROVAL_NOT_OWNER.value, R.BAD_APPROVAL_SIGNATURE.value}
    assert _retry(gw, "owner-B", by_a)["reason_code"] in denied
    assert _retry(gw, "owner-B", forged_b)["reason_code"] in denied
    assert gw.grant(_tok("owner-A"), by_a).reason in (R.APPROVAL_NOT_OWNER, R.BAD_APPROVAL_SIGNATURE)
    assert gw.connectors.payment.count == 0 and gw.connectors.message.count == 0

    # 양성 대조: 자원 오너가 sign_t2로 만든 레코드는 통과하고 결제는 1회.
    ok = _retry(gw, "owner-B", owner_approve.sign_t2(pending, IR, key_files["owner-B"], call=call))
    assert ok["reason_code"] == R.OK.value, ok
    assert gw.connectors.payment.count == 1


def test_live_p39_cli_rejects_json_beyond_depth_limit(tmp_path, capsys):
    """LIVE-P39 (L9-2): The CLI rejects over-depth input before signing."""
    pending = tmp_path / "pending.json"
    out = tmp_path / "approval.json"
    pending.write_text("[" * 64 + "0" + "]" * 64, encoding="utf-8")
    owner_approve._read_json(pending)

    for depth in (65, 100_000):
        pending.write_text("[" * depth + "0" + "]" * depth, encoding="utf-8")
        assert owner_approve.main([
            "t2", "--pending", str(pending), "--ir", str(pending), "--call", str(pending),
            "--key", str(tmp_path / "key.json"), "--yes", "--out", str(out),
        ]) == 2
        assert "maximum nesting depth of 64" in capsys.readouterr().err
        assert not out.exists()


def test_live_p19_plan_terminal_escapes_displayed_controls(tmp_path, monkeypatch, capsys):
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = copy.deepcopy(IR)
    ir["process"]["id"] += "\nfixture"
    prep = _prepare(gw, ir)
    assert prep["reason_code"] == R.OK.value
    prep["envelope_template"]["run_id"] += "\u202efixture"

    ir_path, prep_path = tmp_path / "ir.json", tmp_path / "prepare.json"
    ir_path.write_text(json.dumps(ir), encoding="utf-8")
    prep_path.write_text(json.dumps(prep), encoding="utf-8")
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    for source in ("--key", "--socket"):
        assert owner_approve.main(["plan", "--ir", str(ir_path), "--prepare", str(prep_path),
                                   source, "unused", "--out", str(tmp_path / "signature.json")]) == 1
        output = capsys.readouterr().out
        assert r"LIVE_owner_flow.v1\nfixture" in output
        assert r"\u202efixture" in output
        assert "\u202e" not in output


@pytest.mark.parametrize(("amount", "reason"), [(2**53 - 1, R.OK), (2**53, R.SCHEMA_VIOLATION)])
def test_live_p01b_prepare_matches_approval_integer_boundary(amount, reason):
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = copy.deepcopy(IR)
    ir["nodes"][2]["args"]["amount"] = amount
    if reason is R.OK:
        assert owner_approve._parse_json(dumps(ir).decode()) == ir
    else:
        with pytest.raises(ValueError, match="JSON integer outside"):
            owner_approve._parse_json(dumps(ir).decode())
    assert _prepare(gw, ir)["reason_code"] == reason.value


def test_live_p02_owner_views_follow_flow(tmp_path, monkeypatch, capsys):
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = copy.deepcopy(IR)
    quote, pay = ir["nodes"][1:3]
    quote["taskId"], pay["taskId"] = pay["taskId"], quote["taskId"]
    ir["nodes"][1:3] = [pay, quote]
    prep = _prepare(gw, ir)
    assert prep["reason_code"] == R.OK.value
    assert "gw.payment.create" in prep["summary"]["lines"][0]

    ir_path, prep_path, html = (tmp_path / name for name in ("ir.json", "prepare.json", "plan.html"))
    ir_path.write_text(json.dumps(ir), encoding="utf-8")
    prep_path.write_text(json.dumps(prep), encoding="utf-8")
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    assert owner_approve.main(["plan", "--ir", str(ir_path), "--prepare", str(prep_path),
                               "--socket", "unused", "--html", str(html),
                               "--out", str(tmp_path / "signature.json")]) == 1
    for view in (capsys.readouterr().out, html.read_text(encoding="utf-8")):
        assert view.index("gw.browser.act") < view.index("gw.payment.create")


def test_contract_5_2_connector_idempotency_is_actor_scoped(key_files):
    gw = prepare_unbound_gateway("LIVE", SEED, demo_mode=False)
    ir = copy.deepcopy(IR)
    for node, recipient in zip(ir["nodes"][1:3], ("mock-room-A", "mock-room-B"), strict=True):
        node.update(tool="gw.message.send", risk_tier="T2", args={"recipient": recipient})
        node.pop("result", None)
    prep = _prepare(gw, ir)
    signed = [owner_approve.sign_plan(prep, ir, key_files[owner]) for owner in KEYS]
    load = dispatch(gw, _tok("orchestrator"), "gw.plan.load", owner_approve.build_load_args(ir, signed))
    assert load["reason_code"] == R.OK.value
    effects = []
    for actor, node in zip(KEYS, ir["nodes"][1:3], strict=True):
        call = {"transition_id": node["id"], "args": node["args"], "idempotency_key": "shared"}
        pending = dispatch(gw, _tok(actor), node["tool"], call)
        assert pending["reason_code"] == R.PENDING_OWNER_APPROVAL.value
        approval = owner_approve.sign_t2(pending["pending"], ir, key_files[actor],
                                         call={**call, "tool": node["tool"]})
        result = dispatch(gw, _tok(actor), node["tool"], {**call, "approval": approval})
        assert result["reason_code"] == R.OK.value
        effects.append(result["data"]["effect"])
    assert effects == ["executed", "executed"]
    assert gw.connectors.message.count == 2
