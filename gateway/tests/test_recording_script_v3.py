"""LIVE-P649. 추가 속성 ID는 (속성 ID 없음)이다.

광장 시연 대본 v3의 장면 시각, 키 형태 문자열, 인용 경로를 확인하고
시드 42 자동 실행 두 회의 감사 루트를 비교한다.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / "media/harness-plaza/script-v3.md"
_CLOCK = re.compile(r"^(\d+):(\d{2})\.(\d{2})$")
_DURATION = re.compile(r"^(\d+)\.(\d{2})s$")
_TOTAL = re.compile(r"장면 길이의 합은 (\d+:\d{2}\.\d{2})이다\.")
_KEY_SHAPES = (
    re.compile(r"sk-[A-Za-z0-9]{8,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)(?:api[_-]?key|secret|token|password|authorization)\s*[:=]\s*\S+"),
    re.compile(r"(?i)\b(?:OMNIROUTE_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY)\b"),
)
_NODE_CHECK = r"""
const fs = require("node:fs");
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const publishes = (value) => logic.eventsFromState(value).filter(
  (event) => event.kind === "publish" || event.onBoard === true
);
assert.equal(publishes(input.state).length, 0);
assert.ok(publishes(input).length > 0);
"""


def _text() -> str:
    return _SCRIPT.read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading):]
    follow = re.search(r"\n## ", rest)
    return rest[: follow.start()] if follow else rest


def _centi_clock(value: str) -> int:
    match = _CLOCK.fullmatch(value)
    assert match, value
    minutes, seconds, centi = (int(part) for part in match.groups())
    assert seconds < 60
    return (minutes * 60 + seconds) * 100 + centi


def _centi_duration(value: str) -> int:
    match = _DURATION.fullmatch(value)
    assert match, value
    whole, centi = (int(part) for part in match.groups())
    return whole * 100 + centi


def _scene_rows(text: str) -> list[tuple[int, int, int]]:
    rows = []
    for line in _section(text, "## 장면표").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[0].isdigit():
            continue
        rows.append((int(cells[0]), _centi_clock(cells[1]), _centi_duration(cells[2])))
    return rows


def _function_body(source: str, name: str) -> str:
    marker = f"function {name}("
    start = source.index(marker)
    depth = 0
    opened = False
    for index in range(start, len(source)):
        char = source[index]
        if char == "{":
            depth += 1
            opened = True
        elif char == "}":
            depth -= 1
            if opened and depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"{name} 함수의 끝을 찾지 못했다.")


def _run_plaza(directory: Path) -> dict:
    directory.mkdir()
    completed = subprocess.run(
        [
            sys.executable, "-m", "mesh.harness_plaza",
            "--dir", str(directory), "--seed", "42", "--auto", "--json",
        ],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)


def _audit_roots(payload: dict) -> dict[str, str]:
    nodes = payload["audit"]["nodes"]
    return {name: nodes[name]["audit_root"] for name in sorted(nodes)}


def test_live_p649_scene_times():
    """장면 번호가 연속이고 시작 시각과 길이 합이 총 시간과 같다."""
    text = _text()
    rows = _scene_rows(text)
    assert rows
    numbers = [number for number, _, _ in rows]
    assert numbers == list(range(1, len(rows) + 1))
    elapsed = 0
    for _, start, duration in rows:
        assert start == elapsed
        elapsed += duration
    totals = _TOTAL.findall(text)
    assert len(totals) == 1
    assert _centi_clock(totals[0]) == elapsed
    headings = [int(value) for value in re.findall(r"^### (\d+)\b", text, re.M)]
    assert headings == numbers


def test_live_p649_no_key_material():
    """대본 본문에 키 형태 문자열이 없다."""
    text = _text()
    found = [match.group(0) for pattern in _KEY_SHAPES for match in pattern.finditer(text)]
    assert found == []


def test_live_p649_cited_paths():
    """인용 파일 절의 경로가 저장소 안의 파일이다."""
    body = _section(_text(), "## 인용 파일")
    paths = re.findall(r"`([^`]+)`", body)
    assert paths
    missing = []
    for relative in paths:
        path = (_ROOT / relative).resolve()
        if not path.is_relative_to(_ROOT) or not path.is_file():
            missing.append(relative)
    assert missing == []


def test_live_p649_same_seed_same_audit_root(tmp_path):
    """시드 42 자동 실행 두 회의 노드 감사 루트가 같다."""
    first = _run_plaza(tmp_path / "first")
    second = _run_plaza(tmp_path / "second")
    assert first["ok"] is True
    assert second["ok"] is True
    assert first["audit"]["ok"] is True
    assert second["audit"]["ok"] is True
    assert first["state"]["seed"] == 42
    assert second["state"]["seed"] == 42
    roots = _audit_roots(first)
    assert roots
    assert roots == _audit_roots(second)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "web/harness/static/harness.js의 syncPlaza는 PlazaGame.update에 실행 상태만 넘긴다. "
        "상태 단계에는 decision과 op가 없어 공용 게시 연출이 0건으로 남는다. "
        "이 파일은 이 브리프에서 고치지 않는다."
    ),
)
def test_live_p649_syncplaza_publish_input():
    """아바타 광장에 넘기는 값으로 공용 게시 연출이 나와야 한다."""
    node = shutil.which("node")
    assert node
    state = {
        "run_id": "m9",
        "seed": 42,
        "owners": ["owner-A", "owner-B", "owner-C"],
        "attached": {},
        "steps": [{
            "n": 3,
            "label": "공용",
            "kind": "confirm",
            "status": "done",
            "confirm_by": None,
        }],
        "next": None,
        "done": True,
    }
    payload = {
        "state": state,
        "steps": [{
            "n": 3,
            "op": "declassify.commit",
            "decision": "allow",
            "reason_code": "ok",
            "actor": "owner-A",
        }],
        "audit": {"rows": []},
    }
    completed = subprocess.run(
        [node, "-e", _NODE_CHECK, str(_ROOT / "web/harness/static/plaza_game_logic.js")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    body = _function_body((_ROOT / "web/harness/static/harness.js").read_text(encoding="utf-8"), "syncPlaza")
    call = re.search(r"game\.update\(([^)]*)\)", body)
    assert call
    argument = call.group(1)
    assert "steps" in argument and "audit" in argument
