"""UI 검토 화면 노출 보호 속성.

대상은 ``ui_review``와 ``ui_session``의 렌더 결과다.
속성 ID는 ``security/properties.md``, ``gateway/docs/contract.md``, 기존 UI 시험에서 가져온다.
키와 토큰은 이 파일 안에서 만든 합성 값만 쓴다.
"""

from __future__ import annotations

import copy
import hashlib
import secrets
from pathlib import Path

import pytest

from gateway.approval import args_hash
from gateway.demo import run
from gateway.plan_ir import load_ir
from gateway.ui_review import render_pending_t2, render_plan_summary
from gateway.ui_session import render_session_status
from gateway.ui_theme import visible

_EXAMPLE_IR = Path(__file__).resolve().parents[1] / "docs/examples/live-quote-pay-notify.json"
_L3_TITLE = "병원 예약"
_MARKUP = "<script>alert(1)</script>"
_ATTR = '"><img src=x onerror=alert(1)>'
_FORMAT = "merchant\u202e"


def _l3_content_hash(title: str) -> str:
    return "sha256:" + hashlib.sha256(title.encode("utf-8")).hexdigest()


def _synthetic_secrets() -> dict[str, str]:
    return {
        "l3_title": _L3_TITLE,
        "l3_hash": _l3_content_hash(_L3_TITLE),
        "signing_key": "ed25519-priv-" + secrets.token_hex(32),
        "connection_token": "tok_ui_review_" + secrets.token_hex(16),
    }


def _leaked(html: str, secret_values: dict[str, str]) -> list[str]:
    return [name for name, value in secret_values.items() if value and value in html]


def _pending_block() -> dict:
    return {
        "action_hash": "sha256:" + "ab" * 32,
        "tool": "gw.payment.create",
        "transition_id": "PAY",
        "resource_owner": "owner-A",
        "run_id": "run-1",
        "ir_hash": "sha256:" + "cd" * 32,
        "constants": {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"},
        "endorse": [],
    }


def _stopped_pay() -> tuple[dict, dict, dict]:
    """S3를 첫 T2 대기에서 멈추고, 그 호출의 인자로 승인 화면 입력을 만든다."""
    response, gw = run("S3", demo_mode=True, stop_at_pending=True)
    record = next(
        row for row in response["trace"]["records"]
        if row.get("verdict") == "pending" and row.get("transition_id") == "PAY"
    )
    node = next(item for item in gw.ir.raw["nodes"] if item.get("id") == "PAY")
    pending = {
        "action_hash": response["pending_t2"][0]["action_hash"],
        "tool": record["tool"],
        "transition_id": record["transition_id"],
        "resource_owner": response["pending_t2"][0]["resource_owner"],
        "run_id": gw.run_id,
        "ir_hash": response["trace"]["ir_hash"],
        "constants": dict(node["args"]),
        "endorse": [],
        "args_hash": record["args_hash"],
    }
    return response, record, pending


@pytest.fixture(scope="module")
def demo_runs() -> dict[str, dict]:
    return {name: run(name, demo_mode=True)[0] for name in ("S1", "S2", "S3")}


def test_sec_demo_trace_p01_review_screens_omit_l3_plaintext_and_secrets(demo_runs: dict[str, dict]) -> None:
    """SEC-DEMO-TRACE-P01, SEC-C1-P01, SEC-C1-P06, SEC-S14-P01, S1-P03, 계약 1.2, 계약 3.3.

    검토 화면 HTML에는 L3 값 원문, 그 원문의 내용 해시, 서명 키, 연결 토큰이 없다.
    화면이 읽지 않는 필드에 넣은 합성 값도 HTML에 없다.
    """
    secrets_in_test = _synthetic_secrets()
    stopped, _record, pending = _stopped_pay()
    plan = load_ir(_EXAMPLE_IR).raw
    pages = [
        render_session_status(demo_runs[name], scenario_name=name, nav=True)
        for name in ("S1", "S2", "S3")
    ]
    pages.append(render_session_status(stopped, scenario_name="S3", nav=True))
    pages.append(render_pending_t2(pending, nav=True, roots=[("audit_root", stopped["audit_root"])]))
    pages.append(render_plan_summary(plan, nav=True))
    for html in pages:
        assert _leaked(html, secrets_in_test) == []

    hidden = _synthetic_secrets()
    session = copy.deepcopy(demo_runs["S1"])
    session["connection_token"] = hidden["connection_token"]
    session["signing_key"] = hidden["signing_key"]
    session["state"]["memory"]["l3_store"] = {"title": hidden["l3_title"], "content_hash": hidden["l3_hash"]}
    session["trace"]["records"][0]["signature_hex"] = hidden["signing_key"]
    tainted_pending = copy.deepcopy(pending)
    tainted_pending["signature_hex"] = hidden["signing_key"]
    tainted_pending["connection_token"] = hidden["connection_token"]
    tainted_pending["l3_title"] = hidden["l3_title"]
    tainted_plan = copy.deepcopy(plan)
    tainted_plan["process"]["name"] = hidden["l3_title"]
    tainted_plan["signatures"] = [{
        "signature_hex": hidden["signing_key"],
        "connection_token": hidden["connection_token"],
    }]
    for node in tainted_plan["nodes"]:
        node["name"] = hidden["l3_title"]
        node["label"] = hidden["signing_key"]
    tainted_pages = [
        render_session_status(session, scenario_name="S1", nav=True),
        render_pending_t2(tainted_pending, nav=True),
        render_plan_summary(tainted_plan, nav=True),
    ]
    for html in tainted_pages:
        assert _leaked(html, hidden) == []


def test_s3_p05_pending_args_digest_matches_call(demo_runs: dict[str, dict]) -> None:
    """S3-P05, 계약 3.1, 계약 3.5.

    승인 대기 항목이 표시하는 인자 다이제스트는 대기 중 호출의 args_hash와 같다.
    """
    stopped, record, pending = _stopped_pay()
    call_digest = args_hash(pending["constants"])
    assert record["args_hash"] == call_digest
    assert pending["action_hash"] != call_digest

    gaps: list[str] = []
    approval = render_pending_t2(pending, state="pending", nav=True)
    if call_digest not in approval:
        gaps.append("ui_review.render_pending_t2 PAY")
    session_cases = (
        ("S3-stop", stopped),
        ("S1", demo_runs["S1"]),
        ("S3", demo_runs["S3"]),
    )
    for label, response in session_cases:
        html = render_session_status(response, scenario_name=label.split("-")[0], nav=True)
        for row in response["trace"]["records"]:
            digest = row.get("args_hash")
            if row.get("verdict") == "pending" and isinstance(digest, str) and digest not in html:
                gaps.append(f"ui_session.render_session_status {label} {row.get('transition_id')}")
    assert gaps == []


def test_ui_p02_review_screens_escape_user_input(demo_runs: dict[str, dict]) -> None:
    """UI-P02.

    검토 화면에 들어가는 사용자 입력 문자열은 이스케이프되어 문자로 보인다.
    detail, 세션 tool, 세션 reason은 test_ui_approval와 test_ui_session의 UI-P02가 확인한다.
    이 시험은 그 밖의 입력 필드를 확인한다.
    """
    cases: list[tuple[str, str, str]] = []

    payee = copy.deepcopy(_pending_block())
    payee["constants"]["payee"] = _MARKUP
    cases.append(("pending.payee", render_pending_t2(payee), _MARKUP))

    transition = copy.deepcopy(_pending_block())
    transition["transition_id"] = _ATTR
    cases.append(("pending.transition_id", render_pending_t2(transition), _ATTR))

    owner = copy.deepcopy(_pending_block())
    owner["resource_owner"] = _MARKUP
    cases.append(("pending.resource_owner", render_pending_t2(owner), _MARKUP))

    run_id = copy.deepcopy(_pending_block())
    run_id["run_id"] = _ATTR
    cases.append(("pending.run_id", render_pending_t2(run_id), _ATTR))

    amount = copy.deepcopy(_pending_block())
    amount["constants"]["amount"] = _MARKUP
    cases.append(("pending.amount", render_pending_t2(amount), _MARKUP))

    extra = copy.deepcopy(_pending_block())
    extra["constants"][_MARKUP] = "x"
    cases.append(("pending.constant_key", render_pending_t2(extra), _MARKUP))

    endorsed = copy.deepcopy(_pending_block())
    endorsed["endorse"] = [{
        "arg": "amount",
        "var": _MARKUP,
        "value": _ATTR,
        "source": _MARKUP,
        "source_currency": _ATTR,
    }]
    endorsed_html = render_pending_t2(endorsed)
    cases.append(("pending.endorse.var", endorsed_html, _MARKUP))
    cases.append(("pending.endorse.value", endorsed_html, _ATTR))

    approved = copy.deepcopy(_pending_block())
    approved["approval_id"] = _MARKUP
    approved["approver_id"] = _ATTR
    approved_html = render_pending_t2(approved, state="approved")
    cases.append(("pending.approval_id", approved_html, _MARKUP))
    cases.append(("pending.approver_id", approved_html, _ATTR))

    rooted = render_pending_t2(_pending_block(), roots=[(_MARKUP, "sha256:" + "ef" * 32)])
    cases.append(("pending.root_label", rooted, _MARKUP))

    formatted = copy.deepcopy(_pending_block())
    formatted["constants"]["payee"] = _FORMAT
    cases.append(("pending.payee_format", render_pending_t2(formatted), _FORMAT))

    plan = load_ir(_EXAMPLE_IR).raw
    process = copy.deepcopy(plan)
    process["process"]["id"] = "proc" + _MARKUP
    cases.append(("plan.process", render_plan_summary(process, run_id="run-1"), "proc" + _MARKUP))

    payee_plan = copy.deepcopy(plan)
    for node in payee_plan["nodes"]:
        if node.get("tool") == "gw.payment.create":
            node["args"]["payee"] = "payee" + _MARKUP
    cases.append(("plan.payee", render_plan_summary(payee_plan), "payee" + _MARKUP))

    run_plan = copy.deepcopy(plan)
    cases.append(("plan.run_id", render_plan_summary(run_plan, run_id="run" + _ATTR), "run" + _ATTR))

    role_plan = copy.deepcopy(plan)
    for role in role_plan["roles"]:
        if role["key"] == "B":
            role["key"] = "B" + _MARKUP
    for node in role_plan["nodes"]:
        if node.get("role") == "B":
            node["role"] = "B" + _MARKUP
    cases.append(("plan.role", render_plan_summary(role_plan), "B" + _MARKUP))

    session = copy.deepcopy(demo_runs["S1"])
    session["verdicts"][0]["step"] = _MARKUP
    session["verdicts"][0]["actual"]["reason_code"] = _ATTR
    session["trace"]["records"][0]["transition_id"] = _MARKUP
    session["state"]["marking"] = _ATTR
    session["state"]["memory"]["shared"] = [{
        "id": _MARKUP,
        "status": _ATTR,
        "conf": _MARKUP,
        "integ": "LOW",
        "derived_from": [_ATTR],
        "content_hash": "sha256:" + "12" * 32,
    }]
    session["state"]["counters"] = {_MARKUP: 1}
    session["flow_audit_root"] = "sha256:" + "34" * 32
    session["audit_root"] = "sha256:" + "56" * 32
    session_html = render_session_status(session, scenario_name=_MARKUP, nav=True)
    for name in ("session.step", "session.transition_id", "session.chunk_id", "session.counter", "session.scenario_name"):
        cases.append((name, session_html, _MARKUP))
    for name in ("session.reason_code", "session.marking", "session.chunk_status", "session.derived_from"):
        cases.append((name, session_html, _ATTR))

    format_session = copy.deepcopy(demo_runs["S1"])
    format_session["verdicts"][0]["step"] = _FORMAT
    cases.append((
        "session.step_format",
        render_session_status(format_session, scenario_name="S1"),
        _FORMAT,
    ))

    missed = [name for name, html, payload in cases if payload in html or visible(payload) not in html]
    assert missed == []
