"""Design document references for LIVE-P72, LIVE-P73, LIVE-P95, and LIVE-P96."""

import re
from pathlib import Path

import pytest


_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFINITION_DOCS = (
    "security/properties.md",
    "gateway/docs/contract.md",
)
_PROPERTY_ID = re.compile(
    r"(?<![A-Za-z0-9_-])(?:(?:[A-Z][A-Z0-9]*-)*P\d+[a-z]?(?:-lite)?|QA-\d+|F\d+)"
    r"(?![A-Za-z0-9_-])"
)


def _definitions():
    defined = set()
    for filename in _DEFINITION_DOCS:
        in_qa_crosswalk = False
        for line in (_REPO_ROOT / filename).read_text(encoding="utf-8").splitlines():
            if line.startswith("|"):
                label = line.split("|", 2)[1].strip().strip("`*")
                defined.update(
                    part for part in label.split("/") if _PROPERTY_ID.fullmatch(part)
                )
            # The contract's QA crosswalk numbers its rows under "QA #".
            qa_row = re.match(r"\| (\d+) \|", line)
            if qa_row and in_qa_crosswalk:
                defined.add(f"QA-{qa_row[1]}")
            if line.startswith("## "):
                in_qa_crosswalk = line.startswith("## 10. QA ")
            # Prose definitions include bold property labels and inline flow bits.
            defined.update(re.findall(r"^\*\*([^*]+)\*\*", line))
            defined.update(re.findall(r"\b(F\d+) bit\d+\b", line))
    return defined


def _references():
    for path in sorted((_REPO_ROOT / "docs/design").rglob("*.md")):
        location = path.relative_to(_REPO_ROOT / "docs/design").as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for property_id in dict.fromkeys(_PROPERTY_ID.findall(line)):
                yield pytest.param(
                    property_id, location, number,
                    id=f"{property_id}-{location}:{number}",
                )


@pytest.mark.parametrize(("property_id", "location", "number"), list(_references()))
def test_live_p72_p73_p95_p96_design_property_reference(property_id, location, number):
    """LIVE-P72, LIVE-P73, LIVE-P95, LIVE-P96 및 P100–P103의 정의를 확인한다."""
    assert property_id in _definitions(), (
        f"docs/design/{location}:{number}: {property_id} 정의 누락"
    )
