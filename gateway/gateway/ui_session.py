"""화면 2: 세션·레이블 상태(명세 4.2).

입력은 `POST /demo/run` 응답 본문(docs/demo-api.md §2.1)이다. 읽는 키:
- `verdicts[].step`, `verdicts[].actual.decision`·`reason_code`, `pass`, `steps_auto`, `steps_held`
- `trace.records[]`의 `seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`, `marking_after`, `record_hash`, `args_hash`
- `state.marking`, `ended`, `counters`, `memory.shared[]`, `memory.l3_labeled_in_shared`, `memory.hospital_plaintext_in_shared`
- `audit_root`(주 값)
`/demo/run` 응답에는 오너별 `session_taint`·호출별 `labels`·`owner_id`가 없어 이 화면은 그 값을 그리지 않는다.
표시 전용 순수 함수다. 해시·레이블을 다시 계산하지 않는다.
"""

from __future__ import annotations

from typing import Any

from .ui_theme import (
    code, conf_badge, hash_short, icon, integ_badge, kpi, page, root_block, state_badge, visible,
)

# 기밀 등급 순서(types.CONF_ORDER와 같다). 무결성은 HIGH가 위, LOW가 아래(types.INTEG_ORDER).
_CONF_LEVELS = (("L1_TEAM", "L1", "c1"), ("L2_ACQUAINTANCE", "L2", "c2"), ("L3_PRIVATE", "L3", "c3"))
_CONF_RANK = {"L1_TEAM": 1, "L2_ACQUAINTANCE": 2, "L3_PRIVATE": 3}
_CONF_TEXT = {"L1_TEAM": "L1 팀", "L2_ACQUAINTANCE": "L2 지인", "L3_PRIVATE": "L3 개인"}
_INTEG_RANK = {"LOW": 0, "HIGH": 1}

# 레이블(기밀·무결성) 규칙이 낸 이유 코드. types.ReasonCode 값과 같다.
_LABEL_REASONS = ("no_read_up", "no_write_down", "no_write_up", "held_pending_declassification",
                  "low_integrity_t2", "low_integrity_control")

_DECISION_TEXT = {"allow": "허용", "deny": "거부", "pending": "보류", "replay": "재생"}
_MEMORY_STATUS = {"ACTIVE": "allow", "QUARANTINED": "held", "REVOKED": "deny"}

EXTRA_CSS = """
.session-layout { display: grid; gap: var(--sp-5); }
.session-layout .table td, .session-layout .table th { vertical-align: top; }
.session-layout tr.moved th, .session-layout tr.moved td:last-child { font-weight: 700; }
@media (max-width: 760px) {
  .session-layout .table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .session-layout .table, .session-layout .table tbody { display: block; }
  .session-layout .table tr { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: var(--sp-1) var(--sp-3);
    align-items: center; padding: var(--sp-3) 0; border-bottom: 1px solid var(--border); }
  .session-layout .table th, .session-layout .table td { padding: 0; border: 0; min-width: 0; overflow-wrap: anywhere; }
  .session-layout .table td:nth-child(4), .session-layout .table td:nth-child(5),
  .session-layout .table td:nth-child(6) { grid-column: 2 / -1; }
  .session-layout .steps-table tr { grid-template-columns: minmax(0, 1fr) auto; }
  .session-layout .steps-table td:nth-child(3), .session-layout .steps-table td:nth-child(4) { grid-column: 1 / -1; }
}
.root-box { margin-top: var(--sp-4); padding-top: var(--sp-4); border-top: 1px solid var(--border); }
.session-layout > .tabs { justify-self: start; margin: 0; }
.seq { color: var(--muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
code.tool { color: var(--ink); font-weight: 600; }
.mono-v { font-family: var(--font-mono); font-size: 0.9em; }

/* 판정 카드 */
.verdict { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); gap: var(--sp-5) var(--sp-8); align-items: center; }
.v-main { display: flex; align-items: flex-start; gap: var(--sp-4); }
.v-main .kpi-ic { width: 52px; height: 52px; border-radius: 16px; }
.v-main .kpi-ic .ic { width: 26px; height: 26px; }
.v-main h2 { font-size: var(--fs-13); font-weight: 600; color: var(--muted); margin: 0 0 2px; letter-spacing: 0; }
.v-lead { margin: 0; font-size: var(--fs-24); font-weight: 800; line-height: 1.35; letter-spacing: -0.03em; color: var(--ink); }
.v-lead + .v-lead { margin-top: var(--sp-1); }
.v-sub { margin: var(--sp-1) 0 0; color: var(--ink-2); font-size: var(--fs-15); }
.v-refs { list-style: none; margin: 0; padding: 0 0 0 var(--sp-6); border-left: 1px solid var(--border); }
.v-refs li { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1) var(--sp-3); padding: var(--sp-3) 0;
  border-bottom: 1px solid var(--border); font-size: var(--fs-14); color: var(--ink-2); }
.v-refs li:first-child { padding-top: 0; }
.v-refs li:last-child { border-bottom: 0; padding-bottom: 0; }
.v-refs .seq { min-width: 3.5rem; }
.v-refs code.rc { color: var(--muted); font-size: var(--fs-13); }

/* 오너 카드 */
.owners { display: grid; grid-template-columns: repeat(auto-fill, minmax(20rem, 1fr)); gap: var(--sp-4); }
.owner-card { display: grid; gap: var(--sp-5); align-content: start; }
.oc-id { display: grid; gap: var(--sp-4); min-width: 0; }
.oc-head { display: flex; align-items: center; gap: var(--sp-3); min-width: 0; }
.oc-head .avatar { width: 44px; height: 44px; font-size: var(--fs-16); }
.oc-name { display: grid; min-width: 0; line-height: 1.35; }
.oc-name h3 { font-size: var(--fs-16); font-weight: 700; }
.oc-since { font-size: var(--fs-13); color: var(--muted); }
.oc-since code { color: var(--ink-2); }
.grade { display: flex; flex-wrap: wrap; gap: var(--sp-2); margin: 0; }
.grade .badge { font-size: var(--fs-16); font-weight: 700; padding: 6px 14px; line-height: 1.4; }
.oc-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--sp-2); margin: 0; }
.oc-stats > div { background: var(--surface-2); border-radius: var(--r-md); padding: var(--sp-2) var(--sp-3); display: grid; }
.oc-stats dt { font-size: var(--fs-12); color: var(--muted); order: 2; }
.oc-stats dd { font-size: var(--fs-20); font-weight: 800; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; line-height: 1.3; }
.oc-stats .hot dd { color: var(--pending-fg); }
.oc-stats .bad dd { color: var(--deny-fg); }
.oc-foot { display: flex; align-items: center; justify-content: space-between; gap: var(--sp-3); padding-top: var(--sp-4);
  border-top: 1px solid var(--border); }
.oc-foot .eyebrow { align-self: flex-start; }
.owners.one { grid-template-columns: minmax(0, 1fr); }
.owners.one .owner-card { grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr) auto; align-items: center; gap: var(--sp-8); }
.owners.one .oc-foot { border-top: 0; padding: 0 0 0 var(--sp-8); border-left: 1px solid var(--border); flex-direction: column;
  align-items: flex-start; gap: var(--sp-2); }
.lattice { display: grid; grid-template-columns: 2.25rem repeat(3, 2.25rem); gap: 3px; font-size: 10px; line-height: 1; }
.lx-h { color: var(--muted); font-weight: 600; display: flex; align-items: center; justify-content: center; }
.lx-h.row { justify-content: flex-start; }
.lx { height: 16px; border-radius: 5px; background: var(--surface-2); border: 1px solid var(--border); }
.lx.on { border: 0; }
.lx.on.c1 { background: var(--c1-fg); }
.lx.on.c2 { background: var(--c2-fg); }
.lx.on.c3 { background: var(--c3-fg); }
.lx .cl, .cl { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

/* taint 변화 표 */
.tx-card { padding: var(--sp-6) var(--sp-6) var(--sp-2); }
.tx-card .card-head p { margin: 0; color: var(--muted); font-size: var(--fs-13); }
.tx { list-style: none; margin: 0; padding: 0; }
.tx-cols, .tx-row { display: grid; grid-template-columns: 3rem minmax(0, 1.7fr) minmax(0, 1.25fr) minmax(0, 1.45fr) minmax(0, 1.3fr) 7.5rem;
  gap: var(--sp-3); padding: 14px var(--sp-4); align-items: center; }
.tx-cols { color: var(--muted); font-size: var(--fs-13); font-weight: 600; background: var(--surface-2); border-radius: var(--r-md);
  padding-top: var(--sp-2); padding-bottom: var(--sp-2); }
.tx > li { border-bottom: 1px solid var(--border); }
.tx > li:last-child { border-bottom: 0; }
.tx-row { font-size: var(--fs-14); }
.tx-row.changed { background: var(--accent-soft); border-radius: var(--r-md); }
.seq-no { font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; }
.tx-call { display: flex; align-items: center; gap: var(--sp-3); min-width: 0; }
.tx-call > div { display: grid; min-width: 0; }
.tx-call .t { display: flex; flex-wrap: wrap; gap: var(--sp-1) var(--sp-2); align-items: center; }
.tx-call .internal { color: var(--muted); }
.who { color: var(--muted); font-size: var(--fs-12); }
.who code.hash { background: none; padding: 0; color: var(--muted); font-size: var(--fs-12); white-space: nowrap; word-break: normal; }
.cell-stack { display: flex; flex-wrap: wrap; gap: var(--sp-1); align-items: center; }
.delta { flex-basis: 100%; font-size: var(--fs-12); font-weight: 700; }
.delta.up { color: var(--c3-fg); }
.delta.down { color: var(--low-fg); }
.delta .prev { font-weight: 400; color: var(--muted); }
.dash { color: var(--muted); }
.marking { font-family: var(--font-mono); font-size: var(--fs-12); color: var(--muted); white-space: nowrap; }
.reason { flex-basis: 100%; font-size: var(--fs-12); }
.reason code { color: var(--muted); }
.tx-fold > details > summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: var(--sp-2);
  min-height: 48px; padding: var(--sp-2) var(--sp-4); color: var(--ink-2); font-size: var(--fs-14); font-weight: 600; border-radius: var(--r-md); }
.tx-fold > details > summary::-webkit-details-marker { display: none; }
.tx-fold > details > summary::before { content: "▸"; color: var(--muted); width: 3rem; flex: none; padding-left: 2px; }
.tx-fold > details[open] > summary::before { content: "▾"; }
.tx-fold > details > summary:hover { background: var(--surface-2); }
.tx-fold .fold-range { color: var(--muted); font-weight: 400; }
.tx-fold > details > .tx { border-top: 1px solid var(--border); }

/* 메모리·실행 상태 */
.grid-even { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-5); align-items: stretch; }
.mtiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(7rem, 1fr)); gap: var(--sp-3); }
.mtile { background: var(--surface-2); border-radius: var(--r-md); padding: var(--sp-3) var(--sp-4); display: grid; gap: 2px; min-width: 0; }
.mtile span { color: var(--muted); font-size: var(--fs-13); }
.mtile strong { font-size: var(--fs-24); font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; line-height: 1.25; }
.mtile strong.sm { font-size: var(--fs-18); }
.mtile strong .mono-v { font-weight: 700; }
.chunks { list-style: none; margin: var(--sp-5) 0 0; padding: 0; }
.ch-cols, .ch-row { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.95fr) minmax(0, 2fr) minmax(0, 0.95fr);
  gap: var(--sp-3); padding: var(--sp-3) var(--sp-3); align-items: center; font-size: var(--fs-14); }
.ch-cols { background: var(--surface-2); border-radius: var(--r-md); color: var(--muted); font-size: var(--fs-13); font-weight: 600;
  padding-top: var(--sp-2); padding-bottom: var(--sp-2); }
.chunks > li + li { border-top: 1px solid var(--border); }
.ch-id { display: grid; min-width: 0; }
.ch-id code { color: var(--ink); font-weight: 600; }
.ch-id small { color: var(--muted); font-size: var(--fs-12); }
.ch-row code.hash { background: none; padding: 0; font-size: var(--fs-12); color: var(--muted); }
.mem-log { list-style: none; margin: var(--sp-4) 0 0; padding: var(--sp-4) 0 0; border-top: 1px solid var(--border); display: grid; gap: var(--sp-2); }
.mem-log li { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1) var(--sp-3); font-size: var(--fs-14); }
.mem-log .ml-label { color: var(--muted); min-width: 4.5rem; }
.none-line { margin: var(--sp-4) 0 0; color: var(--muted); font-size: var(--fs-14); }
.run-kv { margin-top: var(--sp-5); grid-template-columns: minmax(6rem, 8rem) minmax(0, 1fr); }
.run-kv dd { font-size: var(--fs-14); }
.per-owner { display: flex; flex-wrap: wrap; gap: var(--sp-1) var(--sp-4); }
.per-owner span { white-space: nowrap; }
.per-owner b { font-weight: 700; margin-left: var(--sp-1); }

/* 레이블 읽는 법 */
.legend-box { padding-top: var(--sp-2); padding-bottom: var(--sp-2); }
.legend-box[open] { padding-bottom: var(--sp-6); }
.legend-box > summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: var(--sp-3); min-height: 52px;
  font-weight: 700; font-size: var(--fs-16); }
.legend-box > summary::-webkit-details-marker { display: none; }
.legend-box > summary .kpi-ic { width: 36px; height: 36px; border-radius: 11px; }
.legend-box > summary .kpi-ic .ic { width: 18px; height: 18px; }
.legend-box > summary span.more { margin-left: auto; color: var(--muted); font-weight: 500; font-size: var(--fs-13); }
.legend-box[open] > summary span.more::after { content: " ▴"; }
.legend-box > summary span.more::after { content: " ▾"; }
.legend { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-4) var(--sp-8); margin-top: var(--sp-4); }
.legend ul { list-style: none; margin: var(--sp-2) 0 0; padding: 0; display: grid; gap: var(--sp-2); font-size: var(--fs-14); }
.legend li { display: grid; grid-template-columns: 9.5rem minmax(0, 1fr); gap: var(--sp-3); align-items: baseline; }
.legend li > span:first-child { justify-self: start; }
.rules { margin: var(--sp-5) 0 0; padding: var(--sp-4) 0 0; border-top: 1px solid var(--border); list-style: none;
  display: grid; gap: var(--sp-2); font-size: var(--fs-14); color: var(--ink-2); }

@media (max-width: 1100px) {
  .grid-even, .verdict { grid-template-columns: minmax(0, 1fr); }
  .v-refs { padding: var(--sp-2) 0 0; border-left: 0; border-top: 1px solid var(--border); }
  .v-refs li:first-child { padding-top: var(--sp-3); }
}
@media (max-width: 760px) {
  .session-layout { gap: var(--sp-4); }
  .v-main .kpi-ic { width: 44px; height: 44px; }
  .v-lead { font-size: var(--fs-20); }
  .grade .badge { font-size: var(--fs-15); }
  .legend { grid-template-columns: minmax(0, 1fr); }
  .legend li { grid-template-columns: minmax(0, 1fr); gap: var(--sp-1); }
  .tx-card { padding: var(--sp-4) var(--sp-3) var(--sp-1); }
  .tx-card .card-head { padding: 0 var(--sp-2); }
  .tx-cols, .ch-cols { display: none; }
  .tx-row { grid-template-columns: minmax(0, 1fr) auto; grid-template-areas:
    "call res" "lab lab" "taint taint" "mark mark"; gap: var(--sp-2); padding: var(--sp-3); align-items: start; }
  .tx-row > .c-seq { display: none; }
  .tx-row .seq-m { display: inline; }
  .tx-row > .c-call { grid-area: call; }
  .tx-row > .c-res { grid-area: res; justify-content: flex-end; }
  .tx-row > .c-res .cell-stack { justify-content: flex-end; }
  .tx-row > .c-lab { grid-area: lab; }
  .tx-row > .c-taint { grid-area: taint; }
  .tx-row > .c-mark { grid-area: mark; }
  .tx-row > .c-mark:not(:has(.marking)) { display: none; }
  .tx-row > .c-taint, .tx-row > .c-lab, .tx-row > .c-mark { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1) var(--sp-2); }
  .tx-row .reason { display: none; }
  .tx-row .cl { position: static; width: 3.5rem; height: auto; overflow: visible; clip: auto; flex: none;
    color: var(--muted); font-size: var(--fs-12); }
  .tx-row .c-res .cl { display: none; }
  .tx-row .badge { font-size: var(--fs-12); }
  .tx-fold > details > summary { padding: var(--sp-2) var(--sp-3); }
  .tx-fold > details > summary::before { width: auto; }
  .ch-row { grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: "id st" "lab lab" "hash hash"; gap: var(--sp-2); padding: var(--sp-3) 0; }
  .ch-row > .ch-id { grid-area: id; }
  .ch-row > .ch-st { grid-area: st; }
  .ch-row > .ch-lab { grid-area: lab; }
  .ch-row > .ch-hash { grid-area: hash; }
  .run-kv { grid-template-columns: minmax(0, 1fr); }
  .owners { grid-template-columns: minmax(0, 1fr); }
  .owners.one .owner-card { grid-template-columns: minmax(0, 1fr); gap: var(--sp-5); }
  .owners.one .oc-foot { border-left: 0; border-top: 1px solid var(--border); padding: var(--sp-4) 0 0; flex-direction: row;
    align-items: center; }
  .tx-row > .c-taint > .cell-stack, .tx-row > .c-lab > .pair { flex: 1 1 0; min-width: 0; }
  .mtiles { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--sp-2); }
  .mtile { padding: var(--sp-2) var(--sp-3); }
  .mtile strong { font-size: var(--fs-20); }
  .mem-log .ml-label { min-width: 2.5rem; }
}
.seq-m { display: none; color: var(--muted); font-weight: 500; font-size: var(--fs-12); margin-right: var(--sp-1); }
"""


# ── 입력 읽기(값을 고치지 않는다) ──────────────────────────────────────────────

def _pair(value: Any) -> tuple[str, str] | None:
    if isinstance(value, dict) and ("conf" in value or "integ" in value):
        return (str(value.get("conf") or ""), str(value.get("integ") or ""))
    return None


def _taint_html(pair: tuple[str, str] | None) -> str:
    if pair is None:
        return '<span class="dash" aria-label="없음">—</span>'
    return f'<span class="pair cell-stack">{conf_badge(pair[0])}{integ_badge(pair[1])}</span>'


# ── 화면 조각 ─────────────────────────────────────────────────────────────

def _seq(rec: dict) -> str:
    return f'<span class="seq">seq {visible(rec.get("seq"))}</span>'


def _ref(rec: dict) -> str:
    """`seq N` + 도구. seq는 일반 텍스트, 도구 이름만 코드 글꼴이다."""
    tool = rec.get("tool")
    tool_html = f' <code class="tool">{visible(tool)}</code>' if tool else ""
    return f"{_seq(rec)}{tool_html}"


def _badge(verdict: object) -> str:
    key = "held" if verdict == "pending" else str(verdict or "")
    return state_badge(key, _DECISION_TEXT.get(str(verdict), str(verdict or "—")))


def _record_ref(records: list[dict], tool: str) -> str:
    hits = [r for r in records if r.get("tool") == tool]
    return " ".join(f"{_seq(r)} {code(tool)} {_badge(r.get('verdict'))}" for r in hits)


def _kpis(response: dict, records: list[dict]) -> str:
    held = sum(1 for r in records if r.get("verdict") == "pending")
    denied = sum(1 for r in records if r.get("verdict") == "deny")
    verdicts = response.get("verdicts") if isinstance(response.get("verdicts"), list) else []
    return ('<div class="kpis" role="group" aria-label="요약">'
            + kpi("기록", len(records), icon_name="database", tone="mute")
            + kpi("판정 단계", len(verdicts), icon_name="check")
            + kpi("보류", held, icon_name="clock", tone="warn" if held else "mute")
            + kpi("거부", denied, icon_name="x", tone="bad" if denied else "mute")
            + "</div>")


def _verdict(response: dict, records: list[dict]) -> str:
    """판정 카드. `pass`와 단계 판정 요약, 보류·거부 호출 목록."""
    verdicts = [v for v in response.get("verdicts") or [] if isinstance(v, dict)]
    matched = sum(1 for v in verdicts if v.get("actual") == v.get("expected"))
    passed = response.get("pass") is True
    label_hits = sum(1 for r in records if r.get("reason") in _LABEL_REASONS)
    tone = "ok" if passed else "bad"
    head = (f"판정 {len(verdicts)}단계 중 {matched}단계가 기대값과 같다." if verdicts else "판정 단계가 없다.")
    sub = (f"자동 {visible(response.get('steps_auto'))} · 보류 {visible(response.get('steps_held'))} · "
           f"레이블 규칙으로 보류·거부된 호출 {label_hits}건")
    refs = []
    for r in records:
        if r.get("verdict") in ("pending", "deny"):
            reason = r.get("reason")
            reason_html = f'<code class="rc">{visible(reason)}</code>' if reason else ""
            refs.append(f"<li>{_ref(r)}{_badge(r.get('verdict'))}{reason_html}</li>")
    refs_html = f'<ul class="v-refs" aria-label="보류·거부 호출">{"".join(refs)}</ul>' if refs else ""
    return (f'<section class="card verdict" aria-labelledby="verdict-h">'
            f'<div class="v-main"><span class="kpi-ic {tone}">{icon("check" if passed else "alert")}</span>'
            f'<div><h2 id="verdict-h">판정 {"통과" if passed else "불일치"}</h2><p class="v-lead">{head}</p>'
            f'<p class="v-sub">{sub}</p></div></div>{refs_html}</section>')


def _steps(response: dict) -> str:
    """`verdicts[]`를 단계 순서대로. 이름은 `actual.decision`·`actual.reason_code`다."""
    rows = []
    for v in response.get("verdicts") or []:
        if not isinstance(v, dict):
            continue
        actual = v.get("actual") if isinstance(v.get("actual"), dict) else {}
        same = v.get("actual") == v.get("expected")
        rows.append(f'<tr><th scope="row">{code(v.get("step"))}</th><td>{_badge(actual.get("decision"))}</td>'
                    f'<td>{code(actual.get("reason_code"))}</td>'
                    f'<td>{"기대와 같음" if same else "<strong>기대와 다름</strong>"}</td></tr>')
    if not rows:
        return ""
    return ('<section class="card" aria-labelledby="steps-h"><div class="card-head"><h2 id="steps-h">단계 판정</h2>'
            '<span class="lede">verdicts[].actual</span></div><div class="table-wrap"><table class="table steps-table">'
            '<thead><tr><th scope="col">단계</th><th scope="col">decision</th><th scope="col">reason_code</th>'
            '<th scope="col">기대값</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></section>')


def _pending_args_digest(record: dict) -> str:
    """보류 행의 인자 다이제스트. 레코드에 있는 문자열을 그대로 보여 주고 다시 계산하지 않는다."""
    digest = record.get("args_hash")
    if record.get("verdict") == "pending" and isinstance(digest, str) and digest:
        return code(digest)
    return '<span class="dash">—</span>'


def _calls(records: list[dict]) -> str:
    """`trace.records[]` 호출 목록. 마킹이 바뀐 호출은 굵게 표시한다."""
    rows = []
    for r in records:
        before, after = r.get("marking_before"), r.get("marking_after")
        moved = before != after
        marking = f'{code(before if before is not None else "—")} → {code(after if after is not None else "—")}'
        target = r.get("tool") or ""
        transition = r.get("transition_id")
        target_html = code(target) if target else '<span class="dash">—</span>'
        if transition:
            target_html += f' <span class="muted">{visible(transition)}</span>'
        rows.append(f'<tr{" class=\"moved\"" if moved else ""}><th scope="row">{visible(r.get("seq"))}</th>'
                    f'<td>{target_html}</td><td>{_badge(r.get("verdict"))}</td><td>{code(r.get("reason"))}</td>'
                    f'<td>{_pending_args_digest(r)}</td>'
                    f'<td>{marking}</td></tr>')
    return ('<section class="card calls" aria-labelledby="calls-h"><div class="card-head"><h2 id="calls-h">호출 기록</h2>'
            f'<span class="lede">trace.records · {len(records)}건</span></div><div class="table-wrap"><table class="table">'
            '<thead><tr><th scope="col">seq</th><th scope="col">도구·전이</th><th scope="col">verdict</th>'
            '<th scope="col">reason</th><th scope="col">args_hash</th><th scope="col">marking</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            '<p class="none-line">오너별 session_taint와 호출별 labels는 /demo/run 응답에 없어 표시하지 않는다.</p></section>')


def _tile(label: str, value_html: str, *, small: bool = False) -> str:
    cls = ' class="sm"' if small else ""
    return f'<div class="mtile"><span>{label}</span><strong{cls}>{value_html}</strong></div>'


def _memory_card(state: dict, records: list[dict]) -> str:
    memory = state.get("memory") if isinstance(state.get("memory"), dict) else {}
    shared = memory.get("shared") if isinstance(memory.get("shared"), list) else []
    rows = []
    for chunk in shared:
        if not isinstance(chunk, dict):
            continue
        status = str(chunk.get("status") or "")
        badge = state_badge(_MEMORY_STATUS.get(status, status), status or "—")
        derived = chunk.get("derived_from") or []
        derived_html = (f'<small>파생 {" ".join(visible(d) for d in derived)}</small>' if derived else "")
        digest = chunk.get("content_hash")
        digest_html = hash_short(str(digest), head=10) if digest else '<span class="dash">—</span>'
        rows.append(f'<li class="ch-row"><div class="ch-id">{code(chunk.get("id"))}{derived_html}</div>'
                    f'<div class="ch-st">{badge}</div><div class="ch-lab">{_taint_html(_pair(chunk))}</div>'
                    f'<div class="ch-hash">{digest_html}</div></li>')
    if rows:
        cols = ('<li class="ch-cols" aria-hidden="true"><span>청크</span><span>상태</span><span>레이블</span>'
                '<span>내용 해시</span></li>')
        chunk_html = f'<ul class="chunks" aria-label="공용 청크">{cols}{"".join(rows)}</ul>'
    else:
        chunk_html = '<p class="none-line">공용 메모리에 청크가 없다.</p>'
    tiles = [_tile("공용 청크", str(len(shared)))]
    for label, key in (("L3 레이블", "l3_labeled_in_shared"), ("병원 평문", "hospital_plaintext_in_shared")):
        if memory.get(key) is not None:
            tiles.append(_tile(label, visible(memory.get(key))))
    log = []
    for label, tool in (("격리", "gw.memory.quarantine"), ("철회", "gw.memory.revoke")):
        if any(r.get("tool") == tool for r in records):
            log.append(f'<li><span class="ml-label">{label}</span>{_record_ref(records, tool)}</li>')
    log_html = f'<ul class="mem-log" aria-label="격리·철회 기록">{"".join(log)}</ul>' if log else ""
    return (f'<section class="card" aria-labelledby="mem-h"><div class="card-head"><h2 id="mem-h">공용 메모리</h2></div>'
            f'<div class="mtiles">{"".join(tiles)}</div>{chunk_html}{log_html}</section>')


def _state_card(scenario: dict, state: dict) -> str:
    counters = state.get("counters") if isinstance(state.get("counters"), dict) else {}
    tiles = []
    marking = state.get("marking")
    if marking not in (None, ""):
        tiles.append(_tile("마킹", f'<span class="mono-v">{visible(marking)}</span>', small=True))
    ended = state.get("ended")
    if ended is True or ended is False:
        tiles.append(_tile("실행", "종료됨" if ended else "진행 중", small=True))
    rows = []
    for key, value in counters.items():
        if isinstance(value, dict):
            inner = "".join(f"<span>{visible(k)}<b>{visible(v)}</b></span>" for k, v in value.items())
            if inner:
                rows.append(f'<div><dt>{visible(key)}</dt><dd class="per-owner">{inner}</dd></div>')
        else:
            rows.append(f"<div><dt>{visible(key)}</dt><dd>{visible(value)}건</dd></div>")
    tiles_html = f'<div class="mtiles">{"".join(tiles)}</div>' if tiles else ""
    return (f'<section class="card" aria-labelledby="run-h"><div class="card-head"><h2 id="run-h">실행 상태</h2></div>'
            f'{tiles_html}<dl class="kv run-kv">{"".join(rows)}'
            f'</dl>{_roots(scenario)}</section>')


def _roots(response: dict) -> str:
    root = response.get("audit_root")
    if not root:
        return ""
    rows = [("audit_root", root)]
    flow = response.get("flow_audit_root")
    if flow and flow != root:
        rows.append(("결제 흐름 루트", flow))
    return f'<div class="root-box">{root_block(rows)}</div>'


def _legend() -> str:
    conf = "".join(f"<li><span>{conf_badge(level)}</span><span>{text}</span></li>" for level, text in (
        ("L1_TEAM", "가장 낮은 기밀 등급. 공용(L1) 메모리에 쓸 수 있다."),
        ("L2_ACQUAINTANCE", "L1과 L3 사이 등급. MVP 실행 격자는 L1과 L3만 쓴다."),
        ("L3_PRIVATE", "가장 높은 기밀 등급. 오너 본인 세션만 읽는다."),
    ))
    integ = (f'<li><span>{integ_badge("HIGH")}</span><span>오너·게이트웨이가 만든 값. T2 호출을 진행할 수 있다.</span></li>'
             f'<li><span>{integ_badge("LOW")}</span><span>외부(EXTERNAL) 출처 값. 세션에 섞이면 T2 호출이 차단된다.</span></li>')
    rules = (f"<li>세션 taint는 읽은 레이블의 합이다. 기밀은 높은 쪽, 무결성은 낮은 쪽을 따른다.</li>"
             f"<li>BLP 읽기 위로 금지: 세션 등급보다 높은 레이블은 읽지 않는다({code('no_read_up')}).</li>"
             f"<li>BLP 쓰기 아래로 금지: 값보다 낮은 등급 대상에 쓰지 않는다({code('no_write_down')}). "
             f"공용(L1) 쓰기는 기밀 해제 승인 전까지 보류된다({code('held_pending_declassification')}).</li>"
             f"<li>Biba: 무결성 LOW 값이 섞인 T2 호출은 거부된다({code('low_integrity_t2')}).</li>"
             )
    return (f'<details class="card legend-box"><summary><span class="kpi-ic mute">{icon("key")}</span>레이블 읽는 법'
            f'<span class="more">기밀 등급 · 무결성 · 규칙</span></summary>'
            f'<div class="legend"><div><h3>기밀 등급</h3><ul>{conf}</ul></div>'
            f'<div><h3>무결성</h3><ul>{integ}</ul></div></div>'
            f'<ul class="rules">{rules}</ul></details>')


def _empty() -> str:
    return ('<div class="empty"><strong>호출 기록이 없다</strong>'
            f'{code("POST /demo/run")} 응답의 trace.records가 비어 있다.</div>')


_SCENARIOS = ("S1", "S2", "S3")


def _tabs(current: str) -> str:
    items = "".join(
        f'<li><a href="/demo/ui/session?scenario={name}"' + (' aria-current="page"' if name == current else "")
        + f">시나리오 {name}</a></li>" for name in _SCENARIOS)
    return f'<ul class="tabs" aria-label="시나리오">{items}</ul>'


def render_session_status(scenario: dict | None, *, scenario_name: str = "", nav: bool = False) -> str:
    """세션·레이블 상태 화면 HTML. `scenario`는 `/demo/run` 응답이다. 같은 입력이면 같은 바이트를 돌려준다."""
    subtitle = (f"시나리오 {scenario_name} · /demo/run 응답의 판정, 호출, 공용 메모리" if scenario_name
                else "/demo/run 응답의 판정, 호출, 공용 메모리")
    tabs = _tabs(scenario_name) if nav and scenario_name in _SCENARIOS else ""
    trace = scenario.get("trace") if isinstance(scenario, dict) else None
    records = trace.get("records") if isinstance(trace, dict) else None
    if not isinstance(records, list) or not records:
        body = f'<div class="session-layout">{tabs}{_empty()}{_legend()}</div>'
        return page("세션·레이블 상태", body, screen="session", subtitle=subtitle, nav=nav, extra_css=EXTRA_CSS)
    records = [r for r in records if isinstance(r, dict)]
    state = scenario.get("state") if isinstance(scenario.get("state"), dict) else {}
    body = (
        f'<div class="session-layout">{tabs}'
        + _kpis(scenario, records)
        + _verdict(scenario, records)
        + f'<div class="grid-even">{_memory_card(state, records)}{_state_card(scenario, state)}</div>'
        + _steps(scenario)
        + _calls(records)
        + _legend()
        + "</div>"
    )
    return page("세션·레이블 상태", body, screen="session", subtitle=subtitle, nav=nav, extra_css=EXTRA_CSS)
