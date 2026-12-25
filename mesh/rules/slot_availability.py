"""slot-availability.v1: 슬롯 하나의 가능/불가. 공용 키는 avail-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "slot-availability.v1"
KEY_PREFIX = "avail-"

_DAYS = {"mon": "월요일", "tue": "화요일", "wed": "수요일", "thu": "목요일", "fri": "금요일"}
_HALVES = {"am": ("오전", "09:00", "12:00"), "pm": ("오후", "12:00", "18:00")}
_SLOTS = {
    f"{d}-{h}": (d, f"{dk} {hk}", start, end)
    for d, dk in _DAYS.items() for h, (hk, start, end) in _HALVES.items()
}
SLOTS = MappingProxyType(_SLOTS)
PHRASES = MappingProxyType({
    slot: (f"{name} 가능", f"{name} 불가") for slot, (_, name, _, _) in _SLOTS.items()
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
