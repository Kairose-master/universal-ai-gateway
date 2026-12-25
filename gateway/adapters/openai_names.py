"""OpenAI 함수 별칭과 게이트웨이 계약 ID의 양방향 매핑."""

_OPENAI_NAMES = {
    "gw.plan.propose": "gw_plan_propose",
    "gw.plan.prepare": "gw_plan_prepare",
    "gw.plan.load": "gw_plan_load",
    "gw.calendar.read": "gw_calendar_read",
    "gw.calendar.availability": "gw_calendar_availability",
    "gw.calendar.create": "gw_calendar_create",
    "gw.memory.read": "gw_memory_read",
    "gw.memory.write": "gw_memory_write",
    "gw.memory.quarantine": "gw_memory_quarantine",
    "gw.memory.revoke": "gw_memory_revoke",
    "gw.payment.quote": "gw_payment_quote",
    "gw.payment.create": "gw_payment_create",
    "gw.message.send": "gw_message_send",
    "gw.doc.merge_section": "gw_doc_merge_section",
    "gw.browser.act": "gw_browser_act",
}
_CONTRACT_IDS = {alias: contract_id for contract_id, alias in _OPENAI_NAMES.items()}


def to_openai_name(contract_id: str) -> str:
    """계약 ID에 대응하는 OpenAI 별칭을 반환한다. 미등록 ID는 KeyError."""
    return _OPENAI_NAMES[contract_id]


def to_contract_id(alias: str) -> str:
    """OpenAI 별칭에 대응하는 계약 ID를 반환한다. 미등록 별칭은 KeyError."""
    return _CONTRACT_IDS[alias]
