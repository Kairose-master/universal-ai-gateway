import json
import subprocess
import sys
from html import escape
from html.parser import HTMLParser
from itertools import product
from pathlib import Path

import pytest

from gateway.live_summary_view import render_pending_t2, render_plan_summary
from gateway.plan_ir import load_ir
from gateway.plan_summary import summary_hash


def test_render_plan_summary_uses_semantic_fields():
    """LIVE-P02c: Owner review displays signed semantics and omits hostile author labels."""
    example = Path(__file__).resolve().parents[2] / "docs/examples/live-quote-pay-notify.json"
    ir = load_ir(example).raw
    hostile_process = '<script>alert("HOSTILE_PROCESS")</script>'
    hostile_name = '<h1>HOSTILE_NODE_NAME</h1>'
    hostile_label = '<img src=x onerror="HOSTILE_NODE_LABEL">'
    ir["process"]["name"] = hostile_process
    for node in ir["nodes"]:
        node.update(name=hostile_name, label=hostile_label)

    page = render_plan_summary(ir)

    for hostile in (hostile_process, hostile_name, hostile_label):
        assert hostile not in page
        assert escape(hostile) not in page
    assert "<code>mock-merchant-01</code>" in page
    assert "<code>mock-room-A</code>" in page
    assert 'class="badge t0">T0</span>' in page
    assert page.count('class="badge t2">T2</span>') == 2
    assert f'title="{summary_hash(ir)}"' in page


def test_p10_pending_cli_rejects_non_integer_amount(tmp_path):
    """LIVE-P10: The approval HTML CLI parses pending JSON with the signing parser."""
    fixture = Path(__file__).with_name("pending-quote.json").resolve()
    pending = json.loads(fixture.read_text("utf-8"))
    pending["constants"]["amount"] = 1.0
    path = tmp_path / "pending.json"
    path.write_text(json.dumps(pending), encoding="utf-8")
    output = tmp_path / "approval.html"
    command = [sys.executable, "-m", "scripts.render_plan_summary", "--pending", str(path), "--html", str(output)]
    result = subprocess.run(command, cwd=fixture.parents[2], capture_output=True, text=True)
    assert result.returncode != 0
    assert not output.exists()
    assert "Unsupported JSON number" in result.stderr


def test_p10_pending_quote_html(tmp_path):
    """LIVE-P10: The same gateway quote pending block renders the same approval values and bytes."""
    fixture = Path(__file__).with_name("pending-quote.json").resolve()
    pending = json.loads(fixture.read_text("utf-8"))
    output = tmp_path / "approval.html"
    command = [sys.executable, "-m", "scripts.render_plan_summary", "--pending", str(fixture), "--html", str(output)]
    cwd = fixture.parents[2]
    subprocess.run(command, cwd=cwd, check=True)
    first = output.read_bytes()
    subprocess.run(command, cwd=cwd, check=True)
    assert output.read_bytes() == first

    page = first.decode("utf-8")
    quote = pending["endorse"][0]
    assert f'<code>amount={quote["value"]}</code>' in page
    assert quote["source"] in page
    assert "<h2>외부 값 보증 (endorse)</h2>" in page
    assert f'출처 통화 <code>{quote["source_currency"]}</code>' in page
    for name in ("currency", "payee"):
        assert f'<code>{pending["constants"][name]}</code>' in page
    action_hash = pending["action_hash"]
    prefix = action_hash.removeprefix("sha256:")[:16]
    assert f'title="{action_hash}">{prefix}…</code>' in page


ALLOWED_TAGS = {"html", "head", "meta", "title", "style", "body", "main", "h1", "h2", "dl", "div", "dt", "dd",
                "code", "section", "p", "table", "caption", "tbody", "tr", "th", "td", "footer", "span"}
ALLOWED_ATTRS = {"lang", "charset", "name", "content", "class", "title", "aria-label", "aria-labelledby", "id", "scope"}


class _ApprovalHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.attrs, self.text = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, k, v) for k, v in attrs]

    def handle_data(self, data):
        self.text.append(data)


PAYLOADS = ['<script>alert(1)</script>', '"><img src=x onerror=alert(1)>', "' onmouseover='x", '</code></dd><a href=//e>',
            '&lt;script&gt;', '<!--', ']]>', '<style>body{display:none}</style>']


def test_p10_pending_fields_are_escaped():
    """LIVE-P10 approval screen: pending values render as data in the HTML."""
    fields = (
        "tool", "transition_id", "resource_owner", "run_id", "action_hash",
        "const.payee", "const.currency", "const.newkey", "end.var", "end.source",
        "end.source_currency", "end.arg", "end.value",
    )
    for field, payload in product(fields, PAYLOADS):
        p = json.loads(Path(__file__).with_name("pending-quote.json").read_text("utf-8"))
        kind, _, name = field.partition(".")
        if kind == "const":
            p["constants"][name] = payload
        elif kind == "end":
            p["endorse"][0][name] = payload
        else:
            p[field] = payload
        html = render_pending_t2(p)
        c = _ApprovalHTML()
        c.feed(html)
        bad_tags = set(c.tags) - ALLOWED_TAGS
        bad_attrs = [(t, k) for t, k, _ in c.attrs if k not in ALLOWED_ATTRS]
        assert not bad_tags and not bad_attrs, (field, payload, bad_tags, bad_attrs)
        assert payload in "".join(c.text) + "".join(v or "" for _, _, v in c.attrs), (field, payload)


@pytest.mark.parametrize("source_currency", ["missing", None, ""])
def test_p40_pending_warns_when_quote_currency_is_missing(source_currency):
    """LIVE-P40 approval screen: a missing quote currency is visible beside the quote."""
    pending = json.loads(Path(__file__).with_name("pending-quote.json").read_text("utf-8"))
    if source_currency == "missing":
        del pending["endorse"][0]["source_currency"]
    else:
        pending["endorse"][0]["source_currency"] = source_currency

    page = render_pending_t2(pending)
    assert 'class="external">출처 통화 없음' in page
    assert '<code>KRW</code>' in page


@pytest.mark.parametrize("payee", ["merchant\u202e", "merchant\u200b", "m\u0435rchant", "merchant\n"])
def test_p04_plan_screen_rejects_unsafe_characters(payee):
    """LIVE-P04-lite: The plan signing screen applies the CLI's printable ASCII rule."""
    example = Path(__file__).resolve().parents[2] / "docs/examples/live-quote-pay-notify.json"
    ir = load_ir(example).raw
    next(node for node in ir["nodes"] if node.get("tool") == "gw.payment.create")["args"]["payee"] = payee

    with pytest.raises(ValueError, match="printable ASCII"):
        render_plan_summary(ir)


def test_sessionless_plan_summary_html_bytes_unchanged():
    """세션 없는 IR의 서명 HTML 바이트는 C1 이전과 같다."""
    import hashlib
    example = Path(__file__).resolve().parents[2] / "docs/examples/live-quote-pay-notify.json"
    page = render_plan_summary(load_ir(example).raw)
    assert hashlib.sha256(page.encode()).hexdigest() == "6ce47f7fcb565b29b3cdda8d4a295d28700a883a3317b6de545cf9279a957d87"


def test_split_plan_summary_shows_session_badge_and_warning():
    from tests.live.test_c4_session_split import SPLIT_IR
    from tests.live.test_generic_path_p0 import _ir
    page = render_plan_summary(_ir(SPLIT_IR))
    assert 'class="badge">세션 read</span>' in page
    assert 'class="badge">세션 write</span>' in page
    assert "읽기 세션이 읽은 외부 값은 쓰기 세션 판정에 반영되지 않습니다" in page
