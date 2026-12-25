#!/usr/bin/env python3
"""작업 보고서의 절, 커밋, 저장소 경로를 검사한다."""

import argparse
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


REPORT = re.compile(r"q\d+-report\.md")
HEADING = re.compile(r"^#{1,6}\s+(?:\d+\.\s*)?(.+?)\s*#*\s*$")
SECTIONS = {
    "목표": r"목표|작업 목표|목적",
    "변경 파일": r"변경(?: 예정)? 파일(?:과 감사 지점)?|수정 파일",
    "결과": r"결과|(?:시험|검증|실행|실측)(?: 결과)?|(?:시험|검증)과 커밋",
    "커밋 SHA": r"커밋(?: SHA)?|(?:변경|구현|작업|단계|산출물) 커밋|(?:기준|시험|검증)과 커밋",
}
SHA = re.compile(r"(?<!sha256:)(?<![\w/-])[0-9a-f]{7,40}(?![\w/-])", re.I)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LINK = re.compile(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+[\"'][^\"']*[\"'])?\s*\)")
CODE = re.compile(r"`([^`\s]+)`")
REPO_PATH = re.compile(r"(?:\./)?[\w.-]+(?:/[\w.@+-]+)+/?(?:::\S+|:\d+(?:-\d+)?)?")


def report_lines(report):
    fence = None
    for line in report.read_text(encoding="utf-8").splitlines():
        match = FENCE.match(line)
        if match:
            marker = match[1]
            if fence is None:
                fence = marker
            elif marker.startswith(fence) and not line[match.end():].strip():
                fence = None
        elif fence is None:
            yield line


def references(line, report, root, directories, changed_files):
    for match in LINK.finditer(line):
        destination = urlsplit(match[1] or match[2])
        if destination.scheme or destination.netloc or not destination.path:
            continue
        path = unquote(destination.path)
        base = root if path.startswith("/") else report.parent
        yield path, base / path.lstrip("/")
    for value in CODE.findall(line):
        top = value.removeprefix("./").split("/")[0]
        listed_file = changed_files and re.match(r"^\s*(?:[-*]\s|`|\|)", line)
        if REPO_PATH.fullmatch(value) and (listed_file or top in directories):
            path = value.split(":", 1)[0]
            yield path, root / path
        elif re.fullmatch(r"[\w.-]+\.[\w-]+", value) and (listed_file or (root / value).exists()):
            yield value, root / value


def findings(report, root, directories, commits):
    sections = set()
    shas = set()
    paths = set()
    commit_section = False
    changed_files = False
    for line in report_lines(report):
        heading = HEADING.match(line)
        if heading:
            matched = {name for name, pattern in SECTIONS.items() if re.fullmatch(pattern, heading[1])}
            sections.update(matched)
            commit_section = "커밋 SHA" in matched
            changed_files = "변경 파일" in matched
        if re.match(r"^\s*\|\s*변경 파일\s*\|", line):
            sections.add("변경 파일")
        for match in SHA.finditer(line):
            sha = match[0].lower()
            # 짧은 값은 커밋 표기 문맥에서 확인한다.
            if len(sha) == 40 or commit_section or re.search(r"커밋|\bSHA\b|\bHEAD\b|\bmerge\b", line, re.I):
                shas.add(sha)
        for label, path in references(line, report, root, directories, changed_files):
            if not path.resolve().is_relative_to(root) or not path.exists():
                paths.add(label)

    issues = [("절", name) for name in SECTIONS if name not in sections]
    if not shas:
        issues.append(("SHA", "표기 없음"))
    for sha in sorted(shas):
        if sha not in commits:
            commits[sha] = subprocess.run(
                ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ).returncode == 0
        if not commits[sha]:
            issues.append(("SHA", sha))
    issues.extend(("경로", path) for path in sorted(paths))
    return issues


def read_allowlist(path):
    entries = {}
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            fields = line.split("\t")
            if len(fields) != 4 or not all(field.strip() for field in fields):
                raise ValueError(f"{path.name}:{number}에 보고서, 유형, 값, 근거가 필요하다.")
            report, kind, value, reason = fields
            key = report, kind, value
            if not REPORT.fullmatch(report) or kind not in {"절", "SHA", "경로"} or key in entries:
                raise ValueError(f"{path.name}:{number}의 예외 항목이 올바르지 않다.")
            entries[key] = reason
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="JSON으로 출력한다.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="검사할 저장소 경로를 지정한다.")
    args = parser.parse_args()
    root = args.root.resolve()
    handoff = root / "handoff"
    try:
        allow = read_allowlist(handoff / "report-lint-allow.txt")
        directories = {path.name for path in root.iterdir() if path.is_dir()}
        commits = {}
        rows = []
        for report in sorted(handoff.glob("q*-report.md")):
            if not REPORT.fullmatch(report.name) or not report.is_file():
                continue
            issues = [
                {"kind": kind, "value": value, "reason": allow.get((report.name, kind, value))}
                for kind, value in findings(report, root, directories, commits)
            ]
            rows.append({"report": report.name, "issues": issues})
        if not rows:
            raise ValueError("검사할 작업 보고서가 없다.")
    except (OSError, ValueError) as error:
        if args.json:
            print(json.dumps({"error": str(error)}, ensure_ascii=False))
        else:
            print(error)
        return 1

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print("보고서 | 판정 | 항목")
        print("--- | --- | ---")
        for row in rows:
            issues = row["issues"]
            status = "실패" if any(issue["reason"] is None for issue in issues) else "통과"
            details = []
            for issue in issues:
                detail = f'{issue["kind"]} {issue["value"]}'
                if issue["reason"]:
                    detail += f' (예외: {issue["reason"]})'
                details.append(detail.replace("|", r"\|"))
            print(row["report"], status, "; ".join(details) or "-", sep=" | ")
    return int(any(issue["reason"] is None for row in rows for issue in row["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
