"""meeting-reply.v1: 회의 제안 슬롯 하나의 수락/거절. 공용 키는 reply-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "meeting-reply.v1"
KEY_PREFIX = "reply-"
SLOTS = MappingProxyType({"tue-1500": ("tue", "화요일 오후 3시", "15:00", "16:00")})
PHRASES = MappingProxyType({"tue-1500": ("화요일 오후 3시 수락", "화요일 오후 3시 거절")})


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
