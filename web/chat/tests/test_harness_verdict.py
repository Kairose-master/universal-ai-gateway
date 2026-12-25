"""LIVE-P582 판정 카드의 재현성, 표시 값 보존과 조회 전용 경계를 확인한다."""

import json
import re
import subprocess

import pytest

from test_verdict_card import LIE, NODE, STATIC

_RENDER = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { row, tone, summary, owner, app, lie } = JSON.parse(fs.readFileSync(0, "utf8"));

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.attributes = {};
    this.dataset = {};
    this.listeners = {};
  }
  append(...children) { this.children.push(...children); }
  get childElementCount() { return this.children.length; }
  querySelector(selector) {
    assert.equal(selector, "form, button:not([data-copy]), input, textarea, select, a");
    return nodes(this).find((node) =>
      ["form", "input", "textarea", "select", "a"].includes(node.tag)
      || (node.tag === "button" && !("copy" in node.dataset)));
  }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(event, listener) { this.listeners[event] = listener; }
  set innerHTML(value) { assert.fail("문자열 HTML 삽입"); }
}

const writes = [];
const path = require("node:path");
const context = vm.createContext({
  document: { createElement: (tag) => new Element(tag) },
  window: {},
  navigator: { clipboard: { writeText: async (value) => writes.push(value) } },
});
vm.runInContext(fs.readFileSync(path.join(path.dirname(process.argv[1]), "reasons.js"), "utf8"), context);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), context);
vm.runInContext(app, context);

function nodes(element) {
  return [element, ...element.children.flatMap(nodes)];
}
const render = (text, gateway) => context.gatewayCards({ role: "assistant", text, gateway })[0];

async function check() {
  const card = render("", [row]);
  assert.equal(JSON.stringify(card), JSON.stringify(render("", [row])));
  assert.equal(JSON.stringify(card), JSON.stringify(render(lie, [{ ...row, text: lie }])));
  assert.equal(card.dataset.tone, tone);
  assert.equal(card.dataset.readonly, "true");
  const all = nodes(card);
  const byClass = (name) => all.filter((node) => node.className === name);
  assert.equal(byClass("verdict-reason")[0].textContent, summary);
  assert.equal(byClass("verdict-code")[0].textContent, row.reason_code);
  assert.deepEqual(byClass("verdict-owner").map((node) => node.textContent),
    owner ? ["⏳ " + owner + " 확인 필요"] : []);
  if (tone === "pending") {
    const progress = byClass("verdict-progress")[0];
    assert.equal(progress.tag, "ol");
    assert.deepEqual(progress.children.map((step) => step.children.at(-1).textContent),
      ["계획 ✓ 완료", "게이트웨이 판정 ✓ 완료", "주인 확인 ⏳ 대기", "실행 · 미진행"]);
    if (row.reason_code === "pending_owner_approval") {
      assert.ok(summary.includes("실행되지 않았어요"));
    } else {
      assert.equal(byClass("verdict-pending-note")[0].textContent, "오너 승인 전이라 실행되지 않았습니다");
    }
  } else {
    assert.equal(byClass("verdict-progress").length, 0);
  }

  const details = all.filter((node) => node.tag === "details");
  assert.equal(details.length, 1);
  assert.ok(!details[0].open && !("open" in details[0].attributes));
  const fact = (key) => nodes(details[0]).find((node) => node.dataset.fact === key).children[0].textContent;
  assert.equal(fact("action_hash"), row.action_hash);
  assert.deepEqual(JSON.parse(fact("args")), row.args);
  for (const key of ["tool", "transition_id", "risk_tier", "actor_id"]) {
    if (row[key]) assert.equal(fact(key), row[key]);
  }
  assert.equal(card.children.at(-1).textContent, "이 카드는 조회 전용입니다. 서명은 오너 CLI가 합니다.");
  const allowed = ["section", "p", "span", "code", "ol", "li", "details", "summary", "dl", "dt", "dd", "div", "button"];
  for (const node of all) {
    assert.ok(allowed.includes(node.tag), node.tag);
    for (const key of Object.keys(node.attributes)) {
      assert.ok(["role", "aria-label", "aria-hidden"].includes(key), key);
    }
    assert.ok(!Object.keys(node).some((key) => /^(on|href|src|action)/i.test(key)));
    if (node.tag !== "button") assert.deepEqual(node.listeners, {});
  }
  const buttons = all.filter((node) => node.tag === "button");
  assert.equal(buttons.length, 1);
  const [copy] = buttons;
  assert.equal(copy.dataset.copy, "action_hash");
  assert.equal(copy.type, "button");
  assert.deepEqual(Object.keys(copy.listeners), ["click"]);
  assert.deepEqual(writes, []);
  await copy.listeners.click();
  assert.deepEqual(writes, [row.action_hash]);

  if (tone === "pending") {
    const { decision, ...projected } = row;
    const replay = context.mountApprovalCard(projected);
    assert.equal(JSON.stringify(replay), JSON.stringify(render(lie, [row])));
    const withoutGrades = { ...row, source_conf: undefined, destination_conf: undefined };
    const oneGrade = { ...withoutGrades, source_conf: row.source_conf };
    assert.equal(JSON.stringify(render(lie, [withoutGrades])), JSON.stringify(render(lie, [oneGrade])));
  }
}
check().catch((error) => {
  process.exitCode = 1;
  console.error(error);
});
"""


@pytest.mark.skipif(NODE is None, reason="node가 없다")
@pytest.mark.parametrize(
    ("decision", "code", "tone", "summary", "metadata", "owner"),
    [
        ("allow", "ok", "ok", "게이트웨이가 허용했어요", {}, None),
        (
            "pending", "pending_owner_approval", "pending",
            "오너 승인을 기다려요. 아직 실행되지 않았어요",
            {"actor_id": "owner-B"}, "owner-B",
        ),
        ("deny", "args_not_in_plan", "deny", "계획에 없는 금액이라 막았어요", {}, None),
        (
            "pending", "held_pending_declassification", "pending",
            "L3_PRIVATE → L1_TEAM · 기밀 해제 승인을 기다려요",
            {"source_conf": "L3_PRIVATE", "destination_conf": "L1_TEAM"}, None,
        ),
    ],
)
def test_live_p582_verdict_card(decision, code, tone, summary, metadata, owner):
    """LIVE-P582 DOM 재현성, 모델 본문 독립성, 상세 보존 및 전체 해시 복사를 검사한다."""
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    entry_points = [
        re.search(rf"^function {name}\(.*?^\}}", app, re.M | re.S).group()
        for name in ("gatewayCards", "mountApprovalCard")
    ]
    result = subprocess.run(
        [NODE, "-e", _RENDER, str(STATIC / "verdict.js")],
        input=json.dumps({
            "row": {
                "decision": decision,
                "reason_code": code,
                "tool": "gw.payment.create",
                "transition_id": "02_PAY",
                "risk_tier": "T2",
                "action_hash": "sha256:" + "0123456789abcdef" * 4,
                "args": {"amount": 30000, "currency": "KRW", "memo": "<보관>"},
                **metadata,
            },
            "tone": tone,
            "summary": summary,
            "owner": owner,
            "app": "\n".join(entry_points),
            "lie": LIE,
        }),
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
