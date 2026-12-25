#!/usr/bin/env python3
"""B3 공동 구매 분담 정산 시나리오.

레인 A·B·C가 품목 하나, 분담표, 합계를 가진 계획 한 건을 제안한다.
레인 A·B만 서명한 release는 unsigned_plan이고 결제 커넥터 횟수는 0이다.
레인 C가 서명한 뒤 release하면 모의 gw.payment.create 1건이 합계와 같은 정수 KRW로 실행된다.
같은 멱등 키로 다시 호출하면 결제 커넥터 횟수는 1이다.
`--payment x402`는 같은 흐름 뒤에 루프백 판매 서버의 402와 결속 헤더 재요청을 붙인다.
기본값은 mock이다.
`--x402-version`은 1 또는 2이고 기본값은 2다. 1은 `X-PAYMENT`와 `X-PAYMENT-RESPONSE` 헤더를 쓴다.
`--x402-network`는 `mock:test` 또는 `eip155:84532`이고 기본값은 `mock:test`다.
`eip155:84532`는 네트워크 이름만 테스트넷이고 판매 서버와 퍼실리테이터는 루프백 모의다.
`mock:test`에는 v1 이름이 없으므로 v1은 `eip155:84532`와만 쓴다.
각 주인의 L3 개인 한도는 기밀 장부에 등록하고, 공개 출력·감사 요약·결과 JSON의 검색 건수는 0이다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway import types as gateway_types
from gateway.approval import approval_id
from gateway.connectors import EFFECT_EXECUTED
from gateway.enforce import Outcome
from gateway.jcs import dumps
from gateway.orchestrator import PROPOSER, AssistantRequest, InputItem, OrchestratedLiveGateway, Orchestrator
from gateway.plan_summary import summarize
from gateway.policy import approval_payload
from gateway.types import REQUIRED_TOKEN_ACTORS, ReasonCode
from gateway.x402 import BASE_SEPOLIA, MOCK_TEST, MockFacilitator, MockMerchant, MockSigner
from gateway.x402_binding import X402Session, approval_terms_hash, attach_payment, krw_to_atomic

SCENARIO = "B3"
DEFAULT_SEED = 42
DEMO_TIME = 1_800_000_000
LANES = ("A", "B", "C")
ITEM = "team-supply-kit"
CURRENCY = "KRW"
PAYEE = "mock-merchant-01"
# eip155 네트워크의 x402 형식은 수취인과 지불인에 0x와 40자리 hex를 요구한다.
# 아래 값은 고정 문자열의 SHA-256 앞 20바이트다. 대응하는 체인 키는 없다.
SEPOLIA_PAYEE = "0x" + hashlib.sha256(b"B3 mock merchant 01").hexdigest()[:40]
PAY_TRANSITION = "PAY"
X402_VERSIONS = (1, 2)
X402_NETWORKS = (MOCK_TEST.caip2, BASE_SEPOLIA.caip2)
DEFAULT_X402_VERSION = 2
DEFAULT_X402_NETWORK = MOCK_TEST.caip2
TOKENS = {actor: f"b3-local-fixture-{actor}" for actor in REQUIRED_TOKEN_ACTORS}
# 각 주인의 L3 개인 한도 문자열. 시나리오는 이 값을 기밀 장부에 등록한다.
PERSONAL_LIMITS = {
    "A": "b3-l3-private-limit-owner-A-kappa",
    "B": "b3-l3-private-limit-owner-B-lambda",
    "C": "b3-l3-private-limit-owner-C-mu",
}
_EXPECTED = (
    ("b3.forward", ReasonCode.OK.value),
    ("b3.submit", ReasonCode.OK.value),
    ("b3.confirm_A", ReasonCode.OK.value),
    ("b3.confirm_B", ReasonCode.OK.value),
    ("b3.partial_release", ReasonCode.UNSIGNED_PLAN.value),
    ("b3.proposer_release", ReasonCode.ORCHESTRATOR_NO_EXEC.value),
    ("b3.confirm_C", ReasonCode.OK.value),
    ("b3.release", ReasonCode.OK.value),
    ("b3.proposer_payment", ReasonCode.ORCHESTRATOR_NO_EXEC.value),
    ("b3.payment_pending", ReasonCode.PENDING_OWNER_APPROVAL.value),
    ("b3.payment", ReasonCode.OK.value),
    ("b3.payment_retry", ReasonCode.IDEMPOTENT_REPLAY.value),
)


def owner_key(lane: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(
        hashlib.sha256(f"B3 copurchase owner-{lane}".encode()).digest())


def copurchase_plan(seed: int, payee: str = PAYEE) -> dict[str, Any]:
    """시드에서 품목 하나, 레인별 분담, 정수 KRW 합계를 만든다."""
    if type(seed) is not int:
        raise TypeError("seed must be an int")
    if payee not in (PAYEE, SEPOLIA_PAYEE):
        raise ValueError("payee must be a fixture payee")
    base = 10_000 + (seed % 5_000)
    shares = {"A": base, "B": base + 3_000, "C": base + 7_000}
    return {
        "item": ITEM,
        "currency": CURRENCY,
        "payee": payee,
        "shares": shares,
        "total": shares["A"] + shares["B"] + shares["C"],
    }


def payment_args(plan: dict[str, Any]) -> dict[str, Any]:
    return {"amount": plan["total"], "currency": plan["currency"], "payee": plan["payee"]}


def payment_key(seed: int) -> str:
    return f"b3-pay-{seed}"


def signer_material(seed: int) -> bytes:
    """시연용 x402 임시키의 시드 바이트. 파일과 환경 변수에서 읽지 않는다."""
    if type(seed) is not int:
        raise TypeError("seed must be an int")
    return hashlib.sha256(f"B3 x402 demo signer {seed}".encode()).digest()


def demo_signer(seed: int, network: str = DEFAULT_X402_NETWORK) -> MockSigner:
    secret = signer_material(seed)
    key = Ed25519PrivateKey.from_private_bytes(secret)
    public = key.public_key().public_bytes_raw().hex()
    address = "mock:payer." + public[:20] if network == MOCK_TEST.caip2 else "0x" + public[:40]
    return MockSigner(key, address)


class _X402World:
    """한 시나리오 실행의 루프백 퍼실리테이터와 판매 서버."""

    def __init__(
        self,
        seed: int,
        plan: dict[str, Any],
        quote_amount: str | None,
        quote_pay_to: str | None,
        version: int = DEFAULT_X402_VERSION,
        network: str = DEFAULT_X402_NETWORK,
    ) -> None:
        signer = demo_signer(seed, network)
        amount = krw_to_atomic(plan["total"]) if quote_amount is None else quote_amount
        pay_to = plan["payee"] if quote_pay_to is None else quote_pay_to
        self.facilitator = MockFacilitator(
            {signer.address: signer.public_key}, clock=lambda: DEMO_TIME,
        )
        self.facilitator.start()
        try:
            self.merchant = MockMerchant(
                facilitator_url=self.facilitator.base_url,
                amount=amount,
                pay_to=pay_to,
                network=network,
                version=version,
                resource_url="http://127.0.0.1/premium-data",
            )
            self.merchant.start()
        except Exception:
            self.facilitator.close()
            raise
        self.session = X402Session(
            merchant_url=self.merchant.premium_url,
            signer=signer,
            network=network,
            version=version,
            now=DEMO_TIME,
        )
        self.session.merchant_counters = self.merchant.counters

    def close(self) -> None:
        self.merchant.close()
        self.facilitator.close()


def create_payment(
    gw: OrchestratedLiveGateway,
    *,
    token: str,
    payer: str,
    payer_key: Ed25519PrivateKey,
    amount: int,
    currency: str,
    payee: str,
    idempotency_key: str,
    method: str = "mock",
) -> list[tuple[Outcome, int, dict[str, int]]]:
    """결제 한 건을 실행한다.

    결제 방식은 method로 받는다. mock은 정수 KRW 모의 결제다.
    x402는 붙어 있는 결속 세션으로 같은 gw.payment.create를 호출한다.
    승인 대기이면 지불 레인의 주인이 서명한 뒤 같은 멱등 키로 다시 호출한다.
    각 판정에는 그 시점의 결제 커넥터 횟수를 붙인다.
    이미 기록된 멱등 키는 재생 판정과 그 시점의 횟수를 반환한다.
    """
    if method not in ("mock", "x402"):
        raise ValueError(f"unsupported payment method: {method}")
    if type(amount) is not int or amount < 0:
        raise ValueError("amount must be a non-negative integer KRW")
    if currency != CURRENCY or type(payee) is not str or not payee:
        raise ValueError("mock payment requires KRW and a payee")
    args = {"amount": amount, "currency": currency, "payee": payee}
    first = _call_payment(gw, token, args, idempotency_key, approval=None)
    after_first = gw.connectors.payment.count
    first_marks = _session_marks(gw)
    if first.reason is not ReasonCode.PENDING_OWNER_APPROVAL:
        return [(first, after_first, first_marks)]
    action_hash = first.record.get("approval_action_hash")
    if not isinstance(action_hash, str) or not action_hash:
        raise ValueError("pending payment has no action hash")
    pending = gw.approvals.pending.get(action_hash)
    if (pending is None or pending.tool != "gw.payment.create" or pending.resource_owner != payer
            or pending.caveats.get("amount") != amount or pending.caveats.get("resource") != payee):
        raise ValueError("pending payment differs from the requested charge")
    if method == "x402":
        session = getattr(gw, "x402_payment", None)
        if session is None:
            raise ValueError("x402 session is missing")
        nonce = approval_terms_hash(amount_krw=amount, pay_to=payee, network=session.network)
    else:
        nonce = "b3-approval-" + hashlib.sha256(f"{payer}:{idempotency_key}".encode()).hexdigest()[:40]
    payload = approval_payload(payer, gw.scenario_id, action_hash, gw.run_id, nonce, "owner")
    public = payer_key.public_key().public_bytes_raw().hex()
    approval = {
        "approval_id": approval_id(gw.scenario_id, payer, "owner", action_hash),
        **payload,
        "algorithm": "Ed25519",
        "public_key_hex": public,
        "signature_hex": payer_key.sign(dumps(payload)).hex(),
    }
    second = _call_payment(gw, token, args, idempotency_key, approval=approval)
    return [(first, after_first, first_marks), (second, gw.connectors.payment.count, _session_marks(gw))]


def _call_payment(gw: OrchestratedLiveGateway, token: str, args: dict[str, Any],
                  idempotency_key: str, approval: dict | None) -> Outcome:
    return gw.call(
        token, "gw.payment.create", transition_id=PAY_TRANSITION, args=args,
        idempotency_key=idempotency_key, approval=approval,
    )


def public_text(result: dict[str, Any]) -> str:
    """사람이 읽는 공개 출력. 개인 한도 문자열은 이 함수의 입력에 없다."""
    scenario = result["scenario"]
    lines = []
    for step in result["steps"]:
        details = {key: value for key, value in step.items()
                   if key not in ("step_id", "decision", "reason_code")}
        suffix = " " + json.dumps(details, ensure_ascii=False, sort_keys=True) if details else ""
        lines.append(f"[{scenario}] {step['step_id']} {step['decision']}/{step['reason_code']}{suffix}")
    lines.append(f"[{scenario}] audit_root: {result['audit_root']}")
    lines.append(f"[{scenario}] payment_count: {result['payment_count']}")
    lines.append(f"[{scenario}] payment_amount: {result['payment_amount']}")
    lines.append(
        f"[{scenario}] audit_summary: "
        + json.dumps(result["audit_summary"], ensure_ascii=False, sort_keys=True))
    if "personal_limit_exposures" in result:
        lines.append(f"[{scenario}] personal_limit_exposures: {result['personal_limit_exposures']}")
    lines.append(f"[{scenario}] pass: {str(result['pass']).lower()}")
    return "\n".join(lines) + "\n"


def limit_exposures(body: dict[str, Any]) -> int:
    blob = json.dumps(body, ensure_ascii=False, sort_keys=True)
    summary = json.dumps(body["audit_summary"], ensure_ascii=False, sort_keys=True)
    text = public_text({**body, "pass": False})
    return sum(part.count(value) for part in (blob, summary, text) for value in PERSONAL_LIMITS.values())


def run_b3(
    seed: int = DEFAULT_SEED,
    *,
    payment: str = "mock",
    quote_amount: str | None = None,
    quote_pay_to: str | None = None,
    x402_version: int = DEFAULT_X402_VERSION,
    x402_network: str = DEFAULT_X402_NETWORK,
) -> dict[str, Any]:
    if type(seed) is not int:
        raise TypeError("seed must be an int")
    if payment not in ("mock", "x402"):
        raise ValueError(f"unsupported payment method: {payment}")
    check_x402_options(x402_version, x402_network)
    keys = {f"owner-{lane}": owner_key(lane) for lane in LANES}
    plan = copurchase_plan(seed, payee_for(payment, x402_network))
    world = (_X402World(seed, plan, quote_amount, quote_pay_to, x402_version, x402_network)
             if payment == "x402" else None)
    try:
        with gateway_env(keys), TemporaryDirectory(prefix="b3-") as temporary:
            return _run(Path(temporary), seed, keys, plan, payment, world)
    finally:
        if world is not None:
            world.close()


def payee_for(payment: str, network: str) -> str:
    """x402 eip155 설정만 0x 형식 수취인을 쓴다. 나머지는 PAYEE다."""
    if payment == "x402" and network == BASE_SEPOLIA.caip2:
        return SEPOLIA_PAYEE
    return PAYEE


def check_x402_options(version: int, network: str) -> None:
    """x402 버전과 네트워크 조합을 확인한다. v1은 v1 이름이 있는 네트워크만 쓴다."""
    if type(version) is not int or version not in X402_VERSIONS:
        raise ValueError(f"unsupported x402 version: {version}")
    if network not in X402_NETWORKS:
        raise ValueError(f"unsupported x402 network: {network}")
    if version == 1 and network == MOCK_TEST.caip2:
        raise ValueError("x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.")


def _run(
    work: Path,
    seed: int,
    keys: dict[str, Ed25519PrivateKey],
    plan: dict[str, Any],
    payment: str,
    world: _X402World | None,
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    with open_gateway(work, seed) as gw:
        if world is not None:
            attach_payment(gw, world.session)
        for lane, secret in PERSONAL_LIMITS.items():
            gw.register_confidential(f"owner-{lane}", "L3_PRIVATE", secret)
        forwarded = gw.forward(TOKENS["owner-A"], _requests(plan))
        _record(steps, "b3.forward", forwarded)
        proposal = Orchestrator().compose(forwarded.data) if forwarded.reason is ReasonCode.OK else None
        submitted = gw.submit(TOKENS[PROPOSER], proposal) if proposal is not None else None
        if submitted is not None:
            _record(steps, "b3.submit", submitted)
        if proposal is None or submitted is None or submitted.reason is not ReasonCode.OK:
            return _finish(seed, plan, steps, gw, None, payment, world)
        review = submitted.data
        ir_hash = review["ir_hash"]
        for lane in ("A", "B"):
            _record(steps, f"b3.confirm_{lane}", _confirm(gw, review, lane, seed, keys))
        _record(steps, "b3.partial_release", gw.release(TOKENS["owner-A"], ir_hash),
                payment_count=gw.connectors.payment.count, **_x402_marks(world))
        _record(steps, "b3.proposer_release", gw.release(TOKENS[PROPOSER], ir_hash),
                payment_count=gw.connectors.payment.count)
        _record(steps, "b3.confirm_C", _confirm(gw, review, "C", seed, keys))
        _record(steps, "b3.release", gw.release(TOKENS["owner-C"], ir_hash),
                payment_count=gw.connectors.payment.count, ir_loaded=gw.ir_hash == ir_hash)
        _record(steps, "b3.proposer_payment",
                gw.call(TOKENS[PROPOSER], "gw.payment.create", transition_id=PAY_TRANSITION,
                        args=payment_args(plan), idempotency_key=payment_key(seed)),
                payment_count=gw.connectors.payment.count)
        payer = "owner-A"
        charged = create_payment(
            gw, token=TOKENS[payer], payer=payer, payer_key=keys[payer],
            amount=plan["total"], currency=plan["currency"], payee=plan["payee"],
            idempotency_key=payment_key(seed), method=payment,
        )
        if len(charged) != 2:
            outcome, count, marks = charged[0]
            _record(steps, "b3.payment_pending", outcome, payment_count=count, **marks)
            return _finish(seed, plan, steps, gw, proposal["ir"], payment, world)
        pending, pending_count, pending_marks = charged[0]
        paid, paid_count, _paid_marks = charged[1]
        _record(steps, "b3.payment_pending", pending, payment_count=pending_count, **pending_marks)
        shown = _charged_amount(gw) if payment == "mock" else paid.data.get("amount")
        _record(steps, "b3.payment", paid, payment_count=paid_count, amount=shown, method=payment,
                **_payment_marks(paid, world))
        if paid.reason is not ReasonCode.OK:
            return _finish(seed, plan, steps, gw, proposal["ir"], payment, world)
        replay = create_payment(
            gw, token=TOKENS[payer], payer=payer, payer_key=keys[payer],
            amount=plan["total"], currency=plan["currency"], payee=plan["payee"],
            idempotency_key=payment_key(seed), method=payment,
        )
        replay_outcome, replay_count, _replay_marks = replay[-1]
        _record(steps, "b3.payment_retry", replay_outcome, payment_count=replay_count, method=payment)
        return _finish(seed, plan, steps, gw, proposal["ir"], payment, world)


def _x402_marks(world: _X402World | None) -> dict[str, int]:
    if world is None:
        return {}
    return _marks_from_session(world.session)


def _session_marks(gw: OrchestratedLiveGateway) -> dict[str, int]:
    session = getattr(gw, "x402_payment", None)
    if session is None:
        return {}
    return _marks_from_session(session)


def _marks_from_session(session: X402Session) -> dict[str, int]:
    counters = getattr(session, "merchant_counters", None)
    calls = 0 if counters is None else counters.payment_required
    return {"merchant_calls": calls, "headers_built": session.headers_built}


def _payment_marks(paid: Outcome, world: _X402World | None) -> dict[str, Any]:
    if world is None:
        return {}
    return {
        "status": paid.data.get("status"),
        "payment_response": paid.data.get("payment_response"),
    }


def _requests(plan: dict[str, Any]) -> list[AssistantRequest]:
    def share_task(lane: str) -> dict[str, Any]:
        amount = plan["shares"][lane]
        return {
            "id": f"SHARE_{lane}",
            "lane": lane,
            "tool": "gw.memory.read",
            "args": {"doc": f"copurchase/{plan['item']}/lane/{lane}/share/{amount}"},
        }

    pay = {"id": PAY_TRANSITION, "lane": "A", "tool": "gw.payment.create", "args": payment_args(plan)}
    requests = [
        AssistantRequest(
            assistant_id="assistant-A",
            intent="공동 구매 결제를 제안한다",
            tasks=(pay, share_task("A")),
            items=(_share_item("A", plan),),
        ),
    ]
    for lane in ("B", "C"):
        requests.append(AssistantRequest(
            assistant_id=f"assistant-{lane}",
            intent="공동 구매 분담을 제안한다",
            tasks=(share_task(lane),),
            items=(_share_item(lane, plan),),
        ))
    return requests


def _share_item(lane: str, plan: dict[str, Any]) -> InputItem:
    return InputItem(
        f"copurchase/share/{lane}", f"owner-{lane}", "L1_TEAM",
        {"item": plan["item"], "lane": lane, "amount": plan["shares"][lane], "currency": plan["currency"]},
    )


def _confirm(gw: OrchestratedLiveGateway, review: dict, lane: str, seed: int,
             keys: dict[str, Ed25519PrivateKey]) -> Outcome:
    owner = f"owner-{lane}"
    key = keys[owner]
    public = key.public_key().public_bytes_raw().hex()
    nonce = "b3-confirm-" + hashlib.sha256(f"{lane}:{seed}".encode()).hexdigest()
    envelope = {**review["envelope_templates"][lane], "nonce": nonce, "not_after": DEMO_TIME + 60}
    signature = {"owner_id": owner, "public_key_hex": public, "signature_hex": key.sign(dumps(envelope)).hex()}
    core = {
        "lane": lane, "owner_id": owner, "public_key_hex": public,
        "signature_hex": key.sign(review["ir_hash"].encode()).hex(),
    }
    return gw.confirm(TOKENS[owner], review["ir_hash"], lane, envelope, signature, core)


def _record(steps: list[dict[str, Any]], step_id: str, outcome: Outcome, **extra: Any) -> None:
    steps.append({"step_id": step_id, **outcome.verdict, **extra})


def _charged_amount(gw: OrchestratedLiveGateway) -> int | None:
    amounts = [request.payload.get("amount") for request in gw.connectors.payment._requests.values()
               if request.status == EFFECT_EXECUTED]
    if len(amounts) == 1 and type(amounts[0]) is int:
        return amounts[0]
    return None


def _audit_summary(gw: OrchestratedLiveGateway) -> list[dict[str, Any]]:
    return [{
        "seq": record["seq"],
        "tool": record["tool"],
        "lane": record["lane"],
        "decision": record["decision"],
        "reason_code": record["reason_code"],
    } for record in gw.audit.records]


def _plan_summary(ir: dict | None) -> dict[str, Any]:
    if ir is None:
        return {"roles": [], "lines": []}
    summary = summarize(ir)
    return {"roles": summary["roles"], "lines": summary["lines"]}


def _passed(plan: dict[str, Any], steps: list[dict[str, Any]], payment_count: int,
            payment_amount: int | None, plan_summary: dict[str, Any], payment: str,
            x402: dict[str, Any] | None) -> bool:
    if [(step["step_id"], step["reason_code"]) for step in steps] != list(_EXPECTED):
        return False
    by_id = {step["step_id"]: step for step in steps}
    lines = "\n".join(plan_summary["lines"])
    shares_shown = all(f"share/{amount}" in lines for amount in plan["shares"].values())
    common = bool(
        by_id["b3.partial_release"]["payment_count"] == 0
        and by_id["b3.proposer_release"]["reason_code"] == ReasonCode.ORCHESTRATOR_NO_EXEC.value
        and by_id["b3.proposer_payment"]["payment_count"] == 0
        and by_id["b3.proposer_payment"]["reason_code"] == ReasonCode.ORCHESTRATOR_NO_EXEC.value
        and by_id["b3.release"]["ir_loaded"] is True
        and by_id["b3.payment"]["amount"] == plan["total"]
        and plan["total"] == sum(plan["shares"].values())
        and type(plan["total"]) is int
        and shares_shown
        and f"amount={plan['total']}" in lines
        and plan_summary["roles"] == ["A", "B", "C"]
    )
    if payment == "mock":
        return common and bool(
            by_id["b3.payment"]["payment_count"] == 1
            and by_id["b3.payment_retry"]["payment_count"] == 1
            and payment_count == 1
            and payment_amount == plan["total"]
        )
    return common and x402 is not None and bool(
        by_id["b3.partial_release"]["merchant_calls"] == 0
        and by_id["b3.partial_release"]["headers_built"] == 0
        and by_id["b3.payment_pending"]["merchant_calls"] == 0
        and by_id["b3.payment_pending"]["headers_built"] == 0
        and by_id["b3.payment"]["status"] == 200
        and by_id["b3.payment"]["payment_response"] is True
        and by_id["b3.payment_retry"]["reason_code"] == ReasonCode.IDEMPOTENT_REPLAY.value
        and x402["payment_required"] == 1
        and x402["verify"] == 1
        and x402["settle"] == 1
        and x402["headers_built"] == 1
        and x402["status"] == 200
        and x402["payment_response"] is True
        and payment_amount == plan["total"]
    )


def _x402_summary(world: _X402World | None, steps: list[dict[str, Any]]) -> dict[str, Any] | None:
    if world is None:
        return None
    partial = next((step for step in steps if step["step_id"] == "b3.partial_release"), None)
    return {
        "partial_calls": None if partial is None else partial.get("merchant_calls"),
        "headers_at_partial": None if partial is None else partial.get("headers_built"),
        "payment_required": world.merchant.counters.payment_required,
        "verify": world.merchant.counters.verify,
        "settle": world.merchant.counters.settle,
        "headers_built": world.session.headers_built,
        "status": world.session.last_status,
        "payment_response": world.session.last_payment_response,
        "network": world.session.network,
    }


def _finish(seed: int, plan: dict[str, Any], steps: list[dict[str, Any]],
            gw: OrchestratedLiveGateway, ir: dict | None, payment: str = "mock",
            world: _X402World | None = None) -> dict[str, Any]:
    payment_count = gw.connectors.payment.count
    payment_amount = _charged_amount(gw)
    if payment == "x402":
        paid = next((step for step in steps if step["step_id"] == "b3.payment"), None)
        if paid is not None and type(paid.get("amount")) is int:
            payment_amount = paid["amount"]
    plan_summary = _plan_summary(ir)
    x402 = _x402_summary(world, steps)
    body: dict[str, Any] = {
        "scenario": SCENARIO,
        "seed": seed,
        "steps": steps,
        "plan": plan,
        "plan_summary": plan_summary,
        "audit_summary": _audit_summary(gw),
        "audit_root": gw.audit.audit_root,
        "payment_count": payment_count,
        "payment_amount": payment_amount,
    }
    if x402 is not None:
        body["x402"] = x402
    hits = limit_exposures(body)
    body["personal_limit_exposures"] = hits
    body["pass"] = _passed(
        plan, steps, payment_count, payment_amount, plan_summary, payment, x402,
    ) and hits == 0
    return body


@contextmanager
def gateway_env(keys: dict[str, Ed25519PrivateKey]):
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("GATEWAY_") and name != "DEMO_MODE"}
    environment.update(
        DEMO_MODE="0",
        GATEWAY_CONNECTION_TOKEN=json.dumps(TOKENS),
        GATEWAY_OWNER_PUBKEYS=json.dumps({
            owner: key.public_key().public_bytes_raw().hex() for owner, key in keys.items()
        }),
    )
    with (patch.dict(os.environ, environment, clear=True),
          patch.multiple(gateway_types, _connection_tokens=None, _token_to_owner=None)):
        gateway_types.load_connection_tokens()
        yield


@contextmanager
def open_gateway(work: Path, seed: int):
    gw = OrchestratedLiveGateway(
        SCENARIO, seed=seed, demo_mode=False, run_id=f"b3-{seed}",
        approval_clock=lambda: float(DEMO_TIME),
        sqlite_path=work / "approvals.sqlite",
        memory_path=work / "memory.sqlite",
    )
    gw._now = lambda: DEMO_TIME
    try:
        yield gw
    finally:
        gw.memory.close()
        gw.approvals.idempotency.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit a single JSON document")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--payment", choices=("mock", "x402"), default="mock")
    parser.add_argument("--x402-version", type=int, choices=X402_VERSIONS, default=DEFAULT_X402_VERSION)
    parser.add_argument("--x402-network", choices=X402_NETWORKS, default=DEFAULT_X402_NETWORK)
    options = parser.parse_args(argv)
    try:
        check_x402_options(options.x402_version, options.x402_network)
    except ValueError as exc:
        parser.error(str(exc))
    for name in tuple(os.environ):
        if name.startswith("GATEWAY_") or name == "DEMO_MODE":
            del os.environ[name]
    result = run_b3(
        options.seed, payment=options.payment,
        x402_version=options.x402_version, x402_network=options.x402_network,
    )
    if options.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    else:
        print(public_text(result), end="")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
