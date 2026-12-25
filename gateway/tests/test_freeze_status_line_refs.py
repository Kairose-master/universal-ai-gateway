"""LIVE-P748. 동결 현황 문서의 파일 줄 인용을 확인한다.

추가 속성 ID는 (속성 ID 없음)이다.
"""

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_DOC = _ROOT / "handoff/freeze-status-r22.md"
_CITE = re.compile(
    r"`(?P<path>[A-Za-z0-9_./-]+)` (?P<line>[0-9]+)행 `(?P<needle>[^`\n]+)`"
)
_HANG = re.compile(r"[0-9]+행")


def _citations(text: str):
    return [
        (
            match.group("path"),
            int(match.group("line")),
            match.group("needle"),
            match.start(),
            match.end(),
        )
        for match in _CITE.finditer(text)
    ]


def test_live_p748_freeze_status_line_refs():
    """LIVE-P748 인용 파일이 그 줄 이상이고, 인접 백틱 문자열이 그 줄에 있는지 확인한다."""
    first = _DOC.read_text(encoding="utf-8")
    second = _DOC.read_text(encoding="utf-8")
    parsed = _citations(first)
    again = _citations(second)
    assert [(item[0], item[1], item[2]) for item in parsed] == [
        (item[0], item[1], item[2]) for item in again
    ]
    assert parsed

    errors = []
    for path, line, needle, _start, _end in parsed:
        file = (_ROOT / path).resolve()
        if not file.is_relative_to(_ROOT) or not file.is_file():
            errors.append(f"파일 없음: {path}")
            continue
        rows = file.read_text(encoding="utf-8").splitlines()
        if len(rows) < line:
            errors.append(f"{path} 길이 {len(rows)} < {line}")
            continue
        if needle not in rows[line - 1]:
            errors.append(f"{path}:{line}에 {needle!r} 없음")

    for match in _HANG.finditer(first):
        if not any(start <= match.start() < end for _path, _line, _needle, start, end in parsed):
            errors.append(f"형식 밖 줄 인용: {match.group(0)}")

    assert not errors, "\n".join(errors)
