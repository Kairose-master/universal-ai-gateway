"""Project real audit records into the read-only chat screen contract."""

import json
from html import escape

from gateway.enforce import FIXTURES
from gateway.types import CONF_ORDER, INTEG_ORDER

AUDIT_KEYS = (
    "seq", "actor_id", "owner_id", "lane", "tool", "transition_id", "decision",
    "reason_code", "risk_tier", "labels", "session_taint", "marking_before", "marking_after",
    "args_hash", "approval_action_hash", "approver_id", "declass_rule_id",
)
PENDING = {
    "pending_owner_approval": "pending_t2",
    "held_pending_declassification": "pending_other",
}
PENDING_KEYS = (
    "seq", "tool", "transition_id", "risk_tier", "reason_code", "actor_id", "owner_id",
    "labels", "session_taint", "marking_after",
)
TEXT = {
    "W1": ("일정 조율과 회의 생성", "가능한 시간의 교집합을 찾아 회의를 만들어 주세요."),
    "W2": ("견적 조회·보증·결제·알림", "견적을 확인하고 승인된 금액으로 결제한 뒤 알림을 보내 주세요."),
    "W3": ("외부 MCP 조회와 공용 문서 병합", "외부 일정을 조회하고 공용 문서 doc-1을 병합해 주세요."),
}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def snapshot(records, actors, pending):
    return {
        "actors": [actors[actor] for actor in sorted(actors)],
        **{bucket: [rows[tid] for tid in sorted(rows)] for bucket, rows in pending.items()},
        "audit": records[-8:],
        "audit_count": len(records),
        "marking": records[-1]["marking_after"] if records else None,
    }


def approval_card(scenario, row, records, args):
    later = any(
        other["seq"] > row["seq"] and other["transition_id"] == row["transition_id"]
        and other["decision"] == "allow"
        and (other["tool"] == "gw.approval.grant" or other["approver_id"] is not None)
        for other in records
    )
    card = {
        key: row[key] for key in ("tool", "transition_id", "risk_tier", "reason_code",
                                 "actor_id", "labels", "session_taint", "marking_before",
                                 "marking_after", "args_hash")
    }
    card.update(
        readonly=True, title="승인 대기", scenario=scenario, seed=42,
        step=row["transition_id"], args=args, action_hash=row["approval_action_hash"],
        source="fixture", note="재생용 승인 기록입니다. 이 카드는 조회 전용입니다.",
        footnote="같은 런의 이후 감사 기록에 승인이 있습니다." if later else None,
    )
    fields = (
        ("도구", card["tool"]), ("전이", card["transition_id"]), ("위험 등급", card["risk_tier"]),
        ("사유", card["reason_code"]), ("행위자", card["actor_id"]),
        ("인자", json.dumps(args, ensure_ascii=False, sort_keys=True) if args else None),
        ("action_hash", card["action_hash"]),
    )
    rows = "".join(f"<dt>{label}</dt><dd><code>{escape(str(value))}</code></dd>"
                   for label, value in fields if value is not None)
    footnote = f"<p>{escape(card['footnote'])}</p>" if card["footnote"] else ""
    card["html"] = (f'<article class="approval-card" data-readonly="true"><h3>{card["title"]}</h3>'
                    f'<p>{card["note"]}</p>{footnote}<dl>{rows}</dl></article>')
    return card


def record_text(scenario, row, original, steps):
    decision = f'{row["decision"]} / {row["reason_code"]}'
    text = f'{row["actor_id"] or "gateway"} · {row["tool"]} · {row["transition_id"] or "-"}\n{decision}'
    tool = row["tool"]
    if scenario == "W1":
        if tool == "gw.calendar.availability":
            text += "\n가능 여부를 슬롯당 1비트로 반환했습니다."
        elif tool == "gw.calendar.intersection":
            slot = next(step["slot"] for step in steps if step["step_id"] == "s1.intersection")
            text += f"\n공통 슬롯 {slot}."
        elif row["reason_code"] == "held_pending_declassification":
            text += "\nL3 원문을 공용 목적지에 쓰는 작업을 보류했습니다."
    elif scenario == "W2":
        if original.get("endorsed"):
            text += f'\n외부 견적({original["source_node"]})의 30,000 KRW를 결제 오너가 보증하고 결제했습니다.'
        elif row["transition_id"] == "01_QUOTE" and row["decision"] == "allow":
            text += "\n외부 견적 30,000 KRW · EXTERNAL/LOW."
        elif row["transition_id"] == "03_MSG" and row["decision"] == "allow":
            text += "\n계획과 허용 목록에 있는 수신자에게 모의 알림을 보냈습니다."
    elif tool == "gw.external.calendar_lookup":
        text += "\n외부 응답에 붙은 자체 라벨을 무시하고 EXTERNAL/LOW로 처리했습니다."
    elif row["reason_code"] == "low_integrity_t2":
        deny = next(step for step in steps if step["step_id"] == "message_send")
        text += f'\n상류 호출 {deny["upstream_calls"]}회 · 효과 {deny["effects"]}회.'
    elif tool == "gw.doc.merge_section":
        text += "\n별도 세션의 owner-B가 doc-1의 신뢰된 섹션을 병합했습니다."
    return text


def build_screen(result, gw, *, counts):
    scenario = result["scenario"]
    title, prompt = TEXT[scenario]
    records = [
        {**{name: row.get(name) for name in AUDIT_KEYS}, "record_hash": digest}
        for row, digest in zip(gw.audit.records, gw.audit.hashes)
    ]
    actors = {}
    pending = {bucket: {} for bucket in PENDING.values()}
    approvals = []
    messages = [{
        "id": f"{scenario}:user", "role": "user", "example": False, "text": prompt,
        "cards": [], "cursor": snapshot([], actors, pending),
    }]
    for i, (row, original) in enumerate(zip(records, gw.audit.records)):
        actor, taint, labels = row["actor_id"], row["session_taint"], row["labels"]
        if actor and (taint or labels):
            prior = actors.get(actor, {})
            taint = taint or prior.get("taint")
            actors[actor] = {"actor_id": actor, "taint": taint, "labels": labels or prior.get("labels"),
                             "blp": (taint or {}).get("conf"), "biba": (taint or {}).get("integ")}
        tid = row["transition_id"]
        cards = []
        action = row["approval_action_hash"]
        if tid and row["reason_code"] in PENDING:
            bucket = PENDING[row["reason_code"]]
            pending[bucket][tid] = {**{key: row[key] for key in PENDING_KEYS}, "action_hash": action}
            node = gw.ir.nodes.get(tid, {}) if gw.ir else {}
            # Only publish reviewed, synthetic constants that are safe to display.
            args = {k: v for k, v in node.get("args", {}).items() if k in {"recipient", "currency", "amount"}}
            if scenario == "W2" and tid == "02_PAY":
                quote = next(step for step in result["steps"] if step["step_id"] == "gw.browser.act")
                args["amount"] = quote["amount"]
            cards.append(approval_card(scenario, row, records, args or None))
        if row["decision"] == "allow" and row["approver_id"] and action:
            for bucket in pending.values():
                bucket.pop(tid, None)
            approval = {key: row[key] for key in ("transition_id", "approval_action_hash", "approver_id")}
            if approval not in approvals:
                approvals.append(approval)
        messages.append({
            "id": f"{scenario}:{row['seq']}", "role": "assistant", "example": False,
            "text": record_text(scenario, row, original, result["steps"]), "cards": cards,
            "cursor": snapshot(records[:i + 1], actors, pending),
        })
    focus = next((message for message in messages if message["cards"]), messages[-1])
    subjects = json.loads((FIXTURES / "tuples/project-members.json").read_text(encoding="utf-8"))["subjects"]
    assistants = [
        {"id": subject["id"], "role": subject["role"], "source": "fixtures/tuples/project-members.json"}
        for subject in sorted(subjects, key=lambda subject: subject["id"])
        if subject["role"] in ("owner", "orchestrator")
    ]
    state = gw.state()
    process = gw.ir.raw["process"]["name"] if gw.ir else title
    audit_root = result.get("flow_audit_root", result["audit_root"])
    return {
        "id": scenario, "scenario": scenario, "seed": 42, "source": "fixture", "example": False,
        "title": f"{scenario} · {title}", "focus_message_id": focus["id"],
        "lattice": {
            scale: [{"level": level.value, "rank": order[level]} for level in sorted(order, key=order.get)]
            for scale, order in (("blp", CONF_ORDER), ("biba", INTEG_ORDER))
        },
        "assistants": assistants,
        "run": {
            "pass": result["pass"], "audit_root": audit_root, "steps_auto": counts[0], "steps_held": counts[1],
            "ir_hash": gw.ir_hash, "process": process, "marking": state["marking"], "counters": state["counters"],
            "memory": {key: state["memory"][key] for key in ("l3_labeled_in_shared", "hospital_plaintext_in_shared")},
            "approvals": approvals,
        },
        "messages": messages, "panel": focus["cursor"], "end_panel": messages[-1]["cursor"],
        "demo_mode": "replay",
        "trace": {"records": records, "result_hash": result["result_hash"]},
    }
