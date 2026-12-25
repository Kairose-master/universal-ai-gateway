"""deal-offer.v1: 제시 금액 하나의 수락·거부. 공용 키는 deal-<slot>."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

RULE_ID = "deal-offer.v1"
KEY_PREFIX = "deal-"
MAN_WON = 10_000
MAN_MIN = 10
MAN_MAX = 100
MAN_STEP = 5
MAX_NEW_SLOTS = 2
_BOUND_FIELDS = ("floor", "ceiling")
_TEXT_LIMIT = 18


def _build() -> tuple[
    dict[str, tuple[str, str, str, str]],
    dict[str, tuple[str, str]],
    dict[str, int],
]:
    windows: dict[str, tuple[str, str, str, str]] = {}
    phrases: dict[str, tuple[str, str]] = {}
    amounts: dict[str, int] = {}
    for man in range(MAN_MIN, MAN_MAX + 1, MAN_STEP):
        slot = f"offer-{man}"
        won = man * MAN_WON
        label = f"제시안 {won}원"
        windows[slot] = (str(man), label, str(won), "deal")
        phrases[slot] = (f"{label} 수락 가능", f"{label} 거부")
        amounts[slot] = won
    return windows, phrases, amounts


_WINDOWS, _PHRASES, _AMOUNTS = _build()
SLOTS = MappingProxyType(_WINDOWS)
PHRASES = MappingProxyType(_PHRASES)


def _won(value: object) -> int | None:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and len(value) <= _TEXT_LIMIT and value.isdecimal():
        return int(value)
    return None


def _bounds(entries: object) -> tuple[list[int], list[int]] | None:
    """본문의 floor·ceiling, 또는 그 키의 text. 값을 읽지 못하면 None."""
    if not isinstance(entries, Mapping):
        return None
    floors: list[int] = []
    ceilings: list[int] = []
    buckets = {"floor": floors, "ceiling": ceilings}
    for key, body in entries.items():
        if not isinstance(body, Mapping):
            return None
        used = False
        for name in _BOUND_FIELDS:
            if name not in body:
                continue
            used = True
            parsed = _won(body.get(name))
            if parsed is None:
                return None
            buckets[name].append(parsed)
        if used or key not in buckets:
            continue
        parsed = _won(body.get("text"))
        if parsed is None:
            return None
        buckets[key].append(parsed)
    return floors, ceilings


def compare(entries: object, slot: object) -> bool:
    """슬롯 금액이 기록된 하한 이상이고 상한 이하이면 True. 하한과 상한이 모두 없으면 False."""
    if not isinstance(slot, str):
        return False
    amount = _AMOUNTS.get(slot)
    if amount is None:
        return False
    bounds = _bounds(entries)
    if bounds is None:
        return False
    floors, ceilings = bounds
    if not floors and not ceilings:
        return False
    if any(amount < floor for floor in floors):
        return False
    if any(amount > ceiling for ceiling in ceilings):
        return False
    return True


_seen: dict[str, bool] = {}
_closed = False


def reset_quota() -> None:
    """이 프로세스의 슬롯 판정과 닫힘 표시를 비운다."""
    global _closed
    _seen.clear()
    _closed = False


def close_quota() -> None:
    """새 슬롯 판정을 닫는다. 읽어 둔 슬롯은 비운다."""
    global _closed
    _seen.clear()
    _closed = True


def _object(pairs: list[tuple[Any, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if type(key) is not str or key in obj:
            raise ValueError("bad_quota")
        obj[key] = value
    return obj


def _parse_quota(raw: str) -> dict[str, bool]:
    """슬롯은 제시 표 안이고 값은 불리언이며 개수는 MAX_NEW_SLOTS 이하다."""
    parsed = json.loads(raw, object_pairs_hook=_object)
    if not isinstance(parsed, dict) or set(parsed) != {"seen"}:
        raise ValueError("bad_quota")
    seen = parsed["seen"]
    if not isinstance(seen, dict):
        raise ValueError("bad_quota")
    restored: dict[str, bool] = {}
    for slot, result in seen.items():
        if slot not in _AMOUNTS or type(result) is not bool:
            raise ValueError("bad_quota")
        restored[slot] = result
    if len(restored) > MAX_NEW_SLOTS:
        raise ValueError("bad_quota")
    return restored


def load_quota(path: Path) -> None:
    """판정 파일에서 _seen을 되돌린다. 파일이 없으면 비우고, 깨졌으면 새 슬롯을 닫는다."""
    reset_quota()
    try:
        raw = path.read_text("utf-8")
    except FileNotFoundError:
        return
    except (OSError, ValueError):
        close_quota()
        return
    try:
        restored = _parse_quota(raw)
    except (ValueError, RecursionError):
        close_quota()
        return
    _seen.update(restored)


def save_quota(path: Path) -> None:
    """닫혀 있지 않으면 슬롯별 첫 판정을 0600 파일에 쓴다."""
    if _closed:
        return
    from mesh.common import write_private_json
    write_private_json(path, {"seen": {slot: _seen[slot] for slot in _seen}})


def judge(entries: Mapping[str, Mapping[str, Any]], slot: str) -> bool:
    """슬롯의 첫 판정을 유지한다. 새 슬롯이 MAX_NEW_SLOTS를 넘거나 기록이 닫혀 있으면 False."""
    if not isinstance(slot, str) or slot not in _AMOUNTS:
        return False
    if slot in _seen:
        return _seen[slot]
    if _closed or len(_seen) >= MAX_NEW_SLOTS:
        return False
    result = compare(entries, slot)
    _seen[slot] = result
    return result
