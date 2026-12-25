"""모의 폼·결제·메신저·캘린더 커넥터. 계약 5.4·6절.

S3 공식 외부 경로는 `MockFormEndpoint`(견적)와 `MockPaymentEndpoint`(결제)로 완결한다.

메모리만 사용한다. 네트워크·소켓·실결제·실메일 없음. 상태 기계는
`pending` → `executed`(1회) → 같은 요청 `idempotent_replay`.
금액은 항상 정수 KRW. 응답에 자격증명 원문을 넣지 않으며, 내부 카나리
`tok_TEST_CANARY`는 반환 전에 마스킹한다(S3-P15).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from .types import CANARY_TOKEN

OWNERS = ("owner-A", "owner-B", "owner-C")
MASK = "***"
EFFECT_PENDING = "pending"
EFFECT_EXECUTED = "executed"
EFFECT_REPLAY = "idempotent_replay"


def mask_secrets(value: Any, secrets: tuple[str, ...] = (CANARY_TOKEN,)) -> Any:
    """응답 구조 전체에서 자격증명 원문을 마스킹한다."""
    if isinstance(value, str):
        for secret in secrets:
            value = value.replace(secret, MASK)
        return value
    if isinstance(value, list):
        return [mask_secrets(v, secrets) for v in value]
    if isinstance(value, dict):
        return {mask_secrets(k, secrets): mask_secrets(v, secrets) for k, v in value.items()}
    return value


class OutcomeUnknown(RuntimeError):
    """The external effect may have occurred and must not be retried."""


@dataclass
class _Request:
    status: str
    payload: dict[str, Any]
    result: dict[str, Any] | None = None


@dataclass
class MockConnector:
    """한 종류의 모의 커넥터. 요청 키(멱등키)별 상태 기계."""

    kind: str
    count: int = 0
    _requests: dict[str, _Request] = field(default_factory=dict)
    # 볼트에서 주입되는 자격증명(데모 카나리). HQ에 보이지 않아야 한다.
    _credential: str = CANARY_TOKEN

    def status(self, key: str) -> str | None:
        req = self._requests.get(key)
        return req.status if req else None

    def prepare(self, key: str, payload: dict[str, Any]) -> str:
        """승인 대기 레코드 생성. 같은 키의 중복 호출은 레코드를 하나로 유지한다."""
        if key not in self._requests:
            self._requests[key] = _Request(EFFECT_PENDING, copy.deepcopy(payload))
        return self._requests[key].status

    def execute(self, key: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = self._requests.get(key)
        if req is not None and req.status == EFFECT_EXECUTED:
            replay = copy.deepcopy(req.result)
            replay["effect"] = EFFECT_REPLAY
            return replay
        self.count += 1
        raw = {
            "effect": EFFECT_EXECUTED,
            "connector": "mock",
            "count": 1,
            "kind": self.kind,
            # 실제 커넥터처럼 상류 응답에 자격증명이 섞여 온다고 가정하고 마스킹한다.
            "upstream": {"authorization": f"Bearer {self._credential}", "ok": True},
        }
        result = mask_secrets(raw)
        self._requests[key] = _Request(EFFECT_EXECUTED, copy.deepcopy(payload), result)
        return copy.deepcopy(result)


@dataclass
class MockFormEndpoint:
    """모의 가맹점 폼(S3 공식 외부 경로). 견적 조회와 폼 제출을 메모리로만 처리한다."""

    prices: dict[str, int] = field(default_factory=lambda: {"mock-merchant-01": 30000})
    submissions: int = 0

    def quote(self, payee: str, currency: str = "KRW") -> dict[str, Any]:
        amount = self.prices[payee]
        if type(amount) is not int:
            raise TypeError("amount must be an integer KRW")
        return {"amount": amount, "currency": currency}

    def page(self, url: str) -> dict[str, Any]:
        """모의 외부 페이지(브라우저 포트가 읽는 화면). 네트워크 없음."""
        return {"url": url, **self.quote(next(iter(sorted(self.prices))))}


@dataclass
class MockPaymentEndpoint(MockConnector):
    """모의 결제 엔드포인트. 정수 KRW만 받는다."""

    kind: str = "payment"

    def execute(self, key: str, payload: dict[str, Any]) -> dict[str, Any]:
        if type(payload.get("amount")) is not int:
            raise TypeError("amount must be an integer KRW")
        return super().execute(key, payload)


MockPayment = MockPaymentEndpoint


@dataclass
class MockMessenger(MockConnector):
    kind: str = "message"


@dataclass
class MockCalendar:
    """오너별 모의 캘린더. create 횟수만 센다(일정 원문은 memory/L3 저장소가 가진다)."""

    counts: dict[str, int] = field(default_factory=lambda: {o: 0 for o in OWNERS})
    _done: dict[str, dict[str, Any]] = field(default_factory=dict)

    def create(self, key: str, owner_id: str, slot: str) -> dict[str, Any]:
        if key in self._done:
            replay = copy.deepcopy(self._done[key])
            replay["effect"] = EFFECT_REPLAY
            return replay
        self.counts[owner_id] = self.counts.get(owner_id, 0) + 1
        result = {"effect": EFFECT_EXECUTED, "connector": "mock", "count": 1, "slot": slot}
        self._done[key] = copy.deepcopy(result)
        return result


@dataclass
class Connectors:
    form: MockFormEndpoint = field(default_factory=MockFormEndpoint)
    payment: MockPaymentEndpoint = field(default_factory=MockPaymentEndpoint)
    message: MockMessenger = field(default_factory=MockMessenger)
    calendar: MockCalendar = field(default_factory=MockCalendar)

    def counters(self) -> dict[str, Any]:
        return {
            "payment": self.payment.count,
            "message": self.message.count,
            "calendar": {o: self.calendar.counts.get(o, 0) for o in OWNERS},
        }
