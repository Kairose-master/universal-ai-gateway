"""LIVE-P584 입력창, 빈 화면, 명령 목록, 대화 목록."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
COMPOSER = STATIC / "harness-composer.js"

_NODE = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const api = require(process.env.COMPOSER);
const emptySrc = fs.readFileSync(process.env.EMPTY, "utf8");
const listSrc = fs.readFileSync(process.env.LIST, "utf8");

assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 13 }, {}), "send");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: true, isComposing: false, keyCode: 13 }, {}), "newline");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: true, keyCode: 13 }, {}), "ignore");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 229 }, {}), "ignore");
assert.equal(api.composerKeyAction({ key: "Process", shiftKey: false, isComposing: false, keyCode: 229 }, {}), "ignore");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: true, keyCode: 229 }, { paletteOpen: true }), "ignore");
assert.equal(api.composerKeyAction({ key: "Enter", shiftKey: false, isComposing: false, keyCode: 13 }, { paletteOpen: true }), "palette-run");
assert.equal(api.composerKeyAction({ key: "ArrowDown", keyCode: 40 }, { paletteOpen: true }), "palette-next");
assert.equal(api.composerKeyAction({ key: "Escape", keyCode: 27 }, { paletteOpen: true }), "close-palette");

assert.equal(api.sendEnabled(""), false);
assert.equal(api.sendEnabled(" \n "), false);
assert.equal(api.sendEnabled("안녕"), true);

const off = { scenarios: [], assistants: [{ id: "openai", role: "로컬 예시" }], plaza: false, audit: false, exportReady: false };
const closed = api.paletteItems("/", off);
assert.deepEqual(closed.map((item) => item.command), ["/시나리오", "/비서", "/광장", "/감사", "/내보내기"]);
assert.equal(closed.find((item) => item.command === "/광장").disabled, true);
assert.equal(closed.find((item) => item.command === "/광장").detail, "사용할 수 없음");
assert.equal(closed.find((item) => item.command === "/감사").disabled, true);
assert.equal(closed.find((item) => item.command === "/내보내기").disabled, true);
const openPlaza = api.paletteItems("/", { ...off, plaza: true, audit: true, exportReady: true });
assert.equal(openPlaza.find((item) => item.command === "/광장").disabled, false);
assert.equal(openPlaza.find((item) => item.command === "/감사").disabled, false);
assert.equal(openPlaza.find((item) => item.command === "/내보내기").disabled, false);
assert.deepEqual(api.paletteItems("안녕", off), []);
assert.equal(api.paletteItems("/광", off).length, 1);
assert.equal(api.paletteItems("/광", off)[0].command, "/광장");

const named = [
  { id: "W1", scenario: "W1", title: "W1 · 알파", group: "workflow" },
  { id: "W2", scenario: "W2", title: "W2 · 베타", group: "workflow" },
  { id: "S1", scenario: "S1", title: "S1 · 감마" },
  { id: "ex-1", scenario: null, title: "내 메모", example: true },
];
const missingTitle = [{ id: "W1", scenario: "W1", title: "  " }, { id: "M1", scenario: "M1", title: "" }];
assert.deepEqual(api.suggestChips(named).map((chip) => chip.title), ["W1 · 알파", "W2 · 베타"]);
assert.deepEqual(api.suggestChips(missingTitle), []);
assert.deepEqual(api.suggestChips([]), []);
assert.equal(api.suggestChips([{ id: "M1", scenario: "M1", title: "M1 이름" }])[0].title, "M1 이름");
const sub = api.paletteItems("/시나리오", { ...off, scenarios: named });
assert.equal(sub.find((item) => item.scenarioId === "W1").disabled, false);
assert.equal(sub.find((item) => item.scenarioId === "W1").label, "W1 · 알파");
assert.equal(sub.find((item) => item.scenarioId === "M1").disabled, true);
assert.equal(api.noticeFor(false), "예시 응답입니다. 서명은 오너 CLI가 합니다.");
assert.equal(api.noticeFor(true), "실제 비서 응답입니다. 서명은 오너 CLI가 합니다.");

assert.equal(api.emptyStateLines(named), api.emptyStateLines(named));
assert.equal(api.conversationLines(named, "W1", ""), api.conversationLines(named, "W1", ""));
assert.equal(api.conversationLines(named, "W2", "베타"), api.conversationLines(named, "W2", "베타"));
assert.ok(api.conversationLines(named, "W1", "").includes("group:재생 워크플로"));
assert.ok(api.conversationLines(named, "ex-1", "").includes("group:내 대화"));
assert.ok(api.conversationLines(named, "W1", "").includes("row:W1:W1 · 알파:current"));

function makeDocument() {
  function node(tag) {
    return {
      tag,
      children: [],
      attrs: {},
      className: "",
      hidden: false,
      dataset: {},
      text: "",
      parentNode: null,
      set textContent(value) { this.text = String(value); this.children = []; },
      get textContent() {
        return this.children.length ? this.children.map((child) => child.textContent).join("") : this.text;
      },
      append(...kids) {
        for (const kid of kids) {
          if (!kid) continue;
          kid.parentNode = this;
          this.children.push(kid);
        }
      },
      insertBefore(kid, ref) {
        kid.parentNode = this;
        const index = this.children.indexOf(ref);
        if (index < 0) this.children.push(kid);
        else this.children.splice(index, 0, kid);
      },
      replaceChildren(...kids) {
        this.children = [];
        for (const kid of kids) {
          if (kid && kid.tag === "#fragment") this.append(...kid.children);
          else this.append(kid);
        }
      },
      setAttribute(name, value) { this.attrs[name] = String(value); },
      addEventListener() {},
      querySelector(selector) { return query(this, selector); },
      get classList() {
        return { add: (name) => { this.className = (this.className + " " + name).trim(); } };
      },
    };
  }
  function query(root, selector) {
    const all = walk(root);
    if (selector === "[data-empty-state]") return all.find((item) => item.attrs["data-empty-state"] !== undefined) || null;
    if (selector === "[data-empty-state-scenarios]") return all.find((item) => item.attrs["data-empty-state-scenarios"] !== undefined) || null;
    if (selector === "[data-empty-state-guide]") return all.find((item) => item.attrs["data-empty-state-guide"] !== undefined) || null;
    if (selector === "p:not([data-empty-state-guide])") {
      return all.find((item) => item.tag === "p" && item.attrs["data-empty-state-guide"] === undefined) || null;
    }
    return null;
  }
  function walk(root) {
    const out = [];
    (function visit(item) {
      out.push(item);
      for (const child of item.children) visit(child);
    })(root);
    return out;
  }
  function sectionTemplate() {
    const section = node("section");
    section.attrs["data-empty-state"] = "";
    const stock = node("p");
    stock.textContent = "아직 대화가 없습니다.";
    const guide = node("p");
    guide.attrs["data-empty-state-guide"] = "";
    guide.textContent = "시나리오를 선택해 대화를 시작하세요.";
    const choices = node("div");
    choices.attrs["data-empty-state-scenarios"] = "";
    section.append(stock, guide, choices);
    const fragment = node("#fragment");
    fragment.append(section);
    return fragment;
  }
  const messages = node("div");
  const template = { content: { cloneNode() { return sectionTemplate(); } } };
  return {
    messages,
    document: {
      createElement: (tag) => node(tag),
      querySelector(selector) {
        if (selector === "#empty-state") return template;
        return null;
      },
    },
  };
}

function serializeEmpty(messages) {
  function visit(item) {
    return {
      tag: item.tag,
      className: item.className,
      hidden: item.hidden,
      text: item.children.length ? "" : item.text,
      type: item.type || "",
      children: item.children.map(visit),
    };
  }
  return JSON.stringify(visit(messages));
}

function renderEmpty(rows) {
  const dom = makeDocument();
  const context = vm.createContext({
    document: dom.document,
    state: { workflows: [], conversations: rows, exampleId: null },
    els: { messages: dom.messages, draft: { value: "", focus() {} } },
    openScenario() {},
    liveSelected: () => false,
    TRY_LINES: [],
    globalThis: {},
  });
  context.globalThis = context;
  vm.runInContext(emptySrc, context);
  vm.runInContext("renderEmptyState()", context);
  return serializeEmpty(dom.messages);
}

const firstEmpty = renderEmpty(named);
const secondEmpty = renderEmpty(named);
assert.equal(firstEmpty, secondEmpty);
assert.equal(renderEmpty(missingTitle), renderEmpty(missingTitle));
assert.ok(firstEmpty.includes("무엇을 할까요?"));
assert.ok(firstEmpty.includes("W1 · 알파"));
assert.ok(firstEmpty.includes("W2 · 베타"));
assert.ok(!renderEmpty(missingTitle).includes("suggest-chip") || !renderEmpty(missingTitle).includes("W1"));

function renderList(rows, currentId) {
  const snapshots = [];
  function node(tag) {
    return {
      tag,
      children: [],
      attrs: {},
      dataset: {},
      className: "",
      type: "",
      text: "",
      parentNode: null,
      set textContent(value) { this.text = String(value); },
      get textContent() { return this.text; },
      append(...kids) { for (const kid of kids) { if (kid) this.children.push(kid); } },
      replaceChildren() { this.children = []; },
      setAttribute(name, value) { this.attrs[name] = String(value); },
      addEventListener() {},
    };
  }
  const list = node("ul");
  const context = vm.createContext({
    document: { createElement: (tag) => node(tag), head: undefined, body: undefined },
    state: { conversations: rows, exampleId: null, screen: null },
    renderConversations() {},
  });
  vm.runInContext(listSrc, context);
  vm.runInContext(`
    renderConversationList(list, rows, currentId, {
      openScenario() {},
      openExample() {},
      badge() { return null; },
      exampleGroup: "내 대화",
    });
  `, context, { list, rows, currentId });
  // vm.runInContext does not take a third sandbox merge that way.
  return list;
}

process.stdout.write("ok");
"""

# The list renderer is checked with an explicit context assignment below.
_LIST = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const listSrc = fs.readFileSync(process.env.LIST, "utf8");
const rows = [
  { id: "W1", scenario: "W1", title: "W1 · 알파", group: "workflow" },
  { id: "S1", scenario: "S1", title: "S1 · 감마" },
  { id: "ex-1", scenario: null, title: "내 메모", example: true },
];

function draw(currentId) {
  function node(tag) {
    return {
      tag,
      children: [],
      attrs: {},
      dataset: {},
      className: "",
      type: "",
      text: "",
      set textContent(value) { this.text = String(value); },
      get textContent() { return this.text; },
      append(...kids) { for (const kid of kids) { if (kid) this.children.push(kid); } },
      replaceChildren() { this.children = []; },
      setAttribute(name, value) { this.attrs[name] = String(value); },
      addEventListener(name, fn) { this[name] = fn; },
    };
  }
  const list = node("ul");
  const context = vm.createContext({
    document: { createElement: (tag) => node(tag) },
    list,
    rows,
    currentId,
  });
  vm.runInContext(listSrc, context);
  vm.runInContext(`
    renderConversationList(list, rows, currentId, {
      openScenario() {},
      openExample() {},
      badge() { return null; },
      exampleGroup: "내 대화",
    });
  `, context);
  return JSON.stringify(list.children.map((item) => ({
    tag: item.tag,
    text: item.text,
    className: item.className,
    button: item.children[0] && {
      type: item.children[0].type,
      current: item.children[0].attrs["aria-current"] || "",
      id: item.children[0].dataset.id,
      title: item.children[0].children[0] && item.children[0].children[0].text,
      titleChildren: item.children[0].children[0] ? item.children[0].children[0].children.length : 0,
      marks: item.children[0].children.slice(1).map((child) => child.text),
    },
  })));
}

const once = draw("W1");
assert.equal(once, draw("W1"));
assert.equal(draw("S1"), draw("S1"));
const parsed = JSON.parse(once);
assert.equal(parsed[0].text, "재생 워크플로");
assert.equal(parsed[1].button.title, "W1 · 알파");
assert.equal(parsed[1].button.current, "true");
assert.equal(parsed[1].button.titleChildren, 0);
assert.deepEqual(parsed[1].button.marks, ["현재"]);
assert.equal(parsed[2].text, "공식 시나리오");
assert.equal(parsed[4].text, "내 대화");
process.stdout.write("ok");
"""


def _run_node(source: str) -> None:
    env = os.environ.copy()
    env["COMPOSER"] = str(COMPOSER)
    env["EMPTY"] = str(STATIC / "empty_state.js")
    env["LIST"] = str(STATIC / "conversation_list.js")
    result = subprocess.run(
        ["node", "-e", source],
        text=True,
        capture_output=True,
        timeout=20,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "ok"


def test_live_p584_composer_keys() -> None:
    """LIVE-P584 Enter, Shift+Enter, 한글 조합 중 Enter."""
    _run_node(_NODE)


def test_live_p584_send_disabled_when_empty() -> None:
    """LIVE-P584 빈 입력은 전송하지 않는다."""
    _run_node(_NODE)


def test_live_p584_slash_commands() -> None:
    """LIVE-P584 `/` 명령 목록과 광장 탭이 없을 때의 비활성."""
    _run_node(_NODE)


def test_live_p584_markup_repeat() -> None:
    """LIVE-P584 같은 입력의 빈 화면·대화 목록 마크업은 두 번 같다."""
    _run_node(_NODE)
    _run_node(_LIST)


def test_live_p584_chips_from_scenario_names() -> None:
    """LIVE-P584 제안 칩 문구는 시나리오 이름 데이터에서만 읽는다."""
    _run_node(_NODE)
    for name in ("empty_state.js", "harness-composer.js"):
        source = (STATIC / name).read_text(encoding="utf-8")
        assert "일정 조율과 회의 생성" not in source
        assert "견적 조회·보증·결제·알림" not in source
        assert "외부 MCP 조회와 공용 문서 병합" not in source
        assert "두 주인 일정 공유" not in source


def _functions(source: str, names: tuple[str, ...]) -> str:
    chunks = []
    for name in names:
        marker = f"function {name}("
        start = source.index(marker)
        rest = source[start + len(marker):]
        next_fn = rest.find("\nfunction ")
        next_async = rest.find("\nasync function ")
        cuts = [len(rest)]
        if next_fn != -1:
            cuts.append(next_fn)
        if next_async != -1:
            cuts.append(next_async)
        chunks.append(source[start:start + len(marker) + min(cuts)])
    return "\n".join(chunks)


def test_live_p584_no_sign_form_or_external() -> None:
    """LIVE-P584 외부 주소, 인라인 스크립트, 서명·확인 버튼, 전송·칩 외 폼 제출이 없다."""
    owned = [
        STATIC / "harness-composer.js",
        STATIC / "harness-composer.css",
        STATIC / "empty_state.js",
        STATIC / "conversation_list.js",
        STATIC / "error_banner.js",
    ]
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    blobs = [path.read_text(encoding="utf-8") for path in owned]
    blobs.append(_functions(app, ("sendDraft", "renderAssistants", "renderConversations")))
    text = "\n".join(blobs)
    assert not re.search(r"https?://|javascript:|data:text/html", text, re.I)
    assert not re.search(r"""["'`]//""", text)
    assert "<script" not in text.lower()
    assert "innerHTML" not in text
    assert "eval(" not in text
    assert "document.write" not in text
    assert not re.search(r"""(?:textContent|aria-label)\s*=\s*["'](?:서명|확인)["']""", text)
    assert "/api/sign" not in text
    assert "/api/approve" not in text
    assert "/api/grant" not in text
    assert "owner_approve" not in text
    assert 'type = "submit"' not in text
    assert 'type="submit"' not in text
    assert text.count("requestSubmit(") == 1
    assert 'button.type = "button"' in (STATIC / "empty_state.js").read_text(encoding="utf-8")
    assert 'input.type = "search"' in (STATIC / "conversation_list.js").read_text(encoding="utf-8")
    loader = (STATIC / "conversation_list.js").read_text(encoding="utf-8")
    assert loader.count('createElement("script")') == 1
    assert 'script.src = "/static/harness-composer.js"' in loader
    assert "fetch(" not in (STATIC / "harness-composer.js").read_text(encoding="utf-8")
    _run_node(_NODE)
