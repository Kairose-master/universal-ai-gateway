"""x402 결제 헤더를 게이트웨이 승인 뒤에 묶는다.

헤더는 이 모듈 안에서, 레인 서명과 T2 건별 승인과 승인 해시 확인을 통과한 호출만 만든다.
통화 환산은 아래 고정 표 한 곳만 쓴다. 외부 시세와 지갑 키 파일과 환경 변수 키는 읽지 않는다.
퍼실리테이터와 판매 서버 주소는 호출자가 연 루프백 모의만 받는다.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import httpx

from .crypto import hash_json
from .types import ReasonCode
from .x402.client import MockSigner
from .x402.codec import (
    PAYMENT_RESPONSE_HEADER,
    PAYMENT_SIGNATURE_HEADER,
    X_PAYMENT_HEADER,
    X_PAYMENT_RESPONSE_HEADER,
    decode_payment_response_header,
)
from .x402.networks import lookup_network
from .x402.types import PaymentRequired, PaymentRequiredV1, amount_of
from .x402._http import require_loopback_url

# 시연용 고정 환율 표. 열은 통화, 자산 기호, 자산 1단위당 KRW, 원자 단위 소수 자리다.
# 1 USDC = 1000 KRW. USDC 원자 단위는 소수 6자리다.
FX_TABLE = (
    ("KRW", "USDC", 1000, 6),
)

_MAINNET_NAMES = frozenset({
    "eip155:8453",
    "eip155:1",
    "base",
    "ethereum",
    "mainnet",
})
_TOKEN = re.compile(r"[A-Za-z0-9:_-]+")

__all__ = [
    "FX_TABLE",
    "PaymentDenied",
    "X402Session",
    "approval_terms_hash",
    "attach_payment",
    "effect",
    "krw_to_atomic",
    "network_decision",
]


class PaymentDenied(Exception):
    """결속 조건이 어긋나 헤더를 만들지 않는다."""

    def __init__(self, reason: ReasonCode) -> None:
        super().__init__(reason.value)
        self.reason = reason


def network_decision(name: str, config: Mapping[str, Any] | None = None) -> ReasonCode | None:
    """허용 네트워크면 None이다. 메인넷 이름과 원격 주소는 설정에 있어도 거부한다."""
    if config is not None and _config_rejected(config):
        return ReasonCode.SCHEMA_VIOLATION
    if type(name) is not str or _mentions_mainnet(name):
        return ReasonCode.SCHEMA_VIOLATION
    try:
        lookup_network(name)
    except ValueError:
        return ReasonCode.SCHEMA_VIOLATION
    return None


def krw_to_atomic(amount: int) -> str:
    """정수 KRW를 표의 USDC 원자 단위 문자열로 바꾼다."""
    if type(amount) is not int or amount < 0:
        raise ValueError("amount must be a non-negative int KRW")
    currency, _asset, per_unit, decimals = FX_TABLE[0]
    if currency != "KRW" or type(per_unit) is not int or per_unit <= 0:
        raise ValueError("fx row missing")
    scale = 10 ** decimals
    if scale % per_unit != 0:
        raise ValueError("fx scale is not divisible")
    return str(amount * (scale // per_unit))


def approval_terms_hash(*, amount_krw: int, pay_to: str, network: str) -> str:
    """T2 승인 nonce에 넣는 해시. 원상은 원자 단위 금액, 자산 주소, 네트워크, 수취인이다."""
    return hash_json(terms_preimage(amount_krw=amount_krw, pay_to=pay_to, network=network))


def terms_preimage(*, amount_krw: int, pay_to: str, network: str) -> dict[str, str]:
    """승인 해시의 원상. 네트워크 표의 자산 주소를 쓴다."""
    if network_decision(network) is not None:
        raise ValueError("network is not allowed")
    if type(pay_to) is not str or pay_to == "":
        raise ValueError("payTo is empty")
    selected = lookup_network(network)
    return {
        "amount": krw_to_atomic(amount_krw),
        "asset": selected.asset,
        "network": selected.caip2,
        "payTo": pay_to,
    }


def payment_nonce(terms_hash: str) -> str:
    """승인 해시에서 x402 nonce 하나를 만든다."""
    if type(terms_hash) is not str or terms_hash == "":
        raise ValueError("approval hash is empty")
    return "0x" + hashlib.sha256(terms_hash.encode("ascii")).hexdigest()


@dataclass
class X402Session:
    """한 실행의 루프백 판매 서버와 시연용 임시기."""

    merchant_url: str
    signer: MockSigner
    network: str
    version: int
    now: int
    headers_built: int = 0
    spent: set[str] = field(default_factory=set)
    used_nonces: set[str] = field(default_factory=set)
    last_status: int | None = None
    last_payment_response: bool = False

    def __post_init__(self) -> None:
        require_loopback_url(self.merchant_url)
        if not isinstance(self.signer, MockSigner):
            raise TypeError("signer must be MockSigner")
        if network_decision(self.network) is not None:
            raise ValueError("network is not allowed")
        if self.version not in (1, 2):
            raise ValueError("version must be 1 or 2")
        if type(self.now) is not int or self.now < 0:
            raise ValueError("now must be a non-negative int")


def attach_payment(gateway: Any, session: X402Session) -> None:
    """게이트웨이 결제 분기가 읽는 세션을 붙인다."""
    if not isinstance(session, X402Session):
        raise TypeError("session must be X402Session")
    gateway.x402_payment = session


def effect(gateway: Any, call: Any, cap: Any) -> dict[str, Any]:
    """gw.payment.create 효과. 조건이 맞을 때만 헤더를 만들어 루프백 판매 서버에 다시 보낸다."""
    session = getattr(gateway, "x402_payment", None)
    preimage, terms_hash, nonce, reason = _approved(gateway, call, cap, session)
    if reason is not None:
        raise PaymentDenied(reason)
    assert session is not None and preimage is not None and terms_hash is not None and nonce is not None
    if terms_hash in session.spent or nonce in session.used_nonces:
        raise PaymentDenied(ReasonCode.IDEMPOTENT_REPLAY)
    try:
        required = _load_requirements(session)
    except ValueError:
        raise PaymentDenied(ReasonCode.EFFECT_FAILED) from None
    item = _matching_accept(required, preimage, session.version)
    if item is None:
        raise PaymentDenied(ReasonCode.APPROVAL_ACTION_HASH_MISMATCH)

    def _payment_header() -> str:
        from .x402.client import build_payment_header

        session.headers_built += 1
        return build_payment_header(item, session.signer, session.now, nonce, session.version)

    header = _payment_header()
    try:
        response = _submit(session, header)
        response_name = X_PAYMENT_RESPONSE_HEADER if session.version == 1 else PAYMENT_RESPONSE_HEADER
        raw = response.headers.get(response_name)
        if response.status_code != 200 or not raw:
            raise PaymentDenied(ReasonCode.EFFECT_FAILED)
        settled = decode_payment_response_header(raw)
    except PaymentDenied:
        raise
    except (ValueError, httpx.HTTPError):
        raise PaymentDenied(ReasonCode.EFFECT_FAILED) from None
    if settled.success is not True:
        raise PaymentDenied(ReasonCode.EFFECT_FAILED)
    session.spent.add(terms_hash)
    session.used_nonces.add(nonce)
    session.last_status = 200
    session.last_payment_response = True
    amount = preimage_amount_krw(gateway, call)
    return {
        "effect": "executed",
        "connector": "x402",
        "count": 1,
        "kind": "payment",
        "amount": amount,
        "currency": "KRW",
        "status": 200,
        "payment_response": True,
    }


def preimage_amount_krw(gateway: Any, call: Any) -> int:
    amount = _constants(gateway, call).get("amount")
    if type(amount) is not int:
        raise ValueError("amount must be a non-negative int KRW")
    return amount


def _approved(
    gateway: Any, call: Any, cap: Any, session: X402Session | None,
) -> tuple[dict[str, str] | None, str | None, str | None, ReasonCode | None]:
    if not isinstance(session, X402Session):
        return None, None, None, ReasonCode.SCHEMA_VIOLATION
    if network_decision(session.network) is not None:
        return None, None, None, ReasonCode.SCHEMA_VIOLATION
    machine = getattr(gateway, "machine", None)
    plan = getattr(machine, "ir", None)
    lanes = getattr(plan, "owner_lanes", ())
    if machine is None or getattr(machine, "signature_reason", None) is not ReasonCode.OK or not lanes:
        return None, None, None, ReasonCode.UNSIGNED_PLAN
    if getattr(gateway, "ir", None) is None:
        return None, None, None, ReasonCode.UNSIGNED_PLAN
    if cap is None or getattr(cap, "kind", None) != "t2" or getattr(cap, "action", None) != "gw.payment.create":
        return None, None, None, ReasonCode.PENDING_OWNER_APPROVAL
    if getattr(cap, "transition_id", None) != getattr(call, "transition_id", None):
        return None, None, None, ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    record = getattr(cap, "record", None)
    if not isinstance(record, Mapping):
        return None, None, None, ReasonCode.PENDING_OWNER_APPROVAL
    constants = _constants(gateway, call)
    amount = constants.get("amount")
    pay_to = constants.get("payee")
    currency = constants.get("currency")
    if type(amount) is not int or amount < 0 or currency != "KRW" or type(pay_to) is not str or pay_to == "":
        return None, None, None, ReasonCode.SCHEMA_VIOLATION
    try:
        preimage = terms_preimage(amount_krw=amount, pay_to=pay_to, network=session.network)
    except ValueError:
        return None, None, None, ReasonCode.SCHEMA_VIOLATION
    terms_hash = hash_json(preimage)
    action_hash = getattr(call, "action_hash", None)
    if record.get("action_hash") != action_hash or record.get("nonce") != terms_hash:
        return None, None, None, ReasonCode.APPROVAL_ACTION_HASH_MISMATCH
    return preimage, terms_hash, payment_nonce(terms_hash), None


def _constants(gateway: Any, call: Any) -> Mapping[str, Any]:
    node = getattr(call, "node", None) or {}
    reader = getattr(gateway, "_constants", None)
    if reader is None:
        args = node.get("args", {}) if isinstance(node, Mapping) else {}
        return args if isinstance(args, Mapping) else {}
    found = reader(node)
    return found if isinstance(found, Mapping) else {}


def _load_requirements(session: X402Session) -> PaymentRequired | PaymentRequiredV1:
    from .x402.client import fetch_requirements

    require_loopback_url(session.merchant_url)
    required = fetch_requirements(session.merchant_url)
    if session.version == 2 and not isinstance(required, PaymentRequired):
        raise ValueError("v2 payment required required")
    if session.version == 1 and not isinstance(required, PaymentRequiredV1):
        raise ValueError("v1 payment required required")
    return required


def _matching_accept(required: PaymentRequired | PaymentRequiredV1, preimage: Mapping[str, str], version: int):
    for item in required.accepts:
        if _same_terms(item, preimage, version):
            return item
    return None


def _same_terms(item: Any, preimage: Mapping[str, str], version: int) -> bool:
    try:
        selected = lookup_network(item.network)
    except ValueError:
        return False
    if version == 2 and item.network != selected.caip2:
        return False
    if version == 1 and item.network != selected.v1_name:
        return False
    return (
        amount_of(item) == preimage["amount"]
        and item.asset == preimage["asset"]
        and selected.caip2 == preimage["network"]
        and item.payTo == preimage["payTo"]
    )


def _submit(session: X402Session, header: str) -> httpx.Response:
    require_loopback_url(session.merchant_url)
    name = X_PAYMENT_HEADER if session.version == 1 else PAYMENT_SIGNATURE_HEADER
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=5.0) as client:
        return client.get(session.merchant_url, headers={name: header})


def _mentions_mainnet(value: str) -> bool:
    if value in _MAINNET_NAMES:
        return True
    return any(part in _MAINNET_NAMES for part in _TOKEN.findall(value))


def _config_rejected(config: Mapping[str, Any]) -> bool:
    for item in _strings(config):
        if _mentions_mainnet(item):
            return True
        if "://" in item and _remote_url(item):
            return True
    return False


def _remote_url(value: str) -> bool:
    try:
        require_loopback_url(value)
    except ValueError:
        return True
    return False


def _strings(value: Any):
    if isinstance(value, str):
        yield value
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)
