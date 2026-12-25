"""plaza-profile.v1: 관심 슬롯 하나의 선택. 공용 키는 plaza-<slot>."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

RULE_ID = "plaza-profile.v1"
KEY_PREFIX = "plaza-"
SLOTS = MappingProxyType({
    "board-game": ("interest", "보드게임", "00:00", "24:00"),
    "hiking": ("interest", "산책", "00:00", "24:00"),
    "coffee": ("interest", "커피", "00:00", "24:00"),
})
PHRASES = MappingProxyType({
    "board-game": ("보드게임 관심 있음", "보드게임 관심 없음"),
    "hiking": ("산책 관심 있음", "산책 관심 없음"),
    "coffee": ("커피 관심 있음", "커피 관심 없음"),
})


def _make_judge(slots: Mapping[str, tuple[str, str, str, str]]):
    def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
        """항목 키가 그 슬롯이면 True. 본문 필드는 읽지 않는다."""
        if not isinstance(entries, Mapping) or not isinstance(slot, str) or slot not in slots:
            return False
        return isinstance(entries.get(slot), Mapping)

    return judge


judge = _make_judge(SLOTS)
