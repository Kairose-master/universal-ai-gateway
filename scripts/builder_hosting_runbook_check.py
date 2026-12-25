"""빌더 호스팅 런북의 환경 변수 표와 자격 증명 노출을 검사한다."""

import argparse
from pathlib import Path
import re
import runpy
import sys


ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "handoff/builder-hosting-runbook.md"
ENV_HEADER = ("이름", "필수 여부", "기본값 유무", "값 출처 종류")
PENDING_HEADER = ("항목", "사용자 확인 또는 작업")
SECTION = re.compile(r"^#{1,6}\s+(.+?)\s*$")
SEPARATOR = re.compile(r":?-{3,}:?")
KEY_SHAPE = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"
    r"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    r"|\b(?:sk[-_]|(?:gh[pousr]|github_pat)_|xox[baprs]-|AIza)[A-Za-z0-9_-]{12,}"
    r"|\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"
    r"|\bBearer[ \t]+[A-Za-z0-9._~+/=-]{12,}"
    r"""|\b(?:[\w-]*(?:api[_-]?key|token|secret|password)|owner-[A-C]|orchestrator)["'`]?"""
    r"""\s*[:=]\s*["'`]?[A-Za-z0-9_-][A-Za-z0-9._~+/=-]{11,}(?![\w./-])""",
    re.IGNORECASE,
)


def table_cells(line: str) -> tuple[str, ...]:
    if not (line.startswith("|") and line.endswith("|")):
        return ()
    return tuple(cell.strip() for cell in line[1:-1].split("|"))


def table_rows(lines: list[str], start: int, header: tuple[str, ...]):
    separator = table_cells(lines[start + 1].strip()) if start + 1 < len(lines) else ()
    if len(separator) != len(header) or not all(SEPARATOR.fullmatch(cell) for cell in separator):
        return
    for index in range(start + 2, len(lines)):
        cells = table_cells(lines[index].strip())
        if not cells:
            break
        yield index + 1, cells


def validate(source: str, variables: set[str]) -> list[tuple[int, str]]:
    lines = source.splitlines()
    errors = []
    section = ""
    pending_line = len(lines) + 1
    has_pending_rows = False
    has_env_rows = False
    env_line = len(lines) + 1
    fence = None
    for index, raw_line in enumerate(lines):
        number = index + 1
        if KEY_SHAPE.search(raw_line):
            errors.append((number, "키 또는 토큰 형태의 값이 있다."))

        line = raw_line.strip()
        marker = re.match(r"^(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        heading = SECTION.fullmatch(line)
        if heading:
            section = heading[1]
            if section == "사용자 확인 대기":
                pending_line = number

        cells = table_cells(line)
        if cells == ENV_HEADER:
            env_line = number
            for row, fields in table_rows(lines, index, ENV_HEADER):
                has_env_rows = True
                if len(fields) != len(ENV_HEADER) or fields[0].strip("`") not in variables:
                    errors.append((row, "템플릿에 없는 환경 변수 또는 잘못된 표 행이다."))
        if section == "사용자 확인 대기" and cells == PENDING_HEADER:
            has_pending_rows |= any(
                len(fields) == len(PENDING_HEADER) and all(fields)
                for _, fields in table_rows(lines, index, PENDING_HEADER)
            )

    if not has_env_rows:
        errors.append((env_line, "환경 변수 표의 데이터 행이 없다."))
    if not has_pending_rows:
        errors.append((pending_line, "사용자 확인 대기 표의 데이터 행이 없다."))
    return sorted(errors)


class HelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=HelpFormatter)
    parser.add_argument("document", type=Path, nargs="?", default=DOCUMENT, metavar="문서")
    args = parser.parse_args()
    try:
        source = args.document.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        print("1: 문서를 읽을 수 없다.", file=sys.stderr)
        return 1

    variables = runpy.run_path(str(ROOT / "deploy/env_template.py"))["VARIABLES"]
    errors = validate(source, set(variables))
    for number, message in errors:
        print(f"{number}: {message}", file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
