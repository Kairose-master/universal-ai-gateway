"""LIVE-P480과 LIVE-P481의 M9 감사 루트 핀을 확인한다."""

import json
from pathlib import Path

from mesh.scenarios import m9_plaza

ROOT = Path(__file__).resolve().parents[2]


def test_live_p480_p481_m9_owner_roots(tmp_path: Path) -> None:
    pins = json.loads((ROOT / "scripts/scenario_roots.json").read_text("utf-8"))
    first = m9_plaza.run(tmp_path / "first", seed=42, owners=2)
    second = m9_plaza.run(tmp_path / "second", seed=42, owners=2)
    default = m9_plaza.run(tmp_path / "default")

    roots = [{node["id"]: node["audit_root"] for node in doc["nodes"]}
             for doc in (first, second, default)]
    assert roots[0].keys() == {"gateway", "shared", "private-A", "private-B"}
    assert roots[0] == roots[1] == pins["M9-2owner"]
    assert roots[2] == pins["M9"]
    assert (tmp_path / "default" / "mesh-run-m9.json").read_bytes() == (
        ROOT / "web/mesh/fixtures/m9-state.json"
    ).read_bytes()
