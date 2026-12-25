"""LIVE-P704 안내 다음 칩이 주인 A 확인 단추와 감사 제목 밖에 있는지를 확인한다."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


_GUIDE_JS = Path(__file__).resolve().parents[1] / "static" / "guide.js"
_GUIDE_CSS = Path(__file__).resolve().parents[1] / "static" / "guide.css"
_CHIP = {"w": 48, "h": 24}

_NODE = r"""
const guide = require(process.argv[1]);
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const run = () => input.cases.map((item) => guide.placeChip(item.anchor, item.chip, item.obstacles, item.bounds || null));
process.stdout.write(JSON.stringify({ once: run(), twice: run() }));
"""

# 1440, 1920, 390에서 잰 확인 단추와 감사 제목 상자. 제목은 블록 전체 폭이다.
_CASES = [
    {
        "anchor": {"x": 342.5, "y": 414, "w": 148, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 342.5, "y": 414, "w": 148, "h": 44},
            {"x": 339.5, "y": 1553, "w": 1006, "h": 40},
        ],
    },
    {
        "anchor": {"x": 671, "y": 504, "w": 148, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 671, "y": 504, "w": 148, "h": 44},
            {"x": 400, "y": 1700, "w": 1200, "h": 40},
        ],
    },
    {
        "anchor": {"x": 124, "y": 373, "w": 148, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 124, "y": 373, "w": 148, "h": 44},
            {"x": 16, "y": 1100, "w": 350, "h": 40},
        ],
    },
    {
        "anchor": {"x": 339.5, "y": 1553, "w": 1006, "h": 40},
        "chip": _CHIP,
        "obstacles": [
            {"x": 339.5, "y": 1553, "w": 1006, "h": 40},
            {"x": 342.5, "y": 414, "w": 148, "h": 44},
        ],
    },
    {
        "anchor": {"x": 200, "y": 200, "w": 160, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 200, "y": 200, "w": 160, "h": 44},
            {"x": 100, "y": 190, "w": 100, "h": 70},
        ],
    },
    {
        "anchor": {"x": 37, "y": 374, "w": 104, "h": 44},
        "chip": _CHIP,
        "obstacles": [
            {"x": 37, "y": 374, "w": 104, "h": 44},
            {"x": 149, "y": 374, "w": 104, "h": 44},
            {"x": 37, "y": 426, "w": 104, "h": 44},
            {"x": 37, "y": 340, "w": 300, "h": 26},
            {"x": 16, "y": 1100, "w": 350, "h": 40},
        ],
        "bounds": {"x": 0, "y": -100000, "w": 390, "h": 200000},
    },
]


def _hit(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def _placed(anchor, place):
    return {"x": anchor["x"] + place["dx"], "y": anchor["y"] + place["dy"], "w": _CHIP["w"], "h": _CHIP["h"]}


def test_live_p704_chip_clears_confirm_and_title():
    """다음 칩 상자는 확인 단추, 감사 제목과 겹치지 않고 같은 입력의 두 결과가 같다."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node가 없어 칩 배치를 실행하지 못한다")
    payload = json.dumps({"cases": _CASES}, ensure_ascii=False).encode()
    out = json.loads(subprocess.check_output([node, "-e", _NODE, str(_GUIDE_JS)], input=payload))
    assert out["once"] == out["twice"]
    assert json.dumps(out["once"]).encode() == json.dumps(out["twice"]).encode()
    for case, place in zip(_CASES, out["once"]):
        box = _placed(case["anchor"], place)
        for obstacle in case["obstacles"]:
            assert not _hit(box, obstacle), (box, obstacle)
        bounds = case.get("bounds")
        if bounds:
            assert box["x"] >= bounds["x"] and box["y"] >= bounds["y"]
            assert box["x"] + box["w"] <= bounds["x"] + bounds["w"]
            assert box["y"] + box["h"] <= bounds["y"] + bounds["h"]
    css = _GUIDE_CSS.read_text(encoding="utf-8")
    assert 'content: "다음"' in css
    assert "z-index: 10" in css and "z-index: 20" in css
    assert "--guide-chip-x" in css and "--guide-chip-y" in css
    assert 'button[data-action="confirm"][data-owner="owner-A"]' in css
    assert "#audit-title" in css
    js = _GUIDE_JS.read_text(encoding="utf-8")
    assert "확인을 누른다." in js
    assert 'id="audit-title"' not in js
    assert 'return action("done", "#audit-title"' in js
