"""빌더 시연 도구와 링크 화면에 표시하는 한국어 문구."""

OWNER_CONFIRMATION = "실행에는 주인 확인이 필요해요."
CONFIRM_LINK = "확인 링크"
AUDIT_LINK = "감사 링크"

TOOL_DESCRIPTIONS = {
    "plaza_schedule": "연결한 주인의 가능 시간을 제출해요. 합의 상태와 시간 제출을 기다리는 주인을 표시해요.",
    "plaza_share_doc": "공유 가능한 문서를 읽어요. 조회가 제한된 자료에는 제한 사유를 표시해요.",
    "plaza_pay": "모의 견적을 읽거나 결제 요청을 접수해요. " + OWNER_CONFIRMATION,
    "plaza_message": "모의 메시지 발송 요청을 접수해요. " + OWNER_CONFIRMATION,
    "approval_link": f"연결한 주인의 확인 대기 상태와 {CONFIRM_LINK}를 보여 줘요.",
    "audit_link": f"감사 요약과 {AUDIT_LINK}를 보여 줘요.",
}

INPUT_DESCRIPTIONS = {
    "claim": "요청 본문의 주장 값이에요. 판정에는 연결에서 확인한 신원과 게이트웨이 상태를 사용해요.",
    "approval": "주인 확인 기록 항목이에요. 확인은 별도의 절차에서 처리돼요.",
    "declassification": "기밀 해제 기록 항목이에요. 기밀 해제는 별도의 절차에서 처리돼요.",
    "share_action": "read는 문서를 읽고 share는 공유 쓰기를 요청해요. 기본값은 read예요.",
    "doc": "읽을 문서 ID예요. 생략하면 기본 문서를 읽어요.",
    "ids": "읽을 문서 조각의 ID 목록이에요.",
    "value_ref": "공유할 자료의 참조 값이에요. 확인을 기다리는 동안에는 저장하지 않아요.",
    "pay_action": "quote는 견적을 읽고 request는 결제를 요청해요. 기본값은 quote예요.",
    "amount": "금액 형식은 정수예요. 생략하면 계획의 금액이 적용돼요.",
    "currency": "통화 코드예요. 생략하면 계획의 통화를 써요.",
    "payee": "받는 곳의 ID예요. 생략하면 계획의 받는 곳을 써요.",
    "recipient": "수신처 ID예요. 생략하면 계획의 수신처를 써요.",
}

REASON_MESSAGES = {
    "ok": "요청을 허용했어요.",
    "pending_owner_approval": "주인 확인을 기다리고 있어요.",
    "held_pending_declassification": "기밀 해제 확인을 기다리고 있어요.",
    "idempotent_replay": "같은 요청의 이전 결과를 보여 줘요.",
    "lane_mismatch": "이 단계는 다른 주인의 차례예요.",
    "transition_not_enabled": "아직 이 단계를 시작할 수 없어요.",
    "transition_not_in_plan": "현재 계획에 이 도구가 없어요.",
    "args_not_in_plan": "입력값이 계획에 정해진 값과 달라요.",
    "no_read_up": "현재 권한으로 이 자료를 읽을 수 없어요.",
    "no_write_down": "더 낮은 등급으로 이 자료를 공유할 수 없어요.",
    "schema_violation": "입력 형식이 계획과 맞지 않아요.",
    "authentication_failed": "연결 정보를 확인하지 못했어요.",
}

TOOL_MESSAGES = {
    "other_reason": "요청 결과에 판정 사유 코드가 포함돼요.",
    "schedule_waiting": "아직 가능 시간을 제출하지 않은 주인이 있어요.",
    "blocked_document": "공유 자료에 없어요.",
    "blocked_documents": "공유 자료에 요청한 항목이 없어요.",
    "approval_pending": "연결한 주인의 확인을 기다리고 있어요.",
    "approval_empty": "대기 중인 주인 확인이 없어요.",
    "approval_others": "다른 주인의 확인도 필요해요.",
    "audit_count": "감사 기록이 {count:,}건 있어요.",
    "quote": "견적은 {amount}이에요.",
}

INPUT_ERRORS = {
    "object": "도구 입력 형식은 객체예요.",
    "claim": "본문의 신원 항목 형식은 문자열이에요.",
    "approval": "확인과 기밀 해제 기록의 형식은 객체예요.",
    "string": "{field} 값의 형식은 문자열이에요.",
    "integer": "{field} 값의 형식은 정수예요.",
    "action": "허용된 작업이 도구 설명에 나와 있어요.",
    "ids": "문서 조각 ID의 형식은 문자열 목록이에요.",
    "unknown": "등록되지 않은 시연 도구 이름이에요.",
}

LINK_LABELS = {
    "confirm": CONFIRM_LINK,
    "audit": AUDIT_LINK,
    "status": "상태",
    "empty": "없음",
    "status_empty": "상태 없음",
    "owner": "주인",
    "tool": "도구",
    "step": "단계",
    "hash": "해시",
    "reason": "사유",
}

LINK_MESSAGES = {
    "get_only": "링크가 지원하는 요청 방식은 GET이에요.",
    "missing": "이 링크에서 확인 상태를 찾을 수 없어요.",
    "outside_chat": "주인 확인과 서명은 기존 명령줄 도구에서 진행돼요.",
    "waiting": "이 단계는 주인 확인을 기다리고 있어요.",
    "confirmed": "주인이 이 단계를 확인했어요.",
    "rejected": "주인이 이 단계를 거부했어요.",
    "bad_id": "링크 식별자 형식은 영문, 숫자, 밑줄, 하이픈으로 구성한 8~64자예요.",
    "audit_count": "행 수 {count:,}건을 확인했어요.",
    "audit_ok": "감사 기록이 체인 검증을 통과했어요.",
    "audit_failed": "감사 기록이 체인 검증을 통과하지 못했어요.",
}


def format_amount(amount: int, currency: str) -> str:
    if currency == "KRW":
        return f"{amount:,}원"
    return f"{amount:,} {currency}"


if __name__ == "__main__":
    from argparse import ArgumentParser

    ArgumentParser(description="빌더 시연 도구와 링크 화면의 한국어 문구를 제공해요.").parse_args()
