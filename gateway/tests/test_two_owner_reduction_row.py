"""LIVE-P734 주인 2명 축소 행의 루트 접두·건수와 같은 시드 재현을 확인한다."""

import re
from pathlib import Path

from mesh.scenarios import m9_plaza

_ROOT = Path(__file__).resolve().parents[2]
_ORDER = _ROOT / "handoff/memory-split/recording-order-r22-final.md"
_SECTION = "## 2026-12-07 24:00 KST 주인 2명 축소"
_PREFIX = 8
_NODE_ROW = re.compile(
    r"^\| (private-A|gateway|shared|private-B) \| (\d+) \| `sha256:([0-9a-f]{64})` \|$",
    re.M,
)
_LINKS = re.compile(r"교차 연결은 (\d+)건이다")


def test_live_p734_two_owner_reduction_row(tmp_path: Path) -> None:
    """문서 2명 행의 루트 접두·건수가 실행과 같고, 같은 시드 두 실행의 노드 루트가 같다."""
    body = _ORDER.read_text(encoding="utf-8").split(_SECTION, 1)[1]
    stated = {
        node: (int(count), digest)
        for node, count, digest in _NODE_ROW.findall(body)
    }
    assert set(stated) == {"private-A", "gateway", "shared", "private-B"}
    links = _LINKS.search(body)
    assert links is not None
    first = m9_plaza.run(tmp_path / "first", seed=42, owners=2)
    second = m9_plaza.run(tmp_path / "second", seed=42, owners=2)
    observed = []
    for doc in (first, second):
        assert doc["seed"] == 42
        assert doc["owners"] == ["owner-A", "owner-B"]
        roots = {node["id"]: node["audit_root"] for node in doc["nodes"]}
        counts = {node["id"]: node["records"] for node in doc["nodes"]}
        observed.append((roots, counts, doc["checks"]["cross_links"]))
    assert observed[0][0] == observed[1][0]
    assert observed[0][1] == observed[1][1]
    assert observed[0][2] == observed[1][2] == int(links.group(1))
    roots, counts, _links = observed[0]
    for node, (count, digest) in stated.items():
        assert counts[node] == count
        assert roots[node] == f"sha256:{digest}"
        assert roots[node].removeprefix("sha256:")[:_PREFIX] == digest[:_PREFIX]
