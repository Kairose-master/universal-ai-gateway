"""LIVE-P525의 요약 재현성과 CI 감사 루트를 검증한다."""

import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_live_p525_same_seed_summary_matches_ci_root(tmp_path: Path) -> None:
    ci = runpy.run_path(str(ROOT / "scripts" / "ci_scenario_roots.py"))
    scenario = ci["MESH_RUNS"]["M9"]
    command = [
        sys.executable, "-m", f"mesh.scenarios.{scenario}", "--seed", ci["SEED"],
        "--run-id", "m9", "--summary", "--dir",
    ]
    first, second = (
        subprocess.check_output([*command, str(tmp_path / name)], cwd=ROOT)
        for name in ("first", "second")
    )
    assert first == second

    root = ci["run_roots"]("M9")["gateway"]
    assert first.decode("utf-8").splitlines()[-1] == f"최종 감사 루트 {root}"
