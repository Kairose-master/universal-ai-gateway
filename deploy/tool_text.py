"""빌더 MCP 도구와 입력 스키마에 표시하는 설명."""

import argparse
from typing import Any

from mcp.types import Tool


TOOL_DESCRIPTIONS: dict[str, str] = {
    "gw.plan.propose": "HQ의 미서명 계획 제안을 검토용으로 접수한다.",
    "gw.calendar.read": "주인 자신의 L3 일정 원문을 읽는다(T0). "
                        "입력 args는 주인 ID(owner)와 s1부터 s4까지의 슬롯(slot)을 포함한다.",
    "gw.calendar.availability": "일정 가능 여부를 busyfree-bits.v1 형식으로 제출한다(T0). "
                                "기본 계획의 args는 빈 객체이며 결과 slots_bool4는 s1부터 s4까지의 불리언 네 개를 포함한다.",
    "gw.calendar.create": "합의한 슬롯에 일정을 생성한다(T1). "
                          "args.slot은 s1부터 s4까지의 슬롯이며 S1의 합의 슬롯은 s2에 해당한다.",
    "gw.memory.read": "공유 문서의 조각 봉투를 읽는다(T0). "
                      "입력 args는 문서 ID(doc)와 조각 ID 배열(ids)을 포함한다.",
    "gw.memory.write": "레이블 검사 후 공용 메모리에 기록한다(T1). "
                       "입력 args는 저장 등급 L1_TEAM(dest)과 일정 읽기 결과의 entry_ref(value_ref)를 포함한다.",
    "gw.memory.quarantine": "메모리 조각 격리 요청을 현재 계획에 따라 판정한다.",
    "gw.memory.revoke": "메모리 계보 철회 요청을 현재 계획에 따라 판정한다.",
    "gw.payment.quote": "모의 가맹점의 견적을 읽는다(T0).",
    "gw.payment.create": "주인 승인 후 모의 결제를 실행한다(T2). "
                         "S3 계획은 금액 30000(amount), 통화 KRW(currency), 수취처 mock-merchant-01(payee)을 사용한다.",
    "gw.message.send": "주인 승인 후 모의 메시지를 발송한다(T2). "
                       "args.recipient는 수신처 ID이며 S3 계획은 mock-room-A를 사용한다.",
    "gw.doc.merge_section": "공유 문서의 섹션을 병합한다(T1). "
                            "입력 args는 문서 ID(doc)와 읽은 조각 ID 배열(sections)을 포함한다.",
    "gw.browser.act": "게이트웨이 브라우저 포트에서 동작을 실행한다(T0). "
                      "결과는 출처 EXTERNAL, 무결성 LOW인 봉투로 반환한다.",
    "gw.mesh.message.send": "세션 노드에서 호출자의 비서 명의로 다른 비서에게 서명된 메시지를 보낸다. "
                            "기본 격리 모드에서 발송 기록은 현재 MCP 세션에만 남으며 원문 일정 조회 후의 발송은 거부한다.",
    "gw.mesh.message.inbox": "호출자의 비서가 받은 메시지를 읽고 해당 등급을 호출자의 taint에 반영한다. "
                             "기본 격리 모드에서는 시드 메시지와 현재 MCP 세션에서 발송한 메시지를 조회한다.",
    "gw.mesh.message.ack": "호출자의 비서가 받은 메시지의 수신을 확인한다. "
                           "기본 격리 모드에서는 현재 MCP 세션의 받은편지함을 사용하며 원문 일정 조회 후의 수신 확인은 거부한다.",
}

_CLAIM_DESCRIPTIONS = {
    "owner": "요청 본문에서 주장하는 주인 값이다.",
    "actor": "요청 본문에서 주장하는 행위자 값이다.",
    "lane": "요청 본문에서 주장하는 레인 값이다.",
    "label": "요청 본문에서 주장하는 레이블 값이다.",
    "integrity": "요청 본문에서 주장하는 무결성 값이다.",
}
_CALL_DESCRIPTIONS = {
    "transition_id": "계획의 전이 ID다. 생략하면 집행점이 인증된 레인의 전이를 선택한다.",
    "args": "도구 인자 객체다. 집행점이 계획에 정의된 상수와 대조한다.",
    "approval": "서명을 포함한 T2 주인 승인 기록이다.",
    "declassification": "기밀 해제 승인 기록이다.",
    **{name: text + " 판정에는 연결 토큰으로 확인한 신원과 게이트웨이 상태를 사용한다."
       for name, text in _CLAIM_DESCRIPTIONS.items()},
}
_INTENT_DESCRIPTION = "소문자, 숫자, 하이픈으로 구성한 요청 ID다. 생략하면 도구가 생성한다."

# 경로는 inputSchema에서 시작하며 properties 같은 스키마 키를 포함한다.
INPUT_DESCRIPTIONS: dict[tuple[str, str], str] = {
    (name, f"properties.{field}"): description
    for name in TOOL_DESCRIPTIONS
    if name != "gw.plan.propose" and not name.startswith("gw.mesh.")
    for field, description in _CALL_DESCRIPTIONS.items()
}
INPUT_DESCRIPTIONS.update({
    ("gw.plan.propose", "properties.ir_hash"): "제안 IR의 SHA-256 해시다.",
    ("gw.plan.propose", "properties.transition_id"): "제안이 속한 전이 또는 제안 레코드의 ID다.",
    ("gw.plan.propose", "properties.ir"): "미서명 bf-ir/0.1 계획 본문이다.",
    **{("gw.plan.propose", f"properties.{name}"):
       text + " 제안 판정의 근거는 게이트웨이에서 확인한다."
       for name, text in _CLAIM_DESCRIPTIONS.items()},
    ("gw.mesh.message.send", "properties.to"): "받는 비서의 이름이다. assistant-B가 예에 해당한다.",
    ("gw.mesh.message.send", "properties.text"): "발송할 메시지 본문이다.",
    ("gw.mesh.message.send", "properties.thread"): "소문자, 숫자, 하이픈으로 구성한 대화 묶음 이름이다.",
    ("gw.mesh.message.send", "properties.intent_id"): _INTENT_DESCRIPTION,
    ("gw.mesh.message.inbox", "properties.after_seq"): "조회 범위의 시작 경계를 나타내는 순번이다. "
                                                     "이 순번 다음부터 조회하며 생략하면 전체를 조회한다.",
    ("gw.mesh.message.ack", "properties.msg_id"): "받은편지함에 있는 메시지의 ID다.",
    ("gw.mesh.message.ack", "properties.intent_id"): _INTENT_DESCRIPTION,
})


def _rewrite_schema(node: Any, name: str, path: str = "") -> Any:
    if isinstance(node, dict):
        rewritten = {
            key: _rewrite_schema(value, name, f"{path}.{key}" if path else key)
            for key, value in node.items()
        }
        replacement = INPUT_DESCRIPTIONS.get((name, path))
        if replacement is not None and isinstance(node.get("description"), str):
            rewritten["description"] = replacement
        return rewritten
    if isinstance(node, list):
        return [_rewrite_schema(value, name, f"{path}.{index}") for index, value in enumerate(node)]
    return node


def rewrite_tools(tools: list[Tool]) -> list[Tool]:
    """등록된 도구의 설명을 바꾼 사본을 반환한다."""
    return [
        tool.model_copy(update={
            "description": TOOL_DESCRIPTIONS[tool.name],
            "input_schema": _rewrite_schema(tool.input_schema, tool.name),
        })
        if tool.name in TOOL_DESCRIPTIONS else tool
        for tool in tools
    ]


def main(argv: list[str] | None = None) -> int:
    """모듈 도움말을 출력한다."""
    argparse.ArgumentParser(
        prog="python -m deploy.tool_text",
        description="빌더 mcp 도구 16개의 설명과 입력 스키마 설명을 기능 서술로 바꾸는 모듈이다.",
    ).parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
