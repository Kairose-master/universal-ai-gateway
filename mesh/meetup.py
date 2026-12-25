"""모임 제안 다중 서명(meetup-propose.v1). 게이트웨이와 공용 노드가 같은 검사를 쓴다.

Intent는 제안 비서의 주인이 Intent 키로 서명한다. 관련 주인(owners) 각자가 승인 키로
meetup_approval_payload에 서명한다. 공용에 오르는 본문은 슬롯의 제안 문구 하나다.
meetup- 키는 kind가 meetup인 커밋으로만 만든다. 단일 주인 기밀 해제로 그 키를 요청하면
meetup_multisign_only다.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .common import content_hash, get_rule, text_hash, verify
from .rules.meetup_propose import KEY_PREFIX as MEETUP_KEY_PREFIX, RULE_ID as MEETUP_RULE_ID

MEETUP_TOOL = "mesh.meetup.propose"
INTENT_FIELDS = frozenset({"intent_id", "proposer", "owners", "rule_id", "slot", "output_text", "tool", "run_id"})
MISSING_SIGNATURE = "missing_owner_signature"
MEETUP_DECLASSIFY_REASON = "meetup_multisign_only"


def meetup_declassify_reason(rule_id: object = None, key: object = None) -> str | None:
    """규칙이 meetup-propose.v1이거나 키가 meetup-로 시작하면 고정 사유를 돌려준다."""
    if rule_id == MEETUP_RULE_ID or (isinstance(key, str) and key.startswith(MEETUP_KEY_PREFIX)):
        return MEETUP_DECLASSIFY_REASON
    return None


def meetup_phrase(slot: str) -> str:
    """슬롯의 제안 문구. 모르는 슬롯이면 ValueError("unknown_slot")."""
    phrases = get_rule(MEETUP_RULE_ID)["phrases"]
    if not isinstance(slot, str) or slot not in phrases:
        raise ValueError("unknown_slot")
    return phrases[slot][0]


def meetup_intent(*, intent_id: str, proposer: str, owners: list[str], slot: str, run_id: str) -> dict[str, Any]:
    return {"intent_id": intent_id, "proposer": proposer, "owners": sorted(set(owners)),
            "rule_id": MEETUP_RULE_ID, "slot": slot, "output_text": meetup_phrase(slot),
            "tool": MEETUP_TOOL, "run_id": run_id}


def meetup_hash(intent: Mapping[str, Any]) -> str:
    return content_hash(dict(intent))


def meetup_approval_payload(intent: Mapping[str, Any], owner: str) -> dict[str, str]:
    return {"kind": "meetup", "owner": owner, "intent_hash": meetup_hash(intent),
            "rule_id": intent["rule_id"], "output_hash": text_hash(intent["output_text"])}


def check_meetup_intent(intent: object, known_owners: Mapping[str, Any]) -> dict[str, Any]:
    """모양·규칙·문구·주인 집합을 검사한다. 틀리면 ValueError(reason_code)."""
    if not isinstance(intent, Mapping) or set(intent) != INTENT_FIELDS:
        raise ValueError("bad_request")
    if not all(isinstance(intent[k], str) and intent[k] for k in INTENT_FIELDS - {"owners"}):
        raise ValueError("bad_request")
    owners = intent["owners"]
    if not isinstance(owners, list) or len(owners) < 2 or not all(isinstance(o, str) for o in owners) \
            or owners != sorted(set(owners)):
        raise ValueError("bad_request")
    if intent["rule_id"] != MEETUP_RULE_ID:
        raise ValueError("unknown_rule")
    if intent["output_text"] != meetup_phrase(intent["slot"]):
        raise ValueError("bad_output")
    if any(o not in known_owners for o in owners) or intent["proposer"] not in owners:
        raise ValueError("unknown_owner")
    return dict(intent)


def check_meetup_approvals(intent: Mapping[str, Any], approvals: object, approval_keys: Mapping[str, str]) -> str:
    """관련 주인 전원의 승인 서명을 확인한다. 하나라도 없으면 missing_owner_signature."""
    if not isinstance(approvals, Mapping) or not all(isinstance(k, str) for k in approvals):
        return "bad_request"
    owners = intent["owners"]
    if set(approvals) - set(owners):
        return "bad_request"
    if any(o not in approvals for o in owners):
        return MISSING_SIGNATURE
    for owner in owners:
        if not verify(approval_keys[owner], meetup_approval_payload(intent, owner), approvals[owner]):
            return "bad_approval_signature"
    return "ok"
