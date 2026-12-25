"""대화 화면에 보이는 호출 줄. 트레이스·API 값은 바꾸지 않는다."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_BLANK = frozenset({"", "none", "null"})
_MISSING = "확인 필요"
_PAYEE_KEYS = ("payee", "recipient", "merchant")


def visible_part(value: Any) -> str | None:
    """화면에 쓸 조각. None·null·빈 문자열은 숨긴다."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in _BLANK:
        return None
    return text


def node_name(node: dict[str, Any] | None) -> str | None:
    """끝 노드(또는 해당 전이 노드)의 표시 이름. `name` 또는 `label`만 쓴다."""
    if not isinstance(node, dict):
        return None
    for key in ("name", "label"):
        part = visible_part(node.get(key))
        if part:
            return part
    return None


def call_line(actor: Any, tool: Any, transition: Any, node: dict[str, Any] | None = None) -> str:
    """행위자 · 도구 · 전이 줄을 만든다. 빈 조각과 구분점은 뺀다.

    도구 값이 없고 노드 이름(`name`/`label`)이 있으면 그 이름을 도구 자리에 넣는다.
    이름이 전이 ID와 같으면 한 번만 쓴다.
    """
    tool_part = visible_part(tool)
    name = node_name(node)
    transition_part = visible_part(transition)
    if tool_part is None and name and name != transition_part:
        tool_part = name
    return " · ".join(part for part in (visible_part(actor), tool_part, transition_part) if part)


def join_call_line(chunks: Iterable[str]) -> str:
    """수신한 호출 줄 조각을 순서대로 이어 붙인다."""
    return "".join(chunks)


def group_digits(text: str) -> str:
    """정수 문자열에 천 단위 구분점을 넣는다. 그 외 문자열은 그대로 둔다."""
    if re.fullmatch(r"-?\d+", text):
        sign = "-" if text.startswith("-") else ""
        digits = text[1:] if sign else text
        chunks: list[str] = []
        while digits:
            chunks.append(digits[-3:])
            digits = digits[:-3]
        return sign + ",".join(reversed(chunks))
    return text


def _summary_plain(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        return ""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not value.is_integer():
            return str(value)
        return str(int(value))
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() in _BLANK:
            return ""
        return text
    return ""


def payment_summary(args: Any) -> dict[str, str]:
    """결제 카드의 금액과 받는 곳. 값이 없으면 '확인 필요'."""
    source = args if isinstance(args, dict) else {}
    amount = _summary_plain(source.get("amount"))
    currency = _summary_plain(source.get("currency"))
    if amount:
        grouped = group_digits(amount)
        shown = f"{grouped} {currency}" if currency else grouped
    else:
        shown = _MISSING
    payee = ""
    for key in _PAYEE_KEYS:
        payee = _summary_plain(source.get(key))
        if payee:
            break
    return {"amount": shown, "payee": payee or _MISSING}


def sanitize_call_text(text: str, node: dict[str, Any] | None = None) -> str:
    """이미 만들어진 호출 줄에서 None/null/빈 조각을 없애고, 가능하면 노드 이름을 넣는다."""
    if not text:
        return text
    first, *rest = text.split("\n", 1)
    pieces = [part.strip() for part in first.split(" · ")]
    if len(pieces) < 2:
        return text
    name = node_name(node)
    filled: list[str] = []
    used_name = False
    existing = {part for part in pieces if visible_part(part)}
    for part in pieces:
        visible = visible_part(part)
        if visible is None:
            if name and not used_name and name not in existing:
                filled.append(name)
                used_name = True
            continue
        filled.append(visible)
    first = " · ".join(filled)
    return first + (f"\n{rest[0]}" if rest else "")
