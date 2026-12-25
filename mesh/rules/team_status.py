"""team-status.v1: 팀 상태 한 줄. 공용 키는 team-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "team-status.v1"
KEY_PREFIX = "team-"
SLOTS = MappingProxyType({
    "status-ok": ("mon", "오늘 정상", "09:00", "18:00"),
    "status-delay": ("mon", "오늘 지연", "09:00", "18:00"),
    "status-blocked": ("mon", "오늘 차단", "09:00", "18:00"),
})
PHRASES = MappingProxyType({
    "status-ok": ("오늘 일정대로 진행합니다", "정상 공지를 취소합니다"),
    "status-delay": ("오늘 일정이 지연되었습니다", "지연 공지를 취소합니다"),
    "status-blocked": ("오늘 진행이 막혔습니다", "차단 공지를 취소합니다"),
})


def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
    """표에 있는 슬롯이면 True. 개인 항목은 문구를 바꾸지 않는다."""
    del entries
    return isinstance(slot, str) and slot in SLOTS
