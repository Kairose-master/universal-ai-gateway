"""(속성 ID 없음) LIVE-P654 운영자 안내서의 단계 수, 명령 경로와 키 형태를 확인한다."""

import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "handoff/harness-plaza-operator-guide.md"
COMMAND = re.compile(
    r"(?:^\s*|`)(?:python\s+-m\s+(?P<module>[\w.]+)"
    r"|(?:bash|python)\s+(?P<script>[^\s`]+\.(?:py|sh)))(?=\s|`|$)",
    re.MULTILINE,
)


def test_live_p654_guide_steps_and_audit_roots(tmp_path):
    declared = re.findall(
        r"^.*?광장 시나리오는 ([1-9][0-9]*)단계다\.",
        GUIDE.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert len(declared) == 1, "안내서의 광장 시나리오 단계 수 선언을 확인한다."
    expected_steps = list(range(1, int(declared[0]) + 1))
    audit_roots = []
    for run_name in ("first", "second"):
        result = subprocess.run(
            [
                sys.executable, "-m", "mesh.harness_plaza", "--dir", str(tmp_path / run_name),
                "--seed", "42", "--auto", "--json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        run = json.loads(result.stdout)
        assert run["ok"] and run["state"]["done"]
        assert [step["n"] for step in run["steps"]] == expected_steps
        assert [step["n"] for step in run["state"]["steps"]] == expected_steps
        audit_roots.append({
            node: audit["audit_root"] for node, audit in run["audit"]["nodes"].items()
        })
    assert audit_roots[0] == audit_roots[1]


def test_live_p654_guide_command_paths():
    commands = list(COMMAND.finditer(GUIDE.read_text(encoding="utf-8")))
    assert any(command["module"] for command in commands)
    assert any(command["script"] for command in commands)
    for command in commands:
        if module := command["module"]:
            path = ROOT.joinpath(*module.split("."))
            assert path.with_suffix(".py").is_file() or (path / "__main__.py").is_file(), module
        elif script := command["script"]:
            assert (ROOT / script).is_file(), script


def test_live_p654_guide_has_no_key_shapes():
    key_shape = runpy.run_path(str(ROOT / "scripts/builder_hosting_runbook_check.py"))["KEY_SHAPE"]
    for number, line in enumerate(GUIDE.read_text(encoding="utf-8").splitlines(), 1):
        if key_shape.search(line):
            raise AssertionError(f"안내서 {number}행에 키 또는 토큰 형태의 값이 있다.")
