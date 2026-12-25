#!/usr/bin/env python3
"""절차서의 저장소 명령을 도움말로 검증한다."""

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
PYTHON = re.compile(r"python(?:3(?:\.\d+)?)?$")
OPTION = re.compile(r"-{1,2}[a-zA-Z][\w-]*")
HELP_OPTION = re.compile(r"(?<![\w-])-{1,2}[a-zA-Z][\w-]*")


def code_lines(document):
    fence = ""
    pending = ""
    for number, line in enumerate(document.splitlines(), 1):
        marker = FENCE.match(line)
        if not fence:
            if marker:
                fence = marker[1]
            continue
        if marker and marker[1].startswith(fence) and not marker[2].strip():
            fence = pending = ""
            continue
        if not pending:
            start = number
        if line.endswith("\\"):
            pending += line[:-1]
            continue
        yield start, pending + line
        pending = ""


def shell_commands(line):
    lexer = shlex.shlex(line, posix=True, punctuation_chars=";&|<>()")
    lexer.whitespace_split = True
    lexer.commenters = "#"
    command = []
    redirect = False
    for token in lexer:
        if re.fullmatch(r"[;&|()]+", token):
            if command:
                yield command
                command = []
            redirect = False
        elif re.fullmatch(r"[<>]+", token):
            redirect = True
        elif redirect:
            redirect = False
        else:
            command.append(token)
    if command:
        yield command


def target(command):
    while command:
        head, *args = command
        if (head in {"exec", "time", "env", "$"}
                or re.match(r"[A-Za-z_]\w*=", head)):
            command = args
        elif head == "setsid":
            command = args[1:] if args and args[0] in {"--wait", "-w"} else args
        else:
            break
    if not command:
        return None
    head, *args = command
    python = PYTHON.fullmatch(Path(head).name)
    if python:
        while args and args[0] in {"-B", "-u"}:
            args = args[1:]
        if len(args) >= 2 and args[0] == "-m":
            return [sys.executable, "-m", args[1]], args[2:], None
    script = args[0] if args and (python or head in {"bash", "sh"}) else head
    if not script.removeprefix("./").startswith("scripts/"):
        return None
    path = Path(script)
    if python or head in {"bash", "sh"}:
        return [sys.executable if python else head, str(path)], args[1:], path
    return [f"./{path}"], args, path


def check(invocation, args, script):
    if script is not None and not (ROOT / script).is_file():
        return "파일 없음"
    try:
        result = subprocess.run(
            [*invocation, "--help"], cwd=ROOT, capture_output=True,
            encoding="utf-8", errors="replace", timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"도움말 실행 실패 ({type(error).__name__})"
    if result.returncode:
        return f"도움말 종료 코드 {result.returncode}"
    help_text = result.stdout + "\n" + result.stderr
    if not help_text.strip():
        return "도움말 비어 있음"
    options = set(HELP_OPTION.findall(help_text))
    unknown = set()
    for arg in args:
        if arg == "--":
            break
        option = arg.partition("=")[0]
        if OPTION.fullmatch(option) and option not in options:
            unknown.add(option)
    return "없는 옵션 " + ", ".join(sorted(unknown)) if unknown else ""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runbook", type=Path)
    args = parser.parse_args(argv)
    print("| 줄 | 명령 | 결과 |")
    print("| --- | --- | --- |")
    failed = False
    try:
        for number, line in code_lines(args.runbook.read_text(encoding="utf-8")):
            try:
                commands = list(shell_commands(line))
            except ValueError:
                print(f"| {number} | 셸 구문 | 토큰을 읽을 수 없음 |")
                failed = True
                continue
            for command in commands:
                parsed = target(command)
                if parsed is None:
                    continue
                invocation, options, script = parsed
                problem = check(invocation, options, script)
                label = shlex.join([*invocation, *options]).replace("|", r"\|")
                print(f"| {number} | {label} | {problem or '통과'} |")
                failed |= bool(problem)
    except (OSError, UnicodeError):
        print("| — | 절차서 | 읽을 수 없음 |")
        return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
