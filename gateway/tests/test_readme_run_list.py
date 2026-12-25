"""(속성 ID 없음) LIVE-P462에 따라 두 README의 런 목록과 시나리오 핀을 검사한다."""

import json
import re
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_live_p462_readme_run_list():
    run_names = set(runpy.run_path(str(ROOT / "scripts/ci_scenario_roots.py"))["RUN_NAMES"])
    pins = json.loads((ROOT / "scripts/scenario_roots.json").read_text(encoding="utf-8"))
    assert run_names == pins.keys()

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*감사 루트 대조\s*\|[^\n]*", readme, re.MULTILINE)
    assert len(rows) == 1, "README의 감사 루트 대조 행은 하나여야 한다."
    row = re.sub(
        r"(?<![A-Za-z0-9_-])M(\d+)~M(\d+)(?![A-Za-z0-9_-])",
        lambda match: ", ".join(
            f"M{number}" for number in range(int(match[1]), int(match[2]) + 1)
        ),
        rows[0],
    )
    mesh_readme = (ROOT / "mesh/README.md").read_text(encoding="utf-8")
    for location, document in (
        ("README.md의 감사 루트 대조 행", row),
        ("mesh/README.md", mesh_readme),
    ):
        missing = {
            name
            for name in run_names
            if not re.search(
                rf"(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])", document
            )
        }
        assert not missing, f"{location}에 빠진 런은 {', '.join(sorted(missing))}이다."
