"""meeting-decision.v1: 주인별 회의 수락·거절. 공용 키는 decision-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "meeting-decision.v1"
KEY_PREFIX = "decision-"

# 슬롯 식별자는 소문자다. 공용 키는 common.KEY_RE를 통과해야 한다.
SLOTS = MappingProxyType({
    "tue-1500-a": ("tue", "화요일 오후 3시 주인 A", "15:00", "16:00"),
    "tue-1500-b": ("tue", "화요일 오후 3시 주인 B", "15:00", "16:00"),
})
PHRASES = MappingProxyType({
    "tue-1500-a": ("화요일 오후 3시 주인 A 수락", "화요일 오후 3시 주인 A 거절"),
    "tue-1500-b": ("화요일 오후 3시 주인 B 수락", "화요일 오후 3시 주인 B 거절"),
})
# 슬롯에 묶인 주인. 서명 검사는 proposal.owner의 승인 키를 본다.
SLOT_OWNER = MappingProxyType({
    "tue-1500-a": "owner-A",
    "tue-1500-b": "owner-B",
})


def _make_judge(slots: Mapping[str, tuple[str, str, str, str]]):
    def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
        """시간창과 겹치는 busy 일정이 없으면 True."""
        day, _, start, end = slots[slot]
        for body in entries.values():
            if body.get("day") != day or not body.get("busy"):
                continue
            begin, finish = body.get("start"), body.get("end")
            if not (isinstance(begin, str) and isinstance(finish, str)):
                return False
            if begin < end and finish > start:
                return False
        return True

    return judge


judge = _make_judge(SLOTS)
