"""LIVE-P87 대화 응답 조각 전송 계약."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from display import call_line, join_call_line  # noqa: E402
from stream import response_chunks  # noqa: E402


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (("owner-A", "gw.doc.read", "READ", None), "owner-A · gw.doc.read · READ"),
        (("gateway", " null ", "end", {"label": "문서 병합 완료 📄"}), "gateway · 문서 병합 완료 📄 · end"),
        (("gateway", None, "end", {"name": "end"}), "gateway · end"),
        ((None, "", "None", None), ""),
    ],
    ids=["tool", "unicode-node", "duplicate-node", "empty"],
)
def test_live_p87_call_line_has_identical_bytes(fields, expected: str) -> None:
    """LIVE-P87 조각을 수신 순서대로 붙이면 기존 호출 줄과 UTF-8 바이트가 같다."""
    line = call_line(*fields)
    chunks = list(response_chunks(line, l3_values=(), chunk_size=3))

    assert chunks == [expected[i : i + 3] for i in range(0, len(expected), 3)]
    assert join_call_line(iter(chunks)).encode("utf-8") == line.encode("utf-8") == expected.encode("utf-8")


def test_live_p87_chunks_and_join_omit_l3() -> None:
    """LIVE-P87 전송한 각 조각과 이어 붙인 줄에 L3 원문이 없다."""
    l3_values = ("합성 L3 원문", "별도 L3 원문")
    line = call_line("gateway", "gw.doc.read", "READ")
    chunks = list(response_chunks(line, l3_values=l3_values, chunk_size=2))

    assert len(chunks) > 1
    assert all(value not in chunk for value in l3_values for chunk in chunks)
    joined = join_call_line(chunks)
    assert joined == line
    assert all(value not in joined for value in l3_values)


@pytest.mark.parametrize("chunk_size", [2, 64], ids=["crosses-boundary", "fits-in-chunk"])
def test_live_p87_rejects_l3_before_first_chunk(chunk_size: int) -> None:
    """LIVE-P87 L3 원문이 있는 줄은 첫 조각을 내보내기 전에 거부한다."""
    l3_value = "합성 L3 원문"
    line = call_line("gateway", l3_value, "READ")
    chunks = response_chunks(line, l3_values=("별도 L3 원문", l3_value), chunk_size=chunk_size)

    with pytest.raises(ValueError, match="^response contains an L3 value$"):
        next(chunks)
