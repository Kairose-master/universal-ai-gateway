"""공용 테마와 화면 데이터 출처(`/demo/run`) 검증."""

import re

from pathlib import Path

from fastapi.testclient import TestClient

from gateway import ui_theme
from gateway.api import create_app

GATEWAY = Path(ui_theme.__file__).resolve().parent


def test_ui_p02_visible_shows_control_and_format_characters():
    """UI-P02: 제어 문자와 서식 문자는 이스케이프 표기로 보이고 마크업은 이스케이프된다."""
    text = ui_theme.visible("a\u202eb\x00<script>")
    assert "\\u202e" in text and "\\x00" in text
    assert "<script>" not in text and "&lt;script&gt;" in text
    assert "\u202e" not in ui_theme.attr("x\u202e")


def test_ui_p01_page_has_no_script_external_url_or_form():
    """UI-P01: 공용 문서 틀은 스크립트·외부 요청·폼·이미지를 만들지 않는다."""
    page = ui_theme.page("제목", "<p>본문</p>", nav=True)
    lowered = page.lower()
    for forbidden in ("<script", "<form", "<img", "<iframe", "<link", "@import", "http://", "https://"):
        assert forbidden not in lowered
    # 글꼴은 같은 출처의 서브셋만 읽는다. 다른 url() 사용은 없다.
    assert set(re.findall(r"url\(([^)]+)\)", page)) == {ui_theme.FONT_URL, ui_theme.MONO_URL}
    assert re.findall(r'href="([^"]+)"', page) == ["#main", "/demo/ui", "/demo/ui/approval", "/demo/ui/session",
                                                   "/demo/ui/audit", "/demo/ui/mcp"]


def test_ui_p03_hash_helpers_pass_values_through():
    """UI-P03: 해시 칩은 입력 문자열을 자르거나 그대로 보여 주며 값을 만들지 않는다."""
    value = "sha256:" + "0123456789abcdef" * 4
    short = ui_theme.hash_short(value)
    assert f'title="{value}"' in short and ">0123456789abcdef…<" in short
    assert value in ui_theme.hash_full(value)
    assert "hashlib" not in open(ui_theme.__file__, encoding="utf-8").read()


def test_ui_p05_screens_read_demo_run_and_show_its_root_first():
    """UI-P05: 화면은 같은 앱의 /demo/run 응답을 읽고, 픽스처 파일·비공개 함수를 import하지 않는다."""
    assert not (GATEWAY.parent / "fixtures/ui/demo-data.json").exists()
    for path in GATEWAY.glob("ui_*.py"):
        source = path.read_text("utf-8")
        assert "demo-data" not in source and "ui_demo" not in source and "load_demo_data" not in source
        assert "import _" not in source and not re.search(r"import [^\n]*\b_[a-z]", source)
    approval = (GATEWAY / "demo_approval.py").read_text("utf-8")
    assert not re.search(r"from \.\w+ import [^\n]*\b_[a-z]", approval)
    with TestClient(create_app(warmup=False)) as client:
        for name in ("S1", "S2", "S3"):
            root = client.post("/demo/run", json={"scenario": name, "seed": 42}).json()["audit_root"]
            for path in (f"/demo/ui/session?scenario={name}", f"/demo/ui/audit?scenario={name}"):
                html = client.get(path).text
                block = html.split('<dl class="roots">')[1].split("</dl>")[0]
                assert block.startswith('<div class="root-line primary"><dt>audit_root</dt>')
                assert f'<code class="root-hash">{root}</code>' in block
        s3 = client.post("/demo/run", json={"scenario": "S3", "seed": 42}).json()
        html = client.get("/demo/ui/approval").text
        assert s3["trace"]["approvals"][0]["approval_action_hash"].removeprefix("sha256:")[:16] in html
        assert f'<code class="root-hash">{s3["audit_root"]}</code>' in html
        assert "sample-badge" not in html.split("<main")[1]
        assert "sample-badge" in client.get("/demo/ui/approval?state=denied").text.split("<main")[1]
        bad = client.get("/demo/ui/plan?scenario=S9")
        assert bad.status_code == 400 and bad.json() == {"error": "unknown scenario"}
        html_plan = client.get("/demo/ui/plan")
        assert html_plan.status_code == 200 and html_plan.headers["content-type"].startswith("text/html")
        assert "sample-badge" in html_plan.text.split("<main")[1]
        json_plan = client.get("/demo/ui/plan", headers={"Accept": "application/json"})
        assert json_plan.status_code == 200
        assert json_plan.headers["content-type"].startswith("application/json")
        assert json_plan.json()["scenario"] == "LIVE"
