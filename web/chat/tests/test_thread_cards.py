"""LIVE-P633 채팅 스레드의 결제 요약, 실시간 상태 폴링, 사유 설명, 카드 마크업."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
sys.path.insert(0, str(ROOT))

import display  # noqa: E402
import view  # noqa: E402

NODE = "/usr/local/bin/node" if Path("/usr/local/bin/node").exists() else shutil.which("node")
S3_ROOT = "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0"
SPEC_REASONS = {
    "waiting_confirm": "주인 확인을 기다림",
    "missing_owner_signature": "주인 서명이 없어 거부",
    "not_your_confirmation": "다른 주인의 확인 차례라 거부",
    "no_write_down": "더 낮은 등급에는 쓸 수 없어 거부",
    "not_owner": "주인이 아니라 거부",
}
BADGES = {
    "allow": "✓ 허용",
    "pending": "⏳ 확인 대기",
    "deny": "✕ 거부",
    "info": "ℹ",
}


def _node(script: str, payload: str, extra: list[str] | None = None) -> str:
    result = subprocess.run(
        [NODE, "-e", script, *(extra or [])],
        input=payload, text=True, capture_output=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _fn(source: str, name: str) -> str:
    match = re.search(rf"^function {name}\(.*?^\}}", source, re.M | re.S)
    assert match, name
    return match.group(0)


def test_live_p633_payment_summary_values() -> None:
    """LIVE-P633 같은 결제 인자는 같은 금액·받는 곳 문자열을 내고, 접힌 입력과 따로 보인다."""
    cases = [
        {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"},
        {"amount": 30000, "currency": "KRW"},
        {"amount": 0, "currency": "KRW", "payee": "mock-merchant-01"},
        {"amount": -1200},
        {"amount": 1.5, "currency": "KRW"},
        {"amount": 30000.0, "currency": "USD"},
        {"amount": True},
        {"amount": False},
        {"amount": None},
        {"amount": " 30000 ", "currency": " KRW "},
        {"amount": "", "recipient": "room"},
        {"merchant": "shop"},
        {"payee": "", "recipient": "  second  ", "merchant": "third"},
        {"amount": "none", "payee": "null"},
        [],
        None,
        "30000",
        {"amount": 30000, "token": "synthetic-secret-value"},
    ]
    normalized = json.loads(json.dumps(cases))
    python = [display.payment_summary(item) for item in normalized]
    assert python == [display.payment_summary(item) for item in normalized]
    assert python[0] == {"amount": "30,000 KRW", "payee": "mock-merchant-01"}
    assert python[1] == {"amount": "30,000 KRW", "payee": "확인 필요"}
    assert python[2] == {"amount": "0 KRW", "payee": "mock-merchant-01"}
    assert python[3] == {"amount": "-1,200", "payee": "확인 필요"}
    assert python[4]["amount"] == "1.5 KRW"
    assert python[5] == {"amount": "30,000 USD", "payee": "확인 필요"}
    assert python[6] == {"amount": "확인 필요", "payee": "확인 필요"}
    assert python[7] == python[6]
    assert python[10] == {"amount": "확인 필요", "payee": "room"}
    assert python[11] == {"amount": "확인 필요", "payee": "shop"}
    assert python[12]["payee"] == "second"
    assert "synthetic-secret-value" not in "".join(python[-1].values())

    if NODE is not None:
        script = (
            "const pack = require(process.argv[1]);"
            "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
            "process.stdout.write(JSON.stringify(cases.map((item) => pack.paymentSummary(item))));"
        )
        node = json.loads(_node(script, json.dumps(normalized), [str(STATIC / "reasons.js")]))
        assert node == python

    screen = view.screen_for("S3")
    assert screen["run"]["audit_root"] == S3_ROOT
    cards = [card for message in screen["messages"] for card in message["cards"]]
    pay = [card for card in cards if card.get("tool") == "gw.payment.create"]
    message = [card for card in cards if card.get("tool") == "gw.message.send"]
    assert pay and message
    html = pay[0]["html"]
    assert "30,000" in html and "mock-merchant-01" in html
    assert 'class="pay-summary"' in html and "결제 요약" in html
    assert "amount=30000" in html
    lowered = html.lower()
    for token in ("<form", "<button", "<input", "<textarea", "<select", "<a ", "<script"):
        assert token not in lowered
    assert "pay-summary" not in message[0]["html"]
    other = view.render_approval_card({"tool": "gw.memory.write", "args": {"amount": 30000}, "readonly": True})
    assert "pay-summary" not in other and "확인 대기" in other


def test_live_p633_poll_plan() -> None:
    """LIVE-P633 404는 한 번 뒤 멈추고, 503은 30초까지 늘며, 200은 기본 간격으로 돌아간다."""
    if NODE is None:
        pytest.skip("node가 없다")
    source = (STATIC / "app.js").read_text(encoding="utf-8")
    functions = "\n".join(_fn(source, name) for name in ("liveStatePollPlan", "runLivePoll"))
    script = functions + r"""
const once = runLivePoll([404, 200, 503], 1000);
const backoff = runLivePoll([503, 503, 503, 503, 503, 503], 1000).map((step) => step.delayMs);
const reset = runLivePoll([503, 200, 503], 1000).map((step) => step.delayMs);
const missing = liveStatePollPlan(undefined, 1000, 1000);
const zero = liveStatePollPlan(0, 4000, 1000);
const again = runLivePoll([404, 200, 503], 1000);
if (JSON.stringify(once) !== JSON.stringify(again)) throw new Error("repeat");
if (once.length !== 1 || once[0].stop !== true || once[0].notice !== "실시간 상태 없음") {
  throw new Error("404 " + JSON.stringify(once));
}
if (JSON.stringify(backoff) !== JSON.stringify([2000, 4000, 8000, 16000, 30000, 30000])) {
  throw new Error("503 " + JSON.stringify(backoff));
}
if (JSON.stringify(reset) !== JSON.stringify([2000, 1000, 2000])) throw new Error("200 " + JSON.stringify(reset));
if (missing.stop || missing.notice || missing.delayMs !== 1000) throw new Error("missing");
if (zero.stop || zero.delayMs !== 1000) throw new Error("zero");
const custom = liveStatePollPlan(503, 100, 5000);
if (custom.delayMs !== 10000) throw new Error("base " + custom.delayMs);
process.stdout.write("ok");
"""
    assert _node(script, "") == "ok"


def test_live_p633_reason_table() -> None:
    """LIVE-P633 규격 사유 코드는 한국어 한 줄과 배지 어휘를 그대로 보인다."""
    if NODE is None:
        pytest.skip("node가 없다")
    script = (
        "const pack = require(process.argv[1]);"
        "process.stdout.write(JSON.stringify({reasons: pack.REASONS, badges: pack.BADGES}));"
    )
    payload = json.loads(_node(script, "", [str(STATIC / "reasons.js")]))
    for code, text in SPEC_REASONS.items():
        assert payload["reasons"][code] == text
    assert payload["badges"] == BADGES
    assert "unknown_code_xyz" not in payload["reasons"]


def test_live_p633_card_markup() -> None:
    """LIVE-P633 확인 대기 카드는 결제 요약과 접힌 인자 JSON을 같이 두고 폼을 만들지 않는다."""
    if NODE is None:
        pytest.skip("node가 없다")
    script = r"""
const fs = require("fs");
const vm = require("vm");
const path = require("path");
class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.attributes = {};
    this.dataset = {};
    this.className = "";
    this.textContent = "";
  }
  append(...children) { this.children.push(...children); }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  addEventListener() {}
  get childElementCount() { return this.children.length; }
}
const context = vm.createContext({
  document: { createElement: (tag) => new Element(tag) },
  window: {},
});
const dir = process.argv[1];
vm.runInContext(fs.readFileSync(path.join(dir, "reasons.js"), "utf8"), context);
vm.runInContext(fs.readFileSync(path.join(dir, "verdict.js"), "utf8"), context);
const row = {
  decision: "pending",
  reason_code: "pending_owner_approval",
  tool: "gw.payment.create",
  transition_id: "02_PAY",
  risk_tier: "T2",
  action_hash: "sha256:0123456789abcdef",
  args: { amount: 30000, currency: "KRW", payee: "mock-merchant-01", memo: "<보관>" },
};
const deny = { decision: "deny", reason_code: "no_write_down", tool: "gw.memory.write" };
function project(node) {
  return {
    tag: node.tag,
    className: node.className || "",
    text: node.children.length ? node.children.map((child) => child.textContent || child.className || "").join("") : node.textContent,
    attrs: node.attributes,
    dataset: node.dataset,
    open: Boolean(node.open),
    children: node.children.filter((child) => child && child.tag).map(project),
  };
}
const first = context.window.renderApprovalView(row);
const second = context.window.renderApprovalView(row);
if (JSON.stringify(project(first)) !== JSON.stringify(project(second))) throw new Error("repeat");
const card = project(first);
const flat = [];
(function walk(node) { flat.push(node); node.children.forEach(walk); })(card);
const summary = flat.find((node) => node.className === "pay-summary");
if (!summary || !summary.attrs["aria-label"].includes("결제 요약")) throw new Error("summary");
if (!summary.attrs["aria-label"].includes("30,000 KRW")) throw new Error("amount label");
if (!summary.attrs["aria-label"].includes("mock-merchant-01")) throw new Error("payee label");
const values = flat.filter((node) => node.className === "pay-value").map((node) => node.text);
if (values.join("|") !== "30,000 KRW|mock-merchant-01") throw new Error(values.join("|"));
const details = flat.filter((node) => node.tag === "details");
if (details.length !== 1 || details[0].open) throw new Error("details");
const args = flat.find((node) => node.dataset && node.dataset.fact === "args");
if (!args || JSON.parse(args.text) .payee !== "mock-merchant-01") throw new Error("args");
const title = flat.find((node) => node.className === "verdict-title");
if (!title || title.text !== "⏳ 확인 대기") throw new Error(title && title.text);
const banned = flat.filter((node) => ["form", "input", "textarea", "select", "a", "script"].includes(node.tag));
if (banned.length) throw new Error(banned[0].tag);
const buttons = flat.filter((node) => node.tag === "button");
if (buttons.length !== 1 || buttons[0].dataset.copy !== "action_hash") throw new Error("button");
const reason = context.window.verdictView(deny);
if (reason.reasonKo !== "더 낮은 등급에는 쓸 수 없어 거부" || reason.tone !== "deny") throw new Error(reason.reasonKo);
const send = context.window.renderApprovalView({ tool: "gw.message.send", args: { recipient: "mock-room-A" } });
if (project(send).children.some((node) => node.className === "pay-summary")) throw new Error("message summary");
process.stdout.write("ok");
"""
    assert _node(script, "", [str(STATIC)]) == "ok"
