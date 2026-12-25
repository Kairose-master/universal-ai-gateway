import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
PROPOSAL = ROOT / "proposal"
TOC = PROPOSAL / "00_toc.md"
NON_CONTENT = re.compile(
    r"^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n"
    r".*?(?:^ {0,3}(?P=fence)(?:(?<=`)`+|(?<=~)~+)?[ \t]*$|\Z)"
    r"|<!--.*?(?:-->|\Z)",
    re.MULTILINE | re.DOTALL,
)
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)([^\n]*?)(?<!`)\1(?!`)")
FILE_REFERENCE = re.compile(r"[\w./-]+\.(?:md|py|mp4|pptx|png)(?:#[^\s]+)?")
# 목차 1.6절은 이 경로를 로컬 사본에만 있다고 설명한다.
LOCAL_PREVIEW = "qa/preview/approval.png"
DESTINATION = r"(?:<[^<>\n]*>|(?:\\[^\n]|[^\s()\\]|\((?:\\[^\n]|[^\s()\\])*\))+)"
LINK = re.compile(
    r"(?<!\\)\[(?:\\.|[^\[\]\\]|\[[^\[\]]*\])*\]"
    rf"\(\s*(?P<inline>{DESTINATION})"
    r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)"""
    rf"|^ {{0,3}}\[[^\]\n]+\]:[ \t]*(?P<reference>{DESTINATION})",
    re.MULTILINE,
)
HEADING = re.compile(
    r"^ {0,3}#{1,6}[ \t]+(?P<atx>[^\n]+)$"
    r"|^ {0,3}(?P<setext>\S[^\n]*)\n {0,3}(?:=+|-+)[ \t]*$",
    re.MULTILINE,
)


def _markdown(path):
    return NON_CONTENT.sub("\n", path.read_text(encoding="utf-8"))


@pytest.fixture
def toc_targets():
    """목차의 Markdown 링크와 인라인 파일 경로를 해석한다."""
    markdown = _markdown(TOC)
    code_spans = list(CODE_SPAN.finditer(markdown))
    destinations = [
        (match["inline"] or match["reference"], False)
        for match in LINK.finditer(markdown)
        if not any(span.start() <= match.start() < span.end() for span in code_spans)
    ]
    destinations.extend(
        (span[2], True)
        for span in code_spans
        if FILE_REFERENCE.fullmatch(span[2]) and span[2] != LOCAL_PREVIEW
    )

    targets = []
    for destination, is_code_span in destinations:
        url = urlsplit(destination.removeprefix("<").removesuffix(">"))
        if url.scheme or url.netloc:
            continue
        path = unquote(re.sub(r"\\([^\w\s])", r"\1", url.path))
        if not path:
            target = TOC
        else:
            target = PROPOSAL / path
            if path.startswith("/"):
                target = ROOT / path.lstrip("/")
            elif is_code_span and not target.is_file() and not path.startswith(("./", "../")):
                target = ROOT / path
        targets.append((destination, target.resolve(), unquote(url.fragment)))
    return targets


def _heading_anchors(path):
    anchors = set()
    for match in HEADING.finditer(_markdown(path)):
        title = re.sub(r"[ \t]+#+[ \t]*$", "", match["atx"] or match["setext"])
        title = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        anchor = slug
        suffix = 1
        while anchor in anchors:
            anchor = f"{slug}-{suffix}"
            suffix += 1
        anchors.add(anchor)
    return anchors


def test_sec_contract_p03_proposal_toc_target_files(toc_targets):
    """SEC-CONTRACT-P03 관련 경로 검사. 제안서 목차가 가리키는 저장소 파일을 확인한다."""
    missing = {
        destination
        for destination, target, _ in toc_targets
        if not target.is_relative_to(ROOT) or not target.is_file()
    }
    assert not missing, f"proposal/00_toc.md 대상 파일 누락 {missing}"


def test_sec_contract_p03_proposal_toc_heading_anchors(toc_targets):
    """SEC-CONTRACT-P03 관련 문서 검사. 목차 링크의 Markdown 제목 앵커를 확인한다."""
    missing = [
        destination
        for destination, target, anchor in toc_targets
        if anchor
        and target.is_relative_to(ROOT)
        and target.suffix.lower() == ".md"
        and target.is_file()
        and anchor not in _heading_anchors(target)
    ]
    assert not missing, f"proposal/00_toc.md 제목 앵커 누락 {missing}"


@pytest.mark.parametrize(
    "document",
    [
        pytest.param(document, id=document.relative_to(PROPOSAL).as_posix())
        for document in sorted(PROPOSAL.rglob("*.md"))
        if document != TOC and document.is_file()
    ],
)
def test_sec_contract_p03_proposal_document_in_toc(document, toc_targets):
    """SEC-CONTRACT-P03 관련 문서 검사. 제안서 Markdown 문서마다 목차 참조를 확인한다."""
    assert document in {target for _, target, _ in toc_targets}, (
        f"proposal/00_toc.md에 {document.relative_to(ROOT)} 참조가 빠져 있다."
    )
