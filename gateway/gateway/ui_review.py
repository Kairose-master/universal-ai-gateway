"""/demo/ui 계획·승인 화면. 공식 조회 화면은 `live_summary_view`에 그대로 둔다.

계획 요약은 `summarize`·`execution_steps`·`_check_plan_text`로 서명된 의미 필드만 그린다.
작성자 이름과 설명은 표시하지 않는다. 값은 `ui_theme.visible`로 이스케이프한다.
"""

import json

from .live_plan import execution_steps, is_printable_ascii, load_live_ir
from .plan_summary import summarize, summary_hash

from .ui_theme import attr, avatar, cmd_block, kpi, code, hash_full, hash_row, hash_short, icon, is_example_source, page, root_block, state_badge, visible

def _check_plan_text(value: object) -> None:
    if isinstance(value, str) and not is_printable_ascii(value):
        raise ValueError("Plan summary requires printable ASCII in displayed IR fields and run_id")
    if isinstance(value, dict):
        for key, item in value.items():
            _check_plan_text(key)
            _check_plan_text(item)
    elif isinstance(value, list):
        for item in value:
            _check_plan_text(item)


EXTRA_CSS = """
.approval-layout { overflow-wrap: anywhere; }
.approval-layout .args { table-layout: fixed; }
.approval-layout .args th { width: 32%; white-space: normal; }
.approval-layout .summary-bar, .approval-layout .meta { margin: 0; }
.approval-layout .meta { color: var(--muted); }
.approval-layout .meta > div { flex-wrap: wrap; }
.hero-id { display: flex; align-items: center; gap: var(--sp-3); }
.hero .amount { margin: var(--sp-6) 0 var(--sp-6); }
.hero .amount-label { display: block; margin-bottom: var(--sp-1); }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: var(--sp-3); }
.tile { background: var(--surface-2); border-radius: var(--r-md); padding: var(--sp-4); display: grid; gap: var(--sp-2); min-width: 0; }
.tile-label { color: var(--muted); font-size: var(--fs-13); font-weight: 500; }
.tile-value { display: flex; align-items: center; flex-wrap: wrap; gap: var(--sp-2) var(--sp-3); font-weight: 700; font-size: var(--fs-16); min-width: 0; }
.tile-value code { color: var(--ink); font-size: 0.95em; font-weight: 600; }
.tile-note { color: var(--muted); font-size: var(--fs-13); font-weight: 500; }
.stepper { list-style: none; margin: 0 0 var(--sp-5); padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--sp-3); }
.stepper li { display: flex; align-items: center; gap: var(--sp-3); padding-top: var(--sp-3); border-top: 3px solid var(--border); color: var(--muted); font-size: var(--fs-14); font-weight: 600; }
.stepper .dot { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: var(--surface-2); font-size: var(--fs-13); font-weight: 700; flex: none; }
.stepper .dot .ic { width: 15px; height: 15px; stroke-width: 2.4; }
.stepper li.cur { border-top-color: var(--ink); color: var(--ink); }
.stepper li.cur .dot { background: var(--ink); color: var(--surface); }
.stepper li.done { border-top-color: var(--ok-fg); color: var(--ink); }
.stepper li.done .dot { background: var(--ok-bg); color: var(--ok-fg); }
.stepper li.bad { border-top-color: var(--deny-fg); color: var(--ink); }
.stepper li.bad .dot { background: var(--deny-bg); color: var(--deny-fg); }
.decision-lead { margin: 0 0 var(--sp-5); font-size: var(--fs-15); color: var(--ink-2); }
.actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-4); }
.action { border: 1px solid var(--border); border-radius: var(--r-lg); padding: var(--sp-5); display: grid; gap: var(--sp-4); align-content: start; }
.action.go { border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink); }
.action-head { display: flex; align-items: flex-start; gap: var(--sp-3); }
.action-head h3 { font-size: var(--fs-18); letter-spacing: -0.02em; }
.action-head p { margin: 2px 0 0; color: var(--muted); font-size: var(--fs-14); }
.action-ic { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; flex: none; background: var(--surface-2); color: var(--ink); }
.action.go .action-ic { background: var(--ink); color: var(--surface); }
.action.stop .action-ic { background: var(--deny-bg); color: var(--deny-fg); }
.keycap { display: inline-flex; align-items: center; gap: var(--sp-2); justify-self: start; padding: 6px var(--sp-3); border-radius: var(--r-pill); background: var(--surface-2); color: var(--ink-2); font-size: var(--fs-13); font-weight: 500; }
.keycap strong { display: inline-grid; place-items: center; min-width: 22px; height: 22px; border-radius: 6px; background: var(--ink); color: var(--surface); font-family: var(--font-mono); }
.action.stop .keycap strong { background: var(--deny-fg); }
.actions + .cmd-block { margin-top: var(--sp-4); }
.tabs { justify-self: start; }
.action-note { margin: 0; color: var(--muted); font-size: var(--fs-13); }
.action-note code { color: var(--ink); font-weight: 700; }
.approval-layout .cmd { font-size: var(--fs-13); padding: var(--sp-4) var(--sp-5); }
.result { display: flex; gap: var(--sp-4); align-items: flex-start; padding: var(--sp-5); border-radius: var(--r-lg); }
.result h3 { font-size: var(--fs-18); }
.result p { margin: var(--sp-1) 0 0; font-size: var(--fs-14); }
.result .kv { margin-top: var(--sp-3); }
.result.ok { background: var(--ok-bg); color: var(--ok-fg); }
.result.ok h3, .result.ok code { color: var(--ok-fg); }
.result.ok .action-ic { background: var(--surface); color: var(--ok-fg); }
.result.bad { background: var(--deny-bg); color: var(--deny-fg); }
.result.bad h3, .result.bad code { color: var(--deny-fg); }
.result.bad .action-ic { background: var(--surface); color: var(--deny-fg); }
.foot-note { margin-top: var(--sp-5); }
.endorse { display: grid; gap: 0; margin: var(--sp-2) 0 0; }
.endorse > div { display: grid; grid-template-columns: 4rem minmax(0, 1fr); gap: var(--sp-3); align-items: baseline; padding: var(--sp-3) 0; border-top: 1px solid var(--border); }
.endorse > div:first-child { border-top: 0; }
.endorse dt { font-size: var(--fs-13); }
.endorse dd { font-size: var(--fs-14); }
.endorse code { font-size: var(--fs-13); color: var(--ink); }
.src-low code { color: var(--low-fg); font-weight: 600; }
.idlist { display: grid; gap: 0; }
.idlist > div { display: grid; grid-template-columns: 7.5rem minmax(0, 1fr); gap: var(--sp-3); align-items: baseline; padding: var(--sp-3) 0; border-top: 1px solid var(--border); }
.idlist > div:first-child { border-top: 0; padding-top: 0; }
.idlist dt { font-size: var(--fs-13); }
.idlist code { font-size: var(--fs-13); }
.aside-stack .card-head .lede { margin: 0; font-size: var(--fs-13); }
.decision p { margin: 0; }
.decision .decision-lead { margin: 0 0 var(--sp-5); }
@media (max-width: 760px) {
  .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tile.party { grid-column: 1 / -1; }
  .tile { padding: var(--sp-3) var(--sp-4); }
  .approval-layout > .grid-2 { display: flex; flex-direction: column; }
  .actions { grid-template-columns: minmax(0, 1fr); }
  .stepper .lbl { font-size: var(--fs-13); }
  .stepper li { flex-direction: column; align-items: flex-start; gap: var(--sp-2); }
  .idlist > div { grid-template-columns: minmax(0, 1fr); gap: 2px; }
}
"""



def _kv(label: str, value: object) -> str:
    return f"<dt>{visible(label)}</dt><dd>{code(value)}</dd>"


def _amount(value: object, currency: object) -> str:
    if value is None or isinstance(value, dict):
        return ""
    formatted = f"{value:,}" if type(value) in (int, float) else value
    return (
        '<div class="amount"><span class="amount-label">결제 금액</span>'
        f'<strong class="amount-value" title="{attr(value)}">{visible(formatted)}'
        f' <span class="amount-unit">{visible(currency)}</span></strong></div>'
    )


def _arguments(args: dict) -> str:
    if not args:
        return ""
    rows = []
    has_variable = False
    for key, value in sorted(args.items()):
        if isinstance(value, dict) and "var" in value:
            has_variable = True
            source = value.get("source", "")
            if isinstance(source, str) and source.rsplit(":", 1)[-1] == "EXTERNAL/LOW":
                display = '<span class="external">실행 시 외부 값(EXTERNAL/LOW) · 별도 승인 필요</span>'
            else:
                display = f'실행 시 변수 {code(value["var"])}'
        else:
            constant = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            display = code(constant)
        label = {"payee": "수취인", "recipient": "수신처"}.get(key, key)
        rows.append(f'<tr><th scope="row">{visible(label)}</th><td>{display}</td></tr>')
    caption = "서명된 상수 및 실행 시 인수" if has_variable else "서명된 상수"
    return f'<table class="args"><caption>{caption}</caption><tbody>{"".join(rows)}</tbody></table>'


def _step(node: dict, binding: str | None) -> str:
    tier = node.get("risk_tier")
    risk_class = {"T0": "t0", "T1": "t1", "T2": "t2"}.get(tier, "t0")
    badge = f'<span class="badge {risk_class}">{visible(tier or "—")}</span>'
    args = node.get("args", {})
    fingerprint = f'<dl class="kv">{hash_row("등록 지문", binding)}</dl>' if binding else ""
    return (
        f'<li class="{risk_class}"><div class="step-head">'
        f'<h3>{code(node["tool"])}</h3>{badge}<span class="muted">레인 {visible(node["role"])}</span></div>'
        f'{_amount(args.get("amount"), args.get("currency", ""))}{_arguments(args)}{fingerprint}</li>'
    )


def render_plan_summary(ir: dict, *, run_id: str | None = None, nav: bool = False) -> str:
    """Render signed semantic fields in execution order."""
    # The legacy dict API obtains the signed-summary identifiers from the existing IR APIs.
    ir_hash = load_live_ir(ir).ir_hash
    summary = summarize(ir)
    steps = execution_steps(ir, summary)
    bindings = {node["id"]: node.get("external_binding") for node in ir["nodes"]}
    _check_plan_text([summary["process"], summary["roles"], run_id])
    for node in steps:
        _check_plan_text([node["role"], node["tool"], node.get("risk_tier"), node.get("args", {})])
    lanes = ", ".join(role for role in summary["roles"] if role != "Gateway")
    t2_count = sum(node.get("risk_tier") == "T2" for node in steps)
    send_count = sum(node["tool"] == "gw.message.send" for node in steps)
    hashes = hash_row("ir_hash", ir_hash) + hash_row("summary_hash", summary_hash(ir))
    run = "" if run_id is None else _kv("run_id", run_id)
    cards = "".join(_step(node, node.get("external_binding") or bindings.get(node["id"])) for node in steps)
    body = f"""<div class="approval-layout stack">
  <div class="kpis">
    {kpi("전체 단계", len(steps), icon_name="layers", tone="mute")}
    {kpi("T2 단계", t2_count, sub="오너 승인 필요", icon_name="shield", tone="bad")}
    {kpi("외부 전송", send_count, icon_name="send", tone="warn")}
    {kpi("오너 레인", lanes or "—", icon_name="user", tone="info")}
  </div>
  <dl class="meta">{_kv("프로세스 ID", summary["process"])}</dl>
  <div class="grid-2">
    <section class="stack"><h2>실행 단계</h2><ol class="steps">{cards}</ol></section>
    <section class="card"><h2>식별자</h2><dl class="kv">{hashes}{run}</dl></section>
  </div>
</div>"""
    return page("계획 서명 요청", body, screen="approval", nav=nav, extra_css=EXTRA_CSS)


def render_plan_view(data: dict, *, nav: bool = False) -> str:
    """Render official `plan_view()` fields. Hashes and order come from the view."""
    nodes = [node for node in data.get("nodes", []) if "tool" in node]
    process = data.get("process")
    roles = data.get("roles") or []
    source = data.get("source")
    scenario = data.get("scenario")
    _check_plan_text([process, roles, scenario, source])
    for node in nodes:
        _check_plan_text([node.get("role"), node.get("tool"), node.get("risk_tier"), node.get("args", {})])
    lanes = ", ".join(role for role in roles if role != "Gateway")
    t2_count = sum(node.get("risk_tier") == "T2" for node in nodes)
    send_count = sum(node.get("tool") == "gw.message.send" for node in nodes)
    hashes = hash_row("ir_hash", data.get("ir_hash")) + hash_row("summary_hash", data.get("summary_hash"))
    cards = "".join(_step(node, node.get("external_binding")) for node in nodes)
    meta = _kv("프로세스 ID", process) + _kv("시나리오", scenario) + _kv("출처", source)
    body = f"""<div class="approval-layout stack">
  <div class="kpis">
    {kpi("전체 단계", len(nodes), icon_name="layers", tone="mute")}
    {kpi("T2 단계", t2_count, sub="오너 승인 필요", icon_name="shield", tone="bad")}
    {kpi("외부 전송", send_count, icon_name="send", tone="warn")}
    {kpi("오너 레인", lanes or "—", icon_name="user", tone="info")}
  </div>
  <dl class="meta">{meta}</dl>
  <div class="grid-2">
    <section class="stack"><h2>실행 단계</h2><ol class="steps">{cards}</ol></section>
    <section class="card"><h2>식별자</h2><dl class="kv">{hashes}</dl></section>
  </div>
</div>"""
    return page("계획 서명 요청", body, screen="approval", nav=nav, extra_css=EXTRA_CSS,
                illustrative=is_example_source(source))


_FACT_LABELS = {"payee": "수취인", "recipient": "수신처", "currency": "통화"}
_TOOL_TITLES = {"gw.payment.create": "결제 승인 요청", "gw.message.send": "메시지 전송 승인 요청"}


def _facts(constants: dict, skip: set[str]) -> str:
    cells = []
    for key, value in constants.items():
        if key in skip:
            continue
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        cells.append(f"<div><dt>{visible(_FACT_LABELS.get(key, key))}</dt><dd>{code(text)}</dd></div>")
    return f'<dl class="facts">{"".join(cells)}</dl>' if cells else ""


def _endorsement(item: dict) -> str:
    value = json.dumps(item["value"], ensure_ascii=False, sort_keys=True)
    argument = code(str(item["arg"]) + "=" + value)
    currency = item.get("source_currency")
    source_currency = f' · 출처 통화 {code(currency)}' if currency else ""
    warning = "" if currency else (
        '<p class="callout warn"><span class="external">출처 통화 없음 · 견적을 확인하세요.</span></p>'
    )
    return (f'<dl class="endorse"><div><dt>출처</dt><dd><span class="src-low">{code(item["source"])}</span></dd></div>'
            f'<div><dt>변수</dt><dd>{code(item["var"])}</dd></div>'
            f'<div><dt>인수</dt><dd>{argument}{source_currency}</dd></div></dl>{warning}')


def _approval_effect(tool: str, constants: dict, amount: object) -> str:
    if tool == "gw.payment.create" and "payee" in constants and amount is not None:
        formatted = f"{amount:,}" if type(amount) is int else amount
        return (f'수취인 {code(constants["payee"])}에게 '
                f'{visible(formatted)} {visible(constants.get("currency", ""))} 결제가 한 번 실행된다.')
    if tool == "gw.message.send" and "recipient" in constants:
        return f'수신처 {code(constants["recipient"])}로 메시지가 한 번 전송된다.'
    return "표시된 작업이 한 번 실행된다."


_TOOL_ICON = {"gw.payment.create": "wallet", "gw.message.send": "send"}
_PARTY_KEYS = ("payee", "recipient")
_STEP_NAMES = ("값 확인", "CLI 서명", "1회 실행")


def _stepper(state: str) -> str:
    marks = {"pending": ("cur", "todo", "todo"), "approved": ("done", "done", "cur"),
             "denied": ("done", "bad", "off"), "expired": ("done", "bad", "off")}[state]
    items = "".join(
        f'<li class="{mark}"><span class="dot" aria-hidden="true">{icon("check") if mark == "done" else icon("x") if mark == "bad" else idx}</span>'
        f'<span class="lbl">{name}</span></li>'
        for idx, (name, mark) in enumerate(zip(_STEP_NAMES, marks), start=1))
    return f'<ol class="stepper" aria-label="승인 진행 단계">{items}</ol>'


def _tile(label: str, inner: str, extra: str = "") -> str:
    return f'<div class="tile {extra}"><span class="tile-label">{visible(label)}</span><div class="tile-value">{inner}</div></div>'


def _tiles(pending: dict, constants: dict, endorsed_args: set, tier: str) -> str:
    tiles = []
    for key in _PARTY_KEYS:
        if key in constants:
            tiles.append(_tile(_FACT_LABELS.get(key, key), f'{avatar(constants[key])}<code>{visible(constants[key])}</code>', "party"))
    tiles.append(_tile("위험 등급", f'<span class="badge t2">{visible(tier)}</span><span class="tile-note">오너 승인 필요</span>'))
    for key, value in constants.items():
        if key in _PARTY_KEYS or key == "amount" or key in endorsed_args:
            continue
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        tiles.append(_tile(_FACT_LABELS.get(key, key), f"<code>{visible(text)}</code>"))
    tiles.append(_tile("실행 횟수", '<strong>1회</strong><span class="tile-note">승인 한 번에 한 번</span>'))
    return f'<div class="tiles">{"".join(tiles)}</div>'


def _id_row(label: str, value: object, *, short: bool = True, head: int = 16) -> str:
    if value in (None, ""):
        return ""
    if not short:
        return f"<div><dt>{visible(label)}</dt><dd>{code(value)}</dd></div>"
    return (f'<div><dt>{visible(label)}</dt><dd>{hash_short(str(value), head=head)}'
            f'<details class="hash-more"><summary>전체 보기</summary>{hash_full(str(value))}</details></dd></div>')


def _decision_panel(state: str, pending: dict, effect: str, reason: str) -> str:
    cmd = "python scripts/owner_approve.py t2"
    if state == "pending":
        actions = (
            '<div class="actions">'
            '<div class="action go"><div class="action-head"><span class="action-ic">' + icon("check") + '</span>'
            '<div><h3>승인한다</h3><p>서명이 제출되고 행동이 한 번 실행된다.</p></div></div>'
            '<span class="keycap">확인 단계에서 <strong>Y</strong></span></div>'
            '<div class="action stop"><div class="action-head"><span class="action-ic">' + icon("x") + '</span>'
            '<div><h3>거부한다</h3><p>서명 없이 끝나고 행동은 실행되지 않는다.</p></div></div>'
            '<span class="keycap">확인 단계에서 <strong>N</strong></span></div>'
            '</div>' + cmd_block(cmd, label="오너 CLI에서 실행해 같은 대기 블록을 검토한다"))
        lead = "오너의 서명을 기다리는 중이다. 이 화면은 조회 전용이고, 승인과 거부는 오너 CLI의 서명 단계에서 한다."
        tone = "warn"
    elif state == "approved":
        rows = "".join(_id_row(k, pending[k], short=False) for k in ("approval_id", "approver_id") if k in pending)
        actions = (f'<div class="result ok"><span class="action-ic">{icon("check")}</span>'
                   f'<div><h3>승인이 기록됐다</h3><p>승인 레코드는 <code>action_hash</code> 하나에 묶여 게이트웨이에서 검증됐다.</p>'
                   f'{"<dl class=kv>" + rows + "</dl>" if rows else ""}</div></div>')
        lead, tone = "오너가 승인했다.", "ok"
    else:
        head = "승인 요청이 거부됐다" if state == "denied" else "승인 요청이 만료됐다"
        body_text = ("아래 사유 코드로 거부됐고 같은 행동은 실행되지 않았다." if state == "denied"
                     else "만료된 요청은 실행되지 않는다. 새 승인 요청이 필요하다.")
        actions = (f'<div class="result bad"><span class="action-ic">{icon("x")}</span>'
                   f'<div><h3>{head}</h3><p>{body_text}</p>{reason}</div></div>')
        lead, tone = "", "danger"
    lead_html = f'<p class="decision-lead {tone}">{visible(lead)}</p>' if lead else ""
    note = (f"{effect} " if state in {"pending", "approved"} else "") + f'오너 본인만 승인할 수 있고, 다른 계정의 서명은 {code("approval_not_owner")}로 거부된다.'
    return (f'<section class="card decision" aria-labelledby="decision-title">'
            f'<div class="card-head"><h2 id="decision-title">오너 결정</h2></div>'
            f'{_stepper(state)}{lead_html}{actions}'
            f'<p class="lede foot-note">{note}</p></section>')


def _state_tabs() -> str:
    labels = (("pending", "승인 대기"), ("approved", "승인됨"), ("denied", "거부됨"), ("expired", "만료됨"))
    return "".join(f'<li><a href="/demo/ui/approval?state={key}">{text}</a></li>' for key, text in labels)


def render_pending_t2(pending: dict, *, state: str = "pending", detail: str | None = None, nav: bool = False,
                      illustrative: bool = True, roots: list[tuple[str, str]] | None = None) -> str:
    """Display a gateway approval block with its supplied state and identifiers.

    `roots`는 `[(이름, 값), ...]`이고 첫 줄이 `audit_root`다. 식별자 카드 맨 위에 그대로 보인다.
    """
    constants = pending["constants"]
    endorsements = pending.get("endorse", [])
    endorsed_args = {item["arg"] for item in endorsements}
    amount = next((item["value"] for item in endorsements if item["arg"] == "amount"), constants.get("amount"))
    evidence = ""
    if endorsements:
        evidence = ('<section class="card"><div class="card-head"><h2>외부 값 보증 (endorse)</h2><span class="badge t2">EXTERNAL/LOW</span></div>'
                    '<p class="lede"><span class="external">별도 승인 필요</span> 외부에서 읽은 값을 오너가 보증한다.</p>'
                    + "".join(map(_endorsement, endorsements)) + '</section>')
    reason = f"<p>{code(detail)}</p>" if detail is not None and state in {"denied", "expired"} else ""
    title = _TOOL_TITLES.get(pending["tool"], "T2 승인 요청")
    effect = _approval_effect(pending["tool"], constants, amount)
    badge_state = state_badge(state)
    tier = "T2"
    tabs = ""
    if nav:
        tabs = '<ul class="tabs" aria-label="상태 보기">' + _state_tabs().replace(
            f'href="/demo/ui/approval?state={state}"', f'href="/demo/ui/approval?state={state}" aria-current="page"') + "</ul>"
    root_html = (f'<section class="card"><div class="card-head"><h2>감사 루트</h2>'
                 f'<span class="lede">/demo/run 응답</span></div>{root_block(roots)}</section>') if roots else ""
    ids = "".join((
        _id_row("action_hash", pending["action_hash"]),
        _id_row("args_hash", pending.get("args_hash"), short=False),
        _id_row("run_id", pending["run_id"], head=12),
        _id_row("transition_id", pending["transition_id"], short=False),
        _id_row("오너", pending["resource_owner"], short=False),
        _id_row("ir_hash", pending.get("ir_hash")),
    ))
    body = f"""<div class="approval-layout stack">
  {tabs}
  <section class="card hero risk-t2" aria-labelledby="hero-title">
    <div class="hero-top">
      <div class="hero-id"><span class="kpi-ic bad">{icon(_TOOL_ICON.get(pending["tool"], "shield"))}</span>
        <div class="tool"><h2 id="hero-title">{visible(title)}</h2>{code(pending["tool"])}</div></div>
      <span class="hero-badges">{badge_state}</span>
    </div>
    {_amount(amount, constants.get("currency", ""))}
    {_tiles(pending, constants, endorsed_args, tier)}
  </section>
  <div class="grid-2 decision-grid">
    {_decision_panel(state, pending, effect, reason)}
    <div class="stack aside-stack">
      {root_html}
      {evidence}
      <section class="card ids"><div class="card-head"><h2>식별자</h2><span class="lede">끝까지 같은 값이어야 한다</span></div>
        <dl class="idlist">{ids}</dl></section>
    </div>
  </div>
</div>"""
    return page("T2 오너 승인", body, screen="approval", nav=nav, extra_css=EXTRA_CSS, illustrative=illustrative)
