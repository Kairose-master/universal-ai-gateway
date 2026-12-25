import copy
from copy import deepcopy
from html.parser import HTMLParser

from gateway.ui_external_mcp import EXAMPLE_VIEW, render_external_mcp


def _view():
    return copy.deepcopy(EXAMPLE_VIEW)


def test_ui_p01_external_mcp_is_read_only():
    """UI-P01: External MCP exposes only local navigation and read-only markup."""
    class ReadOnlyHTML(HTMLParser):
        def handle_starttag(self, tag, attrs):
            assert tag not in {"script", "img", "form", "button", "input", "iframe"}
            for key, value in attrs:
                assert key != "src" and not key.startswith("on")
                if key == "href":
                    assert tag == "a" and (value in {"#main", "/demo/ui"} or value.startswith("/demo/ui/"))

    ReadOnlyHTML().feed(render_external_mcp(_view(), nav=True))
    for view in (None, {"servers": []}):
        html = render_external_mcp(view)
        assert "등록된 외부 도구가 없어 공식 도구 13개만 노출된다." in html
        assert "<code>policies/external_tools.json</code>" in html


def test_ui_p02_external_mcp_escapes_tool_name_and_command():
    """UI-P02: Tool names and commands expose formatting characters as escaped text."""
    view = _view()
    view["servers"][0]["command"].append("cmd<script>\u202e")
    view["servers"][0]["tools"][0]["name"] = "name<script>\u202e"
    html = render_external_mcp(view)
    assert "<script>" not in html and "\u202e" not in html
    for prefix in ("cmd", "name"):
        assert prefix + '&lt;script&gt;<span class="ctl">\\u202e</span>' in html


def test_ui_p03_external_mcp_displays_supplied_hashes():
    """UI-P03: Supplied hashes are preserved and the first differing character is highlighted."""
    view = _view()
    tool = next(tool for tool in view["servers"][0]["tools"] if tool["status"] == "changed")
    tool.update(definition_hash="sha256:abcd", observed_hash="sha256:abed")
    html = render_external_mcp(view)
    assert 'title="sha256:abcd"' in html and 'title="sha256:abed"' in html
    assert 'sha256:ab<span class="hash-diff">c</span>d' in html
    assert 'sha256:ab<span class="hash-diff">e</span>d' in html


def test_ui_p04_external_mcp_orders_changed_tools_first():
    """UI-P04: Changed definitions appear first and all tool statuses have distinct labels."""
    html = render_external_mcp(_view())
    table = html.split("<tbody", 1)[1].split("</tbody>", 1)[0]
    changed_card = html.split('<section class="card stack changed-tools">', 1)[1].split("</section>", 1)[0]
    assert "gw.external.read_menu" in changed_card
    assert html.index("gw.external.read_menu") < html.index("gw.external.send_receipt")
    assert "gw.external.read_menu" not in table
    assert 'class="badge s-deny">정의 변경됨</span>' in changed_card
    assert "정의가 바뀌어 상류 호출 전에 거부됨" in changed_card
    rows = table.split('<tr role="row">')[1:]
    assert len(rows) == 2
    for row in rows:
        assert row.count('<details><summary>해시 보기</summary>') == 1
        assert row.count('role="cell"') == 5
    assert 'class="badge s-ok">정의 일치</span>' in table
    assert 'class="badge s-expired">미확인</span>' in table
    assert 'class="badge s-expired">미등록</span>' in html
    assert html.index("<code>external_mcp_definition_changed</code>") < html.index("<table")
    assert "<code>EXTERNAL/LOW</code>" in html


def test_ui_p05_external_mcp_is_deterministic():
    """UI-P05: Equal inputs render equal bytes without mutating the registration data."""
    view = _view()
    snapshot = deepcopy(view)
    assert render_external_mcp(view).encode() == render_external_mcp(snapshot).encode()
    assert view == snapshot
