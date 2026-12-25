"""LIVE-P719 안내 다음 칩이 확인 카드의 한글 사유와 영문 코드 밖에 있는지, 시드 42 세 주인 재현의 노드별 감사 루트가 같은지 확인한다."""

import json
import shutil
import subprocess
from pathlib import Path

from web.harness.api import RunStore, handle


_GUIDE_JS = Path(__file__).resolve().parents[1] / "static" / "guide.js"
_GUIDE_CSS = Path(__file__).resolve().parents[1] / "static" / "guide.css"
_CHIP = {"w": 48, "h": 24}
_OWNERS = ("owner-A", "owner-B", "owner-C")
_ADAPTERS = ("openai", "anthropic", "mcp")

_NODE = r"""
const guide = require(process.argv[1]);
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const run = () => input.cases.map((item) => guide.placeChip(item.anchor, item.chip, item.obstacles, item.bounds || null));
process.stdout.write(JSON.stringify({ once: run(), twice: run() }));
"""

# 1440에서 잰 주인 C 확인 단추, 요약, 제목, 한글 사유, 영문 코드. 왼쪽과 오른쪽은 이웃 단추로 막는다.
_CASES = [
    {
        "anchor": {"x": 200, "y": 200, "w": 148, "h": 44},
        "chip": _CHIP,
        "obstacles": [{"x": 200, "y": 200, "w": 148, "h": 44}],
        "bounds": {"x": 0, "y": -200, "w": 1440, "h": 800},
    },
    {
        "anchor": {"x": 572.92, "y": 434.58, "w": 148.64, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 572.92, "y": 434.58, "w": 148.64, "h": 44},
            {"x": 416.28, "y": 434.58, "w": 148.64, "h": 44},
            {"x": 350, "y": 396.98, "w": 1003, "h": 25.59},
            {"x": 350, "y": 359.39, "w": 1003, "h": 25.59},
            {"x": 350, "y": 495.58, "w": 163.81, "h": 17},
            {"x": 521.63, "y": 497.58, "w": 147.88, "h": 15},
            {"x": 729.56, "y": 434.58, "w": 220, "h": 44},
            {"x": 347, "y": 2038.25, "w": 1006, "h": 40},
        ],
        "bounds": {"x": 0, "y": 34.58, "w": 1440, "h": 800},
    },
    {
        "anchor": {"x": 36, "y": 406.39, "w": 148.64, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 36, "y": 406.39, "w": 148.64, "h": 44},
            {"x": 36, "y": 316.8, "w": 321, "h": 25.59},
            {"x": 36, "y": 279.2, "w": 321, "h": 25.59},
            {"x": 36, "y": 519.39, "w": 163.81, "h": 17},
            {"x": 207.63, "y": 521.39, "w": 147.88, "h": 15},
            {"x": 192.64, "y": 406.39, "w": 160, "h": 44},
        ],
        "bounds": {"x": 0, "y": 6.39, "w": 390, "h": 800},
    },
]


def _hit(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def _placed(anchor, place):
    return {"x": anchor["x"] + place["dx"], "y": anchor["y"] + place["dy"], "w": _CHIP["w"], "h": _CHIP["h"]}


def _full_run(workdir: Path) -> dict:
    store = RunStore(workdir)

    def call(method, path, body=None):
        data = b"" if body is None else json.dumps(body).encode("utf-8")
        status, _, raw = handle(method, path, data, store)
        return status, json.loads(raw)

    try:
        for owner, adapter in zip(_OWNERS, _ADAPTERS):
            assert call("POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})[0] == 200
        for _ in range(60):
            state = call("GET", "/plaza/api/state")[1]
            if state["done"] or state["next"] is None:
                break
            step = next(item for item in state["steps"] if item["n"] == state["next"])
            if step["status"] == "waiting_confirm":
                call("POST", "/plaza/api/confirm", {"owner": step["confirm_by"]})
            else:
                call("POST", "/plaza/api/advance")
        state = call("GET", "/plaza/api/state")[1]
        assert state["done"] is True and state["seed"] == 42
        status, _, raw = handle("GET", "/plaza/api/audit", b"", store)
        assert status == 200
        return json.loads(raw)["summary"]["nodes"]
    finally:
        close = getattr(store._run, "close", None)
        if close:
            close()


def test_live_p719_seed42_node_roots(tmp_path):
    """시드 42 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같고, 칩은 사유와 코드 밖에 있다."""
    node = shutil.which("node")
    assert node
    payload = json.dumps({"cases": _CASES}, ensure_ascii=False).encode()
    out = json.loads(subprocess.check_output([node, "-e", _NODE, str(_GUIDE_JS)], input=payload))
    assert out["once"] == out["twice"]
    assert json.dumps(out["once"]).encode() == json.dumps(out["twice"]).encode()
    for case, place in zip(_CASES, out["once"]):
        box = _placed(case["anchor"], place)
        for obstacle in case["obstacles"]:
            assert not _hit(box, obstacle), (box, obstacle)
        bounds = case["bounds"]
        assert box["x"] >= bounds["x"] and box["y"] >= bounds["y"]
        assert box["x"] + box["w"] <= bounds["x"] + bounds["w"]
        assert box["y"] + box["h"] <= bounds["y"] + bounds["h"]
    assert out["once"][0] == {"dx": -56, "dy": 0}
    css = _GUIDE_CSS.read_text(encoding="utf-8")
    js = _GUIDE_JS.read_text(encoding="utf-8")
    assert 'content: "다음"' in css
    assert "width: 48px" in css and "height: 24px" in css
    assert "pointer-events: none" in css
    assert "z-index: 10" in css and "z-index: 20" in css
    assert 'button[data-action="confirm"][data-owner="owner-A"]' in css
    assert "#audit-title" in css
    assert ".confirm-card .reason-ko" in js and ".confirm-card .reason-code" in js
    assert "확인을 누른다." in js
    first = _full_run(tmp_path / "one")
    second = _full_run(tmp_path / "two")
    assert first == second
    assert set(first) == {"gateway", "shared", "private-A", "private-B", "private-C"}
