"""빌더에서 표시할 오류, 거부, 확인 대기 문구."""

import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import NamedTuple

from deploy.builder_messages import format_amount


class ErrorMessage(NamedTuple):
    message: str
    next_step: str


_OWNER_CONFIRM = "확인 화면이나 명령줄에서 해당 주인의 확인을 받아요."
_OWNER_SIGN = "기존 명령줄 도구에서 해당 주인의 서명을 받아요."
_CHECK_PLAN = "적용된 계획에 단계와 입력값이 나와 있어요."
_CHECK_STATUS = "요청 상태에 현재 처리 결과가 나와 있어요."
_CHECK_INPUT = "지원하는 입력 형식은 도구 설명에 나와 있어요."
_CONTACT = "연결 관리자가 상태를 확인할 수 있어요."
_UNKNOWN = ErrorMessage("요청을 처리하는 중에 문제가 생겼어요.", _CHECK_STATUS)
_CONNECTION = ErrorMessage("연결 정보를 확인하지 못했어요.", "연결 관리자가 연결 설정을 확인할 수 있어요.")

ERROR_MESSAGES: Mapping[str, ErrorMessage] = MappingProxyType({
    "deny": ErrorMessage("현재 조건에서는 요청을 처리할 수 없어요.", _CHECK_PLAN),
    "pending": ErrorMessage("주인 확인을 기다리고 있어요.", _OWNER_CONFIRM),
    "waiting_confirm": ErrorMessage("이 단계는 주인 확인을 기다리고 있어요.", _OWNER_CONFIRM),
    "pending_owner_approval": ErrorMessage("주인 확인을 기다리고 있어요.", _OWNER_CONFIRM),
    "held_pending_declassification": ErrorMessage("자료 공개에 필요한 기밀 해제 확인을 기다리고 있어요.", _OWNER_CONFIRM),
    "pending_owner_signatures": ErrorMessage("관련 주인의 서명을 기다리고 있어요.", _OWNER_SIGN),
    "approval_pending": ErrorMessage("연결한 주인의 확인을 기다리고 있어요.", _OWNER_CONFIRM),
    "approval_others": ErrorMessage("다른 주인의 확인도 필요해요.", _OWNER_CONFIRM),
    "schedule_waiting": ErrorMessage("가능 시간을 아직 제출하지 않은 주인이 있어요.", "다음 단계에는 해당 주인의 가능 시간 제출이 필요해요."),
    "blocked": ErrorMessage("광장 단계를 아직 진행할 수 없어요.", "광장 단계는 주인의 연결과 확인 상태에 따라 진행돼요."),
    "blocked_document": ErrorMessage("공유 자료에서 요청한 항목을 찾지 못했어요.", "조회 가능한 항목은 공유 목록에 나와 있어요."),
    "blocked_documents": ErrorMessage("공유 자료에서 요청한 항목을 찾지 못했어요.", "조회 가능한 항목은 공유 목록에 나와 있어요."),
    "not_your_confirmation": ErrorMessage("현재 연결의 주인에게 대기 중인 확인이 없어요.", _CHECK_STATUS),
    "not_your_attachment": ErrorMessage("다른 주인의 비서를 연결할 권한이 없어요.", "비서는 해당 주인의 연결에서만 연결할 수 있어요."),
    "unknown_owner": ErrorMessage("이 실행에 참여한 주인을 찾지 못했어요.", "연결 설정에 참여 중인 주인이 나와 있어요."),
    "missing_owner_signature": ErrorMessage("필요한 주인 서명이 빠졌어요.", _OWNER_SIGN),
    "not_owner": ErrorMessage("이 작업은 자료의 주인만 요청할 수 있어요.", "요청 권한은 자료의 주인에게 있어요."),
    "authentication_failed": _CONNECTION,
    "invalid_host": ErrorMessage("이 주소에서는 연결할 수 없어요.", "지원하는 주소는 접속 안내에 나와 있어요."),
    "not_found": ErrorMessage("요청한 주소를 찾지 못했어요.", "연결 설정에 접속 주소가 나와 있어요."),
    "method_not_allowed": ErrorMessage("이 주소에서 사용할 수 없는 요청 방식이에요.", "연결 설정에 지원하는 요청 방식이 나와 있어요."),
    "body_too_large": ErrorMessage("요청 내용이 크기 한도를 넘었어요.", "크기 한도 안의 요청을 처리할 수 있어요."),
    "request_timeout": ErrorMessage("제한 시간 안에 요청 결과를 받지 못했어요.", _CHECK_STATUS),
    "invalid_json": ErrorMessage("요청 형식을 읽을 수 없어요.", _CHECK_INPUT),
    "invalid_input": ErrorMessage("입력값을 처리할 수 없어요.", _CHECK_INPUT),
    "invalid_tool_input": ErrorMessage("도구 입력 형식이나 값이 맞지 않아요.", _CHECK_INPUT),
    "audit_sink_failed": ErrorMessage("감사 기록을 남기지 못했어요.", _CONTACT),
    "effect_attempt": ErrorMessage("작업 실행을 시도했어요.", _CHECK_STATUS),
    "effect_failed": ErrorMessage("작업 실행 중 문제가 생겼어요.", _CHECK_STATUS),
    "policy_mismatch": ErrorMessage("요청이 적용된 정책과 맞지 않아요.", _CONTACT),
    "plan_already_loaded": ErrorMessage("이미 적용된 계획이 있어요.", _CHECK_PLAN),
    "unsigned_plan": ErrorMessage("계획에 주인 서명이 필요해요.", _OWNER_SIGN),
    "bad_signature": ErrorMessage("계획의 서명을 확인하지 못했어요.", _OWNER_SIGN),
    "transition_not_in_plan": ErrorMessage("현재 계획에 이 작업이 없어요.", _CHECK_PLAN),
    "transition_not_enabled": ErrorMessage("아직 이 단계를 시작할 수 없어요.", _CHECK_PLAN),
    "silent_transition_not_callable": ErrorMessage("이 단계는 직접 요청할 수 없어요.", _CHECK_PLAN),
    "lane_mismatch": ErrorMessage("이 단계는 다른 주인의 차례예요.", _CHECK_PLAN),
    "orchestrator_no_exec": ErrorMessage("현재 연결에는 작업을 실행할 권한이 없어요.", _CONTACT),
    "args_not_in_plan": ErrorMessage("입력값이 계획에 정해진 값과 달라요.", _CHECK_PLAN),
    "schema_violation": ErrorMessage("입력 형식이 계획과 맞지 않아요.", _CHECK_INPUT),
    "no_read_up": ErrorMessage("현재 권한으로 이 자료를 읽을 수 없어요.", "조회 범위는 현재 권한에 따라 결정돼요."),
    "no_write_down": ErrorMessage("이 자료를 더 낮은 등급으로 공유할 수 없어요.", "공유 범위는 자료의 등급과 대상 등급에 따라 결정돼요."),
    "low_integrity_t2": ErrorMessage("현재 자료로 이 작업을 요청할 수 없어요.", "작업 판정에는 자료의 검증 상태와 계획이 적용돼요."),
    "memory_quarantine_failed": ErrorMessage("자료 격리를 완료하지 못했어요.", _CONTACT),
    "no_write_up": ErrorMessage("현재 자료를 더 높은 신뢰 등급으로 쓸 수 없어요.", "저장 범위는 자료와 저장 위치의 신뢰 등급에 따라 결정돼요."),
    "approval_pending_limit": ErrorMessage("한 번에 확인할 수 있는 요청 수를 넘었어요.", "주인별 확인 대기 항목 수에 한도가 있어요."),
    "approval_pending_expired": ErrorMessage("요청의 확인 유효 기간을 벗어났어요.", "요청 상태에 확인 기한과 처리 결과가 나와 있어요."),
    "approval_rate_limit": ErrorMessage("정해진 시간 안에 확인 요청이 너무 많아요.", "확인 요청 건수는 정해진 시간 구간마다 집계돼요."),
    "approval_action_hash_mismatch": ErrorMessage("확인 기록이 현재 요청과 맞지 않아요.", _OWNER_CONFIRM),
    "approval_not_owner": ErrorMessage("이 요청을 확인할 수 있는 주인이 달라요.", _OWNER_CONFIRM),
    "bad_approval_signature": ErrorMessage("확인 기록의 서명을 검증하지 못했어요.", _OWNER_SIGN),
    "capability_used": ErrorMessage("이미 사용한 실행 권한이에요.", _CHECK_STATUS),
    "capability_expired": ErrorMessage("이 요청의 실행 권한이 만료됐어요.", _CHECK_STATUS),
    "capability_caveat_mismatch": ErrorMessage("요청이 실행 권한의 조건과 맞지 않아요.", _CHECK_PLAN),
    "outcome_unknown": ErrorMessage("작업 결과를 아직 확인할 수 없어요.", _CHECK_STATUS),
    "idempotency_conflict": ErrorMessage("이전 요청과 현재 입력이 서로 달라요.", _CHECK_STATUS),
    "no_direct_browser": ErrorMessage("직접 브라우저를 실행할 수 없어요.", "사용 가능한 도구는 계획에 나와 있어요."),
    "no_direct_http": ErrorMessage("직접 외부 주소를 호출할 수 없어요.", "사용 가능한 도구는 계획에 나와 있어요."),
    "external_mcp_definition_changed": ErrorMessage("연결한 도구의 정의가 바뀌었어요.", _CONTACT),
    "external_mcp_failed": ErrorMessage("연결한 도구가 요청을 처리하지 못했어요.", _CHECK_STATUS),
    "demo_key_rejected": ErrorMessage("시연에 사용할 수 없는 연결 정보예요.", _CONTACT),
    "label_in_ir": ErrorMessage("계획에 허용되지 않는 자료 등급이 있어요.", _CHECK_PLAN),
    "low_integrity_control": ErrorMessage("현재 자료로 계획의 흐름을 정할 수 없어요.", "작업 판정에는 자료의 검증 상태와 계획이 적용돼요."),
    "plan_envelope_invalid": ErrorMessage("계획의 제출 형식이 맞지 않아요.", _CHECK_PLAN),
    "plan_expired": ErrorMessage("계획의 유효 기간이 지났어요.", _CHECK_PLAN),
    "plan_nonce_reused": ErrorMessage("이미 제출한 계획을 다시 받았어요.", _CHECK_STATUS),
})


def error_message(code: str) -> ErrorMessage:
    """등록된 문구나 고정 안내를 반환한다."""
    return ERROR_MESSAGES.get(code, _UNKNOWN)


def amount_summary(amount: object, currency: object) -> str:
    """표시 가능한 금액과 통화를 한 문장으로 요약한다."""
    if (
        type(amount) is int and 0 <= amount < 10**15
        and type(currency) is str and re.fullmatch(r"[A-Z]{3}", currency)
    ):
        return f"요청 금액은 {format_amount(amount, currency)}이에요."
    return "요청 금액을 표시할 수 없어요."


def recipient_summary(recipient: object) -> str:
    """수신처 값의 입력 여부를 요약한다."""
    if type(recipient) is str and recipient.strip():
        return "요청에 수신처가 포함돼 있어요."
    return "요청에 수신처 정보가 없어요."


if __name__ == "__main__":
    from argparse import ArgumentParser

    ArgumentParser(description="빌더 도구의 오류와 확인 대기 문구를 제공해요.").parse_args()
