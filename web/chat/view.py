"""공식 시나리오 S1·S2·S3의 채팅 화면 데이터.

`gateway.demo.session_view`와 IR 픽스처를 읽는다.
승인 카드 HTML에는 입력 요소를 넣지 않는다.
"""

from __future__ import annotations

import copy
import json
from html import escape
from typing import Any

from gateway.demo import session_view
from gateway.demo_approval import render_bundle_section
from gateway.enforce import FIXTURES
from gateway.plan_ir import load_ir
from gateway.projection import project_for_clearance
from gateway.types import CONF_ORDER, INTEG_ORDER, SCENARIOS, SEED_ONLY, ConfLevel

from display import payment_summary
from memory_panel import memory_panel

IR_FILES = {
    "S1": "ir/s1-meeting.json",
    "S2": "ir/s2-document.json",
    "S3": "ir/s3-payment.json",
}

_REASON_LINE = {
    "ok": "게이트웨이가 이 단계를 허용했습니다.",
    "pending_owner_approval": "게이트웨이가 이 행동을 승인 대기로 두었습니다.",
    "held_pending_declassification": "게이트웨이가 기밀 해제 승인을 대기 중입니다.",
    "transition_not_enabled": "게이트웨이가 현재 marking에서 이 전이를 거부했습니다.",
    "transition_not_in_plan": "게이트웨이가 계획 밖의 전이를 거부했습니다.",
    "no_direct_browser": "게이트웨이가 직접 브라우저 접속을 거부했습니다.",
    "idempotent_replay": "게이트웨이가 같은 행동 해시를 멱등 재전송으로 처리했습니다.",
}

_CARD_NOTE = "서명은 오너 CLI가 합니다. 이 카드는 조회 전용입니다."
_LATER_GRANT = "같은 런의 이후 감사 기록에 픽스처 승인이 있습니다."

EXAMPLE_REPLY = "예시 응답입니다. 공식 시나리오는 S1, S2, S3입니다. 이 입력은 로컬 화면에만 남습니다."

_CACHE: dict[str, dict[str, Any]] = {}


def lattice() -> dict[str, list[dict[str, Any]]]:
    blp = [
        {"level": level.value, "rank": CONF_ORDER[level]}
        for level in sorted(CONF_ORDER, key=CONF_ORDER.__getitem__)
    ]
    biba = [
        {"level": level.value, "rank": INTEG_ORDER[level]}
        for level in sorted(INTEG_ORDER, key=INTEG_ORDER.__getitem__)
    ]
    return {"blp": blp, "biba": biba}


def assistants() -> list[dict[str, str]]:
    path = FIXTURES / "tuples" / "project-members.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [
        {
            "id": subject["id"],
            "role": subject["role"],
            "source": "fixtures/tuples/project-members.json",
        }
        for subject in data.get("subjects", [])
        if subject.get("role") in ("owner", "orchestrator")
    ]
    rows.sort(key=lambda row: row["id"])
    return rows


def catalog() -> list[dict[str, Any]]:
    items = []
    for scenario in SCENARIOS:
        plan = load_ir(FIXTURES / IR_FILES[scenario])
        name = plan.raw["process"]["name"]
        items.append({
            "id": scenario,
            "scenario": scenario,
            "title": f"{scenario} · {name}",
            "example": False,
            "source": "fixture",
        })
    return items


def example_turn(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped in SCENARIOS:
        return {
            "example": True,
            "open_scenario": stripped,
            "text": f"예시 안내입니다. 공식 시나리오 {stripped} 화면을 엽니다.",
        }
    return {"example": True, "open_scenario": None, "text": EXAMPLE_REPLY}


def screen_for(scenario: str) -> dict[str, Any]:
    if scenario not in SCENARIOS:
        raise KeyError(scenario)
    if scenario not in _CACHE:
        _CACHE[scenario] = _build(scenario)
    return copy.deepcopy(_CACHE[scenario])


def screen_json(scenario: str) -> bytes:
    return json.dumps(
        screen_for(scenario),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _payment_summary_html(card: dict[str, Any]) -> str:
    """결제 도구의 금액과 받는 곳. 입력 JSON과 따로 둔다."""
    tool = card.get("tool")
    if not isinstance(tool, str) or "payment" not in tool.lower():
        return ""
    summary = payment_summary(card.get("args"))
    amount = escape(summary["amount"])
    payee = escape(summary["payee"])
    label = escape(f"결제 요약. 금액 {summary['amount']}. 받는 곳 {summary['payee']}.")
    return (
        f'    <div class="pay-summary" role="group" aria-label="{label}">\n'
        f'      <p class="pay-line" aria-hidden="true"><span class="pay-label">금액</span>'
        f'<span class="pay-value">{amount}</span></p>\n'
        f'      <p class="pay-line" aria-hidden="true"><span class="pay-label">받는 곳</span>'
        f'<span class="pay-value">{payee}</span></p>\n'
        "    </div>\n"
    )


def render_approval_card(card: dict[str, Any]) -> str:
    """승인 카드 markup. form, button, input을 만들지 않는다."""
    card = _project_row(card)
    rows = [
        ("도구", card.get("tool")),
        ("전이", card.get("transition_id")),
        ("위험 등급", card.get("risk_tier")),
        ("사유", card.get("reason_code")),
        ("인자", _format_fact(card.get("args")) if card.get("args") else None),
        ("행위자", card.get("actor_id")),
        ("BLP", _pair(card.get("labels"), "conf")),
        ("Biba", _pair(card.get("labels"), "integ")),
        ("taint", _taint_text(card.get("session_taint"))),
        ("marking 전", card.get("marking_before")),
        ("marking 후", card.get("marking_after")),
        ("시나리오", card.get("scenario")),
        ("seed", card.get("seed")),
        ("단계", card.get("step")),
        ("args_hash", card.get("args_hash")),
        ("action_hash", card.get("action_hash")),
        ("출처", card.get("source")),
    ]
    body = "\n".join(
        f"      <dt>{escape(label)}</dt><dd><code>{escape(str(value))}</code></dd>"
        for label, value in rows
        if value is not None and value != ""
    )
    note = escape(str(card.get("note") or _CARD_NOTE))
    footnote = card.get("footnote")
    extra = f"\n    <p>{escape(str(footnote))}</p>" if footnote else ""
    summary = _payment_summary_html(card)
    summary_block = f"{summary}" if summary else ""
    return (
        '<article class="approval-card wait-card" data-readonly="true">\n'
        "    <h3>⏳ 확인 대기</h3>\n"
        f"{summary_block}"
        f"    <p>{note}</p>{extra}\n"
        "    <dl>\n"
        f"{body}\n"
        "    </dl>\n"
        "</article>"
    )


def render_bundle_card(signed: dict[str, Any], pending: Any = (), reason: Any = None) -> str:
    """묶음 승인 카드 markup. 게이트웨이 데모 승인 화면과 같은 구역을 쓰고 입력 요소를 만들지 않는다."""
    section = render_bundle_section(signed, pending, reason)
    return (
        '<article class="approval-card bundle-card" data-readonly="true">\n'
        f"    <p>{escape(_CARD_NOTE)}</p>\n"
        f"{section}\n"
        "</article>"
    )


def _build(scenario: str) -> dict[str, Any]:
    session = session_view(scenario, SEED_ONLY, stop_at_pending=False)
    response = session["run"]
    plan = load_ir(FIXTURES / IR_FILES[scenario])
    records = [_audit_row(row) for row in response["trace"]["records"]]
    pending_steps = iter(_audit_row(row) for row in session["pending_history"])
    end_panel = _panel(session)
    first_hold = _panel(session_view(scenario, SEED_ONLY)) if scenario == "S3" else None

    process = plan.raw["process"]["name"]
    memory = response["state"]["memory"]
    # The session GET uses this escaped projection for every message cursor.
    memory_display = memory_panel(memory)
    end_panel["memory"] = memory_display
    messages: list[dict[str, Any]] = [{
        "id": f"{scenario}:user",
        "role": "user",
        "example": False,
        "text": f"시나리오 {scenario}\nseed {SEED_ONLY}\n{process}",
        "cards": [],
        "cursor": _cursor([], None),
    }]
    for verdict in response["verdicts"]:
        actual = verdict["actual"]
        cards = []
        cursor = end_panel
        if actual["decision"] == "pending":
            matched = next(pending_steps)
            cards.append(_card(scenario, verdict["step"], matched, plan, records))
            if first_hold is not None and matched["seq"] == first_hold["audit"][-1]["seq"]:
                cursor = first_hold
            else:
                cursor = _cursor(records[:matched["seq"] + 1], matched)
        messages.append({
            "id": f"{scenario}:{verdict['step']}",
            "role": "assistant",
            "example": False,
            "text": _step_text(verdict["step"], actual),
            "cards": cards,
            "cursor": cursor,
        })

    for message in messages:
        message["cursor"]["memory"] = memory_display

    focus = next((item["id"] for item in messages if item["cards"]), messages[-1]["id"])
    panel = next(item["cursor"] for item in messages if item["id"] == focus)
    return {
        "id": scenario,
        "scenario": scenario,
        "seed": SEED_ONLY,
        "source": "fixture",
        "example": False,
        "title": f"{scenario} · {process}",
        "focus_message_id": focus,
        "lattice": lattice(),
        "assistants": assistants(),
        "run": _screen_value({
            "pass": response["pass"],
            "audit_root": response["audit_root"],
            "steps_auto": response["steps_auto"],
            "steps_held": response["steps_held"],
            "ir_hash": response["trace"]["ir_hash"],
            "process": process,
            "marking": response["state"]["marking"],
            "memory": {
                "l3_labeled_in_shared": memory["l3_labeled_in_shared"],
                "hospital_plaintext_in_shared": memory["hospital_plaintext_in_shared"],
            },
            "counters": response["state"]["counters"],
            "approvals": response["trace"]["approvals"],
        }),
        "messages": messages,
        "panel": panel,
        "end_panel": end_panel,
    }


def _screen_value(value: Any) -> Any:
    return project_for_clearance(value, clearance=ConfLevel.L1_TEAM)


def _project_row(row: dict[str, Any]) -> dict[str, Any]:
    projected = _screen_value(row)
    if "withheld" in projected:
        return projected
    # These fields describe the audit labels shown on screen.
    for key in ("labels", "session_taint", "taint"):
        if key in row:
            metadata = row[key]
            projected[key] = (
                {
                    name: _screen_value(metadata[name]) for name in ("conf", "integ") if name in metadata
                }
                if isinstance(metadata, dict) else _screen_value(metadata)
            )
    return projected


def _audit_row(row: dict[str, Any]) -> dict[str, Any]:
    public = {key: value for key, value in row.items() if key not in ("verdict", "reason")}
    return {**public, "decision": row["verdict"], "reason_code": row["reason"]}


def _panel(session: dict[str, Any]) -> dict[str, Any]:
    return {
        "actors": [_project_row(actor) for actor in session["actors"]],
        "pending_t2": [_pending_row(_audit_row(row)) for row in session["pending_t2"]],
        "pending_other": [_pending_row(_audit_row(row)) for row in session["pending_other"]],
        "audit": [_project_row(_audit_row(row)) for row in session["audit"]],
        "audit_count": session["audit_count"],
        "marking": _screen_value(session["marking"]),
    }


def _cursor(records: list[dict[str, Any]], hold: dict[str, Any] | None) -> dict[str, Any]:
    taints = {row["actor_id"]: row["session_taint"] for row in records if row["session_taint"] is not None}
    labels = {row["actor_id"]: row["labels"] for row in records if row["labels"] is not None}
    actors = [{
        "actor_id": actor,
        "blp": taints.get(actor, {}).get("conf"),
        "biba": taints.get(actor, {}).get("integ"),
        "taint": taints.get(actor),
        "labels": labels.get(actor),
    } for actor in sorted(taints.keys() | labels.keys())]
    return {
        "actors": [_project_row(actor) for actor in actors],
        "pending_t2": [_pending_row(hold)] if hold and hold["risk_tier"] == "T2" else [],
        "pending_other": [_pending_row(hold)] if hold and hold["risk_tier"] != "T2" else [],
        "audit": [_project_row(row) for row in records[-8:]],
        "audit_count": len(records),
        "marking": _screen_value(records[-1]["marking_after"]) if records else None,
    }


def _pending_row(rec: dict[str, Any]) -> dict[str, Any]:
    rec = _project_row(rec)
    if rec.get("withheld") is True:
        return rec
    return {
        "seq": rec.get("seq"),
        "tool": rec.get("tool"),
        "transition_id": rec.get("transition_id"),
        "risk_tier": rec.get("risk_tier"),
        "reason_code": rec.get("reason_code"),
        "actor_id": rec.get("actor_id"),
        "owner_id": rec.get("owner_id"),
        "action_hash": rec.get("action_hash"),
        "labels": rec.get("labels"),
        "session_taint": rec.get("session_taint"),
        "marking_after": rec.get("marking_after"),
    }


def _card(scenario: str, step: str, rec: dict[str, Any], plan: Any, records: list[dict[str, Any]]) -> dict[str, Any]:
    later = _later_grant(records, rec)
    note = _CARD_NOTE
    card = {
        "readonly": True,
        "title": "확인 대기",
        "scenario": scenario,
        "seed": SEED_ONLY,
        "step": step,
        "tool": rec.get("tool"),
        "transition_id": rec.get("transition_id"),
        "risk_tier": rec.get("risk_tier"),
        "reason_code": rec.get("reason_code"),
        "actor_id": rec.get("actor_id"),
        "labels": rec.get("labels"),
        "session_taint": rec.get("session_taint"),
        "marking_before": rec.get("marking_before"),
        "marking_after": rec.get("marking_after"),
        "args": _node_args(plan, rec.get("transition_id")),
        "args_hash": rec.get("args_hash"),
        "action_hash": rec.get("action_hash"),
        "source": "fixture",
        "note": note,
        "footnote": _LATER_GRANT if later else None,
    }
    card = _project_row(card)
    card["html"] = render_approval_card(card)
    return card


def _later_grant(records: list[dict[str, Any]], rec: dict[str, Any]) -> bool:
    tid = rec.get("transition_id")
    if not isinstance(tid, str):
        return False
    return any(
        other["seq"] > rec["seq"]
        and other.get("tool") == "gw.approval.grant"
        and other.get("transition_id") == tid
        and other.get("decision") == "allow"
        for other in records
    )


def _node_args(plan: Any, transition_id: Any) -> dict[str, Any] | None:
    if not isinstance(transition_id, str):
        return None
    node = plan.nodes.get(transition_id)
    if not isinstance(node, dict):
        return None
    args = node.get("args")
    if not isinstance(args, dict) or not args:
        return None
    return args


def _step_text(step: str, actual: dict[str, Any]) -> str:
    actual = _screen_value(actual)
    reason = actual.get("reason_code")
    decision = actual.get("decision")
    line = _REASON_LINE.get(reason, str(reason))
    facts = []
    for key in sorted(actual):
        if key in ("decision", "reason_code"):
            continue
        facts.append(f"{key}: {_format_fact(actual[key])}")
    text = f"{line}\n{step} · {decision} · {reason}"
    if facts:
        text += "\n" + "\n".join(facts)
    return text


def _format_fact(value: Any) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key}={_format_fact(value[key])}" for key in sorted(value))
    if isinstance(value, list):
        return ", ".join(_format_fact(item) for item in value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return str(value)


def _pair(labels: Any, key: str) -> str | None:
    if not isinstance(labels, dict):
        return None
    value = labels.get(key)
    return None if value is None else str(value)


def _taint_text(taint: Any) -> str | None:
    if not isinstance(taint, dict):
        return None
    conf, integ = taint.get("conf"), taint.get("integ")
    if conf is None and integ is None:
        return None
    return f"conf {conf} · integ {integ}"
