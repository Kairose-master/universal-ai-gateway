"""work-handoff.v1: 업무 항목 상태 하나의 일치. 공용 키는 handoff-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "work-handoff.v1"
KEY_PREFIX = "handoff-"
TASKS = ("task-1", "task-2", "task-3")
STATUSES = (
    ("wait", "대기"),
    ("run", "진행 중"),
    ("block", "차단"),
    ("done", "완료"),
)


def _build() -> tuple[dict[str, tuple[str, str, str, str]], dict[str, tuple[str, str]]]:
    slots: dict[str, tuple[str, str, str, str]] = {}
    phrases: dict[str, tuple[str, str]] = {}
    seen: set[str] = set()
    for task in TASKS:
        for code, label in STATUSES:
            slot = f"{task}-{code}"
            ok, no = f"{task} {label}", f"{task} {label} 아님"
            if ok in seen or no in seen or ok == no:
                raise ValueError("duplicate_phrase")
            seen.add(ok)
            seen.add(no)
            slots[slot] = (task, label, code, "handoff")
            phrases[slot] = (ok, no)
    return slots, phrases


_SLOTS, _PHRASES = _build()
SLOTS = MappingProxyType(_SLOTS)
PHRASES = MappingProxyType(_PHRASES)


def _status_word(text: object) -> str:
    if not isinstance(text, str):
        return ""
    parts = text.split()
    if not parts:
        return ""
    return parts[0]


def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
    """그 항목 본문 text의 첫 낱말이 이 슬롯의 상태와 같으면 True."""
    if not isinstance(slot, str) or not isinstance(entries, Mapping):
        return False
    window = SLOTS.get(slot)
    if window is None:
        return False
    task, _label, status, _kind = window
    body = entries.get(task)
    if not isinstance(body, Mapping):
        return False
    return _status_word(body.get("text")) == status
