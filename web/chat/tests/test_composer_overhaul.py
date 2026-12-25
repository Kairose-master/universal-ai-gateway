"""(속성 ID 없음) LIVE-P640 입력창과 하네스 셸의 마크업, 키 동작, 색 토큰을 확인한다."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATIC = Path(__file__).resolve().parents[1] / "static"
COMPOSER_JS = STATIC / "harness-composer.js"
COMPOSER_CSS = STATIC / "harness-composer.css"
SHELL_JS = STATIC / "harness-shell.js"
SHELL_CSS = STATIC / "harness-shell.css"
PLAZA_TOKENS = ROOT / "web/harness/static/harness-tokens.css"

DARK = {
    "--bg": "#0d0f12",
    "--surface": "#14171c",
    "--surface-2": "#1b1f26",
    "--border": "#2a3039",
    "--text": "#e7e9ee",
    "--muted": "#8e97a6",
    "--accent": "#7aa2f7",
    "--ok": "#3fb950",
    "--wait": "#d6a21a",
    "--deny": "#f2564b",
    "--info": "#58a6ff",
    "--code-bg": "#0a0c0f",
}
LIGHT = {
    "--bg": "#ffffff",
    "--surface": "#f7f7f8",
    "--surface-2": "#ececf0",
    "--border": "#e3e3e8",
    "--text": "#0d0d0f",
    "--muted": "#5f6673",
    "--accent": "#3b5bdb",
    "--ok": "#1a7f37",
    "--wait": "#9a6700",
    "--deny": "#cf222e",
    "--info": "#0969da",
    "--code-bg": "#f3f4f6",
}
_COLOR = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|"
    r"\b(?:rgb|hsl)a?\(|"
    r"(?<![\w-])(?:white|black|red|blue|green|gray|grey|orange|yellow|purple|pink|transparent|currentcolor)(?![\w-])",
    re.I,
)
_DECL = re.compile(r"(--[a-z0-9-]+):\s*([^;]+);")

_NODE = r"""
const assert = require("node:assert/strict");
const api = require(process.env.COMPOSER);

assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 13 }, {}), "send");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: true, isComposing: false, keyCode: 13 }, {}), "newline");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: true, keyCode: 13 }, {}), "ignore");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 229 }, {}), "ignore");
assert.equal(api.composerKeyAction({ key: "ArrowDown", keyCode: 40 }, { paletteOpen: true }), "palette-next");
assert.equal(api.composerKeyAction({ key: "ArrowUp", keyCode: 38 }, { paletteOpen: true }), "palette-prev");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 13 }, { paletteOpen: true }), "palette-run");
assert.equal(api.composerKeyAction({ key: "Escape", keyCode: 27 }, { paletteOpen: true }), "close-palette");
assert.equal(api.composerKeyAction({ key: "ArrowUp", keyCode: 38 }, { paletteOpen: false }), "none");

assert.equal(api.draftRowCount(1, 1), 1);
assert.equal(api.draftRowCount(8, 2), 8);
assert.equal(api.draftRowCount(9, 12), 8);
assert.equal(api.draftRowCount(0, 3), 3);
assert.equal(api.draftRowCount(0, 0), 1);
assert.equal(api.draftRowCount(3.2, 1), 4);
assert.equal(api.draftRowCount(4, 4), api.draftRowCount(4, 4));

const sample = { live: true, model: "demo-model" };
const chrome = api.composerChrome(sample);
assert.deepEqual(chrome, api.composerChrome(sample));
assert.equal(chrome.dataLive, "true");
assert.equal(chrome.liveNoteShown, true);
assert.equal(chrome.liveNote, "실제 AI: 재현 보장 없음");
assert.equal(chrome.modeChip, "모드 실제");
assert.equal(chrome.modelChip, "모델 demo-model");
assert.equal(chrome.fieldMinPx, 52);
assert.equal(chrome.maxLines, 8);
const idle = api.composerChrome({ live: false, model: "  " });
assert.deepEqual(idle, api.composerChrome({ live: false, model: "  " }));
assert.equal(idle.dataLive, "false");
assert.equal(idle.liveNoteShown, false);

const wideInset = api.composerInset(false, 120, 180);
assert.deepEqual(wideInset, { bottom: "", paddingBottom: "" });
assert.deepEqual(wideInset, api.composerInset(false, 120, 180));
const dock = api.composerInset(true, 0, 160);
assert.equal(dock.bottom, "calc(0px + var(--statusbar-h, 28px) + env(safe-area-inset-bottom, 0px))");
assert.equal(dock.paddingBottom, "168px");
assert.deepEqual(dock, api.composerInset(true, 0, 160));
const raised = api.composerInset(true, 240.4, 160);
assert.equal(raised.bottom, "calc(240px + var(--statusbar-h, 28px) + env(safe-area-inset-bottom, 0px))");
assert.equal(raised.paddingBottom, "408px");
assert.equal(api.composerInset(true, -4, 0).paddingBottom, "");
assert.equal(idle.modeChip, "모드 예시");
assert.equal(idle.modelChip, "모델 기록 없음");
assert.equal(idle.liveNote, chrome.liveNote);

function element(tag) {
  return {
    tag,
    _id: "",
    className: "",
    children: [],
    attrs: {},
    text: "",
    hidden: false,
    disabled: false,
    value: "",
    rows: 1,
    parentNode: null,
    get id() { return this._id; },
    set id(value) { this._id = String(value); registry[this._id] = this; },
    set textContent(value) { this.text = String(value); this.children = []; },
    get textContent() {
      return this.children.length ? this.children.map((child) => child.textContent).join("") : this.text;
    },
    get classList() {
      const self = this;
      return {
        add(name) {
          const parts = self.className.split(/\s+/).filter(Boolean);
          if (!parts.includes(name)) parts.push(name);
          self.className = parts.join(" ");
        },
      };
    },
    get firstChild() { return this.children[0] || null; },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    getAttribute(name) { return this.attrs[name]; },
    addEventListener() {},
    append(...kids) {
      for (const kid of kids) {
        if (!kid) continue;
        detach(kid);
        kid.parentNode = this;
        this.children.push(kid);
      }
    },
    insertBefore(kid, ref) {
      detach(kid);
      kid.parentNode = this;
      const index = ref ? this.children.indexOf(ref) : -1;
      if (index < 0) this.children.push(kid);
      else this.children.splice(index, 0, kid);
    },
    querySelector(selector) {
      const all = [];
      for (const child of this.children) visit(child, all);
      return all.find((node) => matches(node, selector)) || null;
    },
  };
}
function detach(kid) {
  if (!kid.parentNode) return;
  const index = kid.parentNode.children.indexOf(kid);
  if (index >= 0) kid.parentNode.children.splice(index, 1);
  kid.parentNode = null;
}
function visit(node, out) {
  out.push(node);
  for (const child of node.children) visit(child, out);
}
function matches(node, selector) {
  if (selector === "button" || selector === "#composer button") return node.tag === "button";
  if (selector.startsWith(".")) return node.className.split(/\s+/).includes(selector.slice(1));
  const chip = selector.match(/^\[data-chip="(.+)"\]$/);
  if (chip) return node.attrs["data-chip"] === chip[1];
  return false;
}
const registry = {};
const draft = element("textarea");
draft.id = "draft";
const button = element("button");
button.id = "send-draft";
button.textContent = "보내기";
const composer = element("div");
composer.id = "composer";
composer.append(draft, button);
const roots = [composer];
global.document = {
  getElementById(id) { return registry[id] || null; },
  createElement: (tag) => element(tag),
  querySelector(selector) {
    for (const root of roots) {
      const all = [];
      visit(root, all);
      const found = all.find((node) => matches(node, selector));
      if (found) return found;
    }
    return null;
  },
};
global.liveSelected = () => false;
global.state = { live: { model: "" } };

function tree(node) {
  return {
    tag: node.tag,
    id: node.id,
    className: node.className,
    attrs: { ...node.attrs },
    hidden: node.hidden,
    text: node.children.length ? "" : node.text,
    children: node.children.map(tree),
  };
}

api.install();
const first = tree(composer);
api.syncNotice();
const second = tree(composer);
assert.deepEqual(first, second);
const meta = composer.querySelector(".composer-meta");
assert.equal(meta.getAttribute("data-live"), "false");
assert.equal(composer.querySelector('[data-chip="mode"]').textContent, "모드 예시");
assert.equal(composer.querySelector('[data-chip="model"]').textContent, "모델 기록 없음");
assert.equal(composer.querySelector(".composer-live-note").textContent, "실제 AI: 재현 보장 없음");
assert.equal(button.getAttribute("aria-label"), "보내기");
assert.ok(button.className.split(/\s+/).includes("send-button"));
assert.equal(button.textContent, "↑");
assert.ok(composer.querySelector(".composer-field"));
const palette = composer.querySelector(".command-palette");
assert.equal(palette.hidden, true);
assert.equal(palette.id, "command-palette");
const names = composer.children.map((child) => child.className);
assert.deepEqual(names, ["command-palette", "composer-field", "composer-meta", "composer-notice"]);

global.liveSelected = () => true;
global.state = { live: { model: "demo-model" } };
api.syncNotice();
const shown = tree(composer);
global.liveSelected = () => true;
global.state = { live: { model: "demo-model" } };
api.syncNotice();
assert.deepEqual(shown, tree(composer));
assert.equal(meta.getAttribute("data-live"), "true");
assert.equal(composer.querySelector('[data-chip="mode"]').textContent, "모드 실제");
assert.equal(composer.querySelector('[data-chip="model"]').textContent, "모델 demo-model");
process.stdout.write("ok");
"""


def _run_node() -> None:
    result = subprocess.run(
        ["node", "-e", _NODE],
        text=True,
        capture_output=True,
        timeout=20,
        env={**os.environ, "COMPOSER": str(COMPOSER_JS)},
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "ok"


def _root_blocks(text: str) -> list[str]:
    blocks = []
    index = 0
    while True:
        found = text.find(":root", index)
        if found < 0:
            break
        brace = text.find("{", found)
        selector = text[found:brace].strip() if brace >= 0 else ""
        if selector not in {":root", ':root[data-theme="dark"]'}:
            index = found + 5
            continue
        depth = 0
        closed = False
        for end in range(brace, len(text)):
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
                if depth == 0:
                    blocks.append(text[found:end + 1])
                    index = end + 1
                    closed = True
                    break
        if not closed:
            break
    return blocks


def _theme_blocks(text: str) -> dict[str, str]:
    found = {}
    for selector in (':root[data-theme="dark"]', ':root[data-theme="light"]'):
        start = text.find(selector)
        assert start >= 0, selector
        brace = text.find("{", start)
        depth = 0
        for end in range(brace, len(text)):
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
                if depth == 0:
                    found[selector] = text[start:end + 1]
                    break
    return found


def _decls(block: str) -> dict[str, str]:
    return {name: value.strip() for name, value in _DECL.findall(block)}


def test_live_p640_markup() -> None:
    """LIVE-P640 입력 칸, 명령 목록, 모드 칩, 하단 고정 마크업."""
    css = COMPOSER_CSS.read_text(encoding="utf-8")
    shell = SHELL_CSS.read_text(encoding="utf-8")
    assert "min-height: 52px" in css
    assert "border-radius: 50%" in css
    assert "max-height: calc(1.6em * 8)" in css
    assert "font-family: var(--font-mono)" in css
    assert ".command-palette" in css
    assert ".command-option.is-active" in css
    assert "background: var(--text)" in css
    assert "color: var(--bg)" in css
    assert '.composer-meta[data-live="true"] .composer-live-note' in css
    assert "env(safe-area-inset-bottom, 0px)" in css
    assert "env(safe-area-inset-bottom, 0px)" in shell
    assert "position: fixed" in css
    assert "position: fixed" in shell
    widths = [int(item) for item in re.findall(r"max-width:\s*(\d+)px", css)]
    assert widths and min(widths) >= 390
    _run_node()


def test_live_p640_keys() -> None:
    """LIVE-P640 키 동작, 8줄 높이, data-live 순수 함수와 같은 입력의 반복."""
    _run_node()


def test_live_p640_colors() -> None:
    """LIVE-P640 규격 토큰과 컴포넌트 색 하드코딩 0건, 셸 :root 유지."""
    composer = COMPOSER_CSS.read_text(encoding="utf-8")
    shell = SHELL_CSS.read_text(encoding="utf-8")
    themes = _theme_blocks(composer)
    assert _decls(themes[':root[data-theme="dark"]']) == DARK
    assert _decls(themes[':root[data-theme="light"]']) == LIGHT
    stripped = composer
    for block in themes.values():
        stripped = stripped.replace(block, "")
    assert _COLOR.findall(stripped) == []
    assert _COLOR.findall(shell) == []
    assert _root_blocks(shell) == _root_blocks(PLAZA_TOKENS.read_text(encoding="utf-8"))
    for path in (COMPOSER_JS, COMPOSER_CSS, SHELL_JS, SHELL_CSS):
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "fetch(" not in text
    script = COMPOSER_JS.read_text(encoding="utf-8")
    assert script.count("requestSubmit(") == 1
    assert "실제 AI: 재현 보장 없음" in script
