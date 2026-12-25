"""pytest 실행 시간 출력에서 폴더별 Markdown 표를 만든다."""

import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

DURATION = re.compile(r"^\s*(\d+(?:\.\d+)?)s\s+(setup|call|teardown)\s+(.+?)\s*$")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
DURATION_HEADER = re.compile(r"^=+ slowest (?:\d+ )?durations =+$")


@dataclass(frozen=True)
class Duration:
    seconds: Decimal
    phase: str
    node: str

    @property
    def folder(self):
        path = self.node.split("::", 1)[0].removeprefix("./")
        return path.split("/", 1)[0] if "/" in path else "."


def parse_durations(output):
    lines = ANSI.sub("", output).splitlines()
    in_section = not any(DURATION_HEADER.fullmatch(line) for line in lines)
    for line in lines:
        if line.startswith("="):
            in_section = DURATION_HEADER.fullmatch(line) is not None
        if not in_section:
            continue
        match = DURATION.fullmatch(line)
        if match:
            seconds, phase, node = match.groups()
            yield Duration(Decimal(seconds), phase, node)


def markdown_cell(value):
    return value.replace("\\", "\\\\").replace("|", r"\|").replace("`", r"\`")


def render(durations, top, minimum):
    groups = {}
    for duration in set(durations):
        if duration.seconds >= minimum:
            groups.setdefault(duration.folder, []).append(duration)

    sections = []
    for folder, entries in sorted(groups.items()):
        lines = [
            f"## {markdown_cell(folder)}",
            "",
            "| 시험 노드 | 단계 | 초 |",
            "| --- | --- | ---: |",
        ]
        entries.sort(key=lambda entry: (-entry.seconds, entry.node, entry.phase))
        for entry in entries[:top]:
            lines.append(
                f"| {markdown_cell(entry.node)} | {entry.phase} | {entry.seconds:.2f} |"
            )
        sections.append("\n".join(lines))
    return "\n\n".join(sections) or "조건에 맞는 시간 기록이 없다."


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("1 이상의 정수가 필요하다.")
    return number


def nonnegative_seconds(value):
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("0 이상의 유한한 숫자가 필요하다.") from exc
    if not number.is_finite() or number < 0:
        raise argparse.ArgumentTypeError("0 이상의 유한한 숫자가 필요하다.")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+", metavar="FILE")
    parser.add_argument("--top", type=positive_int, default=30, metavar="N")
    parser.add_argument("--min-seconds", type=nonnegative_seconds, default=Decimal(0), metavar="S")
    args = parser.parse_args()

    durations = []
    for path in args.files:
        try:
            durations.extend(parse_durations(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeError) as exc:
            parser.error(str(exc))
    print(render(durations, args.top, args.min_seconds))


if __name__ == "__main__":
    main()
