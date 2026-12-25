"""LIVE-P23 CI 게이트의 단계 이름 문서화와 미등록 이름 거부를 확인한다."""

import re
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts/ci_gate.sh"
DOCS = (
    "gateway/docs/freeze-checklist.md",
    "docs/README.md",
)
STAGE_LIST = re.compile(
    r"^[ \t]*(?:[-*] )?(?:Stages|게이트 단계)[:：][ \t]*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
STAGE_SELECTION = re.compile(
    r"(?:\./)?scripts/ci_gate\.sh[ \t]+[^`\n]*?"
    r"--(?:only|skip)[ \t]+[\"']?([a-z0-9]+(?:,[a-z0-9]+)*)"
)


@pytest.fixture(scope="module")
def script_stages():
    source = GATE.read_text(encoding="utf-8")
    declaration = re.search(r"^stages=\(([^)]*)\)$", source, re.MULTILINE)
    assert declaration is not None, "Missing stages array in scripts/ci_gate.sh"
    return set(declaration[1].split())


def test_live_p23_ci_gate_only_names_are_documented(script_stages):
    """LIVE-P23 등록 단계 이름 전체가 지정 운영 문서에 나온다."""
    documented = set()
    for path in DOCS:
        source = (ROOT / path).read_text(encoding="utf-8")
        for listing in STAGE_LIST.findall(source):
            documented.update(listing.replace("`", "").replace(",", " ").split())
        for selection in STAGE_SELECTION.findall(source):
            documented.update(selection.split(","))

    assert not (missing := script_stages - documented), (
        f"CI gate stages missing from {', '.join(DOCS)}: {sorted(missing)}"
    )


def test_live_p23_ci_gate_only_rejects_unknown_name(script_stages, tmp_path):
    """LIVE-P23 --only가 미등록 단계 이름을 받으면 비정상 종료한다."""
    unknown = "q344unknown"
    assert unknown not in script_stages

    # A file in the output path prevents stage execution if parsing regresses.
    blocked_output = tmp_path / "blocked"
    blocked_output.touch()
    result = subprocess.run(
        ["bash", str(GATE), "--only", unknown],
        cwd=ROOT,
        env={"PATH": "/usr/bin:/bin", "GATE_OUT": str(blocked_output / "gate")},
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode != 0
    assert f"Unknown stage: {unknown}" in result.stderr.splitlines()
