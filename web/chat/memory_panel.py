"""공식 시나리오의 런 종료 공용 메모리를 조회 전용으로 표시한다."""

from __future__ import annotations

from html import escape
from typing import Any

from gateway.types import ConfLevel, MemoryStatus


def memory_panel(snapshot: dict[str, Any]) -> dict[str, Any]:
    """팀 등급 청크의 키와 상태만 표시용 데이터로 옮긴다."""
    statuses = {status.value for status in MemoryStatus}
    entries = [
        {"key": chunk["id"], "value": chunk["status"]}
        for chunk in snapshot["shared"]
        if chunk["conf"] == ConfLevel.L1_TEAM.value and chunk["status"] in statuses
    ]
    entries.sort(key=lambda entry: entry["key"])
    rows = "".join(
        f'<dt><code>{escape(entry["key"])}</code></dt><dd>{escape(entry["value"])}</dd>'
        for entry in entries
    )
    content = f"<dl>{rows}</dl>" if rows else '<p class="lattice">0건</p>'
    html = (
        '<section class="panel-section" data-readonly="true">'
        "<h3>런 종료 메모리 항목</h3>"
        f"{content}</section>"
    )
    return {"readonly": True, "entries": entries, "html": html}
