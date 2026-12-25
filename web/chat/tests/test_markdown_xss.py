"""LIVE-P103 라이브 응답의 마크다운 렌더링은 허용 태그 외의 요소·속성·스크립트를 만들지 않는다."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parents[1] / "static"
MARKDOWN = STATIC / "markdown.js"
ALLOWED = ["p", "strong", "em", "code", "pre", "ul", "ol", "li", "br"]
NODE = shutil.which("node")

HOSTILE = [
    "<script>alert(1)</script>",
    "[x](javascript:alert(1))",
    "<img src=x onerror=alert(1)>",
    "**<b>x</b>**",
]
TOKEN_TYPES = {"paragraph", "list", "code_block", "text", "strong", "em", "code"}


class _Scripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.scripts: list[tuple[dict, str]] = []
        self._open: dict | None = None
        self._body = ""

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self._open, self._body = dict(attrs), ""

    def handle_data(self, data):
        if self._open is not None:
            self._body += data

    def handle_endtag(self, tag):
        if tag == "script" and self._open is not None:
            self.scripts.append((self._open, self._body))
            self._open = None


def test_live_p103_markdown_renderer_static_contract():
    source = MARKDOWN.read_text(encoding="utf-8")
    # (a) 문자열 HTML·코드 실행·URL 속성 경로가 없다.
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval",
                   "new Function", "href", "src", "setAttribute"):
        assert banned not in source, banned
    assert not re.search(r"\.on[a-z]+\s*=", source)
    # (b) 허용 태그 상수가 정확히 9개이고, 요소는 그 목록을 거치는 el()로만 만든다.
    constant = re.search(r"ALLOWED_TAGS = Object\.freeze\(\[([^\]]*)\]\)", source)
    assert constant
    assert re.findall(r'"([a-z]+)"', constant.group(1)) == ALLOWED
    assert source.count("createElement(") == 1
    assert "ALLOWED_TAGS.includes(tag)" in source

    # (c) CSP script-src 'self': 인라인 스크립트 없이 /static/ 경로로 app.js보다 먼저 로드된다.
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    page = _Scripts()
    page.feed(index)
    srcs = [attrs.get("src") for attrs, _ in page.scripts]
    assert all(src and src.startswith("/static/") for src in srcs)
    assert all(not body.strip() for _, body in page.scripts)
    assert srcs.index("/static/markdown.js") < srcs.index("/static/app.js")
    assert not re.search(r"\son[a-z]+\s*=", index, re.IGNORECASE)

    # (d) app.js는 live 비서 말풍선에서만 마크다운을 그린다.
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert app.count("renderMarkdown(") == 1
    guard = app.index('if (message.live === true && message.role === "assistant"')
    call = app.index("renderMarkdown(")
    assert guard < call < app.index("return body;", guard)
    assert "live: result.live === true," in app


@pytest.mark.skipif(NODE is None, reason="node가 없다")
def test_live_p103_hostile_input_parses_to_text_tokens_only():
    script = (
        "const md = require(process.argv[1]);"
        "const inputs = JSON.parse(process.argv[2]);"
        "process.stdout.write(JSON.stringify(inputs.map((s) => md.parseMarkdown(s))));"
    )
    out = subprocess.check_output(
        [NODE, "-e", script, str(MARKDOWN), json.dumps(HOSTILE)], timeout=30
    )
    results = json.loads(out)

    def walk(node, texts):
        if isinstance(node, list):
            for item in node:
                walk(item, texts)
            return
        assert isinstance(node, dict)
        if "type" in node:
            assert node["type"] in TOKEN_TYPES, node
        assert set(node) <= {"type", "text", "children", "lines", "items", "ordered"}, node
        if "<" in node.get("text", "") or ">" in node.get("text", ""):
            assert node["type"] in {"text", "code", "code_block"}, node
        if node.get("type") == "text":
            texts.append(node["text"])
        for key in ("children", "lines", "items"):
            if key in node:
                walk(node[key], texts)

    for raw, blocks in zip(HOSTILE, results):
        texts: list[str] = []
        walk(blocks, texts)
        assert "".join(texts) == raw.replace("**", "")
