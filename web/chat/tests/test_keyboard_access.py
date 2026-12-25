"""Static keyboard accessibility contracts for the chat interface."""

import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

CHAT = Path(__file__).resolve().parents[1]
STATIC = CHAT / "static"


class Controls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self.named = []
        self.control = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag in {"button", "label", "textarea", "select", "a"}:
            self.control = (tag, attrs, [])

    def handle_data(self, data):
        if self.control:
            self.control[2].append(data)

    def handle_endtag(self, tag):
        if self.control and self.control[0] == tag:
            self.named.append(self.control)
            self.control = None


def test_kbd_01_static_controls_have_accessible_names():
    page = Controls()
    page.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    labels = {
        attrs.get("for")
        for tag, attrs, content in page.named
        if tag == "label" and "".join(content).strip()
    }
    for tag, attrs, content in page.named:
        if tag == "label":
            continue
        assert (
            attrs.get("aria-label", "").strip()
            or attrs.get("id") in labels
            or (tag in {"button", "a"} and "".join(content).strip())
        ), (tag, attrs)


def test_kbd_02_dynamic_controls_have_accessible_names():
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    a11y = (STATIC / "a11y.js").read_text(encoding="utf-8")
    conversation_list = (STATIC / "conversation_list.js").read_text(encoding="utf-8")
    server = (CHAT / "server.py").read_text(encoding="utf-8")
    sources = "\n".join(path.read_text(encoding="utf-8") for path in STATIC.glob("*.js"))
    assert sources.count('document.createElement("button")') >= 2
    assert 'button.textContent = id;' in app
    assert 'title.textContent = row.title;' in conversation_list
    assert 'button.append(title);' in conversation_list
    assert 'button.textContent = "세션 보기";' in a11y
    assert 'button.setAttribute("aria-label", `' in a11y
    # LIVE-P87 app.js is served with the radio renderer appended.
    assert 'body += _ASSISTANT_SWITCH_JS' in server
    assert 'input.type = "radio";' in server
    assert 'label.append(input, " " + row.id);' in server
    assert 'li.append(label, role);' in server


def test_kbd_03_tab_order_and_visible_focus():
    page = Controls()
    page.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    for _, attrs in page.elements:
        if "tabindex" in attrs:
            assert int(attrs["tabindex"]) <= 0
    sources = [*STATIC.glob("*.js"), CHAT / "server.py"]
    for source in sources:
        assert not re.search(r'\btabindex["\x27]?\s*(?:=|,)\s*["\x27]?\+?0*[1-9]',
                             source.read_text(encoding="utf-8"), re.IGNORECASE), source
    styles = (STATIC / "a11y.css").read_text(encoding="utf-8")
    assert re.search(r"button, input, textarea\):focus-visible\s*\{[^}]*outline:\s*2px solid", styles)
    assert ("link", {"rel": "stylesheet", "href": "/static/a11y.css"}) in page.elements
    assert ("script", {"src": "/static/a11y.js", "defer": None}) in page.elements


# Q463 좁은 화면에서 닫힌 서랍의 '새 대화' 사본이 보조기술·자동화에 노출되지 않는다.
_DRAWER_STATES = """
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(0, "utf8");

class Element {
  constructor(id) { this.id = id; this.attrs = {}; this.inert = false; this.listeners = {}; this.open = false; }
  get classList() { return { contains: (name) => name === "open" && this.open }; }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  removeAttribute(name) { delete this.attrs[name]; }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  focus() {}
}

function run(narrow, openId) {
  const nodes = {};
  const get = (id) => (nodes[id] ??= new Element(id));
  if (openId) get(openId).open = true;
  const context = vm.createContext({
    matchMedia: () => ({ matches: narrow, addEventListener: () => {} }),
    closeDrawers: () => {},
    document: {
      querySelector: (selector) => get(selector.replace(/^[#.]/, "")),
      getElementById: get,
      addEventListener: () => {},
      activeElement: null,
    },
  });
  vm.runInContext(source, context);
  const sidebar = get("sidebar");
  return { inert: sidebar.inert, ariaHidden: sidebar.attrs["aria-hidden"] ?? null };
}

process.stdout.write(JSON.stringify({
  desktop: run(false, null),
  narrowClosed: run(true, null),
  narrowOpen: run(true, "sidebar"),
}));
"""


def test_q463_new_chat_item_is_exposed_exactly_once():
    page = Controls()
    page.feed((STATIC / "index.html").read_text(encoding="utf-8"))
    new_chat = [
        attrs for tag, attrs, content in page.named
        if "".join(content).strip() == "새 대화"
    ]
    assert len(new_chat) == 1, new_chat
    assert new_chat[0].get("id") == "new-chat"

    result = subprocess.run(
        ["node", "-e", _DRAWER_STATES],
        input=(STATIC / "a11y.js").read_text(encoding="utf-8"),
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    states = json.loads(result.stdout)
    # 넓은 화면과 열린 서랍에서는 그 하나가 그대로 노출된다.
    assert states["desktop"] == {"inert": False, "ariaHidden": None}
    assert states["narrowOpen"] == {"inert": False, "ariaHidden": None}
    # 닫힌 서랍 안의 사본은 inert와 aria-hidden으로 함께 숨는다.
    assert states["narrowClosed"] == {"inert": True, "ariaHidden": "true"}

    css = (STATIC / "app.css").read_text(encoding="utf-8")
    narrow = css.split("@media (max-width: 860px)", 1)[1].split("@media", 1)[0]
    closed = re.search(r"\n  \.sidebar, \.panel \{([^}]*)\}", narrow).group(1)
    opened = re.search(r"\n  \.sidebar\.open, \.panel\.open \{([^}]*)\}", narrow).group(1)
    assert "visibility: hidden;" in closed
    assert "visibility: visible;" in opened
