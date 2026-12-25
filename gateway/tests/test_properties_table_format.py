"""(속성 ID 없음) 보안 속성 표의 LIVE 행 형식을 검사한다."""

import re
from pathlib import Path

_PROPERTIES = Path(__file__).resolve().parents[2] / "security/properties.md"
_ROW_START = re.compile(r"^(?=.*\|)\s*\|?\s*[`*]*LIVE-P")
_PROPERTY_ID = re.compile(r"LIVE-P[0-9]+")
_TEST_PATH = re.compile(r"`[\w.-]+(?:/[\w.-]+)*\.[\w-]+(?:::\w+)*`")


def test_live_p474_properties_table_format():
    """LIVE-P474 표 행의 열, ID, 시험 경로와 끝 공백을 확인한다."""
    first_lines = {}
    errors = []
    for number, line in enumerate(_PROPERTIES.read_text(encoding="utf-8").splitlines(), 1):
        if not _ROW_START.match(line):
            continue

        location = f"security/properties.md:{number}"
        if line != line.rstrip():
            errors.append(f"{location} 줄 끝에 공백이 있다.")

        cells = line.strip().split("|")
        if len(cells) != 5 or cells[0] or cells[-1]:
            errors.append(f"{location} 양끝에 구분자가 있는 세 열이 필요하다.")
            continue

        property_id = cells[1].strip()
        if not _PROPERTY_ID.fullmatch(property_id):
            errors.append(f"{location} 첫 열의 ID 형식이 잘못됐다. ({property_id})")
        elif property_id in first_lines:
            first = first_lines[property_id]
            errors.append(f"{location} {property_id} 행이 {first}행과 중복된다.")
        else:
            first_lines[property_id] = number

        if not _TEST_PATH.search(cells[3]):
            errors.append(f"{location} 시험 열에 백틱으로 감싼 경로가 필요하다.")

    if "LIVE-P474" not in first_lines:
        errors.append("security/properties.md에 LIVE-P474 행이 필요하다.")

    assert not errors, "\n".join(errors)
