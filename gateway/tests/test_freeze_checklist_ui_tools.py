"""LIVE-P672 동결 점검표 'UI·재녹화 도구' 절의 스크립트와 도움말을 확인한다."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_CHECKLIST = _ROOT / "handoff/freeze-checklist-1209.md"
_HEADING = "## (g) UI·재녹화 도구"
_COMMAND_CELL = re.compile(r"^\|[^|\n]*\|\s*`([^`\n]+)`\s*\|", re.M)
_SCRIPT = re.compile(r"(?<![\w./-])(scripts/[\w./-]+\.(?:py|sh))(?![\w./-])")
# 이번 절에 반드시 들어가야 하는 도구다.
_REQUIRED = {
    "scripts/rerecord_state.py",
    "scripts/plaza_live_full_smoke.py",
    "scripts/ui_spec_check.py",
    "scripts/ui_xss_lint.py",
    "scripts/ui_a11y_check.py",
    "scripts/ui_theme_check.py",
}
# 키 형태 문자열. 접두사 뒤에 8자 이상이 붙은 값만 본다.
_KEY_LIKE = re.compile(
    r"(?i)\bbearer[ \t]+[A-Za-z0-9._~+/=-]{8,}"
    r"|\b(?:sk|or|pk|rk)[-_][A-Za-z0-9_-]{8,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{16,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\bxox[abpr]-[A-Za-z0-9-]{8,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
_KEY_ENV = ("OMNIROUTE_API_KEY", "GATEWAY_LLM_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")


def _section():
    text = _CHECKLIST.read_text(encoding="utf-8")
    start = text.index(_HEADING)
    end = text.find("\n## ", start + len(_HEADING))
    return text[start:] if end < 0 else text[start:end]


def _scripts():
    found = []
    for command in _COMMAND_CELL.findall(_section()):
        for path in _SCRIPT.findall(command):
            if path not in found:
                found.append(path)
    return sorted(found)


def _env():
    env = {key: value for key, value in os.environ.items() if key not in _KEY_ENV}
    env["PYTHONHASHSEED"] = "0"
    return env


def test_live_p672_section_lists_required_scripts():
    section = _section()
    scripts = _scripts()
    assert _REQUIRED <= set(scripts), f"절에 빠진 도구: {sorted(_REQUIRED - set(scripts))}"
    for path in scripts:
        assert (_ROOT / path).is_file(), f"{path} 파일 없음"
    assert not _KEY_LIKE.search(section), "점검표 절에 키 형태 문자열이 있다."


@pytest.mark.parametrize("path", _scripts())
def test_live_p672_help_exit_zero_without_key(path):
    runner = ["bash"] if path.endswith(".sh") else [sys.executable]
    result = subprocess.run(
        [*runner, path, "--help"],
        cwd=_ROOT,
        env=_env(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, f"{path} --help 종료 코드 {result.returncode}\n{output}"
    assert result.stdout.strip(), f"{path} --help 출력 없음"
    assert not _KEY_LIKE.search(output), f"{path} --help 출력에 키 형태 문자열이 있다."


def test_live_p672_same_seed_audit_root(tmp_path):
    outputs = []
    for name in ("first", "second"):
        result = subprocess.run(
            [sys.executable, "-m", "mesh.harness_plaza", "--dir", str(tmp_path / name), "--auto", "--json"],
            cwd=_ROOT,
            env=_env(),
            capture_output=True,
            timeout=300,
        )
        assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
        outputs.append(result.stdout)
    assert outputs[0] == outputs[1]
    audit = json.loads(outputs[0])["audit"]
    roots = {node: info["audit_root"] for node, info in audit["nodes"].items()}
    assert audit["errors"] == [] and audit["links"] == 17
    assert len(roots) == 5 and all(re.fullmatch(r"sha256:[0-9a-f]{64}", root) for root in roots.values())
