"""Read-only owner views of LIVE plans and pending T2 actions."""

import json
from html import escape

from .live_plan import execution_steps, is_printable_ascii, load_live_ir
from .plan_summary import summarize, summary_hash

_RISK_CLASSES = {"T0": "t0", "T1": "t1", "T2": "t2"}
_EXTERNAL_SEND_TOOLS = {"gw.message.send"}
_STYLES = """
:root { color-scheme: light; --navy: #1f2a5a; --border: #d8deeb; }
* { box-sizing: border-box; }
body {
  margin: 0; background: #eef1f7; color: #222a3d;
  font: 16px/1.5 "Noto Sans CJK KR", "Malgun Gothic", sans-serif;
}
main {
  max-width: 1120px; margin: 28px auto; background: #fff;
  border: 1px solid var(--border); border-top: 5px solid var(--navy);
  border-radius: 12px; padding: 22px 32px;
}
h1, h2 { color: var(--navy); margin: 0; }
h1 { font-size: 32px; }
h2 { font-size: 20px; }
code { font: 0.95em/1.5 ui-monospace, monospace; overflow-wrap: anywhere; white-space: pre-wrap; }
.meta, .counts, .hashes { display: flex; flex-wrap: wrap; gap: 8px 24px; }
.meta { margin: 5px 0 15px; }
.meta dt, .meta dd, .hashes dt, .hashes dd { display: inline; }
.meta dd, .hashes dd { margin-left: 8px; }
dt { font-weight: 700; }
dd { margin: 0; }
.overview {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 8px 20px; padding: 8px 14px; background: #edf0f8; border-radius: 6px;
}
.counts { display: block; margin: 0; }
.counts span { display: inline-block; margin-left: 20px; }
.counts strong { color: var(--navy); margin-left: 5px; }
ol { margin: 10px 0 14px; padding-left: 32px; }
li { padding: 5px 12px; margin-bottom: 6px; border: 1px solid var(--border); border-radius: 6px; }
li::marker { color: var(--navy); font-weight: 700; }
.step { display: flex; flex-wrap: wrap; align-items: center; gap: 5px 12px; }
.step code { color: var(--navy); font-size: 16px; font-weight: 700; }
.badge { border-radius: 5px; padding: 1px 8px; font: 700 14px/1.5 ui-monospace, monospace; }
.t0 { background: #e9ebef; color: #3e4656; }
.t1 { background: #ffedbf; color: #784700; }
.t2 { background: #fce2e5; color: #98202e; }
table { border-collapse: collapse; margin-top: 3px; font-size: 14px; }
caption { text-align: left; color: #46536e; font-weight: 700; }
th, td { padding: 0 10px 0 0; text-align: left; vertical-align: top; }
th { color: #46536e; }
.external { color: #784700; }
footer { border-top: 1px solid var(--border); padding-top: 10px; font-size: 14px; }
.hashes, footer p { margin: 0; }
footer p { margin-top: 4px; color: #46536e; }
@media (max-width: 1160px) { main { margin: 20px; } }
"""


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
                display = '<span class="external">실행 시 외부 값(EXTERNAL/LOW) — 별도 승인 필요</span>'
            else:
                display = f'실행 시 변수 <code>{escape(str(value["var"]))}</code>'
        else:
            constant = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            display = f"<code>{escape(constant)}</code>"
        rows.append(f'<tr><th scope="row"><code>{escape(key)}</code></th><td>{display}</td></tr>')
    caption = "서명된 상수 및 실행 시 인수" if has_variable else "서명된 상수"
    return f"<table><caption>{caption}</caption><tbody>{''.join(rows)}</tbody></table>"


def _step(node: dict) -> str:
    tier = node.get("risk_tier")
    risk_class = _RISK_CLASSES.get(tier, "t0")
    badge = f'<span class="badge {risk_class}">{escape(tier or "—")}</span>'
    session = node.get("session")
    session_badge = f'<span class="badge">세션 {escape(session)}</span>' if session in ("read", "write") else ""
    binding = node.get("external_binding")
    registry = ""
    if binding:
        details = [_hash_entry("등록 지문", binding)]
        for key, value in node["external"].items():
            display = "없음" if value is None else json.dumps(value, ensure_ascii=True)
            details.append(f"<div><dt>{key}</dt><dd><code>{escape(display)}</code></dd></div>")
        registry = f"<dl>{''.join(details)}</dl>"
    return (
        '<li><div class="step">'
        f'<span>레인 {escape(node["role"])}</span>'
        f'<code>{escape(node["tool"])}</code>{badge}{session_badge}</div>'
        f'{registry}{_arguments(node.get("args", {}))}</li>'
    )


def _hash_entry(label: str, value: str) -> str:
    prefix = value.removeprefix("sha256:")[:16]
    return f'<div><dt>{label}</dt><dd><code title="{escape(value)}">{escape(prefix)}…</code></dd></div>'


def _page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{_STYLES}</style>
</head>
<body>
<main>
  <h1>{title}</h1>
{body}
</main>
</body>
</html>
"""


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


def render_plan_summary(ir: dict, *, run_id: str | None = None) -> str:
    """Render the semantic summary in LIVE flow order."""
    ir_hash = load_live_ir(ir).ir_hash
    summary = summarize(ir)
    steps = execution_steps(ir, summary)
    _check_plan_text([summary["process"], summary["roles"], run_id])
    for node in steps:
        _check_plan_text([node["role"], node["tool"], node.get("risk_tier"), node.get("args", {})])
    lanes = ", ".join(escape(role) for role in summary["roles"] if role != "Gateway")
    t2_count = sum(node.get("risk_tier") == "T2" for node in steps)
    send_count = sum(node["tool"] in _EXTERNAL_SEND_TOOLS for node in steps)
    split = any(node.get("session") in ("read", "write") for node in steps)
    warning = (
        "<p>읽기 세션이 읽은 외부 값은 쓰기 세션 판정에 반영되지 않습니다. "
        "읽기 뒤 상수 인자 T2가 오너 승인으로 실행될 수 있습니다</p>"
        if split else ""
    )
    hashes = _hash_entry("ir_hash", ir_hash) + _hash_entry("summary_hash", summary_hash(ir))
    run = "" if run_id is None else f"<div><dt>run_id</dt><dd><code>{escape(run_id)}</code></dd></div>"
    return _page("계획 서명 요청", f"""  <dl class="meta">
    <div><dt>프로세스 ID</dt><dd><code>{escape(summary["process"])}</code></dd></div>
    <div><dt>오너 레인</dt><dd>{lanes}</dd></div>
  </dl>
  <section aria-labelledby="steps">
    <div class="overview">
      <h2 id="steps">실행 단계</h2>
      <p class="counts"><span>T2 단계 <strong>{t2_count}개</strong></span>
      <span>외부 전송 <strong>{send_count}건</strong></span></p>{warning}
    </div>
    <ol>{''.join(_step(node) for node in steps)}</ol>
  </section>
  <footer>
    <dl class="hashes">{hashes}{run}</dl>
    <p>이 화면은 IR 의미 필드에서만 만들었습니다. 계획 작성자가 붙인 이름과 설명은 표시하지 않습니다.</p>
  </footer>""")


def uncertain_attempt_warning(pending: dict) -> str:
    attempt = pending.get("uncertain_attempt")
    if attempt is None:
        return ""
    return f'<p role="alert">이전 시도 결과 불확실 · 최초 run_id <code>{escape(attempt["run_id"])}</code></p>'


def render_pending_t2(pending: dict) -> str:
    """Display a gateway pending block without resolving arguments or hashing."""
    action_hash = pending["action_hash"]
    constants = pending["constants"]
    endorsements = pending.get("endorse", [])
    endorsed_args = {item["arg"] for item in endorsements}
    details = []
    for item in endorsements:
        value = escape(json.dumps(item["value"], ensure_ascii=False, sort_keys=True))
        if item.get("source_currency"):
            currency = f' · 출처 통화 <code>{escape(item["source_currency"])}</code>'
        else:
            currency = ' · <span class="external">출처 통화 없음 — 견적을 확인하세요.</span>'
        details.append(
            f'<p><code>{escape(item["arg"])}={value}</code> '
            f'<code>{escape(item["var"])} · {escape(item["source"])}</code>{currency}</p>'
        )
    if details:
        details.insert(0, "<h2>외부 값 보증 (endorse)</h2>")
    args = _arguments({name: value for name, value in constants.items() if name not in endorsed_args})
    return _page("T2 오너 승인 대기", f"""  <dl class="meta">
    <div><dt>도구</dt><dd><code>{escape(pending["tool"])}</code></dd></div>
    <div><dt>전이</dt><dd><code>{escape(pending["transition_id"])}</code></dd></div>
    <div><dt>오너</dt><dd><code>{escape(pending["resource_owner"])}</code></dd></div>
    <div><dt>run_id</dt><dd><code>{escape(pending["run_id"])}</code></dd></div>
  </dl>
  <section aria-label="승인 대상">
    {uncertain_attempt_warning(pending)}{''.join(details)}
    {args}
  </section>
  <section aria-labelledby="decision">
    <h2 id="decision">승인 또는 거부</h2>
    <p>승인하려면 <code>owner_approve.py t2</code>에서 같은 대기 블록을 검토하고 서명합니다.
    거부하려면 CLI 확인 단계에서 <code>N</code>을 선택합니다.</p>
  </section>
  <footer>
    <dl class="hashes">{_hash_entry("action_hash", action_hash)}</dl>
  </footer>""")
