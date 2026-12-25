"""LIVE-P632 채팅 셸과 같은 출처 광장의 연결 계약."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path

from mesh.scenarios.m9_plaza import verify_nodes
from web.harness.api import RunStore, handle

STATIC = Path(__file__).resolve().parents[1] / "static"


class ShellPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self.navigation = []
        self.in_navigation = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == "nav" and attrs.get("id") == "shell-nav":
            self.in_navigation = True
        if self.in_navigation and tag in {"button", "a"}:
            self.navigation.append((tag, attrs.get("aria-label"), attrs.get("href")))

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_navigation = False


def test_live_p632_shell_markup():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    page = ShellPage()
    page.feed(html)
    by_id = {attrs["id"]: (tag, attrs) for tag, attrs in page.elements if "id" in attrs}
    assert {"sidebar", "backdrop", "open-sidebar", "new-chat", "conv-list", "draft", "theme"} <= by_id.keys()
    assert by_id["statusbar"][0] == "footer"
    assert page.navigation == [
        ("button", "대화", None),
        ("a", "광장", "/plaza/"),
        ("a", "감사", "/plaza/#audit"),
    ]
    assert by_id["panel-plaza-link"][1]["href"] == "/plaza/"
    scripts = [attrs["src"] for tag, attrs in page.elements if tag == "script"]
    assert scripts[0] == "/static/theme.js"
    assert "/static/shell.js" in scripts
    for tag, attrs in page.elements:
        assert tag != "form"
        assert not {"action", "formaction", "target", "srcset"} & attrs.keys()
        assert attrs.get("type") != "submit"
        assert all(not name.startswith("on") for name in attrs)
        for name in {"src", "href"} & attrs.keys():
            assert re.fullmatch(r"/(?!/)[\w./#-]*", attrs[name])

    theme = (STATIC / "theme.js").read_text(encoding="utf-8")
    assert 'const key = "kg-theme"' in theme
    assert "localStorage.getItem(key)" in theme
    assert "localStorage.setItem(key, selected)" in theme
    assert "prefers-color-scheme" in theme
    for filename in ("theme.js", "shell.js", "app.css", "mobile.css", "m1.css"):
        source = (STATIC / filename).read_text(encoding="utf-8")
        assert not re.search(r"""(?i)\b[a-z][a-z0-9+.-]*://|["'`]//""", source)


def test_live_p632_plaza_seed_42_audit_roots_match(tmp_path):
    results = []
    for attempt in ("first", "second"):
        store = RunStore(tmp_path / attempt)
        try:
            def request(method, path, payload=None):
                body = b"" if payload is None else json.dumps(payload).encode()
                status, _, response = handle(method, path, body, store)
                assert status == 200
                return response

            assert b'id="audit"' in request("GET", "/plaza/")
            state = json.loads(request("GET", "/plaza/api/state"))
            assert state["seed"] == 42
            for owner, adapter in zip(state["owners"], ("gemini", "mcp", "openai"), strict=True):
                request("POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})
            for _ in state["steps"]:
                if state["done"]:
                    break
                current = next(step for step in state["steps"] if step["n"] == state["next"])
                owner = current["confirm_by"]
                update = request("POST", "/plaza/api/confirm", {"owner": owner}) if owner else request(
                    "POST", "/plaza/api/advance",
                )
                state = json.loads(update)["state"]
            assert state["done"]
            verified = verify_nodes(store._run.audit_dir())
            assert verified["ok"]
            roots = {node: data["audit_root"] for node, data in verified["nodes"].items()}
            assert roots
            audit = request("GET", "/plaza/api/audit")
            assert json.loads(audit)["summary"]["ok"]
            results.append((roots, audit))
        finally:
            store._run.close()

    assert results[0] == results[1]
