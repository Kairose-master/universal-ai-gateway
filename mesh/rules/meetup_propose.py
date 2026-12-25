"""meetup-propose.v1: 모임 시간 슬롯 하나의 제안/사양. 공용 키는 meetup-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "meetup-propose.v1"
KEY_PREFIX = "meetup-"
SLOTS = MappingProxyType({
    "sat-1500": ("sat", "토요일 오후 3시", "15:00", "16:00"),
    "sun-1400": ("sun", "일요일 오후 2시", "14:00", "15:00"),
})
PHRASES = MappingProxyType({
    "sat-1500": ("토요일 오후 3시 모임 제안", "토요일 오후 3시 모임 사양"),
    "sun-1400": ("일요일 오후 2시 모임 제안", "일요일 오후 2시 모임 사양"),
})


def _make_judge(slots: Mapping[str, tuple[str, str, str, str]]):
    def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
        """시간창과 겹치는 busy 일정이 없으면 True."""
        day, _, start, end = slots[slot]
        for body in entries.values():
            if body.get("day") != day or not body.get("busy"):
                continue
            s, e = body.get("start"), body.get("end")
            if not (isinstance(s, str) and isinstance(e, str)):
                return False
            if s < end and e > start:
                return False
        return True

    return judge


judge = _make_judge(SLOTS)
