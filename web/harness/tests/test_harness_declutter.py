"""LIVE-P659 하네스의 접힌 실행 설정과 전체 단계 목록을 확인한다."""

import re

from web.harness.api import RunStore
from web.harness.tests.test_ui import _HTML, _STATIC, _model, _node_json


def test_live_p659_declutter(tmp_path):
    store = RunStore(tmp_path)
    try:
        state = store.state()
        markup = _node_json(_model(state, selection={"owner-B": "mcp"}))
    finally:
        store.close()

    for html in (_HTML.read_text(encoding="utf-8"), markup):
        assert re.search(r'<button[^>]+id="setup-toggle"[^>]+'
                         r'aria-controls="setup-controls"[^>]+aria-expanded="false"', html)
        assert '<div id="setup-controls" hidden>' in html
        assert re.search(r'<p id="setup-summary"[^>]*>[^\n<]+</p>', html)

    assert "주인 B mcp" in markup
    assert re.findall(r'<li class="step-row[^"]*" data-n="(\d+)"', markup) == [
        str(step["n"]) for step in state["steps"]
    ]

    css = (_STATIC / "harness.css").read_text(encoding="utf-8")
    width = re.search(r"#steps\s*\{[^}]*max-width:\s*(\d+)px", css)
    row = re.search(r"\.step-row\s*\{[^}]*font-size:\s*(\d+)px", css)
    title = re.search(r"#steps-title\s*\{[^}]*font-size:\s*([\d.]+)rem", css)
    assert width and int(width[1]) >= 960
    assert row and 15 <= int(row[1]) <= 16
    assert title and float(title[1]) * 16 >= 20
