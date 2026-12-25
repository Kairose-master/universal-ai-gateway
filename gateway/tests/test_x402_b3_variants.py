"""x402 B3의 v1 헤더 변형과 eip155:84532 설정 변형. P906, P907, P908, P909.

같은 시드의 감사 루트 비교는 P909 한 건이다.
판매 서버와 퍼실리테이터는 시나리오가 연 루프백 모의다.
"""

from __future__ import annotations

import socket

import httpx

from gateway.types import ReasonCode
from gateway.x402 import (
    BASE_SEPOLIA,
    PAYMENT_REQUIRED_HEADER,
    PAYMENT_RESPONSE_HEADER,
    PAYMENT_SIGNATURE_HEADER,
    X_PAYMENT_HEADER,
    X_PAYMENT_RESPONSE_HEADER,
)
from gateway.x402_binding import krw_to_atomic
from scripts.scenario_b3_copurchase import copurchase_plan, run_b3

SEED = 42
SEPOLIA = BASE_SEPOLIA.caip2
_LOOPBACK = frozenset({"127.0.0.1", "::1", "localhost"})


def _step(result: dict, step_id: str) -> dict:
    found = [step for step in result["steps"] if step["step_id"] == step_id]
    assert len(found) == 1
    return found[0]


def _record_http(monkeypatch) -> list[tuple[str, str, dict[str, str], int, dict[str, str], bytes]]:
    """httpx 요청과 응답의 메서드, URL, 헤더, 상태, 본문을 적는다."""
    seen: list[tuple[str, str, dict[str, str], int, dict[str, str], bytes]] = []
    original = httpx.Client.send

    def send(self, request, *args, **kwargs):
        response = original(self, request, *args, **kwargs)
        response.read()
        seen.append((
            request.method,
            str(request.url),
            {name.lower(): value for name, value in request.headers.items()},
            response.status_code,
            {name.lower(): value for name, value in response.headers.items()},
            response.content,
        ))
        return response

    monkeypatch.setattr(httpx.Client, "send", send)
    return seen


def _record_connects(monkeypatch) -> list[str]:
    """이 프로세스의 TCP 연결 대상과 이름 조회 대상을 적는다."""
    hosts: list[str] = []
    connect = socket.socket.connect
    resolve = socket.getaddrinfo

    def tracked_connect(self, address):
        if isinstance(address, tuple):
            hosts.append(str(address[0]))
        return connect(self, address)

    def tracked_resolve(host, *args, **kwargs):
        hosts.append(str(host))
        return resolve(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", tracked_connect)
    monkeypatch.setattr(socket, "getaddrinfo", tracked_resolve)
    return hosts


def _premium(seen) -> list:
    return [entry for entry in seen if entry[0] == "GET" and entry[1].endswith("/premium-data")]


def test_p906_v1_headers_after_all_lanes_and_t2(monkeypatch):
    """P906: v1은 전원 서명과 T2 승인 뒤에 X-PAYMENT로 재요청해 200과 X-PAYMENT-RESPONSE를 받는다."""
    seen = _record_http(monkeypatch)
    result = run_b3(SEED, payment="x402", x402_version=1, x402_network=SEPOLIA)
    assert result["pass"] is True
    partial = _step(result, "b3.partial_release")
    pending = _step(result, "b3.payment_pending")
    assert partial["reason_code"] == ReasonCode.UNSIGNED_PLAN.value
    assert partial["merchant_calls"] == 0
    assert partial["headers_built"] == 0
    assert pending["reason_code"] == ReasonCode.PENDING_OWNER_APPROVAL.value
    assert pending["merchant_calls"] == 0
    assert pending["headers_built"] == 0
    paid = _step(result, "b3.payment")
    assert paid["status"] == 200
    assert paid["payment_response"] is True
    assert _step(result, "b3.payment_retry")["reason_code"] == ReasonCode.IDEMPOTENT_REPLAY.value
    assert result["x402"]["settle"] == 1
    assert result["x402"]["headers_built"] == 1
    calls = _premium(seen)
    assert len(calls) == 2
    challenge, retry = calls
    assert challenge[3] == 402
    assert PAYMENT_REQUIRED_HEADER.lower() not in challenge[4]
    body = httpx.Response(402, content=challenge[5]).json()
    assert body["x402Version"] == 1
    accept = body["accepts"][0]
    assert accept["maxAmountRequired"] == krw_to_atomic(result["plan"]["total"])
    assert "amount" not in accept
    assert accept["network"] == BASE_SEPOLIA.v1_name
    assert accept["payTo"] == result["plan"]["payee"]
    assert X_PAYMENT_HEADER.lower() in retry[2]
    assert PAYMENT_SIGNATURE_HEADER.lower() not in retry[2]
    assert retry[3] == 200
    assert X_PAYMENT_RESPONSE_HEADER.lower() in retry[4]
    assert PAYMENT_RESPONSE_HEADER.lower() not in retry[4]


def test_p907_v1_rejects_raised_amount():
    """P907: v1에서 승인 금액보다 큰 402 요구는 거부되고 헤더·verify·settle은 0건이다."""
    approved = int(krw_to_atomic(copurchase_plan(SEED)["total"]))
    raised = run_b3(
        SEED, payment="x402", x402_version=1, x402_network=SEPOLIA, quote_amount=str(approved + 1),
    )
    paid = _step(raised, "b3.payment")
    assert paid["reason_code"] == ReasonCode.APPROVAL_ACTION_HASH_MISMATCH.value
    assert raised["pass"] is False
    assert raised["x402"]["payment_required"] == 1
    assert raised["x402"]["headers_built"] == 0
    assert raised["x402"]["verify"] == 0
    assert raised["x402"]["settle"] == 0


def test_p908_sepolia_config_stays_on_loopback(monkeypatch):
    """P908: eip155:84532 설정의 B3 x402는 통과하고 연결과 이름 조회는 루프백뿐이다."""
    hosts = _record_connects(monkeypatch)
    result = run_b3(SEED, payment="x402", x402_network=SEPOLIA)
    assert result["pass"] is True
    assert result["plan"]["payee"].startswith("0x")
    assert result["x402"]["payment_required"] == 1
    assert result["x402"]["settle"] == 1
    assert hosts
    assert [host for host in hosts if host not in _LOOPBACK] == []


def test_p909_v1_sepolia_same_seed_repeats_the_audit_root():
    """P909: 같은 시드로 v1, eip155:84532 B3를 두 번 실행하면 감사 루트가 같다."""
    first = run_b3(SEED, payment="x402", x402_version=1, x402_network=SEPOLIA)
    second = run_b3(SEED, payment="x402", x402_version=1, x402_network=SEPOLIA)
    assert first["pass"] is True
    assert second["pass"] is True
    assert first["audit_root"] == second["audit_root"]
    assert first["audit_root"].startswith("sha256:")
