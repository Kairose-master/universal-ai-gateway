"""(속성 ID 없음) LIVE-P656의 공개 오류 문구를 검증한다."""

import re

import pytest

from deploy.builder_error_messages import (
    ERROR_MESSAGES,
    amount_summary,
    error_message,
    recipient_summary,
)
from gateway.types import DECISION_FOR_REASON, Decision, ReasonCode
from mesh.harness_plaza import _steps

_BUILDER_CODES = {
    "deny", "pending", "waiting_confirm", "pending_owner_signatures",
    "approval_pending", "approval_others", "schedule_waiting", "blocked",
    "blocked_document", "blocked_documents", "not_your_confirmation",
    "not_your_attachment", "unknown_owner",
    "authentication_failed", "invalid_host", "not_found", "method_not_allowed",
    "body_too_large", "request_timeout", "invalid_json", "invalid_input",
    "invalid_tool_input",
}
_TEXT = re.compile(r"[가-힣0-9, ]+요\.")


def _assert_sentence(text):
    assert len(text) <= 60
    assert _TEXT.fullmatch(text), text


def test_live_p656_code_coverage():
    gateway_codes = {
        reason.value for reason in ReasonCode
        if DECISION_FOR_REASON.get(reason, Decision.DENY) in (Decision.DENY, Decision.PENDING)
    }
    plaza_codes = {
        reason for _, _, _, _, _, _, _, decision, reason, _, _ in _steps(3)
        if decision in {"deny", "pending"}
    }
    assert set(ERROR_MESSAGES) == _BUILDER_CODES | gateway_codes | plaza_codes
    for code, entry in ERROR_MESSAGES.items():
        assert error_message(code) == entry
        _assert_sentence(entry.message)
        _assert_sentence(entry.next_step)


@pytest.mark.parametrize("value", [
    "sk-test-synthetic",
    "Bearer synthetic-token",
    "tok" + "_test_example",
    "/workspace/example/private.json",
    "owner-A",
    "gw.message.send",
    "sha256:" + "a" * 64,
    "example.internal",
])
def test_live_p656_raw_values_are_not_exposed(value):
    assert error_message(value) == error_message("unknown")
    for text in (*error_message(value), amount_summary(30000, value), recipient_summary(value)):
        _assert_sentence(text)
        assert value not in text


def test_live_p656_summaries():
    assert amount_summary(30000, "KRW") == "요청 금액은 30,000원이에요."
    assert amount_summary(12345, "USD") == "요청 금액은 12,345 USD이에요."
    for amount in (True, -1, 10**15, 10**5000, None, "30000"):
        _assert_sentence(amount_summary(amount, "KRW"))
        assert amount_summary(amount, "KRW") == amount_summary(None, None)
    for amount in (0, 10**15 - 1):
        _assert_sentence(amount_summary(amount, "KRW"))
        assert re.fullmatch(r"요청 금액은 [0-9,]+ [A-Z]{3}이에요\.", amount_summary(amount, "USD"))
        assert len(amount_summary(amount, "USD")) <= 60
    assert recipient_summary("수신처") == "요청에 수신처가 포함돼 있어요."
    for recipient in (None, "", " \n", 42):
        assert recipient_summary(recipient) == "요청에 수신처 정보가 없어요."
