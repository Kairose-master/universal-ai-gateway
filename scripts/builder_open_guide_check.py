#!/usr/bin/env python3
"""빌더 오픈 안내문의 스크립트 명령과 주소를 점검한다.

안내문에 적힌 `python scripts/...`와 `bash scripts/...` 명령마다 파일이 저장소의
scripts 아래에 있는지, `--help`의 종료 코드가 0인지 확인한다. `<빌더 주소>` 자리
표시자 밖의 http·https 주소가 있으면 어긋남으로 본다. 어긋남은 `경로:줄: 내용`으로
출력하고 종료 코드 1을 낸다.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOC = "handoff/builder-open-guide.md"
USAGE = (
    "Usage: python scripts/builder_open_guide_check.py [DOC]\n"
    f"DOC 기본값은 {DEFAULT_DOC}이다. 저장소 루트 기준 경로나 절대 경로를 받는다.\n"
    "python scripts/·bash scripts/ 명령의 파일과 --help 종료 코드 0, "
    "<빌더 주소> 밖의 http 주소 0건을 확인한다.\n"
)
COMMAND_RE = re.compile(r"(?<![\w./-])(python|bash)[ \t]+(scripts/[^\s`'\"<>|;&)]+)")
LINK_RE = re.compile(r"https?://", re.IGNORECASE)
HELP_TIMEOUT = 30


def commands(lines):
    """(줄 번호, 실행기, 스크립트 경로)를 안내문의 순서대로 낸다."""
    for number, line in enumerate(lines, 1):
        for match in COMMAND_RE.finditer(line):
            yield number, match.group(1), match.group(2)


def script_file(relative):
    """scripts 아래의 실제 파일이면 절대 경로를, 아니면 None을 낸다."""
    scripts = (ROOT / "scripts").resolve()
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(scripts) or not path.is_file():
        return None
    return path


def help_status(runner, path):
    """`--help`의 종료 코드를 낸다. 실행하지 못하면 문구를 함께 낸다."""
    interpreter = sys.executable if runner == "python" else "bash"
    env = dict(os.environ)
    extra = os.pathsep.join((str(ROOT / "gateway"), str(ROOT)))
    env["PYTHONPATH"] = extra + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(
            [interpreter, str(path), "--help"], cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=HELP_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return None, f"--help가 {HELP_TIMEOUT}초 안에 끝나지 않았다"
    except OSError as exc:
        return None, f"--help를 실행하지 못했다: {exc.strerror or exc}"
    return result.returncode, ""


def check(doc):
    """(줄 번호, 내용) 어긋남 목록과 확인한 명령 수를 낸다. 목록은 줄 번호순이다."""
    try:
        text = doc.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [(0, f"안내문을 읽지 못했다: {exc}")], 0
    lines = text.splitlines()
    problems = []
    seen = {}
    found = 0
    for number, runner, relative in commands(lines):
        found += 1
        path = script_file(relative)
        if path is None:
            problems.append((number, f"{runner} {relative}: scripts 아래의 파일이 없다"))
            continue
        key = (runner, path)
        if key not in seen:
            seen[key] = help_status(runner, path)
        code, note = seen[key]
        if code is None:
            problems.append((number, f"{runner} {relative}: {note}"))
        elif code != 0:
            problems.append((number, f"{runner} {relative}: --help 종료 코드 {code}"))
    for number, line in enumerate(lines, 1):
        for match in LINK_RE.finditer(line):
            end = line.find(" ", match.start())
            link = line[match.start():end if end >= 0 else len(line)]
            problems.append((number, f"<빌더 주소> 밖의 http 주소: {link}"))
    problems.sort(key=lambda item: item[0])
    return problems, found


def main(argv):
    if any(arg in ("-h", "--help") for arg in argv):
        sys.stdout.write(USAGE)
        return 0
    if len(argv) > 1 or any(arg.startswith("-") for arg in argv):
        sys.stderr.write(USAGE)
        return 2
    doc = Path(argv[0]) if argv else Path(DEFAULT_DOC)
    if not doc.is_absolute():
        doc = ROOT / doc
    problems, found = check(doc)
    for number, message in problems:
        print(f"{doc}:{number}: {message}")
    if problems:
        return 1
    print(f"builder-open-guide OK commands={found}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
