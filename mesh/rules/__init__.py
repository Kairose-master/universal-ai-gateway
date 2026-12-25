"""기밀 해제 규칙을 import 시점에 한 번 모아 RULES로 동결한다.

이 패키지의 `<이름>.py`가 규칙 모듈이다.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

_Rule = dict[str, Any]


def _phrase_pair(value: object) -> tuple[str, str]:
    if isinstance(value, tuple) and len(value) == 2 and all(isinstance(item, str) for item in value):
        ok, no = value
        if ok and no:
            if ok == no:
                raise ValueError("duplicate_phrase")
            return ok, no
        raise ValueError("empty_phrases")
    raise ValueError("bad_phrases")


def _slot_window(value: object) -> tuple[str, str, str, str]:
    if (isinstance(value, tuple) and len(value) == 4
            and all(isinstance(item, str) and item for item in value)):
        day, name, start, end = value
        return day, name, start, end
    raise ValueError("bad_slots")


def _read_module(module: Any) -> _Rule:
    rule_id = getattr(module, "RULE_ID", None)
    key_prefix = getattr(module, "KEY_PREFIX", None)
    slots = getattr(module, "SLOTS", None)
    phrases = getattr(module, "PHRASES", None)
    judge = getattr(module, "judge", None)
    if not isinstance(rule_id, str) or not rule_id:
        raise ValueError("bad_rule_id")
    if not isinstance(key_prefix, str) or not key_prefix:
        raise ValueError("bad_key_prefix")
    if not isinstance(slots, Mapping) or not isinstance(phrases, Mapping):
        raise ValueError("bad_phrases")
    if len(phrases) == 0:
        raise ValueError("empty_phrases")
    if set(slots) != set(phrases):
        raise ValueError("bad_phrases")
    if not isinstance(judge, Callable):
        raise ValueError("bad_judge")
    phrase_copy = {slot: _phrase_pair(phrases[slot]) for slot in phrases}
    slot_copy = {slot: _slot_window(slots[slot]) for slot in slots}
    return {
        "rule_id": rule_id,
        "key_prefix": key_prefix,
        "phrases": phrase_copy,
        "slots": slot_copy,
        "judge": judge,
    }


def _prefix_error(key_prefix: str, others: list[str]) -> str | None:
    for other in others:
        if key_prefix == other:
            return "duplicate_key_prefix"
        if key_prefix.startswith(other) or other.startswith(key_prefix):
            return "key_prefix_overlap"
    return None


def _collect() -> Mapping[str, Mapping[str, Any]]:
    here = Path(__file__).resolve().parent
    sources = [path for path in here.glob("*.py") if path.name != "__init__.py"]
    if any(not path.stem.isidentifier() for path in sources):
        raise ValueError("bad_module")
    names = sorted(path.stem for path in sources)
    loaded = [_read_module(importlib.import_module(f"{__name__}.{name}")) for name in names]
    found: dict[str, Mapping[str, Any]] = {}
    prefixes: list[str] = []
    seen_phrases: set[str] = set()
    for record in loaded:
        rule_id = record["rule_id"]
        if rule_id in found:
            raise ValueError("duplicate_rule_id")
        key_prefix = record["key_prefix"]
        error = _prefix_error(key_prefix, prefixes)
        if error is not None:
            raise ValueError(error)
        prefixes.append(key_prefix)
        phrase_copy: dict[str, tuple[str, str]] = {}
        for slot, pair in record["phrases"].items():
            ok, no = pair
            if ok in seen_phrases or no in seen_phrases:
                raise ValueError("duplicate_phrase")
            seen_phrases.add(ok)
            seen_phrases.add(no)
            phrase_copy[slot] = (ok, no)
        found[rule_id] = MappingProxyType({
            "phrases": MappingProxyType(phrase_copy),
            "key_prefix": key_prefix,
            "slots": MappingProxyType(dict(record["slots"])),
            "judge": record["judge"],
        })
    return MappingProxyType(found)


RULES: Mapping[str, Mapping[str, Any]] = _collect()
