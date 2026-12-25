"""(속성 ID 없음) LIVE-P440에 따라 README에 적힌 명령의 진입점을 검사한다."""

import os
import re
import shlex
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_PYTHON = re.compile(r"(?:\S*/)?python(?:3(?:\.\d+)?)?|\$PY|\$\{PY\}")
_SCRIPT = re.compile(r"(?:\./)?(?:[\w.-]+/)*scripts/[\w./-]+")
_SUBCOMMANDS = {"mesh.launch", "mesh.assistant", "mesh.owner_cli"}
# 표준 입출력 서버라 --help 없이 환경 변수를 요구한다. import 검사만 한다.
_NO_HELP = {"mesh.mcp_adapter"}


def _read_commands(readme):
    fence = None
    cwd = _ROOT
    continued = ""
    for number, line in enumerate((_ROOT / readme).read_text(encoding="utf-8").splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            delimiter, info = marker.groups()
            if fence is None:
                fence = delimiter
                cwd = _ROOT
            elif delimiter.startswith(fence) and not info.strip():
                fence = None
            continue
        if fence:
            if not continued:
                start = number
            continued += line.strip()
            if continued.endswith("\\"):
                continued = continued[:-1] + " "
                continue
            if continued == "cd gateway":
                cwd = _ROOT / "gateway"
            yield start, cwd, continued
            continued = ""
        elif line.lstrip().startswith("|"):
            for snippet in re.findall(r"`([^`]+)`", line):
                yield number, _ROOT, snippet


@lru_cache(maxsize=None)
def _probe(cwd, *arguments):
    # README의 환경 변수와 자격 증명 경로를 전달하지 않는다.
    result = subprocess.run(
        [sys.executable, *arguments],
        cwd=cwd,
        env={
            "PATH": os.defpath,
            "PYTHONPATH": os.pathsep.join(map(str, (_ROOT / "gateway", _ROOT))),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        },
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return result.returncode, result.stdout + result.stderr


def _help(cwd, command, flags, location, errors):
    try:
        code, output = _probe(cwd, *command, "--help")
    except subprocess.TimeoutExpired:
        errors.append(f"{location} {' '.join(command)} --help 시간 초과")
        return
    if code:
        errors.append(f"{location} {' '.join(command)} --help 종료 코드 {code}\n{output.strip()}")
        return
    advertised = set(re.findall(r"(?<![\w-])--[\w][\w-]*", output))
    missing = flags - advertised
    if missing:
        errors.append(f"{location} {' '.join(command)} 도움말에 옵션 없음 {', '.join(sorted(missing))}")


def test_readme_commands_exist():
    errors = []
    for readme in ("README.md", "mesh/README.md"):
        modules = set()
        for number, cwd, snippet in _read_commands(readme):
            if not re.search(r"(?:python|\$\{?PY\b|scripts/)", snippet):
                continue
            location = f"{readme}:{number}"
            words = shlex.split(snippet, comments=True)
            for word in words:
                if _SCRIPT.fullmatch(word) and not (cwd / word).is_file():
                    errors.append(f"{location} 스크립트 파일 없음 {word}")

            python = next((i for i, word in enumerate(words) if _PYTHON.fullmatch(word)), None)
            if python is None:
                continue
            args = words[python + 1:]
            if args[:1] == ["-m"] and len(args) >= 2:
                module = args[1]
                modules.add(module)
                try:
                    code, output = _probe(cwd, "-c", "import importlib, sys; importlib.import_module(sys.argv[1])", module)
                    if code:
                        errors.append(f"{location} {module} import 종료 코드 {code}\n{output.strip()}")
                except subprocess.TimeoutExpired:
                    errors.append(f"{location} {module} import 시간 초과")
                command, args = args[:2], args[2:]
            elif args and args[0].endswith(".py"):
                if not (cwd / args[0]).is_file():
                    if not _SCRIPT.fullmatch(args[0]):
                        errors.append(f"{location} 스크립트 파일 없음 {args[0]}")
                    continue
                module = None
                command, args = args[:1], args[1:]
            else:
                continue

            if module in _NO_HELP:
                continue
            flags = {arg.split("=", 1)[0] for arg in args if arg.startswith("--")}
            if module in _SUBCOMMANDS:
                if module == "mesh.assistant":
                    while args and args[0] in {"--bundle", "--tls-ca"}:
                        _help(cwd, command, {args[0]}, location, errors)
                        flags.discard(args[0])
                        args = args[2:]
                if args and not args[0].startswith("-"):
                    command = [*command, args[0]]
            _help(cwd, command, flags, location, errors)
        if not modules:
            errors.append(f"{readme}에서 Python 모듈 명령을 찾지 못함")

    assert not errors, "\n" + "\n".join(errors)
