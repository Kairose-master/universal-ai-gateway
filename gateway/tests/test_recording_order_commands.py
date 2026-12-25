"""LIVE-P505 녹화 순서표의 명령을 저장소와 대조한다."""

import ast
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_ORDER = "handoff/memory-split/recording-order-r22-final.md"
_CODE = re.compile(r"^```(?:bash|sh)\n(.*?)^```[ \t]*$|`([^`\n]+)`", re.M | re.S)
_PYTHON = re.compile(r'^\s*(?:[A-Z_]+="[^"]*"\s+)?(?:"?\$PY"?|python3?)\s+(.+)$')
_REPO_PATH = re.compile(r"(?:\./)?(?:gateway/scripts|scripts|web|mesh)/[\w./-]+")
_OPTION = re.compile(r"(?<![\w-])--[a-zA-Z0-9][\w-]*(?![\w-])")
_PATH_EXCLUSIONS = {
    "/home/box/gate-venv-t/bin/python": "촬영 호스트의 가상환경이며 시험은 현재 인터프리터를 사용한다.",
    "$TAKES/": "촬영 중 임시 디렉터리에 기록을 생성한다.",
    "$RUN": "실행 중 mktemp로 결과 디렉터리를 정한다.",
    "$(mktemp -d)/": "건강 검사에 사용할 임시 경로를 실행 중 정한다.",
}


def _python(*args, location):
    try:
        result = subprocess.run(
            [sys.executable, *args],
            cwd=_ROOT,
            env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (_ROOT / "gateway", _ROOT)))},
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired as error:
        raise AssertionError(f"{location} {args} 실행이 30초를 넘겼다") from error
    assert result.returncode == 0, f"{location} {args} 실패\n{result.stdout}{result.stderr}"
    return result.stdout + result.stderr


def _check_path(word, location):
    if any(word.startswith(path) for path in _PATH_EXCLUSIONS):
        return
    if _REPO_PATH.fullmatch(word):
        path = (_ROOT / word).resolve()
        assert path.is_relative_to(_ROOT) and path.is_file(), f"{location} 파일 없음 ({word})"


def _cli(words, location):
    if words[0] == "-m":
        module = words[1]
        _python(
            "-c", "from importlib import import_module; import sys; import_module(sys.argv[1])",
            module, location=location,
        )
        return words[:2], words[2:]

    if words[0] == "-c":
        # 순서표의 로그 래퍼에서 대상 경로만 읽어 도움말을 직접 호출한다.
        paths = [
            node.args[0].value
            for node in ast.walk(ast.parse(words[1]))
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "runpy"
            and node.func.attr == "run_path"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ]
        assert len(paths) == 1, f"{location} runpy 대상 경로를 확인할 수 없다"
        target, arguments = paths[0], words[2:]
    else:
        target, *arguments = words

    assert _REPO_PATH.fullmatch(target), f"{location} 저장소 스크립트 경로 확인 실패 ({target})"
    _check_path(target, location)
    return [target], arguments


def test_live_p505_recording_order_commands():
    document = (_ROOT / _ORDER).read_text(encoding="utf-8")
    checked = 0
    help_options = {}
    for match in _CODE.finditer(document):
        group = match.lastindex
        first_line = document.count("\n", 0, match.start(group)) + 1
        block = match[group]
        for logical_line in re.finditer(r"(?:[^\n]*\\\n)*[^\n]+", block):
            line_number = first_line + block.count("\n", 0, logical_line.start())
            line = logical_line[0].replace("\\\n", "")
            location = f"{_ORDER}:{line_number}"
            command = _PYTHON.fullmatch(line)
            if not command:
                _check_path(line.strip(), location)
                continue
            lexer = shlex.shlex(command[1], posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            words = list(lexer)
            for index, word in enumerate(words):
                if word[0:1] in (">", "<", "|", "&", ";"):
                    words = words[:index]
                    break
            cli, arguments = _cli(words, location)
            options = set()
            for word in arguments:
                option, separator, value = word.partition("=")
                if _OPTION.fullmatch(option):
                    options.add(option)
                    if separator:
                        _check_path(value, location)
                else:
                    _check_path(word, location)
            if options:
                key = tuple(cli)
                if key not in help_options:
                    help_options[key] = set(_OPTION.findall(_python(*cli, "--help", location=location)))
                missing = options - help_options[key]
                assert not missing, f"{location} {' '.join(cli)} 도움말에 옵션 없음 ({', '.join(sorted(missing))})"
            checked += 1
    assert checked, f"{_ORDER} 검사할 명령 없음"
