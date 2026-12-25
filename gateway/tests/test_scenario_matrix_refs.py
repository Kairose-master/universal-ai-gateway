"""LIVE-P742의 시나리오 표 실행 근거 경로를 확인한다."""

import re
from pathlib import Path


_REPO = Path(__file__).resolve().parents[2]
_MATRIX = _REPO / "proposal/03_scenario_matrix.md"
_REFERENCE = re.compile(
    r"(?<![\w./:-])(?:\.{1,2}/)*(?:[\w.-]+/)+[\w.-]+\.(?:py|sh)(?![\w./-])"
)


def test_live_p742_scenario_matrix_refs():
    """LIVE-P742의 시험과 스크립트 참조가 저장소 파일로 이어진다."""
    references = []
    for number, line in enumerate(_MATRIX.read_text(encoding="utf-8").splitlines(), 1):
        references.extend((number, path) for path in _REFERENCE.findall(line))

    assert references, "시나리오 표에 시험과 스크립트 경로가 없다."
    missing = []
    for number, path in references:
        base = _MATRIX.parent if path.startswith(("./", "../")) else _REPO
        target = (base / path).resolve()
        if not target.is_relative_to(_REPO) or not target.is_file():
            missing.append(f"proposal/03_scenario_matrix.md:{number} {path}")

    assert not missing, "\n".join(missing)
