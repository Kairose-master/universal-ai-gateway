#!/usr/bin/env python3
"""기획서와 README의 근거 표시를 파일별로 센다."""

import argparse
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
MARKS = {
    "(제출 시 외부 근거 필요)": re.compile(r"\(제출 시 외부 근거 필요\)"),
    "(운영 환경에서 확인)": re.compile(r"\(운영 환경에서 확인\)"),
    "(기록 시점 값, 날짜)": re.compile(r"\(기록 시점 값, (?:날짜|[0-9]{4}-[0-9]{2}-[0-9]{2})\)"),
    "[근거 필요]": re.compile(r"\[근거 필요\]"),
}


def count_marks(root: Path) -> dict[str, dict[str, int]]:
    counts = {}
    for path in sorted([root / "README.md", *root.glob("proposal/*.md")]):
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print(f"{name} 읽기 실패 ({exc})", file=sys.stderr)
            continue
        counts[name] = {mark: len(pattern.findall(content)) for mark, pattern in MARKS.items()}
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="집계 결과를 JSON으로 출력한다.")
    try:
        args = parser.parse_args()
    except SystemExit:
        return

    counts = count_marks(ROOT)
    if args.json:
        print(json.dumps(counts, ensure_ascii=False, indent=2))
        return

    print("| 파일 | " + " | ".join(MARKS) + " |")
    print("| --- |" + " ---: |" * len(MARKS))
    for name, marks in counts.items():
        values = " | ".join(str(count) for count in marks.values())
        print(f"| {name} | {values} |")


if __name__ == "__main__":
    main()
