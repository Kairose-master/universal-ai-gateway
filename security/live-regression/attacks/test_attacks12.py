"""review-7 후속 3: feature/live-approve-ui(417f2ef) 승인 HTML 점검 (결정적).

tests/live/ 사본에 test_attacks9.py와 함께 넣어 실행한다. 원본 저장소 불변.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.live_summary_view import render_pending_t2  # noqa: E402
from owner_approve import review_t2, sign_t2  # noqa: E402
from test_attacks9 import _invoke, _pay, _start, env, rec  # noqa: E402,F401

ALLOWED_TAGS = {"html", "head", "meta", "title", "style", "body", "main", "h1", "h2", "dl", "div", "dt", "dd",
                "code", "section", "p", "table", "caption", "tbody", "tr", "th", "td", "footer", "span"}
ALLOWED_ATTRS = {"lang", "charset", "name", "content", "class", "title", "aria-label", "aria-labelledby", "id", "scope"}


class Collect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.attrs, self.text = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, k, v) for k, v in attrs]

    def handle_data(self, data):
        self.text.append(data)


def _real_pending(env):
    gw, ir, _ = _start(env)
    pay = _pay(ir, 30000)
    first = _invoke(env, gw, pay)
    assert first["reason_code"] == "pending_owner_approval"
    return gw, ir, pay, first["pending"]


def test_h1_determinism_and_key_order(env, tmp_path):
    _, _, _, p = _real_pending(env)
    a = render_pending_t2(p)
    b = render_pending_t2(json.loads(json.dumps(p)))
    rev = {k: p[k] for k in reversed(list(p))}
    rev["constants"] = {k: p["constants"][k] for k in reversed(list(p["constants"]))}
    c = render_pending_t2(rev)
    root = Path(__file__).resolve().parents[2]
    outs = []
    for i in range(3):
        f = tmp_path / "p.json"; f.write_text(json.dumps(rev if i else p, ensure_ascii=False), "utf-8")
        o = tmp_path / f"o{i}.html"
        subprocess.run([sys.executable, "-m", "scripts.render_plan_summary", "--pending", str(f), "--html", str(o)],
                       cwd=root, check=True)
        outs.append(o.read_bytes())
    rec("h1.det", (a == b, a == c, len(set(outs)), outs[0] == a.encode()))
    assert a == b == c and len(set(outs)) == 1 and outs[0] == a.encode()


PAYLOADS = ['<script>alert(1)</script>', '"><img src=x onerror=alert(1)>', "' onmouseover='x", '</code></dd><a href=//e>',
            '&lt;script&gt;', '<!--', ']]>', '<style>body{display:none}</style>']


@pytest.mark.parametrize("field", ["tool", "transition_id", "resource_owner", "run_id", "action_hash",
                                   "const.payee", "const.currency", "const.newkey", "end.var", "end.source",
                                   "end.source_currency", "end.arg", "end.value"])
@pytest.mark.parametrize("payload", PAYLOADS, ids=range(len(PAYLOADS)))
def test_h2_injection_escaped(env, field, payload):
    _, _, _, p = _real_pending(env)
    p = copy.deepcopy(p)
    kind, _, name = field.partition(".")
    if kind == "const":
        p["constants"][name] = payload
    elif kind == "end":
        p["endorse"][0][name] = payload
    else:
        p[field] = payload
    html = render_pending_t2(p)
    c = Collect(); c.feed(html)
    bad_tags = set(c.tags) - ALLOWED_TAGS
    bad_attrs = [(t, k) for t, k, _ in c.attrs if k not in ALLOWED_ATTRS]
    assert not bad_tags and not bad_attrs, (field, payload, bad_tags, bad_attrs)
    assert payload in "".join(c.text) + "".join(v or "" for _, _, v in c.attrs) or kind == "end" and name == "arg"


SPOOF = {"rtl": "mock-merchant-01\u202e10-tnahcrem", "zw": "mock-merchant-01\u200b", "fullwidth": "ｍｏｃｋ-merchant-01",
         "homoglyph": "mосk-merchant-01", "newline": "mock-merchant-01\n\nKRW 30000"}


@pytest.mark.parametrize("kind", list(SPOOF))
def test_h3_unicode_spoof_shown_raw_but_cli_refuses(env, kind):
    gw, ir, pay, p = _real_pending(env)
    p = copy.deepcopy(p)
    p["constants"]["payee"] = SPOOF[kind]
    html = render_pending_t2(p)
    raw = SPOOF[kind] in html
    try:
        review_t2(p, ir, call=pay); cli = "accepts"
    except ValueError as e:
        cli = f"refuses:{str(e)[:50]}"
    rec(f"h3.{kind}", (raw, cli))
    assert cli.startswith("refuses")


@pytest.mark.parametrize("field", ["action_hash", "run_id", "scenario_id", "end.source", "end.var",
                                   "end.source_currency.drop", "end.value", "const.amount", "endorse.drop",
                                   "tool", "resource_owner"])
def test_h4_screen_vs_signed(env, field):
    """pending의 표시 필드만 바꾸고 CLI가 같은 서명을 만드는지(화면과 서명의 결합)."""
    gw, ir, pay, p = _real_pending(env)
    base = sign_t2(p, ir, Path(env[0]) / "keys/owner-B.json", call=pay, nonce="h4-fixed-nonce-0001")
    q = copy.deepcopy(p)
    if field == "end.source_currency.drop":
        q["endorse"][0].pop("source_currency")
    elif field == "endorse.drop":
        q.pop("endorse")
    elif field.startswith("end."):
        q["endorse"][0][field[4:]] = "X" if field != "end.value" else 30001
    elif field.startswith("const."):
        q["constants"][field[6:]] = 30001
    else:
        q[field] = "sha256:" + "0" * 64 if field == "action_hash" else "X"
    screen_changed = render_pending_t2(q) != render_pending_t2(p)
    try:
        s = sign_t2(q, ir, Path(env[0]) / "keys/owner-B.json", call=pay, nonce="h4-fixed-nonce-0001")
        res = "same-signature" if s == base else "different-signature"
        out = _invoke(env, gw, pay, approval=s)["reason_code"]
    except (ValueError, KeyError, TypeError) as e:
        res, out = f"refuses:{str(e)[:50]}", "-"
    rec(f"h4.{field}", (screen_changed, res, out, gw.connectors.payment.count))


def test_h5_no_currency_quote_screen(env):
    """통화 없는 견적: 게이트웨이가 pending 전에 schema_violation으로 거부한다. 그래도 출처 통화가 빠진 pending이
    화면에 오면 렌더러는 '출처 통화 없음' 경고를 보여 주고 통화 값을 만들어 내지 않는다."""
    from test_attacks9 import Port
    gw, ir, _ = _start(env, port=Port(amount=30000, currency=None))
    out = _invoke(env, gw, _pay(ir, 30000))
    assert out["reason_code"] == "schema_violation" and "pending" not in out
    assert gw.connectors.payment.count == 0
    _, _, _, p = _real_pending(env)
    p = json.loads(json.dumps(p))
    for item in p["endorse"]:
        item.pop("source_currency")
    html = render_pending_t2(p)
    c = Collect(); c.feed(html)
    text = " ".join(t.strip() for t in c.text if t.strip())
    rec("h5.no-currency", ("출처 통화 없음" in html, [t for t in c.text if "amount" in t or "KRW" in t]))
    assert "출처 통화 없음" in html and "출처 통화 KRW" not in text


def test_h6_hash_prefix_shown(env):
    _, _, _, p = _real_pending(env)
    html = render_pending_t2(p)
    shown = p["action_hash"][:16]
    rec("h6.hash-prefix", (shown, len(shown.removeprefix("sha256:"))))


@pytest.mark.parametrize("bad", [[], {"action_hash": "x"}, {"x": 1}, "str"], ids=repr)
def test_h7_cli_bad_pending(tmp_path, bad):
    root = Path(__file__).resolve().parents[2]
    f = tmp_path / "p.json"; f.write_text(json.dumps(bad), "utf-8")
    r = subprocess.run([sys.executable, "-m", "scripts.render_plan_summary", "--pending", str(f), "--html",
                        str(tmp_path / "o.html")], cwd=root, capture_output=True, text=True)
    rec(f"h7.{bad!r}", (r.returncode, (tmp_path / "o.html").exists(), r.stderr.strip().splitlines()[-1][:80]))
    assert r.returncode != 0 and not (tmp_path / "o.html").exists()
