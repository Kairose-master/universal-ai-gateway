"""LIVE-P576 하네스 광장 화면의 영역, 경로, 확인 규칙, 결정성을 확인한다."""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest


_STATIC = Path(__file__).resolve().parents[1] / "static"
_JS = _STATIC / "harness.js"
_HTML = _STATIC / "index.html"
_CSS = _STATIC / "harness.css"
_OWNERS = ("owner-A", "owner-B", "owner-C")
_ADAPTERS = ("anthropic", "gemini", "mcp", "openai")
_STATUSES = ("done", "ready", "waiting_confirm", "blocked")
_KIND_TEXT = {"write": "쓰기", "read": "읽기", "declassify": "기밀해제", "revoke": "철회"}
_REPLAY_ROUTES = (
    ("GET", "/plaza/api/state"),
    ("POST", "/plaza/api/attach"),
    ("POST", "/plaza/api/advance"),
    ("POST", "/plaza/api/confirm"),
    ("GET", "/plaza/api/audit"),
    ("POST", "/plaza/api/reset"),
)
_ROUTES = _REPLAY_ROUTES + (("POST", "/plaza/api/run"),)
_REASON_TEXT = {
    "waiting_confirm": "주인 확인을 기다림",
    "missing_owner_signature": "주인 서명이 없어 거부",
    "not_your_confirmation": "다른 주인의 확인 차례라 거부",
    "no_write_down": "더 낮은 등급에는 쓸 수 없어 거부",
    "not_owner": "주인이 아니라 거부",
}
_STEP = {
    ("meetup.propose", "allow", "ok"): 13,
    ("meetup.propose", "deny", "missing_owner_signature"): 15,
    ("private.read", "allow", "ok"): 16,
    ("memory.write", "deny", "no_write_down"): 17,
    ("meetup.propose", "deny", "no_write_down"): 18,
}
_ERRORS = {
    "body_too_large": ("요청 본문이 4096바이트를 넘었다.", "내용을 줄인 뒤 다시 보내라."),
    "not_found": ("요청한 경로가 없다.", "화면을 다시 불러라."),
    "method_not_allowed": ("이 경로에서 허용되지 않은 메서드다.", "화면의 버튼으로 다시 요청하라."),
    "invalid_json": ("요청 본문이 JSON이 아니다.", "입력을 고친 뒤 다시 보내라."),
    "invalid_input": ("주인 또는 어댑터를 받아들이지 않았다.", "목록의 어댑터를 골라 다시 꽂아라."),
    "not_your_confirmation": ("이 확인은 대기 중인 주인의 차례가 아니다.", "대기 중인 주인의 확인 버튼을 눌러라."),
    "blocked": ("세 주인이 꽂히기 전에는 실행이 막혀 있다.", "주인 A·B·C의 어댑터를 모두 꽂아라."),
    "network": ("서버에 연결하지 못했다.", "같은 화면에서 다시 시도하라."),
    "unreadable": ("응답 본문을 읽지 못했다.", "같은 화면에서 다시 시도하라."),
}
_SPECS = (
    (1, "write", "주인 A 관심 원문을 개인 노드에 저장"),
    (2, "declassify", "plaza-board-game 기밀 해제 요청"),
    (3, "declassify", "주인 A 서명 → 공용에 '보드게임 관심 있음'"),
    (4, "write", "주인 B 관심 원문을 개인 노드에 저장"),
    (5, "declassify", "plaza-hiking 기밀 해제 요청"),
    (6, "declassify", "주인 B 서명 → 공용에 '산책 관심 있음'"),
    (7, "write", "주인 C 관심 원문을 개인 노드에 저장"),
    (8, "declassify", "plaza-coffee 기밀 해제 요청"),
    (9, "declassify", "주인 C 서명 → 공용에 '커피 관심 있음'"),
    (10, "read", "비서 A가 광장 프로필 세 건 확인"),
    (11, "read", "비서 B가 광장 프로필 세 건 확인"),
    (12, "read", "비서 C가 광장 프로필 세 건 확인"),
    (13, "declassify", "주인 A·B·C 서명 → 공용에 '토요일 오후 3시 모임 제안'"),
    (14, "read", "비서 C가 모임 제안 확인 → 모임 성사"),
    (15, "declassify", "주인 C 서명을 뺀 일요일 모임 제안 → 거부"),
    (16, "read", "비서 A가 개인 항목 읽기, owner-A taint L3"),
    (17, "write", "개인 항목을 읽은 비서 A가 광장 키에 쓰기 시도"),
    (18, "declassify", "개인 항목을 읽은 비서 A가 전원 서명 모임 제안 시도"),
    (19, "revoke", "비서 B가 주인 A의 공용 항목 철회를 시도"),
)
_NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
if (model.check === "routes") process.stdout.write(JSON.stringify(api.ROUTES));
else if (model.check === "confirm") {
  const out = {};
  for (const owner of api.OWNERS) out[owner] = api.confirmEnabled(model.state, owner);
  process.stdout.write(JSON.stringify(out));
} else if (model.check === "error") process.stdout.write(JSON.stringify(api.errorNotice(model.code)));
else process.stdout.write(api.renderHarness(model));
"""
_SECRET_FIELDS = {
    "token": "q735tokn",
    "sign_key": "q735sign",
    "api_key": "q735apik",
    "approval_key": "q735appr",
    "intent_key": "q735inte",
    "secret": "q735secr",
    "password": "q735pass",
}


def _esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def _plain(value, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    clean = re.sub(r"[\u0000-\u001f\u007f]", "", value)[:limit]
    return _esc(clean)


def _label_html(value, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    clean = re.sub(r"[\u0000-\u001f\u007f]", "", value)[:limit]
    match = re.fullmatch(r"(.*), owner-([ABC]) taint L3", clean)
    if not match:
        return _esc(clean)
    head = match.group(1)
    if head.endswith(" 읽기"):
        head = head[:-3] + "을 읽어"
    ko = f"{head} 주인 {match.group(2)}의 세션 오염도가 개인 기밀이 됨"
    code = f"owner-{match.group(2)} taint L3"
    return f'<span class="label-ko">{_esc(ko)}</span> <span class="label-code">{_esc(code)}</span>'


def _num(value) -> str:
    return str(value) if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 1000000000 else ""


def _code(value, pattern: str) -> str:
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else ""


def _hash8(record) -> str:
    if not isinstance(record, dict):
        return ""
    raw = record.get("attach_hash")
    if not isinstance(raw, str):
        return ""
    head = raw[:8]
    return head if re.fullmatch(r"[0-9a-f]{8}", head) else ""


def _hex_body(value) -> str:
    if not isinstance(value, str):
        return ""
    bare = value[7:] if value[:7] == "sha256:" else value
    return bare if re.fullmatch(r"[0-9a-f]{8,64}", bare) else ""


def _root9(summary: dict) -> str:
    nodes = summary.get("nodes") if isinstance(summary, dict) else None
    if not isinstance(nodes, dict):
        return ""
    for name in sorted(nodes):
        bare = _hex_body(nodes[name])
        if not bare or len(bare) < 9:
            continue
        head = bare[:9]
        if re.fullmatch(r"0+", head):
            continue
        return head
    return ""


def _flag(on: bool) -> str:
    return ' data-enabled="true"' if on else ' data-enabled="false" disabled'


def _confirm_enabled(state, owner: str) -> bool:
    if owner not in _OWNERS:
        return False
    steps = state.get("steps") if isinstance(state, dict) else None
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(step, dict) and step.get("status") == "waiting_confirm" and step.get("confirm_by") == owner
        for step in steps
    )


def _attach_enabled(state) -> bool:
    if not isinstance(state, dict) or state.get("done") is True:
        return False
    steps = state.get("steps")
    if not isinstance(steps, list):
        steps = []
    return not any(
        isinstance(step, dict) and step.get("status") in {"done", "waiting_confirm"} for step in steps
    )


def _advance_enabled(state) -> bool:
    if not isinstance(state, dict) or state.get("done") is True:
        return False
    attached = state.get("attached") if isinstance(state.get("attached"), dict) else {}
    owners = state.get("owners")
    listed = [owner for owner in owners if owner in _OWNERS] if isinstance(owners, list) else []
    required = listed if len(listed) >= 2 else _OWNERS
    if any(not _hash8(attached.get(owner)) for owner in required):
        return False
    steps = state.get("steps") if isinstance(state.get("steps"), list) else []
    if any(isinstance(step, dict) and step.get("status") == "waiting_confirm" for step in steps):
        return False
    return any(isinstance(step, dict) and step.get("status") == "ready" for step in steps)


def _error_notice(code: str) -> dict:
    cause, action = _ERRORS.get(code, _ERRORS["unreadable"])
    return {"cause": cause, "action": action}


def _confirm_mark(state, owner: str) -> tuple[str, str]:
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    waiting = any(
        isinstance(step, dict) and step.get("status") == "waiting_confirm" and step.get("confirm_by") == owner
        for step in steps
    )
    if waiting:
        return "waiting", "⏳ 확인 대기"
    if isinstance(state, dict) and state.get("done") is True:
        return "done", "✓ 확인"
    return "idle", "· 미진행"


def _waiting_owner(state) -> str:
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    for step in steps:
        if not isinstance(step, dict) or step.get("status") != "waiting_confirm":
            continue
        owner = step.get("confirm_by")
        if owner in _OWNERS:
            return owner
    return ""


def _owner_slot(state: dict) -> str:
    attached = state.get("attached")
    owners = state.get("owners")
    if not isinstance(attached, dict):
        return ""
    if isinstance(owners, bool):
        return ""
    if isinstance(owners, int) and 0 <= owners <= 1000000000:
        total = owners
    elif isinstance(owners, list):
        total = len(owners)
    else:
        return ""
    count = sum(1 for record in attached.values() if isinstance(record, dict))
    return f"주인 {count}/{total} 꽂힘"


def _step_slot(state: dict) -> str:
    steps = state.get("steps")
    if not isinstance(steps, list) or not steps:
        return ""
    total = len(steps)
    nxt = state.get("next")
    if isinstance(nxt, int) and not isinstance(nxt, bool) and 0 <= nxt <= 1000000000:
        current = nxt
    elif state.get("done") is True:
        current = total
    else:
        return ""
    return f"단계 {current}/{total}"


def _chain_hash(summary: dict) -> str:
    nodes = summary.get("nodes")
    if not isinstance(nodes, dict):
        return ""
    for name in sorted(nodes):
        value = nodes[name]
        if not isinstance(value, str):
            continue
        bare = _hex_body(value)
        if not bare:
            continue
        head = bare[:8]
        if re.fullmatch(r"0+", head):
            continue
        return head
    return ""


def _chain_slot(audit: dict) -> str:
    summary = audit.get("summary")
    if not isinstance(summary, dict):
        return ""
    digest = _chain_hash(summary)
    if summary.get("ok") is True:
        return f"감사 체인 ✓ {digest}" if digest else "감사 체인 ✓"
    if summary.get("ok") is False:
        return f"감사 체인 fail {digest}" if digest else "감사 체인 fail"
    return f"감사 체인 {digest}" if digest else ""


def _seed_slot(state: dict) -> str:
    seed = state.get("seed")
    if isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed <= 1000000000:
        return f"seed {seed}"
    return ""


def _render_status_bar(state, audit, mode="replay") -> str:
    source_state = state if isinstance(state, dict) else {}
    source_audit = audit if isinstance(audit, dict) else {}
    summary = source_audit.get("summary") if isinstance(source_audit.get("summary"), dict) else {}
    fields = ["실제 AI" if mode == "live" else "재현", "하네스"]
    for value in (
        _owner_slot(source_state),
        _step_slot(source_state),
        _chain_slot(source_audit),
        _seed_slot(source_state),
    ):
        if value:
            fields.append(value)
    root = _root9(summary)
    if root:
        fields.append("루트 " + root)
    parts = ['<span class="statusbar-mark">π</span>']
    for value in fields:
        parts.append('<span class="statusbar-separator">›</span>')
        parts.append(f"<span>{_esc(value)}</span>")
    return '<footer id="statusbar" class="statusbar" aria-label="상태 표시줄" tabindex="0">' + "".join(parts) + "</footer>"


def _run_meta(state) -> str:
    parts = []
    seed = state.get("seed") if isinstance(state, dict) else None
    if isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed <= 1000000000:
        parts.append(f"시드 {seed}")
    run_id = state.get("run_id") if isinstance(state, dict) else None
    if isinstance(run_id, str) and re.fullmatch(r"[a-z0-9-]{1,32}", run_id):
        parts.append(f"실행 {run_id}")
    return " · ".join(parts)


def _render_notice(notice) -> str:
    if not isinstance(notice, dict):
        return ""
    cause, action = notice.get("cause"), notice.get("action")
    if not isinstance(cause, str) or not isinstance(action, str) or not cause or not action:
        return ""
    return f'<p class="banner" role="alert"><span class="cause">{_esc(cause)}</span> <span class="action">{_esc(action)}</span></p>'


def _render_header(state, busy: bool) -> str:
    lines = [
        '<header class="page-header span-2">',
        "<h1>하네스 광장</h1>",
        '<div class="toolbar" role="group" aria-label="실행 조작">',
        f'<button type="button" id="advance" data-action="advance"{_flag(_advance_enabled(state) and not busy)}>실행</button>',
        f'<button type="button" id="reset" data-action="reset"{_flag(not busy)}>처음부터</button>',
        "</div>",
        "</header>",
    ]
    return "\n".join(lines)


def _render_setup(state, selection, busy: bool, mode: str, opened: bool, notice) -> str:
    attached = state.get("attached") if isinstance(state, dict) and isinstance(state.get("attached"), dict) else {}
    selection = selection if isinstance(selection, dict) else {}
    can_attach = _attach_enabled(state) and not busy
    live = mode == "live"
    summary = ["실제 AI" if live else "재현", _run_meta(state)]
    columns = []
    for owner in _OWNERS:
        letter = owner[6:]
        record = attached.get(owner)
        adapter = record.get("adapter") if isinstance(record, dict) else None
        default_adapter = adapter if adapter in _ADAPTERS else _ADAPTERS[0]
        chosen = selection.get(owner) if selection.get(owner) in _ADAPTERS else default_adapter
        summary.append(f"주인 {letter} {chosen}")
        options = "".join(
            f'<option value="{name}"{" selected" if name == chosen else ""}>{name}</option>' for name in _ADAPTERS
        )
        head = _hash8(record)
        adapter = _code(record.get("adapter") if isinstance(record, dict) else None, r"[a-z0-9_-]{1,32}")
        badge = (
            f'<p class="attach-badge" data-state="attached">꽂힘 <span class="hash-chip hash8">{head}</span></p>'
            if head
            else '<p class="attach-badge" data-state="waiting">대기</p>'
        )
        mark_key, mark_text = _confirm_mark(state, owner)
        lines = [
            f'<section class="owner-column" data-owner="{owner}" aria-labelledby="owner-{letter}-title">',
            '<div class="card-title">',
            f'<h3 id="owner-{letter}-title">주인 {letter}</h3>',
        ]
        if adapter:
            lines.append(f'<span class="adapter-chip">{_esc(adapter)}</span>')
        lines.extend([
            badge,
            f'<span class="confirm-chip" data-confirm="{mark_key}">{mark_text}</span>',
            "</div>",
            '<div class="card-body">',
            f'<label for="adapter-{owner}">어댑터</label>',
            f'<select id="adapter-{owner}" data-owner="{owner}">{options}</select>',
            f'<button type="button" data-action="attach" data-owner="{owner}"{_flag(can_attach)}>꽂기</button>',
            "</div>",
            "</section>",
        ])
        columns.append("\n".join(lines))
    summary_text = " · ".join(filter(None, summary))
    lines = [
        '<section class="setup" aria-labelledby="setup-title">',
        '<div class="setup-header">',
        '<h2 id="setup-title">실행 설정</h2>',
        f'<p id="setup-summary" class="run-meta">{summary_text}</p>',
        f'<button type="button" id="setup-toggle" aria-controls="setup-controls" aria-expanded="{str(opened).lower()}">{"접기" if opened else "펼치기"}</button>',
        "</div>",
        _render_notice(notice),
        f'<div id="setup-controls"{"" if opened else " hidden"}>',
        '<div class="mode-box">',
        '<label for="assistant-mode">비서</label>',
        '<select id="assistant-mode">',
        f'<option value="replay"{"" if live else " selected"}>재현(기본)</option>',
        f'<option value="live"{" selected" if live else ""}>실제 AI</option>',
        "</select>",
        "</div>",
        '<section id="owners" class="span-2" aria-labelledby="owners-title">',
        '<h2 id="owners-title">주인</h2>',
        '<div class="owner-columns">',
        "\n".join(columns),
        "</div>",
        "</section>",
        "</div>",
        "</section>",
    ]
    return "\n".join(filter(None, lines))


def _pad2(value) -> str:
    text = _num(value)
    if not text:
        return ""
    return text if len(text) >= 2 else "0" + text


def _verdict_for(step, trace) -> dict | None:
    if not isinstance(step, dict) or not isinstance(trace, dict):
        return None
    item = trace.get(str(step.get("n")))
    if item is None:
        item = trace.get(step.get("n"))
    if not isinstance(item, dict) or item.get("decision") not in {"allow", "deny", "pending"}:
        return None
    return {
        "decision": item.get("decision"),
        "reason": item.get("reason") if isinstance(item.get("reason"), str) else "",
        "op": item.get("op") if isinstance(item.get("op"), str) else "",
    }


def _badge_view(status, verdict) -> dict:
    known = status if status in _STATUSES else "unknown"
    if known == "waiting_confirm":
        return {"status": known, "mark": "wait", "text": "⏳ 확인 대기"}
    if known == "ready":
        return {"status": known, "mark": "info", "text": "ℹ 준비"}
    if known == "blocked":
        return {"status": known, "mark": "info", "text": "ℹ 막힘"}
    if known == "done" and verdict and verdict.get("decision") == "deny":
        return {"status": known, "mark": "deny", "text": "✕ 거부"}
    if known == "done" and verdict and verdict.get("decision") == "allow":
        return {"status": known, "mark": "ok", "text": "✓ 허용"}
    if known == "done" and verdict and verdict.get("decision") == "pending":
        return {"status": known, "mark": "wait", "text": "⏳ 확인 대기"}
    if known == "done":
        return {"status": known, "mark": "info", "text": "ℹ 마침"}
    return {"status": known, "mark": "info", "text": "ℹ"}


def _reason_line(reason) -> str:
    clean = reason if isinstance(reason, str) and re.fullmatch(r"[a-z0-9_-]{1,64}", reason) else ""
    if not clean:
        return ""
    ko = _REASON_TEXT.get(clean, "")
    ko_html = f' <span class="reason-ko">{_esc(ko)}</span>' if ko else ""
    return f'<span class="reason-line"><span class="reason-code">{_esc(clean)}</span>{ko_html}</span>'


def _confirm_reason_line(reason) -> str:
    clean = reason if isinstance(reason, str) and re.fullmatch(r"[a-z0-9_-]{1,64}", reason) else ""
    if not clean:
        return ""
    ko = _REASON_TEXT.get(clean, "")
    if not ko:
        return f'<span class="reason-line"><span class="reason-code">{_esc(clean)}</span></span>'
    return (
        f'<span class="reason-line"><span class="reason-ko">{_esc(ko)}</span> '
        f'<span class="reason-code">{_esc(clean)}</span></span>'
    )


def _current_step_number(state):
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    for step in steps:
        if isinstance(step, dict) and step.get("status") == "waiting_confirm" and isinstance(step.get("n"), int) and not isinstance(step.get("n"), bool):
            return step.get("n")
    for step in steps:
        if isinstance(step, dict) and step.get("status") == "ready" and isinstance(step.get("n"), int) and not isinstance(step.get("n"), bool):
            return step.get("n")
    if isinstance(state, dict):
        nxt = state.get("next")
        if isinstance(nxt, int) and not isinstance(nxt, bool):
            return nxt
    return None


def _owners_in(label: str) -> dict:
    match = re.search(r"주인 ([A-C](?:·[A-C])*)", label)
    if not match:
        return {"author": "", "confirmers": ""}
    names = ["주인 " + letter for letter in match.group(1).split("·")]
    return {"author": names[0], "confirmers": ", ".join(names)}


def _shared_items(state, trace) -> list:
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    items = []
    for step in steps:
        if not isinstance(step, dict) or step.get("status") != "done" or not isinstance(step.get("label"), str):
            continue
        verdict = _verdict_for(step, trace)
        if verdict and verdict.get("decision") != "allow":
            continue
        if "공용" not in step["label"]:
            continue
        quote = re.search(r"'([^']{1,120})'", step["label"])
        if not quote:
            continue
        who = _owners_in(step["label"])
        if not who["author"]:
            continue
        items.append({
            "line": step.get("n"),
            "summary": quote.group(1),
            "author": who["author"],
            "confirmers": who["confirmers"],
        })
    return items


def _confirm_button(owner: str, busy: bool, state) -> str:
    letter = owner[6:]
    on = _confirm_enabled(state, owner) and not busy
    return f'<button type="button" data-action="confirm" data-owner="{owner}" aria-label="주인 {letter} 확인"{_flag(on)}>주인 {letter} 확인</button>'


def _render_confirm_card(state, busy: bool, card_notice, confirm_notice=None) -> str:
    banner = _render_notice(confirm_notice)
    turn = _waiting_owner(state)
    if not turn:
        return banner
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    step = next((item for item in steps if isinstance(item, dict) and item.get("status") == "waiting_confirm"), None)
    summary = _label_html(step.get("label") if isinstance(step, dict) else None, 240)
    buttons = "\n".join(_confirm_button(owner, busy, state) for owner in _OWNERS)
    other = next((owner for owner in _OWNERS if owner != turn), "")
    demo = (
        f'<button type="button" id="confirm-other" data-action="confirm-other" data-owner="{other}"{_flag(not busy)}>다른 주인이 대신 확인 시도</button>'
        if other else ""
    )
    note = ""
    if isinstance(card_notice, dict) and isinstance(card_notice.get("code"), str):
        note = f'<p class="card-reason" role="status">{_confirm_reason_line(card_notice.get("code")) or _esc(card_notice.get("text") or "")}</p>'
    lines = [
        '<article class="confirm-card" aria-labelledby="confirm-card-title">',
        '<h3 id="confirm-card-title">⏳ 확인 대기</h3>',
        banner,
        f'<p class="confirm-summary">{summary}</p>',
        '<div class="confirm-actions" role="group" aria-label="인라인 확인">',
        buttons,
        demo,
        "</div>",
        note,
        "</article>",
    ]
    return "\n".join(line for line in lines if line != "")


def _render_shared(state, trace) -> str:
    items = _shared_items(state, trace)
    if items:
        cards = []
        for item in items:
            cards.append("\n".join([
                '<article class="memory-card">',
                "<dl>",
                f'<div><dt>내용 요약</dt><dd>{_esc(item["summary"])}</dd></div>',
                f'<div><dt>올린 주인</dt><dd>{_esc(item["author"])}</dd></div>',
                f'<div><dt>확인한 주인</dt><dd>{_esc(item["confirmers"])}</dd></div>',
                f'<div><dt>줄 번호</dt><dd>{_num(item["line"])}</dd></div>',
                "</dl>",
                "</article>",
            ]))
        body = "\n".join(cards)
    else:
        body = '<p class="empty">기록 없음</p>'
    return "\n".join([
        '<aside id="shared-memory" aria-labelledby="shared-title">',
        '<h2 id="shared-title">하네스 공용 메모리</h2>',
        body,
        "</aside>",
    ])


def _render_steps(state, trace=None, busy: bool = False, card_notice=None, confirm_notice=None) -> str:
    steps = state.get("steps") if isinstance(state, dict) and isinstance(state.get("steps"), list) else []
    trace = trace if isinstance(trace, dict) else {}
    current = _current_step_number(state if isinstance(state, dict) else {})
    items = []
    for step in steps:
        if not isinstance(step, dict):
            continue
        verdict = _verdict_for(step, trace)
        badge = _badge_view(step.get("status"), verdict)
        on = step.get("n") == current
        reason = _reason_line(verdict.get("reason")) if verdict and verdict.get("decision") == "deny" else ""
        items.append(
            f'<li class="step-row{" is-current" if on else ""}" data-n="{_num(step.get("n"))}" data-current="{"true" if on else "false"}">'
            f'<span class="step-n">{_pad2(step.get("n"))}</span> <span class="step-sep">▸</span> '
            f'<span class="step-label">{_label_html(step.get("label"), 240)}</span> <span class="step-ellipsis">…</span> '
            f'<span class="badge" data-status="{badge["status"]}" data-mark="{badge["mark"]}">{badge["text"]}</span>'
            f'{(" " + reason) if reason else ""}</li>'
        )
    if not items:
        items.append('<li class="empty">기록 없음</li>')
    card = _render_confirm_card(state, busy, card_notice, confirm_notice)
    lines = [
        '<div class="stage">',
        '<section id="steps" aria-labelledby="steps-title">',
        '<h2 id="steps-title">단계</h2>',
        '<p class="status-legend">상태 <span class="badge" data-status="done" data-mark="ok">✓ 허용</span> <span class="badge" data-status="ready" data-mark="info">ℹ 준비</span> <span class="badge" data-status="waiting_confirm" data-mark="wait">⏳ 확인 대기</span> <span class="badge" data-status="blocked" data-mark="info">ℹ 막힘</span></p>',
        '<div class="step-scroll">',
        '<ol class="step-list">',
        *items,
        "</ol>",
        "</div>",
        card,
        "</section>",
        _render_shared(state, trace),
        '<div id="plaza-game"></div>',
        "</div>",
    ]
    return "\n".join(line for line in lines if line != "")


def _render_confirms(state) -> str:
    turn = _waiting_owner(state)
    items = []
    for owner in _OWNERS:
        letter = owner[6:]
        reason = f'<p class="confirm-reason">주인 {turn[6:]} 차례</p>' if turn and turn != owner else ""
        lines = [
            '<div class="confirm-item">',
            f'<span class="confirm-owner">주인 {letter}</span>',
            reason,
            "</div>",
        ]
        items.append("\n".join(line for line in lines if line != ""))
    return "\n".join([
        '<section id="confirms" class="span-2" aria-labelledby="confirms-title">',
        '<h2 id="confirms-title">확인</h2>',
        '<div class="confirm-row" role="group" aria-label="주인 확인">',
        "\n".join(items),
        "</div>",
        "</section>",
    ])


def _audit_step(row) -> str:
    if isinstance(row, dict):
        step = row.get("step")
        if isinstance(step, int) and not isinstance(step, bool) and 0 <= step <= 1000000000:
            return str(step)
    op = _code(row.get("op") if isinstance(row, dict) else None, r"[a-z0-9._-]{1,64}")
    decision = _code(row.get("decision") if isinstance(row, dict) else None, r"[a-z_]{1,32}")
    reason = _code(row.get("reason") if isinstance(row, dict) else None, r"[a-z0-9_-]{1,64}")
    known = _STEP.get((op, decision, reason))
    return str(known) if isinstance(known, int) else "기록 없음"


def _ordered_audit(rows: list) -> list:
    listed = [(row, index) for index, row in enumerate(rows) if isinstance(row, dict)]

    def key(item):
        row, index = item
        seq = row.get("seq") if isinstance(row.get("seq"), int) and not isinstance(row.get("seq"), bool) else 0
        node = row.get("node") if isinstance(row.get("node"), str) else ""
        n = row.get("n") if isinstance(row.get("n"), int) and not isinstance(row.get("n"), bool) else 0
        return (seq, node, n, index)

    return [row for row, _index in sorted(listed, key=key)]


def _render_row(row, order: int) -> str:
    if not isinstance(row, dict):
        return ""
    reason = _code(row.get("reason"), r"[a-z0-9_-]{1,64}")
    ko = _REASON_TEXT.get(reason, "") if reason else ""
    reason_cell = (
        f'<span class="reason-code">{_esc(reason)}</span>' + (f' <span class="reason-ko">{_esc(ko)}</span>' if ko else "")
        if reason else ""
    )
    digest = _code(row.get("hash8"), r"[0-9a-f]{8}")
    peer = _code(row.get("peer8"), r"[0-9a-f]{8}")
    cells = [
        _num(order),
        _esc(_audit_step(row)),
        _code(row.get("node"), r"[A-Za-z0-9_-]{1,32}"),
        _num(row.get("seq")),
        _code(row.get("actor"), r"[A-Za-z0-9_-]{1,32}"),
        _code(row.get("op"), r"[a-z0-9._-]{1,64}"),
        _code(row.get("decision"), r"[a-z_]{1,32}"),
        reason_cell,
        f'<span class="hash-chip">{digest}</span>' if digest else "기록 없음",
        f'<span class="hash-chip">{peer}</span>' if peer else "기록 없음",
    ]
    return "<tr>" + "".join(f"<td>{field}</td>" for field in cells) + "</tr>"


def _render_audit(audit) -> str:
    audit = audit if isinstance(audit, dict) else {}
    summary = audit.get("summary") if isinstance(audit.get("summary"), dict) else {}
    rows = audit.get("rows") if isinstance(audit.get("rows"), list) else []
    verdict = "ok" if summary.get("ok") is True else "fail"
    verdict_text = "✓ 허용" if summary.get("ok") is True else "✕ 거부"
    nodes = summary.get("nodes") if isinstance(summary.get("nodes"), dict) else {}
    node_lines = []
    for name in sorted(nodes):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
            continue
        bare = _hex_body(nodes[name])
        if not bare:
            continue
        text = "기록 없음" if re.fullmatch(r"0+", bare[:16]) else bare[:16]
        node_lines.append(f'<li><span class="node-name">{name}</span> <code class="hash-chip">{text}</code></li>')
    node_block = (
        '<ul class="node-roots">\n' + "\n".join(node_lines) + "\n</ul>"
        if node_lines
        else '<p class="empty">기록 없음</p>'
    )
    ordered = _ordered_audit(rows)
    rendered = [line for line in (_render_row(row, index + 1) for index, row in enumerate(ordered)) if line]
    body = "\n".join(rendered) if rendered else '<tr><td colspan="10">기록 없음</td></tr>'
    return "\n".join([
        '<section id="audit" class="span-2" aria-labelledby="audit-title">',
        '<h2 id="audit-title">감사</h2>',
        '<dl class="audit-summary chain-line">',
        f'<div><dt>체인 검증</dt><dd data-verdict="{verdict}">{verdict_text}</dd></div>',
        f'<div><dt>교차 연결</dt><dd>{_num(summary.get("links"))}</dd></div>',
        f'<div><dt>행 수</dt><dd>{_num(summary.get("rows"))}</dd></div>',
        "</dl>",
        node_block,
        '<div class="table-wrap" tabindex="0" role="region" aria-label="감사 기록 표">',
        "<table>",
        "<caption>감사 기록</caption>",
        "<thead>",
        '<tr><th scope="col">전체 순번</th><th scope="col">단계</th><th scope="col">노드</th><th scope="col">노드 내 순번</th><th scope="col">actor</th><th scope="col">op</th><th scope="col">decision</th><th scope="col">reason</th><th scope="col">hash8</th><th scope="col">peer8</th></tr>',
        "</thead>",
        "<tbody>",
        body,
        "</tbody>",
        "</table>",
        "</div>",
        "</section>",
    ])


def _py_render(model) -> str:
    model = model if isinstance(model, dict) else {}
    state = model.get("state") if isinstance(model.get("state"), dict) else {}
    audit = model.get("audit") if isinstance(model.get("audit"), dict) else {}
    selection = model.get("selection") if isinstance(model.get("selection"), dict) else {}
    notices = model.get("notices") if isinstance(model.get("notices"), dict) else {}
    trace = model.get("trace") if isinstance(model.get("trace"), dict) else {}
    busy = model.get("busy") is True
    mode = "live" if model.get("assistantMode") == "live" else "replay"
    card_notice = model.get("cardNotice") if isinstance(model.get("cardNotice"), dict) else None
    parts = [
        _render_header(state, busy),
        '<p id="live-banner" class="live-banner" role="status">실제 AI: 재현 보장 없음</p>' if mode == "live" else "",
        _render_notice(notices.get("page")),
        _render_setup(state, selection, busy, mode, model.get("setupOpen") is True, notices.get("owners")),
        _render_notice(notices.get("steps")),
        _render_steps(state, trace, busy, card_notice, notices.get("confirms")),
        _render_confirms(state),
        _render_notice(notices.get("audit")),
        _render_audit(audit),
        _render_status_bar(state, audit, mode),
    ]
    return "\n".join(part for part in parts if part != "") + "\n"


def _node_json(model) -> str:
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("node가 없다")
    payload = json.dumps(model, ensure_ascii=False).encode()
    return subprocess.check_output([node, "-e", _NODE, str(_JS)], input=payload).decode()


def render_markup(model) -> str:
    """node가 있으면 화면 스크립트를, 없으면 같은 규칙의 파이썬 구현을 실행한다."""
    if shutil.which("node"):
        return _node_json(model)
    return _py_render(model)


def _attach(owner: str, adapter: str, adapter_class: str) -> dict:
    record = {"owner": owner, "adapter": adapter, "adapter_class": adapter_class}
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return {**record, "attach_hash": digest}


def _attached_three() -> dict:
    return {
        "owner-A": _attach("owner-A", "openai", "OpenAIAdapter"),
        "owner-B": _attach("owner-B", "anthropic", "AnthropicAdapter"),
        "owner-C": _attach("owner-C", "mcp", "McpAdapter"),
    }


def _state(position: int, waiting: bool, attached: dict, confirm_by: str | None) -> dict:
    steps = []
    for index, (n, kind, label) in enumerate(_SPECS):
        owner = None
        if index < position:
            status = "done"
        elif len(attached) != 3 or index > position:
            status = "blocked"
        elif waiting:
            status = "waiting_confirm"
            owner = confirm_by
        else:
            status = "ready"
        steps.append({"n": n, "label": label, "kind": kind, "status": status, "confirm_by": owner})
    done = position >= len(_SPECS)
    return {
        "run_id": "m9",
        "seed": 42,
        "owners": list(_OWNERS),
        "attached": attached,
        "steps": steps,
        "next": None if done else _SPECS[position][0],
        "done": done,
    }


def _audit(rows: list, ok: bool, links: int) -> dict:
    return {
        "rows": rows,
        "summary": {
            "ok": ok,
            "nodes": {
                "gateway": "1111111111111111",
                "private-A": "2222222222222222",
                "private-B": "3333333333333333",
                "private-C": "4444444444444444",
                "shared": "5555555555555555",
            },
            "links": links,
            "rows": len(rows),
        },
    }


def _blank_notices():
    return {"page": None, "owners": None, "steps": None, "confirms": None, "audit": None}


def _model(state, audit=None, notices=None, selection=None) -> dict:
    return {
        "state": state,
        "audit": audit if audit is not None else {"rows": [], "summary": {"ok": False, "nodes": {}, "links": 0, "rows": 0}},
        "notices": notices if notices is not None else _blank_notices(),
        "selection": selection or {},
    }


def _row(n, node, seq, actor, op, decision, reason) -> dict:
    return {
        "n": n, "node": node, "seq": seq, "actor": actor, "op": op,
        "decision": decision, "reason": reason, "hash8": "abc12345", "peer8": "def67890",
    }


def sample_models() -> list[tuple[str, dict]]:
    """꽂기 전, 세 주인 꽂힘, 확인 대기, 전체 완료, 거부 단계 다섯 상태."""
    empty_attached: dict = {}
    attached = _attached_three()
    done_audit = _audit([
        _row(3, "shared", 3, "owner-A", "declassify.commit", "allow", "ok"),
        _row(13, "shared", 13, "assistant-A", "meetup.propose", "allow", "ok"),
    ], True, 4)
    rejected_audit = _audit([
        _row(15, "shared", 15, "assistant-A", "meetup.propose", "deny", "missing_owner_signature"),
        _row(17, "gateway", 17, "assistant-A", "memory.write", "deny", "no_write_down"),
        _row(18, "shared", 18, "assistant-A", "meetup.propose", "deny", "no_write_down"),
    ], True, 6)
    return [
        ("before_attach", _model(_state(0, False, empty_attached, None))),
        ("attached", _model(
            _state(0, False, attached, None),
            selection={"owner-A": "openai", "owner-B": "anthropic", "owner-C": "mcp"},
        )),
        ("waiting_confirm", _model(_state(2, True, attached, "owner-A"))),
        ("complete", _model(_state(len(_SPECS), False, attached, None), done_audit)),
        ("rejected", _model(_state(17, True, attached, "owner-A"), rejected_audit)),
    ]


def _confirm_flags(markup: str) -> dict[str, bool]:
    flags = {}
    for owner in _OWNERS:
        letter = owner[6:]
        needle = f'data-action="confirm" data-owner="{owner}"'
        match = re.search(
            rf'<button type="button" data-action="confirm" data-owner="{owner}" '
            rf'aria-label="주인 {letter} 확인" data-enabled="(true|false)"( disabled)?>',
            markup,
        )
        if needle not in markup:
            flags[owner] = False
            continue
        assert match, owner
        enabled = match.group(1) == "true"
        assert (match.group(2) is None) is enabled
        flags[owner] = enabled
    return flags


def _advance_on(markup: str) -> bool:
    match = re.search(r'<button type="button" id="advance" data-action="advance" data-enabled="(true|false)"', markup)
    assert match
    return match.group(1) == "true"


def _contrast(fore: str, back: str) -> float:
    def channel(hex_color: str):
        value = int(hex_color, 16) / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    def luminance(color: str) -> float:
        red, green, blue = color[1:3], color[3:5], color[5:7]
        return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)

    hi, lo = sorted((luminance(fore), luminance(back)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _css_vars(block: str) -> dict[str, str]:
    return {name: value.lower() for name, value in re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", block)}


def test_live_p576_static_regions():
    """한 페이지의 네 영역과 실행, 처음부터, 꽂기, 확인이 마크업에 있다."""
    html = _HTML.read_text(encoding="utf-8")
    css = _CSS.read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>")
    assert '<html lang="ko">' in html
    assert 'name="viewport"' in html
    for region in ("owners", "steps", "confirms", "audit"):
        assert f'id="{region}"' in html
        assert f'aria-labelledby="{region}-title"' in html
    assert 'id="owners-title"' in html
    assert 'id="steps-title"' in html
    assert 'id="confirms-title"' in html
    assert 'id="audit-title"' in html
    for letter in ("A", "B", "C"):
        assert f"주인 {letter}" in html
    assert html.count(">꽂기<") == 3
    assert len(re.findall(r'data-action="confirm"', html)) == 3
    assert ">실행<" in html
    assert ">처음부터<" in html
    for status in _STATUSES:
        assert f'data-status="{status}"' in html
    for word in ("✓ 허용", "⏳ 확인 대기", "ℹ 준비", "ℹ 막힘"):
        assert word in html
    for column in ("전체 순번", "단계", "노드", "노드 내 순번", "actor", "op", "decision", "reason", "hash8", "peer8"):
        assert f">{column}<" in html
    anchors = re.findall(r"<a\b[^>]*>", html)
    assert [re.search(r'href="([^"]*)"', tag).group(1) for tag in anchors] == ["/plaza/", "/plaza/#audit"]
    assert "<form" not in html
    assert "onclick" not in html
    assert "tabindex=" not in html
    for tag in re.findall(r"<button\b[^>]*>", html):
        assert 'type="button"' in tag
    for owner in _OWNERS:
        assert f'<label for="adapter-{owner}">' in html
        assert f'<select id="adapter-{owner}"' in html
    assert "focus-visible" in css
    assert "prefers-reduced-motion" in css
    assert "prefers-color-scheme: dark" in css


def test_live_p576_routes():
    """재현 경로는 여섯 개다. 실제 AI 실행만 POST /plaza/api/run을 더한다."""
    js = _JS.read_text(encoding="utf-8")
    found = re.findall(r'\["(GET|POST)", "(/plaza/api/[a-z]+)"\]', js)
    assert found == list(_ROUTES)
    assert js.count("fetch(") == 1
    assert "XMLHttpRequest" not in js
    assert "WebSocket" not in js
    assert "EventSource" not in js
    if shutil.which("node"):
        exported = json.loads(_node_json({"check": "routes"}))
        assert exported == [list(route) for route in _ROUTES]


def test_live_p576_confirm_rule():
    """확인 버튼은 waiting_confirm이고 confirm_by가 그 주인일 때만 활성이다."""
    cases = {
        "before_attach": (_state(0, False, {}, None), {"owner-A": False, "owner-B": False, "owner-C": False}),
        "attached": (_state(0, False, _attached_three(), None), {"owner-A": False, "owner-B": False, "owner-C": False}),
        "waiting_a": (_state(2, True, _attached_three(), "owner-A"), {"owner-A": True, "owner-B": False, "owner-C": False}),
        "waiting_b": (_state(5, True, _attached_three(), "owner-B"), {"owner-A": False, "owner-B": True, "owner-C": False}),
        "waiting_c": (_state(8, True, _attached_three(), "owner-C"), {"owner-A": False, "owner-B": False, "owner-C": True}),
        "complete": (_state(len(_SPECS), False, _attached_three(), None), {"owner-A": False, "owner-B": False, "owner-C": False}),
        "reject_waiting_a": (_state(14, True, _attached_three(), "owner-A"), {"owner-A": True, "owner-B": False, "owner-C": False}),
        "reject_waiting_b": (_state(14, True, _attached_three(), "owner-B"), {"owner-A": False, "owner-B": True, "owner-C": False}),
    }
    ready_with_owner = _state(0, False, _attached_three(), None)
    ready_with_owner["steps"][0]["confirm_by"] = "owner-A"
    cases["ready_owner_ignored"] = (ready_with_owner, {"owner-A": False, "owner-B": False, "owner-C": False})
    for name, (state, expected) in cases.items():
        markup = render_markup(_model(state))
        assert _confirm_flags(markup) == expected, name
        for owner in _OWNERS:
            assert _confirm_enabled(state, owner) is expected[owner]


def test_live_p576_render_deterministic():
    """다섯 상태 JSON을 두 번 그리면 마크업 바이트가 같다."""
    for name, model in sample_models():
        first = render_markup(model)
        second = render_markup(json.loads(json.dumps(model, sort_keys=True, ensure_ascii=False)))
        assert first == second, name
        assert first.encode() == second.encode()
        for region in ("owners", "steps", "confirms", "audit"):
            assert f'id="{region}"' in first
        for status in _STATUSES:
            assert f'data-status="{status}"' in first
        assert ">실행<" in first and ">처음부터<" in first
        assert first.count(">꽂기<") == 3
        bottom = first[first.index('<section id="confirms"'):first.index('<section id="audit"')]
        assert 'data-action="confirm"' not in bottom
        expected_buttons = 3 if '<article class="confirm-card"' in first else 0
        assert len(re.findall(r'data-action="confirm"', first)) == expected_buttons, name
        assert 'class="table-wrap" tabindex="0" role="region" aria-label="감사 기록 표"' in first
    attached = dict(sample_models())["attached"]
    assert "꽂힘" in render_markup(attached)
    rejected = render_markup(dict(sample_models())["rejected"])
    assert "missing_owner_signature" in rejected
    assert "no_write_down" in rejected
    assert "거부" in rejected
    complete = render_markup(dict(sample_models())["complete"])
    assert 'data-verdict="ok"' in complete
    assert _advance_on(render_markup(dict(sample_models())["attached"])) is True
    assert _advance_on(render_markup(dict(sample_models())["before_attach"])) is False
    assert _advance_on(render_markup(dict(sample_models())["waiting_confirm"])) is False
    assert _advance_on(complete) is False


def test_live_p576_secrets_absent():
    """토큰, 키, 전체 붙임 해시는 마크업에 없고 표식은 이스케이프된다."""
    name, model = sample_models()[1]
    assert name == "attached"
    state = json.loads(json.dumps(model["state"]))
    for field, marker in _SECRET_FIELDS.items():
        state[field] = marker
    state["attached"]["owner-A"]["approval_key"] = _SECRET_FIELDS["approval_key"]
    state["attached"]["owner-A"]["intent_key"] = _SECRET_FIELDS["intent_key"]
    state["steps"][0]["secret"] = _SECRET_FIELDS["secret"]
    state["steps"][0]["label"] = '<img src=x onerror="alert(1)">'
    full_hash = state["attached"]["owner-A"]["attach_hash"]
    audit = {"rows": [{**_row(1, "private-A", 1, "assistant-A", "private.write", "allow", "ok"), "password": _SECRET_FIELDS["password"], "token": _SECRET_FIELDS["token"]}], "summary": {"ok": True, "nodes": {"private-A": "2222222222222222" + "aa" * 8, "sign_key": _SECRET_FIELDS["sign_key"]}, "links": 1, "rows": 1}}
    markup = render_markup(_model(state, audit))
    for marker in _SECRET_FIELDS.values():
        assert marker not in markup
    assert full_hash not in markup
    assert full_hash[:8] in markup
    assert "<img" not in markup
    assert "&lt;img" in markup
    assert "sign_key" not in markup


def test_live_p576_no_external_calls():
    """화면 파일의 외부 주소 호출은 0건이다."""
    for path in (_JS, _HTML, _CSS):
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "ws://" not in text
        assert "wss://" not in text
        assert "//" not in text
    html = _HTML.read_text(encoding="utf-8")
    assert html.count('href="/plaza/static/harness.css"') == 1
    assert html.count('src="/plaza/static/harness.js"') == 1
    urls = re.findall(r"(?:href|src)=\"([^\"]+)\"", html)
    assert urls == [
        "/plaza/static/theme.js",
        "/plaza/static/harness-tokens.css",
        "/plaza/static/harness.css",
        "/plaza/static/guide.css",
        "/plaza/static/audit_view.css",
        "/plaza/static/plaza_game.css",
        "/plaza/",
        "/plaza/#audit",
        "/plaza/static/reasons.js",
        "/plaza/static/harness.js",
        "/plaza/static/guide.js",
        "/plaza/static/audit_view.js",
        "/plaza/static/plaza_game.js",
    ]


def test_live_p576_error_notice():
    """오류는 원인 한 문장과 조치 한 문장으로 해당 영역 위에 놓인다."""
    notices = _blank_notices()
    notices["owners"] = _error_notice("invalid_input")
    notices["steps"] = _error_notice("blocked")
    notices["confirms"] = _error_notice("not_your_confirmation")
    notices["audit"] = _error_notice("unreadable")
    notices["page"] = _error_notice("network")
    markup = render_markup(_model(_state(0, False, {}, None), notices=notices))
    first = markup
    assert render_markup(_model(_state(0, False, {}, None), notices=notices)) == first
    for key in ("page", "owners", "steps", "confirms", "audit"):
        cause, action = notices[key]["cause"], notices[key]["action"]
        assert cause.endswith("다.") or cause.endswith("중이다.") or "다." in cause
        assert action.endswith("라.")
        assert f'<span class="cause">{cause}</span> <span class="action">{action}</span>' in markup
    assert markup.index(notices["page"]["cause"]) < markup.index('id="owners"')
    assert markup.index('id="owners"') > markup.index(notices["owners"]["cause"])
    assert markup.index(notices["owners"]["cause"]) < markup.index('id="owners"')
    assert markup.index('id="owners"') < markup.index(notices["steps"]["cause"]) < markup.index('id="steps"')
    assert markup.index('id="steps"') < markup.index(notices["confirms"]["cause"]) < markup.index('id="confirms"')
    assert markup.index('id="confirms"') < markup.index(notices["audit"]["cause"]) < markup.index('id="audit"')
    if shutil.which("node"):
        for code, pair in _ERRORS.items():
            sent = json.loads(_node_json({"check": "error", "code": code}))
            assert (sent["cause"], sent["action"]) == pair


def test_live_p576_contrast():
    """밝은 화면과 어두운 화면의 글자 대비는 4.5 이상이다."""
    css = _CSS.read_text(encoding="utf-8")
    light_src, _, dark_src = css.partition("@media (prefers-color-scheme: dark)")
    pairs = (
        ("text", "panel"), ("text", "page"), ("muted", "panel"), ("muted", "inset"),
        ("ok", "panel"), ("deny", "panel"), ("pending", "panel"), ("focus", "panel"),
        ("on-focus", "focus"),
    )
    for block in (_css_vars(light_src), _css_vars(dark_src)):
        for fore, back in pairs:
            assert _contrast(block[fore], block[back]) >= 4.5


def test_live_p576_python_fallback_matches():
    """파이썬 그리기와 화면 스크립트 그리기의 바이트가 같다."""
    models = sample_models()
    notices = _blank_notices()
    notices["steps"] = _error_notice("blocked")
    models.append(("error", _model(_state(0, False, {}, None), notices=notices)))
    for name, model in models:
        python_markup = _py_render(model)
        assert python_markup == _py_render(json.loads(json.dumps(model)))
        if shutil.which("node"):
            assert python_markup == _node_json(model), name
