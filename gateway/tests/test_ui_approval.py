import json
from copy import deepcopy
from pathlib import Path

from gateway.demo_approval import render_approval
from gateway.ui_review import render_pending_t2, render_plan_summary
from gateway.live_plan import load_live_ir
from gateway.plan_ir import load_ir


def _pending():
    """§3.3 MCP `pending` 블록 예시(tests/live/pending-quote.json)."""
    return json.loads((Path(__file__).resolve().parent / "live/pending-quote.json").read_text("utf-8"))


def test_ui_p02_approval_reason_is_visible_and_escaped():
    """UI-P02: Approval detail renders markup and format characters as text."""
    html = render_pending_t2(_pending(), state="denied", detail="<script>\u202e")
    assert "<script>" not in html and "\u202e" not in html
    assert '<code>&lt;script&gt;<span class="ctl">\\u202e</span></code>' in html


def test_ui_p03_approval_shows_supplied_identifiers():
    """UI-P03: The pending action hash and displayed registration fingerprint are preserved."""
    pending = _pending()
    assert f'title="{pending["action_hash"]}"' in render_pending_t2(pending)
    assert '<strong class="amount-value" title="30000">30,000' in render_pending_t2(pending)
    plan = _plan()
    assert f'title="{load_live_ir(plan).ir_hash}"' in render_plan_summary(plan)


def _plan():
    return load_ir(Path(__file__).resolve().parents[1] / "docs/examples/live-quote-pay-notify.json").raw


def test_ui_p04_approval_badges_and_reason_codes():
    """UI-P04: Each review state shows its badge and terminal states display their reason code."""
    pending = _pending()
    pending.update(approval_id="approval-001", approver_id="owner-B")
    for state, badge, label, detail in (
        ("pending", "s-pending", "승인 대기", "pending_owner_approval"),
        ("approved", "s-ok", "승인됨", None),
        ("denied", "s-deny", "거부됨", "bad_approval_signature"),
        ("expired", "s-expired", "만료됨", "capability_expired"),
    ):
        html = render_pending_t2(pending, state=state, detail=detail)
        assert f'<span class="badge {badge}">{label}</span>' in html
        if state in {"denied", "expired"}:
            assert f"<code>{detail}</code>" in html
        if state == "approved":
            assert "<code>approval-001</code>" in html
            assert "<dt>approver_id</dt><dd><code>owner-B</code>" in html


def test_ui_p04_plan_uses_flow_order_for_shuffled_nodes():
    """UI-P04: Reordering the IR node array preserves the presentation order of the tools."""
    ir = _plan()
    shuffled = deepcopy(ir)
    shuffled["nodes"].reverse()
    tools = ("gw.browser.act", "gw.payment.create", "gw.message.send")
    for plan in (ir, shuffled):
        html = render_plan_summary(plan)
        locations = [html.index(f"<h3><code>{tool}</code></h3>") for tool in tools]
        assert locations == sorted(locations)


def test_ui_p04_demo_approval_shows_checkpoints_in_flow_order():
    """UI-P04: docs/demo-api.md §2.4: title `S3 승인 대기`, PAY then MSG T2 cards, no quote card."""
    html = render_approval()
    locations = [html.index(f"<code>{tool}</code>") for tool in ("gw.payment.create", "gw.message.send")]
    assert locations == sorted(locations)
    assert "<code>gw.payment.quote</code>" not in html
    assert "S3 승인 대기" in html
    assert "조회 전용" in html and "데모 시드 42" in html


def test_ui_p05_approval_is_deterministic():
    """UI-P05: A pending block renders the same bytes for equal inputs."""
    pending = _pending()
    assert render_pending_t2(pending).encode() == render_pending_t2(deepcopy(pending)).encode()
