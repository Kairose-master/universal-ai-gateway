"""인수인계 색인을 생성하고 최신 상태를 확인한다."""

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from builder_hosting_runbook_check import KEY_SHAPE

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / "handoff"
INDEX = HANDOFF / "index.md"
FIRST_READS = (
    "harness-plaza-plan.md",
    "harness-plaza-operator-guide.md",
    "freeze-checklist-1209.md",
    "ui-overhaul-spec.md",
    "builder-hosting-runbook.md",
)
TOPICS = (
    ("UI", ("ui-", "web-", "x402view-"), r"\b(?:ui|ux|css|chromium)\b|화면|접근성|아바타|테마|채팅|브라우저"),
    ("광장", ("plaza-", "harness-plaza-", "harness-to-", "m9-"), r"광장|하네스|모임|공용 메모리|\b(?:plaza|m9)\b"),
    ("빌더", ("builder-",), r"빌더|\bbuilder\b"),
    ("x402", ("x402-",), r"\bx402\b"),
    ("동결", ("freeze-", "rerecord-", "rec-", "recording-"), r"동결|녹화|핫픽스|\bfreeze\b"),
    ("보안 점검", ("security-", "audit-", "harness-audit-"), r"보안|감사|취약점|변이|서명|토큰|인증|\b(?:audit|security|owasp)\b"),
    ("운영 도구", ("ci-", "final4-", "slow-", "repro-"), r"운영|런북|도구|\b(?:runbook|pytest)\b"),
)
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)(?:\s+#+)?$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
BLOCK = re.compile(r"^ {0,3}(?:[|<>]|[-+*]\s|\d+[.)]\s|[-=_*]{3,}\s*$)|^(?: {4}|\t)")
LIST_ITEM = re.compile(r"^ {0,3}(?:[-+*]|\d+[.)])\s+(.+)")
LINK = re.compile(r"!?\[([^\]\n]+)\]\([^\n)]*\)")


def document_text(path):
    title = ""
    paragraph = []
    first_item = ""
    paragraph_ended = False
    fence = ""
    in_comment = False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if in_comment or line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            continue
        if line.strip() == "보안 감사 대상":
            continue
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not line[marker.end():].strip():
                fence = ""
            continue
        heading = HEADING.match(line)
        if heading and not title:
            title = heading[1]
        if marker:
            fence = marker[1]
        if not first_item and (item := LIST_ITEM.match(line)):
            first_item = item[1]
        if not line.strip() or heading or marker or BLOCK.match(line):
            paragraph_ended |= bool(paragraph)
            if paragraph_ended and title:
                break
            continue
        if not paragraph_ended:
            paragraph.append(line.strip())
    return title or path.stem, " ".join(paragraph) or first_item


def topic_for(filename, title):
    for topic, prefixes, _ in TOPICS:
        if filename.startswith(prefixes):
            return topic
    for topic, _, keywords in TOPICS:
        if re.search(keywords, title, re.IGNORECASE):
            return topic
    return "운영 도구"


def markdown_cell(value, limit=None):
    value = LINK.sub(r"\1", value)
    value = KEY_SHAPE.sub("[가림]", value)
    value = " ".join(value.split())
    if limit is not None and len(value) > limit:
        value = value[:limit - 1].rstrip() + "…"
    # 표 구분자와 링크, HTML의 시작 문자를 평문으로 표시한다.
    return re.sub(r"[&<>|:@\[\]`*_~\\]", lambda match: f"&#{ord(match[0])};", value)


def documents():
    for path in sorted(HANDOFF.glob("*.md")):
        if path == INDEX:
            continue
        title, paragraph = document_text(path)
        yield path, title, paragraph, topic_for(path.name, title)


def render():
    topics = {topic: [] for topic, _, _ in TOPICS}
    links = {}
    for path, title, paragraph, topic in documents():
        label = path.name if title == path.stem else f"{title} · {path.name}"
        link = f"[{markdown_cell(label)}]({quote(path.name)})"
        links[path.name] = link
        topics[topic].append(
            f"| {link} | {markdown_cell(paragraph, 80) or '—'} |"
        )

    lines = [
        "# 인수인계 문서 색인",
        "",
        "<!-- scripts/handoff_index.py에서 생성 -->",
        "",
        "## 먼저 읽을 5개",
        "",
        *(f"{number}. {links[name]}" for number, name in enumerate(FIRST_READS, 1)),
    ]
    for topic, rows in topics.items():
        lines.extend([
            "", f"## {topic}", "",
            "| 문서 | 한 줄 요약 |",
            "| --- | --- |",
            *rows,
        ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", help="색인의 최신 상태를 확인한다.")
    args = parser.parse_args()
    expected = render().encode("utf-8")
    if args.check:
        if not INDEX.is_file() or INDEX.read_bytes() != expected:
            print("인수인계 색인을 다시 생성해야 한다.", file=sys.stderr)
            return 1
    else:
        INDEX.write_bytes(expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
