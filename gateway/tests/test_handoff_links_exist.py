"""LIVE-P510 handoff 문서의 상대 링크가 파일을 가리키는지 검사한다."""

import re
from pathlib import Path
from urllib.parse import unquote

_ROOT = Path(__file__).resolve().parents[2]
_MIN_LINKS = 1000
_LINK = re.compile(
    r"(?<![!\\])\[(?:\\.|[^\]\\])+\]\("
    r"\s*(?:<([^<>]+)>|((?:\\.|[^\s()\\]|\([^()]*\))+))"
    r"""(?:[ \t]+(?:"[^"]*"|'[^']*'|\([^()]*\)))?[ \t]*\)"""
)
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")

# 키는 (저장소 기준 문서 경로, 링크에 적힌 대상)이며 값은 예외 사유다.
KNOWN_BROKEN: dict[tuple[str, str], str] = {
    ("handoff/proposal-marks-rest.md", "02_impl_status.md"): "proposal/00_toc.md 45행을 표에 옮겨 적은 인용이며 링크 기준 디렉터리가 proposal이다",
}


def _inline_links(document):
    fence = ""
    for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
        marker = _FENCE.match(line)
        if fence:
            if marker:
                delimiter, suffix = marker.groups()
                if delimiter.startswith(fence) and not suffix.strip():
                    fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        # 코드 예시를 건너뛰면서 링크 레이블 안의 코드 표기는 허용한다.
        line = _INLINE_CODE.sub("`코드`", line)
        for match in _LINK.finditer(line):
            destination = match[1] or match[2]
            path = destination.partition("#")[0]
            if path and not destination.lower().startswith("http"):
                yield number, destination, unquote(path)


def test_live_p510_handoff_links_exist():
    handoff = _ROOT / "handoff"
    checked = 0
    broken = []
    for document in sorted(handoff.rglob("*.md")):
        if document.relative_to(handoff).parts[0] in {"queue", "hr"}:
            continue
        location = document.relative_to(_ROOT).as_posix()
        for number, destination, path in _inline_links(document):
            if Path(path).is_absolute():
                continue
            checked += 1
            if (location, destination) in KNOWN_BROKEN:
                continue
            if not (document.parent / path).is_file():
                broken.append(f"{location}:{number}: {destination}")

    assert checked >= _MIN_LINKS, f"상대 링크 검사 {checked}건, 하한 {_MIN_LINKS}건"
    assert not broken, "대상 파일이 없는 상대 링크\n" + "\n".join(broken)
