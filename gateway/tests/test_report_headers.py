"""LIVE-P513 보고서의 첫 문구와 속성 참조를 확인한다."""

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_REPORT_NAME = re.compile(r"q([0-9]+)-report\.md")
_MIN_REPORTS = 48
_PROPERTY_ID = r"LIVE-P[0-9]+[a-z]?(?:-lite)?"
_REFERENCE = re.compile(rf"(?<![A-Za-z0-9_-]){_PROPERTY_ID}(?![A-Za-z0-9_*-])")

# 보고서 이름과 첫 문구 예외 사유를 기록한다.
EXEMPT: dict[str, str] = {}

# 보고서 이름과 ID가 일치하는 참조에만 예외를 적용한다.
PROPERTY_EXEMPT = {
    ("q608-report.md", "LIVE-P36"): "검색 명령의 정규식 접두어다.",
    ("q608-report.md", "LIVE-P360"): "폐기된 속성과 대체 속성의 대응을 기록한다.",
    ("q612-report.md", "LIVE-P36"): "검색 명령의 정규식 접두어다.",
    ("q625-report.md", "LIVE-P360"): "기준 커밋의 정의 누락을 기록한다.",
    ("q644-report.md", "LIVE-P360"): "감사 요청서 점검에서 정의 누락을 기록한다.",
    ("q659-report.md", "LIVE-P36"): "검색 명령의 정규식 접두어다.",
    ("q691-report.md", "LIVE-P537"): "중단된 과제의 예약 번호를 기록한다. 구현은 없다.",
    ("q689-report.md", "LIVE-P535"): "적용하지 못한 속성이며 q697이 정의한다.",
    ("q659-report.md", "LIVE-P360"): "폐기된 속성의 기존 예외를 설명한다.",
}


def _reports():
    for path in sorted((_ROOT / "handoff").glob("q*-report.md")):
        match = _REPORT_NAME.fullmatch(path.name)
        if match and int(match[1]) >= 600 and path.is_file():
            yield path


def _defined_ids():
    properties = _ROOT / "security/properties.md"
    defined = set()
    for line in properties.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            cell = line.split("|", 2)[1].strip().strip("`*")
            defined.update(part for part in cell.split("/") if re.fullmatch(_PROPERTY_ID, part))
        label = re.match(rf"^\*\*({_PROPERTY_ID})\*\*", line)
        if label:
            defined.add(label[1])
    return defined


def test_live_p513_report_headers():
    reports = [path for path in _reports() if path.name not in EXEMPT]
    assert len(reports) >= _MIN_REPORTS, (
        f"머리 문구 검사 대상이 {len(reports)}개다. 최소 {_MIN_REPORTS}개가 필요하다."
    )

    mismatches = []
    for path in reports:
        lines = path.read_text(encoding="utf-8").splitlines()
        first_line = next((line for line in lines if line.strip()), None)
        if first_line != "보안 감사 대상":
            mismatches.append(f"handoff/{path.name}: {first_line!r}")
    assert not mismatches, "첫 문구 불일치\n" + "\n".join(mismatches)


def test_live_p513_report_property_ids_defined():
    defined = _defined_ids()
    missing = []
    for path in _reports():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for property_id in sorted(set(_REFERENCE.findall(line)) - defined):
                if (path.name, property_id) not in PROPERTY_EXEMPT:
                    missing.append(f"handoff/{path.name}:{number}: {property_id}")
    assert not missing, "속성 정의 누락\n" + "\n".join(missing)
