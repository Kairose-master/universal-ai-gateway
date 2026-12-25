"""x402 결제 결속. P900, P901, P902, P903, P904, P905.

같은 시드의 감사 루트 비교는 P904 한 건이다.
시연 키는 이 파일과 시나리오가 메모리에서 만든다.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from gateway.types import ReasonCode
from gateway.x402 import MOCK_TEST, MockFacilitator, MockMerchant
from gateway.x402_binding import (
    FX_TABLE,
    PaymentDenied,
    X402Session,
    approval_terms_hash,
    effect,
    krw_to_atomic,
    network_decision,
)
from scripts.scenario_b3_copurchase import demo_signer, public_text, run_b3, signer_material

CLI = Path(__file__).resolve().parents[1] / "scripts/scenario_b3_copurchase.py"
SEED = 42
NOW = 1_800_000_000
PAY_TO = "mock-merchant-01"
AMOUNT_KRW = 1000
BINDING = Path(__file__).resolve().parents[1] / "gateway" / "x402_binding.py"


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


def _session(merchant: MockMerchant, signer, network: str = MOCK_TEST.caip2) -> X402Session:
    session = X402Session(
        merchant_url=merchant.premium_url,
        signer=signer,
        network=network,
        version=2,
        now=NOW,
    )
    session.merchant_counters = merchant.counters
    return session


def _gateway(session: X402Session, *, signed: bool, amount: int = AMOUNT_KRW, pay_to: str = PAY_TO):
    machine = SimpleNamespace(
        signature_reason=ReasonCode.OK if signed else ReasonCode.UNSIGNED_PLAN,
        ir=SimpleNamespace(owner_lanes=("A", "B", "C")),
    )
    gateway = SimpleNamespace(
        machine=machine,
        ir=object() if signed else None,
        x402_payment=session,
    )

    def _constants(node):
        return node.get("args", {})

    gateway._constants = _constants
    call = SimpleNamespace(
        transition_id="PAY",
        action_hash="sha256:b3-x402-pay",
        node={"args": {"amount": amount, "currency": "KRW", "payee": pay_to}},
    )
    terms = approval_terms_hash(amount_krw=amount, pay_to=pay_to, network=session.network)
    cap = SimpleNamespace(
        kind="t2",
        action="gw.payment.create",
        transition_id="PAY",
        record={"action_hash": call.action_hash, "nonce": terms},
    )
    return gateway, call, cap


def _pair(amount: str, pay_to: str = PAY_TO, network: str = MOCK_TEST.caip2):
    signer = demo_signer(SEED)
    facilitator = MockFacilitator({signer.address: signer.public_key}, clock=lambda: NOW)
    facilitator.start()
    merchant = MockMerchant(
        facilitator_url=facilitator.base_url,
        amount=amount,
        pay_to=pay_to,
        network=network,
        version=2,
        resource_url="http://127.0.0.1/premium-data",
    )
    merchant.start()
    return facilitator, merchant, signer


def test_p900_header_absent_before_all_lanes_sign():
    """P900: 전원 서명 전과 T2 승인 전에는 헤더가 없고 판매 서버 호출은 0건이다."""
    import gateway.x402_binding as binding

    assert "build_payment_header" not in binding.__all__
    assert not hasattr(binding, "build_payment_header")
    assert not hasattr(binding, "_payment_header")
    result = run_b3(SEED, payment="x402")
    assert result["pass"] is True
    partial = _step(result, "b3.partial_release")
    pending = _step(result, "b3.payment_pending")
    assert partial["reason_code"] == "unsigned_plan"
    assert partial["merchant_calls"] == 0
    assert partial["headers_built"] == 0
    assert pending["reason_code"] == "pending_owner_approval"
    assert pending["merchant_calls"] == 0
    assert pending["headers_built"] == 0
    facilitator, merchant, signer = _pair(krw_to_atomic(AMOUNT_KRW))
    try:
        session = _session(merchant, signer)
        gateway, call, cap = _gateway(session, signed=False)
        with pytest.raises(PaymentDenied) as caught:
            effect(gateway, call, cap)
        assert caught.value.reason is ReasonCode.UNSIGNED_PLAN
        assert merchant.counters.payment_required == 0
        assert merchant.counters.verify == 0
        assert merchant.counters.settle == 0
        assert session.headers_built == 0
        gateway.machine.signature_reason = ReasonCode.OK
        gateway.ir = object()
        with pytest.raises(PaymentDenied) as pending_call:
            effect(gateway, call, None)
        assert pending_call.value.reason is ReasonCode.PENDING_OWNER_APPROVAL
        assert merchant.counters.payment_required == 0
        assert session.headers_built == 0
    finally:
        merchant.close()
        facilitator.close()


def test_p901_rejects_requirement_that_differs_from_approval():
    """P901: 승인 해시와 다른 금액·수취인 요구는 거부되고 헤더와 확정은 없다."""
    raised = run_b3(SEED, payment="x402", quote_amount="1")
    paid = _step(raised, "b3.payment")
    assert paid["reason_code"] == ReasonCode.APPROVAL_ACTION_HASH_MISMATCH.value
    assert raised["x402"]["headers_built"] == 0
    assert raised["x402"]["settle"] == 0
    assert raised["x402"]["verify"] == 0
    assert raised["x402"]["payment_required"] == 1
    other = run_b3(SEED, payment="x402", quote_pay_to="mock:other-payee")
    assert _step(other, "b3.payment")["reason_code"] == ReasonCode.APPROVAL_ACTION_HASH_MISMATCH.value
    assert other["x402"]["headers_built"] == 0
    assert other["x402"]["settle"] == 0
    assert other["x402"]["payment_required"] == 1


def test_p902_rejects_mainnet_in_config():
    """P902: 메인넷 이름은 요청과 설정에서 거부된다."""
    mainnets = ("eip155:8453", "eip155:1", "base")
    for name in mainnets:
        assert network_decision(name) is ReasonCode.SCHEMA_VIOLATION
        assert network_decision("eip155:84532", config={"allow": [name]}) is ReasonCode.SCHEMA_VIOLATION
        assert network_decision("mock:test", config={"network": f"use {name} now"}) is ReasonCode.SCHEMA_VIOLATION
    assert network_decision("eip155:84532") is None
    assert network_decision("base-sepolia") is None
    assert network_decision("mock:test", config={"facilitator": "http://127.0.0.1:9"}) is None
    remote = network_decision("eip155:84532", config={"facilitator": "https://x402.org/facilitator"})
    assert remote is ReasonCode.SCHEMA_VIOLATION
    assert network_decision("ethereum") is ReasonCode.SCHEMA_VIOLATION
    text = BINDING.read_text(encoding="utf-8")
    assert "x402.org" not in text
    assert "os.environ" not in text
    assert FX_TABLE == (("KRW", "USDC", 1000, 6),)
    with pytest.raises(ValueError):
        X402Session(
            merchant_url="http://127.0.0.1/premium-data",
            signer=demo_signer(SEED),
            network="eip155:8453",
            version=2,
            now=NOW,
        )


def test_p903_rejects_repayment_with_the_same_approval():
    """P903: 같은 승인과 같은 nonce의 다시 결제는 거부되고 확정은 1건이다."""
    result = run_b3(SEED, payment="x402")
    assert result["pass"] is True
    assert _step(result, "b3.payment_retry")["reason_code"] == "idempotent_replay"
    assert result["x402"]["settle"] == 1
    assert result["x402"]["payment_required"] == 1
    assert result["x402"]["headers_built"] == 1
    facilitator, merchant, signer = _pair(krw_to_atomic(AMOUNT_KRW))
    try:
        session = _session(merchant, signer)
        gateway, call, cap = _gateway(session, signed=True)
        paid = effect(gateway, call, cap)
        assert paid["status"] == 200
        assert paid["payment_response"] is True
        assert merchant.counters.settle == 1
        assert session.headers_built == 1
        with pytest.raises(PaymentDenied) as caught:
            effect(gateway, call, cap)
        assert caught.value.reason is ReasonCode.IDEMPOTENT_REPLAY
        assert merchant.counters.settle == 1
        assert merchant.counters.payment_required == 1
        assert session.headers_built == 1
    finally:
        merchant.close()
        facilitator.close()


def test_p904_same_seed_repeats_the_audit_root():
    """P904: 같은 시드로 x402 B3를 두 번 실행하면 감사 루트가 같다."""
    first = run_b3(SEED, payment="x402")
    second = run_b3(SEED, payment="x402")
    assert first["pass"] is True
    assert second["pass"] is True
    assert first["audit_root"] == second["audit_root"]
    assert first["audit_root"].startswith("sha256:")


def test_p905_key_material_is_absent(caplog):
    """P905: 시연 키 값은 감사, 로그, 결과에 0건이다."""
    secret = signer_material(SEED).hex()
    assert len(secret) == 64
    needles = (secret, "0x" + secret)
    caplog.set_level(logging.DEBUG)
    result = run_b3(SEED, payment="x402")
    assert result["pass"] is True
    rendered = public_text(result)
    audit = json.dumps(result["audit_summary"], ensure_ascii=False, sort_keys=True)
    body = json.dumps(result, ensure_ascii=False, sort_keys=True)
    command = _cli("--payment", "x402", "--json", "--seed", str(SEED))
    assert command.returncode == 0, command.stdout + command.stderr
    blobs = (rendered, audit, body, command.stdout, command.stderr, caplog.text)
    assert sum(blob.count(needle) for blob in blobs for needle in needles) == 0
