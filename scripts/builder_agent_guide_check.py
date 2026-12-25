"""빌더 Agent 플로우 안내서의 도구 이름, curl 자리 표시자, 사용자 확인 대기 표시를 점검한다."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOC = ROOT / "handoff" / "builder-agent-flow-guide.md"
TOOLS = ("plaza_state", "plaza_attach", "plaza_advance", "plaza_confirm", "plaza_audit", "plaza_reset")
PENDING = "사용자 확인 대기"
PENDING_ITEMS = (
    "로그인 비밀번호 설정",
    "워크스페이스",
    "MCP Server 등록 방식 선택",
    "시크릿 입력",
    "릴리즈 배포와 자원 사용료 발생",
    "키 발급",
)
# 파일 이름(plaza_mcp.py 등)은 도구 이름으로 세지 않는다.
TOOL_NAME = re.compile(r"(?<![A-Za-z0-9_/])plaza_[A-Za-z0-9_]+(?![A-Za-z0-9_]|\.[A-Za-z])")
PLACEHOLDER = re.compile(r"<[^<>\n]+>")
# 헤더 값이나 내보낸 값은 자리 표시자 하나만 허용한다.
SECRET_FIELD = re.compile(
    r"(?i)(x-api-key|authorization|api[-_]?key|token|bearer)\s*[:=]\s*(?:bearer\s+)?['\"]?([^'\"\s\\]+(?:\s+[^'\"\s\\]+)*)"
)
KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9])(?:sk|pk|rk|ak)[-_][A-Za-z0-9_-]{8,}")
LONG_TOKEN = re.compile(r"[A-Za-z0-9_+/=-]{24,}")


def _looks_like_key(token: str) -> bool:
    return bool(re.search(r"[A-Za-z]", token) and re.search(r"[0-9]", token))


def _curl_blocks(lines: list[str]):
    """curl이 든 코드 블록의 (줄 번호, 줄)을 낸다."""
    block: list[tuple[int, str]] = []
    inside = False
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            if inside and any("curl" in text for _, text in block):
                yield from block
            inside = not inside
            block = []
            continue
        if inside:
            block.append((number, line))
    if inside and any("curl" in text for _, text in block):
        yield from block


def _heading_line(lines: list[str], words: str) -> int:
    for number, line in enumerate(lines, 1):
        if line.startswith("#") and words in line:
            return number
    return 1


def _display(path: Path) -> str:
    """같은 문서면 작업 사본 위치와 상관없이 같은 출력이 나오게 저장소 기준 경로로 적는다."""
    resolved = path.resolve()
    return resolved.relative_to(ROOT).as_posix() if resolved.is_relative_to(ROOT) else str(path)


def check(lines: list[str]) -> list[tuple[int, str]]:
    errors: list[tuple[int, str]] = []

    seen: set[str] = set()
    for number, line in enumerate(lines, 1):
        for name in TOOL_NAME.findall(line):
            if name in TOOLS:
                seen.add(name)
            else:
                errors.append((number, f"알 수 없는 광장 도구 이름 {name}"))
    tool_line = _heading_line(lines, "지시문")
    for name in TOOLS:
        if name not in seen:
            errors.append((tool_line, f"도구 이름 {name}이 문서에 없다"))

    for number, line in _curl_blocks(lines):
        for match in SECRET_FIELD.finditer(line):
            value = match[2].strip()
            if not PLACEHOLDER.fullmatch(value):
                errors.append((number, f"{match[1]} 값이 자리 표시자가 아니다"))
        stripped = PLACEHOLDER.sub("", line)
        for token in KEY_PREFIX.findall(stripped):
            errors.append((number, f"키처럼 보이는 값 {token[:4]}…"))
        for token in LONG_TOKEN.findall(stripped):
            if _looks_like_key(token):
                errors.append((number, f"키처럼 보이는 긴 값 {token[:4]}…"))
        if "curl" in line:
            target = re.search(r"https?://\S+", stripped)
            if target:
                errors.append((number, "curl 주소가 자리 표시자가 아니다"))

    pending_line = _heading_line(lines, PENDING)
    for item in PENDING_ITEMS:
        rows = [number for number, line in enumerate(lines, 1) if item in line]
        if not any(PENDING in lines[number - 1] for number in rows):
            where = rows[0] if rows else pending_line
            errors.append((where, f"{item} 항목에 {PENDING} 표시가 없다"))

    return sorted(set(errors))


USAGE = """Usage: python scripts/builder_agent_guide_check.py [DOC]
빌더 Agent 플로우 안내서를 점검한다.
DOC를 주지 않으면 handoff/builder-agent-flow-guide.md를 본다.
점검: plaza_ 도구 이름 여섯 개, curl 예시의 자리 표시자, 사용자 확인 대기 여섯 항목.
어긋나면 경로:줄 번호: 내용을 출력하고 종료 코드 1이다."""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False, usage=argparse.SUPPRESS)
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("doc", nargs="?", type=Path, default=DEFAULT_DOC)
    args, extra = parser.parse_known_args(argv)
    if args.help:
        print(USAGE)
        return 0
    if extra:
        print(USAGE)
        return 2
    try:
        lines = args.doc.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        print(f"{args.doc}: 읽지 못했다 ({exc.strerror})")
        return 1
    errors = check(lines)
    shown = _display(args.doc)
    for number, message in errors:
        print(f"{shown}:{number}: {message}")
    if errors:
        return 1
    print(f"{shown}: 통과 (도구 {len(TOOLS)}개, 사용자 확인 대기 {len(PENDING_ITEMS)}개)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
