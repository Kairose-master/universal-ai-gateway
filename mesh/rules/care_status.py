"""care-status.v1: 다음 방문 요일과 처방 수령 여부. 공용 키는 care-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "care-status.v1"
KEY_PREFIX = "care-"
PICKUP_SLOT = "pickup-ready"
PICKUP_KEY = "pickup"
PICKUP_READY = "ready"
VISIT_START = "09:00"
VISIT_END = "18:00"

_DAYS = (
    ("mon", "월요일"),
    ("tue", "화요일"),
    ("wed", "수요일"),
    ("thu", "목요일"),
    ("fri", "금요일"),
)


def _build() -> tuple[dict[str, tuple[str, str, str, str]], dict[str, tuple[str, str]]]:
    slots: dict[str, tuple[str, str, str, str]] = {}
    phrases: dict[str, tuple[str, str]] = {}
    for code, name in _DAYS:
        slot = f"visit-{code}"
        slots[slot] = (code, f"{name} 방문", VISIT_START, VISIT_END)
        phrases[slot] = (f"{name} 방문 가능", f"{name} 방문 불가")
    slots[PICKUP_SLOT] = ("pickup", "수령", "00:00", "23:59")
    phrases[PICKUP_SLOT] = ("수령 가능", "수령 불가")
    return slots, phrases


_SLOTS, _PHRASES = _build()
SLOTS = MappingProxyType(_SLOTS)
PHRASES = MappingProxyType(_PHRASES)


def _visit_open(entries: Mapping[str, Any], slot: str) -> bool:
    """시간창과 겹치는 busy 일정이 없으면 True."""
    day, _, start, end = SLOTS[slot]
    for body in entries.values():
        if not isinstance(body, Mapping):
            return False
        if body.get("day") != day or not body.get("busy"):
            continue
        begin, finish = body.get("start"), body.get("end")
        if not (isinstance(begin, str) and isinstance(finish, str)):
            return False
        if begin < end and finish > start:
            return False
    return True


def _pickup_ready(entries: Mapping[str, Any]) -> bool:
    """키 pickup의 text가 ready이면 True. 이 문자열이 수령 플래그다."""
    body = entries.get(PICKUP_KEY)
    if not isinstance(body, Mapping):
        return False
    return body.get("text") == PICKUP_READY


def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
    """방문 슬롯은 개인 일정의 busy, 수령 슬롯은 수령 플래그로 고른다."""
    if not isinstance(slot, str) or slot not in SLOTS or not isinstance(entries, Mapping):
        return False
    if slot == PICKUP_SLOT:
        return _pickup_ready(entries)
    return _visit_open(entries, slot)
