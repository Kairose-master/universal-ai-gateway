"""LIVE-P500의 x402 결정 입력 참조를 검사한다."""

import json
import re
from pathlib import Path

import pytest


_ROOT = Path(__file__).resolve().parents[2]
_SHEETS = (
    "handoff/x402-status-1206.md",
    "handoff/x402-reduction-options-1206.md",
)
_PATH = re.compile(r"`((?:gateway|web|scripts|handoff|mesh|docs)/[^`\r\n]*)`")
_PIN = re.compile(r"(?<![\w-])(?:B3|M[3-9])(?:-[a-z0-9]+)*(?![\w-])")
_LIVE_ID = re.compile(r"\bLIVE-P[0-9]+\b")
# 저장소 밖(개발 환경의 작업 디렉터리)에만 있는 경로는 검사하지 않는다.
_ENV_ONLY = ("handoff/hr/",)
_LIVE_ROW = re.compile(r"^\|\s*(LIVE-P[0-9]+)\s*\|", re.MULTILINE)


@pytest.mark.parametrize("sheet", _SHEETS, ids=lambda sheet: Path(sheet).stem)
def test_live_p500_x402_sheet_refs(sheet):
    content = (_ROOT / sheet).read_text(encoding="utf-8")
    paths = {ref.split("::", 1)[0] for ref in _PATH.findall(content)}
    assert paths, f"{sheet}에 백틱 경로가 없다."

    missing_paths = set()
    for path in paths:
        if path.startswith(_ENV_ONLY):
            continue
        target = _ROOT / path
        if not (target.is_file() or target.is_dir()):
            missing_paths.add(path)

    pins = json.loads((_ROOT / "scripts/scenario_roots.json").read_text(encoding="utf-8"))
    missing_pins = set(_PIN.findall(content)).difference(pins)

    properties = (_ROOT / "security/properties.md").read_text(encoding="utf-8")
    missing_ids = set(_LIVE_ID.findall(content)).difference(_LIVE_ROW.findall(properties))

    assert not (missing_paths or missing_pins or missing_ids), (
        f"{sheet}의 누락 경로 {sorted(missing_paths)}, "
        f"누락 핀 키 {sorted(missing_pins)}, 누락 속성 정의 {sorted(missing_ids)}"
    )
