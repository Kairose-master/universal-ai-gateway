"""LIVE-P743 mesh/README.md의 모듈, 저장소 경로, 명령 옵션을 확인한다."""

from __future__ import annotations

import importlib
import os
import re
import shlex
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_README = _ROOT / "mesh" / "README.md"
_MODULE = re.compile(r"-m\s+(mesh(?:\.[\w]+)+|pytest)(?:\.<모듈>)?")
_FLAG = re.compile(r"--[A-Za-z][A-Za-z0-9-]*")
_FENCE = re.compile(r"^```.*?^```", re.M | re.S)
_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_BACKTICK_PATH = re.compile(r"`((?:mesh|handoff|proposal|docs|gateway|security|web|scripts)/[\w./-]+)`")
# 외부 CLI(claude mcp add)의 옵션이라 저장소 도움말에 없다.
_EXTERNAL_FLAGS = {"--scope"}
_CHOICES = re.compile(r"\{([^{}]+)\}")
_NO_HELP = {"mesh.mcp_adapter"}
_PARENT_FLAGS = {"mesh.assistant": {"--bundle", "--tls-ca"}}
_SUBCOMMANDS = {"mesh.launch", "mesh.assistant", "mesh.owner_cli"}
_PLACEHOLDER = "mesh.scenarios.PLACEHOLDER"


def _text() -> str:
    return _README.read_text(encoding="utf-8")


def _without_claude(text: str) -> str:
    lines = []
    skip = False
    for line in text.splitlines():
        if not skip and line.startswith("claude mcp add"):
            skip = True
            continue
        if skip:
            if line.strip() == "```":
                skip = False
            continue
        lines.append(line)
    return "\n".join(lines)


def _scenario_modules(text: str) -> tuple[str, ...]:
    start = text.index("## M3~M9 시나리오")
    end = text.find("\n## ", start + 3)
    section = text[start:end if end != -1 else None]
    names = re.findall(r"^\| [^|\n]+ \| `([a-z0-9_]+)` \|", section, re.M)
    return tuple(dict.fromkeys(names))


def _modules(text: str) -> tuple[str, ...]:
    found = [name for name in _MODULE.findall(text) if name != "pytest"]
    if "mesh.scenarios.<모듈>" in text:
        found.extend(f"mesh.scenarios.{name}" for name in _scenario_modules(text))
    return tuple(dict.fromkeys(found))


def _paths(text: str) -> tuple[str, ...]:
    found: list[str] = []
    for target in _LINK.findall(text):
        relative = target.split("#", 1)[0]
        if not relative or "://" in relative:
            continue
        path = (_README.parent / relative).resolve()
        if path.is_relative_to(_ROOT):
            found.append(path.relative_to(_ROOT).as_posix())
    found.extend(_BACKTICK_PATH.findall(text))
    if re.search(r"-m pytest\b[^\n]*\bmesh/tests\b", text):
        found.append("mesh/tests")
    return tuple(dict.fromkeys(found))


def _flags(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(_FLAG.findall(_without_claude(text))))


def _python_argv(line: str) -> tuple[str, ...] | None:
    try:
        words = shlex.split(line, comments=True)
    except ValueError:
        return None
    python = next(
        (i for i, word in enumerate(words) if re.fullmatch(r"(?:\S*/)?python(?:3(?:\.\d+)?)?|\$PY", word)),
        None,
    )
    if python is None or words[python + 1:python + 2] != ["-m"]:
        return None
    argv = tuple(words[python + 2:])
    if not argv or not argv[0].startswith("mesh."):
        return None
    return argv


def _commands(text: str) -> tuple[tuple[str, ...], ...]:
    """코드 펜스와 백틱 안의 python -m mesh 명령을 argv로 만든다."""
    sources: list[str] = []
    pending = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            pending = ""
            continue
        pending += stripped
        if pending.endswith("\\"):
            pending = pending[:-1] + " "
            continue
        if pending:
            sources.append(pending)
        pending = ""
    prose = _FENCE.sub("\n", text)
    sources.extend(span for span in re.findall(r"`([^`]+)`", prose) if "-m mesh." in span)

    commands: list[tuple[str, ...]] = []
    scenarios = _scenario_modules(text)
    for line in sources:
        if "-m mesh." not in line:
            continue
        if "mesh.scenarios.<모듈>" in line:
            argv = _python_argv(line.replace("mesh.scenarios.<모듈>", _PLACEHOLDER))
            if argv is None:
                continue
            for name in scenarios:
                commands.append(tuple(
                    f"mesh.scenarios.{name}" if word == _PLACEHOLDER else word for word in argv
                ))
            continue
        argv = _python_argv(line)
        if argv is not None:
            commands.append(argv)
    return tuple(dict.fromkeys(commands))


@lru_cache(maxsize=None)
def _help(*argv: str, plugins: bool = True) -> tuple[int, str]:
    env = {
        "PATH": os.defpath,
        "PYTHONPATH": os.pathsep.join((str(_ROOT / "gateway"), str(_ROOT))),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if not plugins:
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", *argv, "--help"],
        cwd=_ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return result.returncode, result.stdout + result.stderr


def _entry(argv: tuple[str, ...]) -> tuple[str, ...]:
    module, rest = argv[0], list(argv[1:])
    command = [module]
    if module in _PARENT_FLAGS:
        while rest and rest[0] in _PARENT_FLAGS[module] and len(rest) >= 2:
            rest = rest[2:]
    if module in _SUBCOMMANDS and rest and not rest[0].startswith("-"):
        command.append(rest[0])
    return tuple(command)


def _choice_commands(module: str, output: str) -> list[tuple[str, ...]]:
    match = _CHOICES.search(output)
    if match is None:
        return []
    return [(module, name) for name in match.group(1).split(",")]


def test_live_p743_mesh_readme_refs():
    """mesh/README.md를 두 번 읽어 모듈·경로·옵션 집합이 같고, 그 대상이 저장소에 있는지 확인한다."""
    first = (_modules(_text()), _paths(_text()), _flags(_text()), _commands(_text()))
    second = (_modules(_text()), _paths(_text()), _flags(_text()), _commands(_text()))
    assert first == second

    errors: list[str] = []
    modules, paths, flags, commands = first
    if not modules or not paths or not flags or not commands:
        errors.append("mesh/README.md에서 모듈·경로·옵션·명령을 찾지 못했다.")

    for name in modules:
        try:
            importlib.import_module(name)
        except Exception as exc:  # noqa: BLE001 - 문서가 가리키는 모듈의 실패를 한 줄로 모은다.
            errors.append(f"모듈 import 실패 {name}: {exc.__class__.__name__}")

    for relative in paths:
        if not (_ROOT / relative).exists():
            errors.append(f"경로 없음 {relative}")

    outputs: list[str] = []
    seen: set[tuple[str, ...]] = set()
    for argv in commands:
        if argv[0] in _NO_HELP:
            continue
        command = _entry(argv)
        if command in seen:
            continue
        seen.add(command)
        code, output = _help(*command, plugins=False)
        if code:
            errors.append(f"{' '.join(command)} --help 종료 코드 {code}")
            continue
        outputs.append(output)
        if len(command) == 1 and command[0] in _SUBCOMMANDS:
            for sub in _choice_commands(command[0], output):
                if sub in seen:
                    continue
                seen.add(sub)
                sub_code, sub_output = _help(*sub, plugins=False)
                if sub_code:
                    errors.append(f"{' '.join(sub)} --help 종료 코드 {sub_code}")
                else:
                    outputs.append(sub_output)

    for module in _SUBCOMMANDS:
        if module not in modules and not any(argv[0] == module for argv in commands):
            continue
        code, output = _help(module, plugins=False)
        if code:
            errors.append(f"{module} --help 종료 코드 {code}")
            continue
        outputs.append(output)
        for sub in _choice_commands(module, output):
            if sub in seen:
                continue
            seen.add(sub)
            sub_code, sub_output = _help(*sub, plugins=False)
            if sub_code:
                errors.append(f"{' '.join(sub)} --help 종료 코드 {sub_code}")
            else:
                outputs.append(sub_output)

    # README가 적는 셸 스크립트와 시나리오 모듈의 도움말도 옵션 근거로 읽는다.
    shell = subprocess.run(
        ["bash", str(_ROOT / "scripts/local_mcp_quickstart.sh"), "--help"],
        capture_output=True, text=True, timeout=60, cwd=_ROOT,
    )
    outputs.append(shell.stdout + shell.stderr)
    if "b5_notice" in _text():
        code, output = _help("mesh.scenarios.b5_notice", plugins=False)
        if code:
            errors.append(f"mesh.scenarios.b5_notice --help 종료 코드 {code}")
        else:
            outputs.append(output)
    advertised = set(_FLAG.findall("\n".join(outputs))) | _EXTERNAL_FLAGS
    absent = [flag for flag in flags if flag not in advertised]
    if absent:
        errors.append("도움말에 없는 옵션 " + ", ".join(absent))

    if re.search(r"-m pytest\b", _text()):
        code, output = _help("pytest", plugins=True)
        if code:
            errors.append(f"pytest --help 종료 코드 {code}")
        else:
            for short in ("-o", "-p", "-q", "-n"):
                if not re.search(rf"(?<![\w-]){re.escape(short)}\b", output):
                    errors.append(f"pytest 도움말에 옵션 없음 {short}")

    assert not errors, "\n".join(errors)
