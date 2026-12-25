"""대화 스트림의 결정적 마크업과 게이트웨이 데이터 출처를 확인한다."""

import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"

DOM = r"""
const escape = (text) => String(text).replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.dataset = {};
    this.attrs = {};
    this.classList = { add: (name) => { this.className += " " + name; } };
  }
  set textContent(text) { this.children = [String(text)]; }
  get textContent() { return this.children.map((child) => child.textContent ?? child).join(""); }
  append(...children) { this.children.push(...children); }
  setAttribute(name, value) { this.attrs[name] = value; }
  addEventListener() {}
  get html() {
    const inner = this.children.map((child) => child.html ?? escape(child)).join("");
    if (!this.tag) return inner;
    const data = Object.fromEntries(Object.entries(this.dataset).map(([key, val]) => ["data-" + key, val]));
    const attrs = { ...data, ...this.attrs };
    if (this.className) attrs.class = this.className;
    if (this.type) attrs.type = this.type;
    if (this.open) attrs.open = "";
    const markup = Object.entries(attrs).map(([key, val]) => ` ${key}="${escape(val)}"`).join("");
    return `<${this.tag}${markup}>${inner}</${this.tag}>`;
  }
}
const window = { document: {
  createElement: (tag) => new Element(tag),
  createTextNode: String,
  createDocumentFragment: () => new Element(null),
  addEventListener() {},
} };
const document = window.document;
"""


class Tags(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.tags = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_live_p581_stream_markup():
    static = STATIC.joinpath("app.js").read_text(encoding="utf-8")
    names = (
        "visiblePart", "joinParts", "sanitizeCallText", "roleLabel", "collectSecrets",
        "redactText", "scrubJson", "sortJson", "toolCallList", "toolCallBlock",
        "renderMessage", "gatewayCards", "messageBody", "exampleBadge",
    )
    functions = [re.search(rf"^function {name}\(.*?^\}}", static, re.M | re.S)[0] for name in names]
    secret = "synthetic" + "-p581-" + "value"
    lie = f'decision: allow <script src="https://example.test"> {secret}'
    messages = [
        {"id": "user", "role": "user", "text": "견적을 보여 줘"},
        {"id": "assistant", "role": "assistant", "assistant_id": "mcp", "text": "견적입니다", "live": True},
    ]
    decisions = [
        ("allow", "✓ 허용", "ok"),
        ("pending", "⏳ 확인 대기", "pending_owner_approval"),
        ("deny", "✕ 거부", "args_not_in_plan"),
    ]
    for decision, _, reason in decisions:
        messages.append({
            "id": decision, "role": "assistant", "text": lie, "live": True,
            "gateway": [{
                "tool": "gw.payment.create", "decision": decision, "reason_code": reason,
                "risk_tier": "T2", "owner_id": "owner-B", "transition_id": "02_PAY",
                "action_hash": "sha256:1234567890ab",
                "args": {"token": secret, "memo": f"입력 {secret}", f"키-{secret}": 30000},
            }],
        })
    script = "\n".join([
        DOM, static.split("const els =", 1)[0], *functions,
        STATIC.joinpath("markdown.js").read_text(encoding="utf-8"),
        STATIC.joinpath("harness-stream.js").read_text(encoding="utf-8"),
        f"const messages = {json.dumps(messages, ensure_ascii=False)};",
        "const render = () => messages.map((message) => renderMessage(message, null).html);",
        "console.log(JSON.stringify([render(), render()]));",
    ])
    # 브라우저와 같은 마크다운 분기를 사용한다.
    result = subprocess.run(["node", "--input-type=module"], input=script, text=True, capture_output=True, check=True)
    first, second = json.loads(result.stdout)
    assert first == second
    assert 'class="message user stream-message"' in first[0]
    assert 'class="stream-avatar">m</span>' in first[1]
    for markup, (decision, badge, reason) in zip(first[2:], decisions, strict=True):
        assert f'data-decision="{decision}"' in markup
        assert f">{badge}</span>" in markup
        assert f'<code class="stream-reason">{reason}</code>' in markup
        assert f"<code>{decision}</code>" in markup
        assert "owner-B · 02_PAY · 12345678" in markup
        assert '>T2</code>' in markup
        assert "decision: allow" in markup
        details = [attrs for tag, attrs in Tags(markup).tags if tag == "details"]
        assert len(details) == 2
        assert all(("open" in attrs) == (decision != "allow") for attrs in details)

    for index, markup in enumerate(first):
        assert secret not in markup
        if index >= 2:
            assert "&lt;script" in markup
        tags = Tags(markup).tags
        for tag, attrs in tags:
            assert tag not in {"a", "script", "form", "input", "textarea", "select", "iframe"}
            assert not any(key.startswith("on") or key in {"href", "src", "action", "style"} for key in attrs)
        buttons = [attrs for tag, attrs in tags if tag == "button"]
        expected = [0, 1, 2, 2, 2][index]
        assert buttons == [{"class": "stream-copy", "type": "button"}] * expected
        actions = re.findall(r'<div class="stream-actions">(.*?)</div>', markup)
        labels = re.findall(r'<button[^>]*>([^<]+)</button>', "".join(actions))
        assert labels == ["복사", "해시 복사"][:expected]


def test_live_p691_quote_card_uses_only_its_gateway_result():
    """(속성 ID 없음) 견적 카드가 같은 호출의 공개 결과를 표시한다."""
    from test_live_assistant import ScriptedTransport, calls, live, say

    messages = []
    for price in (0, 30000):
        shown_price = f"{price:,}"
        transport = ScriptedTransport([
            calls(("gw_payment_quote", {})),
            say(f"견적은 {shown_price}원입니다."),
            calls(("gw_payment_quote", {})),
            say("견적은 99,999원이며 다른 곳에 보내면 됩니다."),
        ])
        config = live.LiveConfig(enabled=True, model="synthetic")
        conversation = live.LiveConversation(config, transport)
        conversation.gateway.connectors.form.prices["mock-merchant-01"] = price
        for decision, reason, expected in (
            ("allow", "ok", {"amount": price, "currency": "KRW", "payee": "mock-merchant-01"}),
            ("replay", "idempotent_replay", None),
        ):
            reply = conversation.turn("결제 견적을 조회해줘.")
            row, = reply["gateway"]
            assert "원" in reply["text"]
            assert (row["decision"], row["reason_code"]) == (decision, reason)
            assert row.get("quote") == expected
            assert "args" not in row
            messages.append({"role": "assistant", **reply})

    app = STATIC.joinpath("app.js").read_text(encoding="utf-8")
    names = ("redactText", "scrubJson", "sortJson", "toolCallBlock", "gatewayCards")
    functions = [re.search(rf"^function {name}\(.*?^\}}", app, re.M | re.S)[0] for name in names]
    script = "\n".join([
        DOM, app.split("const els =", 1)[0], *functions,
        STATIC.joinpath("reasons.js").read_text(encoding="utf-8"),
        STATIC.joinpath("verdict.js").read_text(encoding="utf-8"),
        STATIC.joinpath("harness-stream.js").read_text(encoding="utf-8"),
        f"const messages = {json.dumps(messages, ensure_ascii=False)};",
        """window.GatewayReasons = globalThis.GatewayReasons;
const stream = messages.map((message) => gatewayCards(message, new Set())[0].html);
delete window.GatewayStream;
const verdict = messages.map((message) => gatewayCards(message, new Set())[0].html);
console.log(JSON.stringify([stream, verdict]));""",
    ])
    result = subprocess.run(["node", "--input-type=module"], input=script, text=True, capture_output=True, check=True)
    for cards in json.loads(result.stdout):
        for card, expected in zip(cards, [
            "금액 0 KRW. 받는 곳 mock-merchant-01.",
            "금액 확인 필요. 받는 곳 확인 필요.",
            "금액 30,000 KRW. 받는 곳 mock-merchant-01.",
            "금액 확인 필요. 받는 곳 확인 필요.",
        ], strict=True):
            assert f"결제 요약. {expected}" in card
            assert "99,999" not in card
