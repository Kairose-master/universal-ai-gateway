"""LIVE-P580 대화 셸의 DOM과 상태 표시줄 재현성을 확인한다."""

import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


class ShellMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_live_p580_shell_markup():
    page = ShellMarkup()
    page.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
    baseline = """
        app sidebar close-sidebar new-chat conv-label conv-list assistant-label
        assistant-list backdrop open-sidebar open-panel thread-title thread-meta
        thread-roots theme toggle-panel workflow-tabs messages empty-state chat-error
        demo-error composer draft panel close-panel show-end panel-body
    """
    assert set(baseline.split()) <= set(ids)
    assert len(ids) == len(set(ids))
    assert ("footer", {
        "id": "statusbar", "class": "statusbar", "aria-label": "상태 표시줄",
    }) in page.tags

    styles = [attrs["href"] for tag, attrs in page.tags if tag == "link"]
    scripts = [attrs.get("src") for tag, attrs in page.tags if tag == "script"]
    css_start = styles.index("/static/app.css") + 1
    js_start = scripts.index("/static/app.js") + 1
    assert styles[css_start:css_start + 5] == [
        f"/static/harness-{name}.css" for name in ("shell", "stream", "verdict", "panel", "composer")
    ]
    assert scripts[js_start:js_start + 4] == [
        f"/static/harness-{name}.js" for name in ("shell", "stream", "panel", "composer")
    ]
    assert scripts[0] == "/static/theme.js"
    for tag, attrs in page.tags:
        assert tag != "form"
        assert attrs.get("type") != "submit"
        assert not {"action", "formaction"} & attrs.keys()
        assert not any(name.startswith("on") for name in attrs)
        if tag == "script":
            assert attrs.get("src")
            if attrs["src"] == "/static/theme.js":
                assert "defer" not in attrs and "async" not in attrs and "nomodule" not in attrs
            else:
                assert "defer" in attrs
        for name in ("href", "src"):
            if name in attrs:
                assert attrs[name].startswith("/") and not attrs[name].startswith("//")


_STATUS = r"""
const fs = require("node:fs");
const vm = require("node:vm");
const detail = JSON.parse(fs.readFileSync(0, "utf8"));
const nodes = new Map();
const listeners = new Map();
const element = (tag) => ({
  textContent: "", className: "", children: [],
  addEventListener() {},
  replaceChildren(...children) { this.children = children; },
  get markup() {
    const text = this.textContent.replaceAll("&", "&amp;").replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
    const classAttr = this.className ? ` class="${this.className}"` : "";
    return `<${tag}${classAttr}>${text}${this.children.map((node) => node.markup).join("")}</${tag}>`;
  },
});
const context = vm.createContext({
  document: {
    createElement: element,
    getElementById(id) {
      if (!nodes.has(id)) nodes.set(id, element(id === "statusbar" ? "footer" : "span"));
      return nodes.get(id);
    },
    addEventListener(name, fn) { listeners.set(name, fn); },
  },
  renderAssistants() {},
  renderExampleMessages() {},
  sendDraft() {},
  els: { assistantList: element("ul"), draft: element("textarea") },
  matchMedia: () => ({ matches: false }),
});
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), context);

function render(input) {
  listeners.get("gw:view")({ detail: input });
  return nodes.get("statusbar").markup;
}

const first = render(detail);
const empty = render({ ...detail, assistantId: null, example: null, counts: null, auditRoot: null, maxTaint: null });
const second = render(detail);
process.stdout.write(JSON.stringify({ first, empty, second }));
"""


def test_live_p580_status_reproducible_and_preserves_values():
    detail = {
        "scenarioId": None,
        "assistantId": "<비서>",
        "assistantRole": None,
        "example": False,
        "counts": {"allow": 17, "pending": None, "deny": 0},
        "auditRoot": "sha256:aBcD012389abcdef",
        "flowAuditRoot": None,
        "maxTaint": "L3",
        "seed": None,
        "messageCount": 2,
    }
    result = subprocess.run(
        ["node", "-e", _STATUS, str(STATIC / "harness-shell.js")],
        input=json.dumps(detail),
        text=True,
        capture_output=True,
        check=True,
        timeout=10,
    )
    markup = json.loads(result.stdout)
    assert markup["first"] == markup["second"]
    assert markup["empty"] == '<footer><span class="statusbar-mark">π</span></footer>'
    assert "<span>&lt;비서&gt; · 실제</span>" in markup["first"]
    assert "<span>허용 17 · 거부 0</span>" in markup["first"]
    assert "<span>감사 체인 aBcD0123</span>" in markup["first"]
    assert "<span>오염 최고 L3</span>" in markup["first"]
    assert all(label not in markup["first"] for label in ("대기", "seed", "null", "undefined"))
