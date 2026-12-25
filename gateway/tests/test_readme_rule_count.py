"""LIVE-P735 README의 규칙 이름과 재현 스크립트의 DEMO_MODE 요구를 맞춘다."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_README = _ROOT / "README.md"
_MESH = _ROOT / "mesh" / "README.md"
_RULES = _ROOT / "mesh" / "rules"
_REPRO = _ROOT / "gateway" / "scripts" / "repro_10x.sh"
_RULE_ID = re.compile(
    r"(?<![A-Za-z0-9_-])([a-z0-9]+(?:-[a-z0-9]+)*\.v1)(?![A-Za-z0-9_-])"
)
_ASSIGN = re.compile(r'^RULE_ID\s*=\s*"([^"]+)"', re.M)
_README_DEMO = re.compile(r"재현 스크립트는 `DEMO_MODE=([^`]+)`을 요구한다")
_COUNT = re.compile(r"(\d+)개")


def _module_rule_ids() -> set[str]:
    found: set[str] = set()
    for path in sorted(_RULES.glob("*.py")):
        if path.name == "__init__.py":
            continue
        match = _ASSIGN.search(path.read_text(encoding="utf-8"))
        assert match, path.name
        found.add(match.group(1))
    return found


def _repro_error(demo_mode: str) -> str:
    proc = subprocess.run(
        ["bash", str(_REPRO)],
        env={"PATH": "/usr/bin:/bin", "DEMO_MODE": demo_mode},
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode != 0
    return proc.stderr.splitlines()[0]


def _accepted_demo_mode() -> str:
    accepted = []
    for value in ("0", "1", "2"):
        line = _repro_error(value)
        if "GATEWAY_CONNECTION_TOKEN" in line:
            accepted.append(value)
        else:
            assert "DEMO_MODE=" in line
    assert len(accepted) == 1
    return accepted[0]


def test_live_p735_mesh_readme_rule_ids() -> None:
    """LIVE-P735: mesh/README.md의 규칙 이름 집합이 mesh/rules의 RULE_ID와 같다."""
    text = _MESH.read_text(encoding="utf-8")
    code = _module_rule_ids()
    stated = int(_COUNT.search(text.splitlines()[45]).group(1))
    assert stated == len(code)
    assert set(_RULE_ID.findall(text)) == code


def test_live_p735_readme_demo_mode() -> None:
    """LIVE-P735: README.md 7행의 재현 DEMO_MODE가 repro_10x.sh와 같다."""
    line = _README.read_text(encoding="utf-8").splitlines()[6]
    match = _README_DEMO.search(line)
    assert match is not None
    assert match.group(1) == _accepted_demo_mode()
