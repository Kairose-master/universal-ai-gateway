"""LIVE-P499 동결 점검표의 명령과 저장소 스크립트를 대조한다."""

import re
import shlex
import subprocess
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_CHECKLIST = "handoff/freeze-checklist-1209.md"
_FENCE = re.compile(r"^ {0,3}```[^`\n]*\n(.*?)^ {0,3}```[ \t]*$", re.M | re.S)
_COMMAND_CELL = re.compile(r"^\|[^|\n]*\|\s*`([^`\n]+)`\s*\|", re.M)
_OPTION = re.compile(r"(?<![\w-])(?:--[a-zA-Z0-9][\w-]*|-h)(?![\w-])")
_SCRIPT_PATH = re.compile(r"(?:scripts|handoff/hr)/[\w./-]+")
_OPTION_SCRIPTS = {
    "scripts/ci_gate.sh",
    "scripts/final4.sh",
    "scripts/ci_scenario_roots.py",
    "handoff/hr/mutlock2.sh",
}
# 감사 인수인계 환경에서 별도로 제공하는 변이 검사 실행기다.
_OPTIONAL_PATHS = {"handoff/hr/mutlock2.sh"}


def _check_command_paths(command, location):
    script_options = None
    words = shlex.shlex(command, posix=True, punctuation_chars=True)
    words.whitespace_split = True
    for word in words:
        if all(char in "();<>|&" for char in word):
            script_options = None
            continue

        path = word.removeprefix("./")
        if _SCRIPT_PATH.fullmatch(path):
            script_options = None
            script = _ROOT / path
            if path in _OPTIONAL_PATHS and not script.exists():
                continue
            assert script.is_file(), f"{location} 파일 없음 ({path})"
            if path in _OPTION_SCRIPTS:
                path_for_options = path
                script_options = set(_OPTION.findall(script.read_text(encoding="utf-8")))
            continue

        option = word.split("=", 1)[0]
        if script_options is not None and _OPTION.fullmatch(option):
            assert option in script_options, f"{location} {path_for_options}에 {option} 옵션 없음"


def test_live_p498_freeze_checklist_commands():
    document = (_ROOT / _CHECKLIST).read_text(encoding="utf-8")
    fences = list(_FENCE.finditer(document))
    assert fences, f"{_CHECKLIST} 명령 블록 없음"

    # 게이트 스크립트 호출은 점검표의 명령 열에도 있다.
    matches = fences + list(_COMMAND_CELL.finditer(document))
    for match in sorted(matches, key=lambda item: item.start(1)):
        line = document.count("\n", 0, match.start(1)) + 1
        location = f"{_CHECKLIST}:{line}"
        block = match[1]
        result = subprocess.run(
            ["bash", "-n"],
            input=block,
            capture_output=True,
            text=True,
            cwd=_ROOT,
            timeout=10,
        )
        assert result.returncode == 0, f"{location} Bash 구문 오류\n{result.stderr}"
        for command in block.replace("\\\n", "").splitlines():
            _check_command_paths(command, location)
