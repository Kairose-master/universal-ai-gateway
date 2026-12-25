"""M9 리허설 결과 JSON을 Markdown 표로 바꾼다."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

Result = tuple[str, str, str]
Step = tuple[int, str]
TOKEN = re.compile(r"[a-z][a-z0-9_]*(?:[.-][a-z0-9_]+)*")


class ReportError(ValueError):
    """보고서 생성에 필요한 입력이나 출력 조건이 맞지 않는다."""


class ReportParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ReportError("명령행 옵션이 올바르지 않다.")


def _result(fields: dict, *, expected: bool = False) -> Result:
    decision, reason, http = (fields[key] for key in ("decision", "reason_code", "http"))
    for value in (decision, reason):
        if value is None and not expected:
            continue
        if not isinstance(value, str) or not TOKEN.fullmatch(value):
            raise ValueError
    if not isinstance(http, list) or not http or any(
        not (type(code) is int and 100 <= code <= 599 or code is None and not expected)
        for code in http
    ):
        raise ValueError
    http_text = ", ".join(str(code) if code is not None else "미기록" for code in http)
    return decision or "미기록", reason or "미기록", http_text


def _read(path: Path) -> tuple[int, bool, dict[Step, tuple[Result, bool]]]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ReportError("입력 파일을 읽을 수 없다.") from exc
    except (ValueError, RecursionError) as exc:
        raise ReportError("입력 파일이 UTF-8 JSON 형식에 맞지 않는다.") from exc

    try:
        owners, ok, steps = (doc[key] for key in ("owners", "ok", "steps"))
        if owners not in (["owner-A", "owner-B"], ["owner-A", "owner-B", "owner-C"]):
            raise ValueError
        if type(ok) is not bool or not isinstance(steps, list) or (ok and not steps):
            raise ValueError
        results = {}
        seen = set()
        for step in steps:
            number, name = step["step"], step["op"]
            if type(number) is not int or number < 1 or number in seen:
                raise ValueError
            if not isinstance(name, str) or not TOKEN.fullmatch(name):
                raise ValueError
            seen.add(number)
            actual = _result(step)
            results[number, name] = actual, actual == _result(step["expected"], expected=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise ReportError("입력 JSON의 주인, 실행 상태 또는 단계 필드가 올바르지 않다.") from exc
    return len(owners), ok, results


def _render(paths: list[Path]) -> tuple[str, bool]:
    results = defaultdict(lambda: {2: set(), 3: set()})
    failed_steps = set()
    failed_runs = set()
    names = {}
    for path in paths:
        owners, ok, steps = _read(path)
        if not ok:
            failed_runs.add(owners)
        for (number, name), (actual, passed) in steps.items():
            if names.setdefault(number, name) != name:
                raise ReportError("입력 JSON에서 같은 단계 번호의 작업 이름이 다르다.")
            key = number, name
            results[key][owners].add(actual)
            if not passed:
                failed_steps.add(key)

    lines = ["| 단계 | 3주인 결과 | 2주인 결과 | 일치 여부 |",
             "| --- | --- | --- | --- |"]
    failed_labels = []
    for number, name in sorted(results, key=lambda step: (step[1], step[0])):
        key = number, name
        label = f"{number} {name}"
        three, two = results[key][3], results[key][2]
        match = "비교 없음"
        if three and two:
            match = "일치" if three == two else "불일치"
        if key in failed_steps or match == "불일치":
            failed_labels.append(label)
        cells = [" / ".join(" · ".join(result) for result in sorted(group)) or "미실행"
                 for group in (three, two)]
        lines.append(f"| {label} | {cells[0]} | {cells[1]} | {match} |")

    lines.extend(("", f"성공 단계 수: {len(results) - len(failed_labels)}",
                  f"실패 단계: {', '.join(failed_labels) or '없음'}"))
    if failed_runs:
        lines.append("리허설 실패: " + ", ".join(f"{owners}주인" for owners in sorted(failed_runs)))
    return "\n".join(lines) + "\n", bool(failed_labels or failed_runs)


def main(argv: list[str] | None = None) -> int:
    parser = ReportParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--in", dest="inputs", required=True, nargs="+", type=Path,
                        metavar="FILE", help="리허설 결과 JSON")
    parser.add_argument("--out", type=Path, metavar="FILE", help="새 Markdown 파일")
    try:
        args = parser.parse_args(argv)
        report, failed = _render(args.inputs)
        if args.out is None:
            sys.stdout.buffer.write(report.encode("utf-8"))
        else:
            try:
                with args.out.open("x", encoding="utf-8", newline="\n") as output:
                    output.write(report)
            except FileExistsError as exc:
                raise ReportError("출력 경로가 이미 존재한다.") from exc
            except OSError as exc:
                raise ReportError("출력 파일을 쓸 수 없다.") from exc
    except ReportError as exc:
        print(exc, file=sys.stderr)
        print("리허설 결과 JSON과 새 출력 경로를 확인한 뒤 다시 실행한다.", file=sys.stderr)
        return 2
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
