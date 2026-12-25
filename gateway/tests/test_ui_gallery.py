"""화면 모음 인덱스 속성."""

from __future__ import annotations

import ast
import copy
from pathlib import Path

from gateway.ui_gallery import render_gallery
from tests.ui_api_data import responses

DATA = responses()


def test_ui_p01_gallery_display_only():
    """UI-P01: 화면 모음에 스크립트·외부 URL·폼이 없고 링크는 내부 경로다."""
    html = render_gallery(DATA)
    lowered = html.lower()
    for token in ("<script", "<form", "<button", "<input", "<img", "<iframe", "http://", "https://"):
        assert token not in lowered
    assert " src=" not in lowered
    assert 'href="#main"' in html
    assert 'href="/demo/ui/approval"' in html
    for href in (
        "/demo/ui/plan",
        "/demo/ui/approval?state=pending",
        "/demo/ui/approval?state=approved",
        "/demo/ui/approval?state=denied",
        "/demo/ui/approval?state=expired",
        "/demo/ui/session?scenario=S1",
        "/demo/ui/session?scenario=S2",
        "/demo/ui/session?scenario=S3",
        "/demo/ui/audit?scenario=S1",
        "/demo/ui/audit?scenario=S2",
        "/demo/ui/audit?scenario=S3",
        "/demo/ui/mcp",
        "/demo/ui/mcp?empty=1",
    ):
        assert f'href="{href}"' in html


def test_ui_p02_gallery_escapes_seed_and_root():
    """UI-P02: 시드와 audit_root의 스크립트·U+202E를 이스케이프해 드러낸다."""
    data = copy.deepcopy(DATA)
    data["S1"]["state"]["seed"] = "42\u202e<script>"
    data["S1"]["audit_root"] = "<script>alert(1)</script>"
    data["S2"]["steps_auto"] = "<script>n</script>"
    html = render_gallery(data)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert '<span class="ctl">\\u202e</span>' in html
    assert "&lt;script&gt;n&lt;/script&gt;" in html


def test_ui_p03_gallery_roots_unchanged():
    """UI-P03: 시나리오 audit_root 문자열이 출력에 그대로 있다."""
    source = Path(render_gallery.__code__.co_filename).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "hashlib" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            imported = {alias.name for alias in node.names}
            assert imported.isdisjoint({"hash_json", "chain_hash", "action_hash", "GENESIS_PREV", "hashlib"})
    html = render_gallery(DATA)
    for name in ("S1", "S2", "S3"):
        root = DATA[name]["audit_root"]
        assert f'<code class="hash">{root}</code>' in html
        assert str(len(DATA[name]["trace"]["records"])) in html
        assert str(DATA[name]["steps_auto"]) in html
        assert str(DATA[name]["steps_held"]) in html


def test_ui_p04_gallery_states_and_footer():
    """UI-P04: 상태 변형 링크와 표시 전용 안내를 둔다."""
    html = render_gallery(DATA)
    assert "화면 모음" in html
    assert "승인 대기" in html
    assert "승인됨" in html
    assert "거부됨" in html
    assert "만료됨" in html
    assert "이 화면은 표시 전용이다. 승인과 거부는 오너 CLI에서 서명한다." in html
    summary = html.split("<tbody", 1)[1].split("</tbody>", 1)[0]
    assert ">18</strong>" in summary
    assert ">7</strong>" in summary
    assert ">11</strong>" in summary
    assert summary.index(">S1</span>") < summary.index(">S2</span>") < summary.index(">S3</span>")
    approval_card = html.split("<h2>승인</h2>", 1)[1].split("</section>", 1)[0]
    assert '<a href="/demo/ui/plan">계획 서명 요청</a>' in approval_card
    assert '<span class="badge' not in approval_card


def test_ui_p05_gallery_same_bytes():
    """UI-P05: 같은 갤러리 입력은 같은 바이트를 만든다."""
    assert render_gallery(DATA) == render_gallery(copy.deepcopy(DATA))
    snapshot = copy.deepcopy(DATA)
    render_gallery(DATA)
    assert DATA == snapshot
