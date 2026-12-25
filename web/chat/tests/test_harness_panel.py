"""LIVE-P583 세션 탭의 입력 보존, 재현성, 조회 전용 마크업을 검사한다."""

import json
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
NODE = shutil.which("node")

_RENDER = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const escape = (text) => String(text).replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");

class Element {
  children = [];
  attrs = {};
  events = {};
  dataset = {};
  textContent = "";
  className = "";
  classList = {
    add: (...names) => { this.className = [this.className, ...names].filter(Boolean).join(" "); },
    contains: (name) => this.className.split(" ").includes(name),
  };

  constructor(tag) { this.tag = tag; }
  get childElementCount() { return this.children.length; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(node) { this.children.unshift(node); }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute(name, value) { this.attrs[name] = value; }
  addEventListener(name, handler) { this.events[name] = handler; }
  focus() { document.activeElement = this; }
  closest(selector) {
    return selector === "[data-audit-message]" && this.dataset.auditMessage ? this : null;
  }
  querySelectorAll(selector) {
    assert.equal(selector, "[data-audit-message]");
    return this.children.flatMap((child) => [
      ...(child.dataset.auditMessage ? [child] : []), ...child.querySelectorAll(selector),
    ]);
  }
  get outerHTML() {
    const attrs = { ...this.attrs };
    for (const key of ["id", "className", "href", "type", "tabIndex", "title"]) {
      if (this[key] !== undefined && this[key] !== "") {
        attrs[{ className: "class", tabIndex: "tabindex" }[key] || key] = this[key];
      }
    }
    if (this.hidden) attrs.hidden = "";
    for (const [name, value] of Object.entries(this.dataset)) {
      attrs["data-" + name.replace(/[A-Z]/g, (c) => "-" + c.toLowerCase())] = value;
    }
    const attributes = Object.entries(attrs).map(([key, value]) => ` ${key}="${escape(value)}"`).join("");
    return `<${this.tag}${attributes}>${escape(this.textContent)}` +
      this.children.map((child) => child.outerHTML).join("") + `</${this.tag}>`;
  }
}

const document = {
  createElement: (tag) => new Element(tag),
  documentElement: new Element("html"),
  querySelector: () => new Element("div"),
  addEventListener() {},
};
const location = { search: input.replay ? "?scenario=M9" : "" };
const window = { location, setTimeout() {} };
const requested = [];
const context = vm.createContext({
  document, window, URLSearchParams, localStorage: { getItem: () => "light" },
  fetch: async (path) => {
    requested.push(path);
    const data = path === "/api/mesh/state" ? input.replay : input.live;
    return { ok: Boolean(data), json: async () => data };
  },
});
for (const file of ["app.js", "verdict.js", "harness-panel.js"]) {
  vm.runInContext(fs.readFileSync(process.argv[1] + "/" + file, "utf8"), context);
}
context.input = input;
vm.runInContext(`
  const chosen = [];
  selectMessage = (id) => { chosen.push(id); renderPanel(input.cursor, input.screen); };
  renderPanel(input.cursor, input.screen);
`, context);

setImmediate(() => {
  const root = vm.runInContext("els.panelBody", context);
  const [bar, status, plaza, audit] = root.children;
  const [statusTab, plazaTab, auditTab] = bar.children;
  assert.equal(statusTab.attrs["aria-selected"], "true");
  assert.equal(status.hidden, false);
  assert.equal(plaza.hidden, true);
  const first = root.outerHTML;
  vm.runInContext("renderPanel(input.cursor, input.screen)", context);
  assert.equal(root.outerHTML, first);

  const key = (node, name) => node.events.keydown({ key: name, preventDefault() {} });
  key(bar, "ArrowRight");
  assert.equal(document.activeElement, plazaTab);
  assert.equal(plaza.hidden, false);
  key(bar, "End");
  assert.equal(document.activeElement, auditTab);
  assert.equal(audit.hidden, false);
  const linked = audit.querySelectorAll("[data-audit-message]");
  assert.equal(linked.length, 3);
  linked[0].focus();
  key(linked[0], "Enter");
  assert.equal(document.activeElement.dataset.auditMessage, "W:2");
  assert.equal(vm.runInContext("chosen[0]", context), "W:2");
  assert.equal(auditTab.attrs["aria-selected"], "true");
  assert.equal(audit.hidden, false);
  key(bar, "ArrowRight");
  assert.equal(document.activeElement, statusTab);
  assert.equal(root.outerHTML, first);
  process.stdout.write(JSON.stringify({ html: first, requested }));
});
"""


class PanelMarkup(HTMLParser):
    def __init__(self, markup: str) -> None:
        super().__init__()
        self.nodes = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


@pytest.mark.skipif(NODE is None, reason="node가 없다")
@pytest.mark.parametrize("mode", ["pending", "clear", "three-owners", "m9"])
def test_live_p583_panel_markup(mode):
    """LIVE-P583 각 입력에서 탭 마크업과 판정·등급·해시를 검사한다."""
    hashes = ["sha256:AbC01234FFFF", "sha256:DeF56789EEEE", "sha256:AA00bB11DDDD"]
    rows = [
        {"seq": i, "record_hash": record_hash, "decision": decision,
         "tool": "gw.<opaque>" if i != 1 else None}
        for i, (record_hash, decision) in enumerate(zip(hashes, ["allow", "pending", "deny"]))
    ]
    actor = {"actor_id": "owner-A", "labels": {"conf": "L1_custom"}, "taint": {"integ": "HIGH"}}
    pending = [{"tool": "gw.sample", "risk_tier": "T2", "actor_id": "owner-A"}] if mode == "pending" else []
    cursor = {
        "actors": [actor], "audit": rows, "audit_count": 13, "marking": "0x000A",
        "pending_t2": pending, "memory": {"entries": [{"key": "<input>", "value": "REVOKED"}]},
    }
    screen = {
        "roots": [{"key": "audit_root", "label": "audit_root", "value": "sha256:0011223344556677aabb"}],
        "checks": {"chains_ok": False},
        "messages": [{"id": f"W:{i}", "cursor": {"audit": rows[:i + 1]}} for i in range(3)],
    }
    live = None
    if mode == "three-owners":
        live = {
            "nodes": [
                {"owner": "owner-A", "label": "L3_as_returned", "adapter": "omp<&", "confirmation": "pending"},
                {"owner": "owner-B", "label": "L1_TEAM"},
                {"owner": "owner-C", "confirmation": "complete"},
            ],
            "taint": {"owner-C": {"conf": "L2_ACQUAINTANCE"}},
            "checks": {"chains_ok": True},
        }
    replay = None
    if mode == "m9":
        replay = json.loads((ROOT / "web/mesh/fixtures/m9-state.json").read_text())
    args = {
        "cursor": cursor, "screen": screen, "live": live, "replay": replay,
    }
    result = subprocess.run(
        [NODE, "-e", _RENDER, str(ROOT / "web/chat/static")],
        input=json.dumps(args), text=True, capture_output=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
    rendered = json.loads(result.stdout)
    html = rendered["html"]
    assert rendered["requested"] == (["/api/mesh/state", "/api/live-state"] if replay else ["/api/live-state"])
    assert "0x000A" in html and ">13<" in html
    assert "BLP L1_custom" in html and "오염 HIGH" in html
    assert "Biba -" not in html and "None" not in html
    assert "audit_root 0011223344556677</summary>" in html
    assert "sha256:0011223344556677aabb" in html
    for value in ("✓ 허용", "⏳ 확인 대기", "✕ 거부", "체인 ✕ 확인 필요"):
        assert value in html
    for record_hash in hashes:
        assert f">{record_hash[7:15]}</span>" in html
    assert ("대기 1</span>" in html) == bool(pending)
    assert "gw.&lt;opaque&gt;" in html and "&lt;input&gt;" in html
    plaza = html.split('id="harness-content-plaza"', 1)[1].split('id="harness-content-audit"', 1)[0]
    if live or replay:
        assert all(f"<h4>{owner}</h4>" in plaza for owner in ("owner-A", "owner-B", "owner-C"))
        assert "BLP L1_custom" not in plaza
        assert "✓ 완료" in plaza and "체인 ✓ 정상" in plaza
    else:
        assert "<h4>owner-A</h4>" in plaza and "BLP L1_custom" in plaza
        assert "owner-B" not in plaza and "체인" not in plaza and "✓ 완료" not in plaza
    if live:
        assert all(value in plaza for value in ("omp&lt;&amp;", "L3_as_returned", "⏳ 확인 대기", "오염 L2_ACQUAINTANCE"))
        assert 'owner-B</h4><span class="harness-panel-chip">BLP L1_TEAM</span></li>' in plaza

    nodes = PanelMarkup(html).nodes
    assert [attrs["href"] for _, attrs in nodes if "href" in attrs] == ["/mesh/"]
    assert [attrs.get("role") for tag, attrs in nodes if tag == "button"] == ["tab"] * 3
    assert all(tag not in {"form", "script", "input", "textarea", "select"} for tag, _ in nodes)
    assert all(not name.startswith("on") and name not in {"action", "formaction", "src"}
               for _, attrs in nodes for name in attrs)
