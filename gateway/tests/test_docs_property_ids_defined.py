"""S3-P04, SEC-CONTRACT-P01, LIVE-P19: 운영 문서의 보호 속성과 계약 ID를 대조한다."""

import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_CONTRACT = _ROOT / "gateway/docs/contract.md"
_PROPERTIES = _ROOT / "security/properties.md"
_ID = r"(?:[A-Z][A-Z0-9]*-)*P[0-9]+[a-z]?(?:-lite)?|CHK-[A-Z]+|QA-[0-9]+|F[0-9]+"
_REFERENCE = re.compile(
    rf"(?<![A-Za-z0-9_-])(?P<first>{_ID})(?![A-Za-z0-9_*-])"
    r"(?:\s*(?:[–~]|\.\.)\s*P(?P<last>[0-9]+)(?![A-Za-z0-9_*-]))?"
)
_P_NUMBER = re.compile(r"(.*P)([0-9]+)")
# 기준 커밋에서 확인한 위치와 ID에만 xfail을 적용한다.
_KNOWN_MISSING = {}


def _defined_ids():
    defined = set()
    for path in (_PROPERTIES, _CONTRACT):
        in_qa_table = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                in_qa_table = path == _CONTRACT and line.startswith("## 10. QA ")
            if line.startswith("|"):
                label = line.split("|", 2)[1].strip().strip("`*")
                defined.update(part for part in label.split("/") if re.fullmatch(_ID, part))
                if in_qa_table and label.isdecimal():
                    defined.add(f"QA-{label}")
            label = re.match(r"^\*\*([^*]+)\*\*", line)
            if label and re.fullmatch(_ID, label[1]):
                defined.add(label[1])
            defined.update(re.findall(r"\b(F[0-9]+) bit[0-9]+\b", line))
    return defined


def _references(path, line):
    for match in _REFERENCE.finditer(line.replace("`", "")):
        first, last = match.groups()
        if first == "P0" and path == "gateway/docs/live-flow.md" and line.startswith("## P0 "):
            # 이 제목에서 P0는 개발 단계 이름으로 쓰인다.
            continue
        if path in {"gateway/docs/deploy.md", "gateway/docs/test-inventory.md"}:
            # 배포 절차와 LIVE 시험 목록에서 접두어를 생략한다.
            if re.fullmatch(r"P[0-9]+[a-z]?", first):
                first = f"LIVE-{first}"
        yield first
        number = _P_NUMBER.fullmatch(first)
        if last and number:
            prefix, start = number.groups()
            for value in range(int(start) + 1, int(last) + 1):
                yield f"{prefix}{value:0{len(start)}d}"


def _reference_cases():
    for directory in ("gateway/docs", "docs"):
        for path in sorted((_ROOT / directory).glob("*.md")):
            # q278이 계약 본문의 참조를 검사한다.
            if path == _CONTRACT or path.name.startswith("spec-") and directory == "gateway/docs":
                continue
            location = path.relative_to(_ROOT).as_posix()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for property_id in dict.fromkeys(_references(location, line)):
                    marks = ()
                    if (number, property_id) in _KNOWN_MISSING.get(location, ()):
                        marks = pytest.mark.xfail(
                            strict=True,
                            raises=AssertionError,
                            reason=f"{location}:{number}의 {property_id} 정의를 등록해야 한다.",
                        )
                    yield pytest.param(
                        property_id, location, number,
                        id=f"{property_id}-{location}:{number}",
                        marks=marks,
                    )


_DEFINED_IDS = _defined_ids()


@pytest.mark.parametrize(("property_id", "location", "number"), list(_reference_cases()))
def test_s3_p04_sec_contract_p01_live_p19_docs_id_defined(property_id, location, number):
    """S3-P04, SEC-CONTRACT-P01, LIVE-P19 등 운영 문서가 참조한 ID의 정의를 확인한다."""
    assert property_id in _DEFINED_IDS, f"{location}:{number}의 {property_id} 정의 누락"
