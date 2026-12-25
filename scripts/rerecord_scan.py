#!/usr/bin/env python3
"""녹화 자료의 SHA-256 감사 루트를 현재 핀과 대조한다."""

import argparse
import json
import re
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
# ci_scenario_roots.py가 읽는 핀 파일이다.
PINS = REPO / "scripts/scenario_roots.json"
M1_STATE = REPO / "mesh/fixtures/m1-state.sample.json"
TEXT_SUFFIXES = {".md", ".txt", ".srt", ".vtt", ".ass", ".ssa", ".html", ".htm", ".json"}
ROOT_TOKEN = re.compile(
    r"\bsha256:([0-9a-f]{8,64})(?:(?:…|\.\.\.)([0-9a-f]{1,64}))?(?![0-9a-f])",
    re.IGNORECASE,
)
ROOT_LABEL = re.compile(r"\b(?:root|루트|audit_root)\b", re.IGNORECASE)


def current_roots():
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    m1 = json.loads(M1_STATE.read_text(encoding="utf-8"))
    roots = {root for run in pins.values() for root in run.values()}
    roots.update(node["audit_root"] for node in m1["nodes"])
    return {root.removeprefix("sha256:").lower() for root in roots}


def scan_paths(directory):
    if directory == REPO:
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=directory)
        paths = {directory / name for name in tracked.decode("utf-8", "surrogateescape").split("\0") if name}
    else:
        paths = directory.rglob("*")
    for path in sorted(paths):
        if path.suffix.lower() in TEXT_SUFFIXES and path.resolve() == path and path.is_file():
            yield path


def scan_lines(source, roots_only):
    if not roots_only:
        yield from enumerate(source, 1)
        return

    lines = source.readlines()
    for index, line in enumerate(lines):
        nearby = lines[max(0, index - 1):index + 2]
        if any(ROOT_LABEL.search(neighbor) for neighbor in nearby):
            yield index + 1, line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-dir", type=Path, help="점검할 디렉터리다. 기본값은 저장소의 Git 추적 파일이다.")
    parser.add_argument(
        "--roots-only", action="store_true",
        help="같은 줄 또는 앞뒤 한 줄에 root, 루트, audit_root 낱말이 있는 해시만 대조한다.",
    )
    args = parser.parse_args()
    directory = args.scan_dir.resolve() if args.scan_dir else REPO
    if not directory.is_dir():
        parser.error("점검할 디렉터리가 필요하다.")

    roots = current_roots()
    stale = False
    for path in scan_paths(directory):
        with path.open(encoding="utf-8", errors="replace") as source:
            for line_number, line in scan_lines(source, args.roots_only):
                for match in ROOT_TOKEN.finditer(line):
                    prefix = match[1].lower()
                    tail = (match[2] or "").lower()
                    if any(root.startswith(prefix) and root.endswith(tail) for root in roots):
                        continue
                    print(f"{path.relative_to(directory)}:{line_number}: {match[0]}")
                    stale = True
    return int(stale)


if __name__ == "__main__":
    raise SystemExit(main())
