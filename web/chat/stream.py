"""완성된 대화 응답을 화면에 보낼 조각으로 나눈다."""

from __future__ import annotations

from collections.abc import Iterable, Iterator


def response_chunks(
    text: str, *, l3_values: Iterable[str], chunk_size: int = 32
) -> Iterator[str]:
    """응답을 문자 단위로 나누고 원래 순서대로 내보낸다.

    호출자는 검사할 L3 원문을 모두 전달한다. 빈 값은 건너뛴다.
    L3 원문이 조각 경계에 걸쳐 있어도 첫 조각을 보내기 전에 응답을 거부한다.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if any(value and value in text for value in l3_values):
        raise ValueError("response contains an L3 value")

    for start in range(0, len(text), chunk_size):
        yield text[start : start + chunk_size]
