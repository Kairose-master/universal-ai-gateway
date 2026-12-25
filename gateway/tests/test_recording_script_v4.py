"""LIVE-P668. 추가 속성 ID는 (속성 ID 없음)이다.

개편 화면 기준 광장 시연 대본 v4의 장면 시각, 키 형태 문자열, 인용 경로를 확인하고
시드 42 자동 실행 두 회의 감사 루트를 비교한다.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / "media/harness-plaza/script-v4.md"
_CLOCK = re.compile(r"^(\d+):(\d{2})\.(\d{2})$")
_DURATION = re.compile(r"^(\d+)\.(\d{2})s$")
_TOTAL = re.compile(r"장면 길이의 합은 (\d+:\d{2}\.\d{2})이다\.")
_KEY_SHAPES = (
    re.compile(r"sk-[A-Za-z0-9]{8,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)(?:api[_-]?key|secret|token|password|authorization)\s*[:=]\s*\S+"),
    re.compile(r"(?i)\b(?:OMNIROUTE_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY)\b"),
)
_REPO_PATH = re.compile(
    r"`((?:mesh|web|sdk|deploy|scripts|handoff|media|security|gateway)/[A-Za-z0-9_./-]+)`"
)
_DONE_ROOT = re.compile(r"`(gateway|shared|private-[ABC]) ([0-9a-f]{9})`")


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


def _scene_bodies(text: str) -> dict[int, str]:
    body = _section(text, "## 내레이션")
    parts = re.split(r"^### (\d+)\b[^\n]*\n", body, flags=re.M)
    return {int(parts[index]): parts[index + 1] for index in range(1, len(parts), 2)}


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


def test_live_p668_scene_times():
    """장면 번호가 1부터 연속이고 시작 시각과 길이 합이 총 시간과 같다."""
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
    bodies = _scene_bodies(text)
    assert list(bodies) == numbers
    for number, body in bodies.items():
        assert "버튼 순서" in body, number
        assert "확인할 문구" in body, number


def test_live_p668_no_key_material():
    """대본 본문에 키 형태 문자열이 없다."""
    text = _text()
    found = [match.group(0) for pattern in _KEY_SHAPES for match in pattern.finditer(text)]
    assert found == []


def test_live_p668_cited_paths():
    """인용 파일 절과 본문에 적은 저장소 경로가 저장소 안에 있다."""
    text = _text()
    cited = re.findall(r"`([^`]+)`", _section(text, "## 인용 파일"))
    assert cited
    missing = []
    for relative in cited:
        path = (_ROOT / relative).resolve()
        if not path.is_relative_to(_ROOT) or not path.is_file():
            missing.append(relative)
    for relative in _REPO_PATH.findall(text):
        path = (_ROOT / relative).resolve()
        if not path.is_relative_to(_ROOT) or not path.exists():
            missing.append(relative)
    assert missing == []


def test_live_p668_same_seed_same_audit_root(tmp_path):
    """시드 42 자동 실행 두 회의 노드 감사 루트가 같고 대본의 완료 루트와 맞는다."""
    first = _run_plaza(tmp_path / "first")
    second = _run_plaza(tmp_path / "second")
    for payload in (first, second):
        assert payload["ok"] is True
        assert payload["audit"]["ok"] is True
        assert payload["state"]["seed"] == 42
    roots = _audit_roots(first)
    assert roots
    assert roots == _audit_roots(second)
    stated = dict(_DONE_ROOT.findall(_section(_text(), "## 재현 모드 촬영")))
    actual = {name: value.removeprefix("sha256:")[:9] for name, value in roots.items()}
    assert stated == actual
