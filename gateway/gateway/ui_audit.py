"""감사 타임라인 화면. 입력은 `POST /demo/run` 응답 본문(docs/demo-api.md §2.1)이다.

읽는 키: `trace.records[]`(`seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`, `marking_after`,
`record_hash`, `args_hash`), `trace.approvals[]`, `trace.ir_hash`, `verdicts[]`(`step`, `expected`, `actual`), `pass`,
`audit_root`. 레코드를 받은 순서대로 보여 주고 해시는 다시 계산하지 않는다.
`/demo/run` 응답에는 `prev_hash`가 없어 기록 사이 연결 대신 마지막 `record_hash`와 `audit_root`의 문자열 일치를 보인다.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from .ui_theme import (
    attr,
    avatar,
    conf_badge,
    hash_short,
    icon,
    integ_badge,
    kpi,
    page,
    root_block,
    state_badge,
    visible,
)

_DECISIONS = ("allow", "pending", "deny", "replay")
_DECISION_LABEL = {"allow": "허용", "pending": "보류", "deny": "거부", "replay": "재생"}
# `/demo/run` `trace.records[]`의 9개 키(§2.1).
_RAW_FIELDS = ("seq", "tool", "transition_id", "verdict", "reason", "marking_before", "marking_after",
               "record_hash", "args_hash")

EXTRA_CSS = """
.root-box { margin-top: var(--sp-4); padding-top: var(--sp-4); border-top: 1px solid var(--border); }
.record-link.root { color: var(--ok-fg, var(--ink)); }
.audit-kpis { grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(8rem, 1fr); margin-bottom: var(--sp-5); }
.audit-kpis .kpi { gap: var(--sp-3); padding: var(--sp-4); }
.audit-kpis .kpi-ic { width: 36px; height: 36px; border-radius: var(--r-md); }
.audit-kpis .kpi-ic .ic { width: 18px; height: 18px; }
.audit-kpis .chain-tile .badge { font-size: var(--fs-16); margin-top: var(--sp-1); }
section.summary-card { margin-bottom: var(--sp-5); }
.mix { display: grid; gap: var(--sp-2); }
.mix-bar { display: flex; height: 8px; border-radius: var(--r-pill); overflow: hidden; background: var(--surface-2); gap: 2px; }
.mix-bar > span { display: block; min-width: 4px; }
.mix-bar .m-allow { background: var(--ok-fg); }
.mix-bar .m-pending { background: var(--pending-fg); }
.mix-bar .m-deny { background: var(--deny-fg); }
.mix-bar .m-replay { background: var(--info-fg); }
.mix-bar .m-other { background: var(--muted); }
.mix-legend { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-5);
  font-size: var(--fs-14); color: var(--ink-2); }
.mix-legend li { display: inline-flex; align-items: center; gap: var(--sp-2); }
.mix-legend strong { font-size: var(--fs-16); color: var(--ink); font-variant-numeric: tabular-nums; }
.mix-legend li.zero { color: var(--muted); }
.mix-legend li.zero strong { color: var(--muted); font-weight: 600; }
.mix-legend li.zero .sym { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); flex: none; }
.sym.d-allow { background: var(--ok-fg); }
.sym.d-pending { background: var(--pending-fg); }
.sym.d-deny { background: var(--deny-fg); }
.sym.d-replay { background: var(--info-fg); }
.sum-meta { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1) var(--sp-2);
  font-size: var(--fs-12); color: var(--muted); }
.summary-card .card-head { margin-bottom: var(--sp-5); }
.audit-grid { display: grid; grid-template-columns: minmax(0, 2.25fr) minmax(0, 1fr); gap: var(--sp-5); align-items: start; }
.audit-aside { display: grid; gap: var(--sp-5); min-width: 0; }
.audit-grid .card { min-width: 0; overflow-wrap: anywhere; }
section.records-card { padding: 0; }
.records-card > .card-head { padding: var(--sp-5) var(--sp-6); margin: 0; }
.record-list, .verdicts, .approvals { list-style: none; margin: 0; padding: 0; }
.record-columns, .record-main { display: grid; align-items: center;
  grid-template-columns: 2rem minmax(9rem, 2fr) 3.25rem 3rem minmax(5.5rem, 1fr) minmax(5.6rem, 1fr);
  gap: var(--sp-2); }
.record-columns { background: var(--surface-2); padding: var(--sp-2) var(--sp-5); color: var(--muted);
  font-size: var(--fs-12); font-weight: 600; border-bottom: 1px solid var(--border); }
.record { border-inline-start: 3px solid transparent; border-bottom: 1px solid var(--border);
  padding: var(--sp-3) var(--sp-5) var(--sp-2) calc(var(--sp-5) - 3px); }
.record:last-child { border-bottom: 0; }
.record.d-deny { border-inline-start-color: var(--deny-fg); }
.record.d-pending { border-inline-start-color: var(--pending-fg); }
.record-seq { color: var(--muted); font-variant-numeric: tabular-nums; font-size: var(--fs-13); }
.identity { display: flex; gap: var(--sp-2); align-items: center; min-width: 0; }
.identity .avatar { flex: none; width: 28px; height: 28px; font-size: var(--fs-12); }
.identity-text { display: grid; min-width: 0; }
.identity-text small, .approval-target, .record-mark, .record-link, .record-note { color: var(--muted); font-size: var(--fs-12); }
.record code.tool { background: transparent; color: var(--ink); font-weight: 700; padding: 0; word-break: normal; }
.tool-fallback { font-weight: 700; font-size: var(--fs-13); }
.record-link { display: inline-flex; gap: var(--sp-1); align-items: center; }
.record-link .ic { width: 14px; height: 14px; flex: none; }
.record-link.linked { color: var(--ok-fg); }
.record-link.broken, .d-deny .record-note { color: var(--deny-fg); }
.d-pending .record-note { color: var(--pending-fg); }
.record-note { margin: var(--sp-1) 0 0; }
.record-more > summary, .raw-fields > summary { width: fit-content; margin-left: auto; cursor: pointer;
  color: var(--accent); font-size: var(--fs-12); padding: var(--sp-1); }
.raw-fields > summary { margin-left: 0; }
.record-more .kv { margin: var(--sp-2) 0; font-size: var(--fs-13); }
.record-more .kv dt { font-size: var(--fs-12); overflow-wrap: anywhere; }
.record-caption { margin: 0; border-top: 1px solid var(--border); padding: var(--sp-3) var(--sp-5);
  color: var(--muted); font-size: var(--fs-12); }
.verdicts li, .approvals li { display: flex; align-items: center; gap: var(--sp-2); padding: var(--sp-2) 0;
  border-top: 1px solid var(--border); font-size: var(--fs-13); }
.verdicts li > .ic { width: 16px; height: 16px; flex: none; color: var(--ok-fg); }
.verdicts .verdict-alert > .ic { color: var(--deny-fg); }
.verdicts .verdict-text { flex: 1; min-width: 0; }
.verdict-text small { display: block; color: var(--muted); }
.approvals li { flex-wrap: wrap; }
.approvals .identity { flex: 1; }
.audit-aside .card-head { margin-bottom: var(--sp-3); }
.audit-aside .sum-meta { margin-top: var(--sp-3); }
.audit-aside p.muted { margin: 0; font-size: var(--fs-13); }
.badge-row { display: inline-flex; flex-wrap: wrap; gap: var(--sp-1); }
@media (max-width: 1170px) {
  .audit-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .audit-grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 620px) {
  .audit-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-2); }
  .audit-kpis .kpi { flex-direction: row; align-items: center; }
  .mix-legend { gap: var(--sp-1) var(--sp-3); }
  .record-columns { display: none; }
  .record-list { display: grid; gap: var(--sp-2); padding: 0 var(--sp-3) var(--sp-3); }
  .record, .record:last-child { border: 1px solid var(--border); border-inline-start-width: 3px;
    border-radius: var(--r-md); padding: var(--sp-3); }
  .record.d-deny { border-inline-start-color: var(--deny-fg); }
  .record.d-pending { border-inline-start-color: var(--pending-fg); }
  .record-main { display: flex; flex-wrap: wrap; gap: var(--sp-2); }
  .record-main .identity { flex: 1 1 calc(100% - 2.5rem); }
  .record-mark { margin-inline-start: auto; }
}
"""


def _records(scenario: dict | None) -> list[dict[str, Any]] | None:
    if not isinstance(scenario, dict):
        return None
    trace = scenario.get("trace")
    raw = trace.get("records") if isinstance(trace, dict) else None
    if not isinstance(raw, list):
        return None
    records = [item for item in raw if isinstance(item, dict)]
    if not records:
        return None
    return records


def _plain(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        try:
            return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        except TypeError:
            return str(value)
    return str(value)


def _missing(value: object) -> bool:
    return value is None or value == ""


def _row(label: str, inner: str) -> str:
    return f"<div><dt>{visible(label)}</dt><dd>{inner}</dd></div>"


def _hash_chip(value: object) -> str:
    if not isinstance(value, str) or value == "":
        return visible("null")
    return hash_short(value, head=10)


def _pair(value: object) -> str:
    if not isinstance(value, dict):
        return visible("null")
    conf = value.get("conf")
    integ = value.get("integ")
    return f'<span class="badge-row">{conf_badge(conf if isinstance(conf, str) else None)}{integ_badge(integ if isinstance(integ, str) else None)}</span>'


def _decision_key(record: dict[str, Any]) -> str:
    """`trace.records[].verdict`."""
    verdict = record.get("verdict")
    return verdict if isinstance(verdict, str) else ""


def _actual(item: dict[str, Any]) -> dict[str, Any]:
    """`verdicts[].actual`. 판정 키 이름은 `decision`·`reason_code`다."""
    actual = item.get("actual")
    return actual if isinstance(actual, dict) else {}


def _tool_html(record: dict[str, Any]) -> str:
    tool = record.get("tool")
    if not _missing(tool):
        return f'<code class="tool">{visible(tool)}</code>'
    return f'<span class="tool-fallback">{visible("게이트웨이 전이")}</span>'


def _chain(index: int, record: dict[str, Any], records: list[dict[str, Any]], root: object) -> str:
    """seq 순서와 마지막 record_hash == audit_root 문자열 비교. 해시를 계산하지 않는다."""
    if record.get("seq") != index:
        return "broken"
    if index == len(records) - 1:
        return "root" if isinstance(root, str) and record.get("record_hash") == root else "broken"
    return "start" if index == 0 else "linked"


def _mix(counts: Counter) -> str:
    """결정마다 같은 색으로 막대 구간과 범례 점을 표시한다."""
    segments = []
    legend = []
    for key in _DECISIONS:
        n = counts.get(key, 0)
        if n:
            segments.append(f'<span class="m-{key}" style="flex: {n} 1 0"></span>')
        zero = " zero" if not n else ""
        legend.append(f'<li class="{key}{zero}"><span class="sym d-{key}" aria-hidden="true"></span>'
                      f'{visible(_DECISION_LABEL[key])} <strong>{visible(n)}</strong></li>')
    extras = sorted(key for key in counts if key not in _DECISION_LABEL)
    for key in extras:
        segments.append(f'<span class="m-other" style="flex: {counts[key]} 1 0"></span>')
        legend.append(f'<li><span class="sym" aria-hidden="true"></span>{visible(key)} '
                      f'<strong>{visible(counts[key])}</strong></li>')
    return (f'<div class="mix"><div class="mix-bar" aria-hidden="true">{"".join(segments)}</div>'
            f'<ul class="mix-legend" aria-label="결과 건수">{"".join(legend)}</ul></div>')


def _hash_meta(label: str, value: object) -> str:
    if not isinstance(value, str) or not value:
        return ""
    return f'<div class="sum-meta"><span>{visible(label)}</span>{_hash_chip(value)}</div>'


def _summary(scenario: dict[str, Any], records: list[dict[str, Any]], chains: list[str]) -> str:
    counts = Counter(_decision_key(record) or _plain(record.get("verdict")) for record in records)
    metrics = [kpi("기록", len(records), icon_name="layers")]
    for key, glyph, tone in (("allow", "check", "ok"), ("pending", "clock", "warn"),
                             ("deny", "x", "bad"), ("replay", "refresh", "info")):
        metrics.append(kpi(_DECISION_LABEL[key], counts[key], icon_name=glyph, tone=tone))
    passed = "broken" not in chains
    outcome = state_badge("approved" if passed else "denied", "통과" if passed else "실패")
    metrics.append(
        f'<div class="kpi chain-tile"><span class="kpi-ic">{icon("link")}</span>'
        f'<div class="kpi-body"><span class="kpi-label">루트 대조</span><div>{outcome}</div></div></div>'
    )
    return (
        f'<div class="kpis audit-kpis">{"".join(metrics)}</div>'
        '<section class="card summary-card" aria-labelledby="distribution-title">'
        '<div class="card-head"><h2 id="distribution-title">결정 분포</h2></div>'
        f'{_mix(counts)}<div class="root-box">{root_block(_roots(scenario))}</div></section>'
    )


def _roots(scenario: dict[str, Any]) -> list[tuple[str, str]]:
    root = scenario.get("audit_root")
    if not isinstance(root, str) or not root:
        return []
    rows = [("audit_root", root)]
    flow = scenario.get("flow_audit_root")
    if isinstance(flow, str) and flow and flow != root:
        rows.append(("결제 흐름 루트", flow))
    return rows


def _raw_fields(record: dict[str, Any]) -> str:
    rows = []
    for key in _RAW_FIELDS:
        if not _missing(record.get(key)):
            rows.append(_row(key, visible(_plain(record[key]))))
    return (
        '<details class="raw-fields"><summary>원본 필드 전체</summary>'
        f'<dl class="kv">{"".join(rows)}</dl></details>'
    )


def _body_fields(record: dict[str, Any]) -> str:
    rows = []
    for key in ("reason", "transition_id"):
        if not _missing(record.get(key)):
            rows.append(_row(key, visible(record[key])))
    for key in ("args_hash", "record_hash"):
        if not _missing(record.get(key)):
            rows.append(_row(key, _hash_chip(record[key])))
    return f'<dl class="kv">{"".join(rows)}</dl>{_raw_fields(record)}'


def _marking(record: dict[str, Any]) -> str:
    before, after = record.get("marking_before"), record.get("marking_after")
    if _missing(before) and _missing(after):
        return ""
    if _missing(before):
        return f'<span class="mk">→ {visible(after)}</span>'
    if _missing(after):
        return f'<span class="mk">{visible(before)} →</span>'
    return f'<span class="mk">{visible(before)} → {visible(after)}</span>'


def _item(record: dict[str, Any], chain: str) -> str:
    decision = _decision_key(record)
    style = decision if decision in _DECISIONS else "other"
    decision_badge = state_badge(decision, _DECISION_LABEL.get(decision) or _plain(record.get("verdict")))
    actor_icon = ""
    actor_name = ""
    transition = record.get("transition_id")
    risk_html = f'<code class="tool">{visible(transition)}</code>' if not _missing(transition) else ''
    link_label, link_text, glyph = {
        "start": ("시작 기록", "시작 기록", "hash"),
        "linked": ("seq 순서 일치", "순서 일치", "link"),
        "root": ("record_hash가 audit_root와 같다", "audit_root", "check"),
        "broken": ("seq 순서 또는 audit_root가 맞지 않는다", "불일치", "alert"),
    }[chain]
    seq = record.get("seq")
    link_title = f"{link_label} · seq {seq}" if chain == "broken" else link_label
    link_hint = f' title="{attr(link_title)}"' if link_title != link_text else ""
    reason = record.get("reason")
    note = f'<p class="record-note">{visible(reason)}</p>' if decision in ("deny", "pending") and not _missing(reason) else ""
    return (
        f'<li class="record d-{style}"><div class="record-main">'
        f'<span class="record-seq">{visible(seq) if not _missing(seq) else ""}</span>'
        f'<div class="identity">{actor_icon}<div class="identity-text">{_tool_html(record)}{actor_name}</div></div>'
        f'<span>{decision_badge}</span><span>{risk_html}</span>'
        f'<span class="record-mark">{_marking(record)}</span>'
        f'<span class="record-link {chain}"{link_hint}>{icon(glyph)}{visible(link_text)}</span>'
        f'</div>{note}<details class="record-more"><summary>기록 내용</summary>'
        f'{_body_fields(record)}</details></li>'
    )


def _verdict(item: dict[str, Any], passed: object) -> str:
    actual = _actual(item)
    decision = actual.get("decision") if isinstance(actual.get("decision"), str) else ""
    badge = state_badge(decision, _DECISION_LABEL.get(decision) or _plain(actual.get("decision")))
    step = item.get("step")
    reason = actual.get("reason_code")
    passed = item.get("actual") == item.get("expected") if "expected" in item else passed
    reason_html = f'<small>{visible(reason)}</small>' if decision in ("deny", "pending") and not _missing(reason) else ""
    glyph = "check" if passed is True else "alert"
    style = ' class="verdict-alert"' if passed is False else ""
    step_html = visible(step) if not _missing(step) else ""
    return (
        f'<li{style}>{icon(glyph)}<span class="verdict-text">{step_html}{reason_html}</span>{badge}</li>'
    )


def _approval(item: dict[str, Any]) -> str:
    approver = item.get("approver_id")
    target = item.get("transition_id")
    action_hash = item.get("approval_action_hash")
    who = f'{avatar(approver, "sm ok")}<strong>{visible(approver)}</strong>' if not _missing(approver) else ""
    target_html = f'<small class="approval-target">대상 {visible(target)}</small>' if not _missing(target) else ""
    action = _hash_chip(action_hash) if not _missing(action_hash) else ""
    return f'<li><div class="identity">{who}{target_html}</div>{action}</li>'


def _side(scenario: dict[str, Any]) -> str:
    passed = scenario.get("pass")
    outcome = ""
    if isinstance(passed, bool):
        outcome = state_badge("approved" if passed else "denied", "통과" if passed else "실패")
    verdicts = scenario.get("verdicts")
    trace = scenario.get("trace") if isinstance(scenario.get("trace"), dict) else {}
    approvals = trace.get("approvals")
    verdict_rows = [_verdict(item, passed) for item in verdicts if isinstance(item, dict)] if isinstance(verdicts, list) else []
    approval_rows = [_approval(item) for item in approvals if isinstance(item, dict)] if isinstance(approvals, list) else []
    verdict_list = f'<ul class="verdicts">{"".join(verdict_rows)}</ul>' if verdict_rows else '<p class="muted">판정 0건</p>'
    approval_list = f'<ul class="approvals" aria-label="승인자와 대상">{"".join(approval_rows)}</ul>' if approval_rows else '<p class="muted">승인 0건</p>'
    return (
        '<aside class="audit-aside"><section class="card" aria-labelledby="verdict-title">'
        f'<div class="card-head"><h2 id="verdict-title">시나리오 판정 <span class="muted">{len(verdict_rows)}</span></h2>{outcome}</div>'
        f'{verdict_list}{_hash_meta("ir_hash", trace.get("ir_hash"))}</section>'
        '<section class="card" aria-labelledby="approval-title">'
        f'<div class="card-head"><h2 id="approval-title">승인 기록 <span class="muted">{len(approval_rows)}</span></h2></div>'
        f'{approval_list}</section></aside>'
    )


def _filled(scenario: dict[str, Any], records: list[dict[str, Any]]) -> str:
    root = scenario.get("audit_root")
    chains = [_chain(index, record, records, root) for index, record in enumerate(records)]
    items = "".join(_item(record, chain) for record, chain in zip(records, chains))
    return (
        f'{_summary(scenario, records, chains)}<div class="audit-grid">'
        '<section class="card records-card" aria-labelledby="timeline-title">'
        '<div class="card-head"><h2 id="timeline-title">기록</h2></div>'
        '<div class="record-columns" aria-hidden="true"><span>seq</span><span>호출 도구</span>'
        '<span>verdict</span><span>전이</span><span>마킹 전 → 후</span><span>대조</span></div>'
        f'<ol class="record-list" role="list">{items}</ol>'
        '<p class="record-caption">/demo/run 응답 trace.records 순서다. 마지막 기록의 record_hash를 audit_root와 문자열로 비교한다. '
        'prev_hash는 응답에 없다.</p>'
        f'</section>{_side(scenario)}</div>'
    )


def render_audit_timeline(scenario: dict | None, *, scenario_name: str = "", nav: bool = False) -> str:
    """감사 로그를 받은 배열 순서 그대로 그린다."""
    records = _records(scenario)
    if records is None:
        body = (
            '<div class="empty">'
            '<strong>기록 0건, 루트는 제네시스 값</strong>'
            '</div>'
        )
    else:
        body = _filled(scenario or {}, records)
    return page(
        "감사 타임라인",
        body,
        screen="audit",
        subtitle=f"시나리오 {scenario_name}" if scenario_name else "",
        nav=nav,
        extra_css=EXTRA_CSS,
    )
