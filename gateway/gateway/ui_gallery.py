"""화면 모음. `/demo/ui` 인덱스. 링크만 두고 값을 바꾸지 않는다."""

from __future__ import annotations

from .ui_theme import NAV, attr, icon, kpi, page, visible

_SCENARIOS = ("S1", "S2", "S3")
_APPROVAL_STATES = (
    ("승인 대기", "/demo/ui/approval?state=pending"),
    ("승인됨", "/demo/ui/approval?state=approved"),
    ("거부됨", "/demo/ui/approval?state=denied"),
    ("만료됨", "/demo/ui/approval?state=expired"),
)

EXTRA_CSS = """
.page-head { margin: 0; padding: var(--sp-6) var(--sp-6) var(--sp-4); background: var(--surface);
  border: 1px solid var(--border); border-bottom: 0; border-radius: var(--r-lg) var(--r-lg) 0 0; }
.gallery-overview { padding: 0 var(--sp-6) var(--sp-6); background: var(--surface);
  border: 1px solid var(--border); border-top: 0; border-radius: 0 0 var(--r-lg) var(--r-lg);
  box-shadow: var(--shadow-1); margin-bottom: var(--sp-5); }
.gallery-overview .kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.gallery-overview .kpi { background: var(--surface-2); border: 0; box-shadow: none; border-radius: var(--r-md); }
.gallery-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: var(--sp-5); }
.gallery-grid > .card { grid-column: span 5; display: flex; flex-direction: column; align-items: flex-start; }
.gallery-grid > .card:nth-child(3n + 1) { grid-column: span 7; }
.gallery-grid .card-head { justify-content: flex-start; margin-bottom: var(--sp-3); }
.gallery-grid .kpi-ic { width: 48px; height: 48px; }
.gallery-grid .purpose { margin: 0; color: var(--muted); font-size: var(--fs-14); }
.screen-links { list-style: none; margin: auto 0 0; padding: var(--sp-4) 0 0;
  display: flex; flex-wrap: wrap; gap: var(--sp-2); }
.screen-links a { display: inline-flex; align-items: center; min-height: 44px; min-width: 44px;
  justify-content: center; padding: 0 var(--sp-3); border: 1px solid var(--border);
  border-radius: var(--r-pill); color: var(--ink); text-decoration: none;
  font-weight: 600; font-size: var(--fs-14); }
.screen-links li:first-child a { background: var(--ink); color: var(--surface); border-color: var(--ink); }
.screen-links a:hover { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
.gallery-scenarios { margin-top: var(--sp-5); }
.gallery-scenarios .scenario-chip { display: inline-block; padding: var(--sp-1) var(--sp-3);
  border-radius: var(--r-pill); background: var(--accent-soft); color: var(--accent); }
.gallery-scenarios .hash { overflow-wrap: anywhere; }
.gallery-scenarios .cell-label { display: none; }
.gallery-scenarios caption { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.gallery-scenarios tbody tr:last-child th { border-bottom: 0; }
@media (max-width: 760px) {
  .gallery-grid { grid-template-columns: minmax(0, 1fr); gap: var(--sp-3); }
  .gallery-grid > .card, .gallery-grid > .card:nth-child(3n + 1) { grid-column: auto; }
  .page-head { padding-inline: var(--sp-4); }
  .gallery-overview { padding: 0 var(--sp-4) var(--sp-4); }
  .gallery-overview .kpis { gap: var(--sp-2); }
  .gallery-overview .kpi { padding: var(--sp-2); }
  .gallery-overview .kpi-ic { width: 32px; height: 32px; border-radius: var(--r-sm); }
  .gallery-overview .kpi-ic .ic { width: 16px; height: 16px; }
  .gallery-scenarios .table-wrap { overflow: visible; border: 0; background: transparent; }
  .gallery-scenarios .table, .gallery-scenarios tbody { display: block; }
  .gallery-scenarios thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .gallery-scenarios tbody tr { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
    padding: var(--sp-3); gap: var(--sp-2); background: var(--surface);
    border: 1px solid var(--border); border-radius: var(--r-md); }
  .gallery-scenarios tbody tr + tr { margin-top: var(--sp-2); }
  .gallery-scenarios tbody th, .gallery-scenarios tbody td { padding: 0; border: 0; }
  .gallery-scenarios tbody th, .gallery-scenarios tbody td:last-child { grid-column: 1 / -1; }
  .gallery-scenarios .cell-label { display: block; color: var(--muted); font-size: var(--fs-13); }
}
"""


def _num(value: object) -> str:
    if value is None:
        return visible("—")
    return visible(value)


def _link(href: str, inner: str) -> str:
    return f'<li><a href="{attr(href)}">{inner}</a></li>'


def _scenario_block(name: str, data: dict) -> dict | None:
    """`data`는 `{시나리오: /demo/run 응답}`이다."""
    block = data.get(name)
    return block if isinstance(block, dict) else None


def _record_count(block: dict | None) -> object:
    trace = (block or {}).get("trace")
    if not isinstance(trace, dict) or not isinstance(trace.get("records"), list):
        return None
    return len(trace["records"])


def _scenario_row(name: str, data: dict) -> str:
    block = _scenario_block(name, data)
    root = (block or {}).get("audit_root")
    root_display = f'<code class="hash">{visible(root)}</code>' if isinstance(root, str) and root else _num(None)
    return f"""<tr role="row">
      <th scope="row" role="rowheader"><span class="scenario-chip">{visible(name)}</span></th>
      <td role="cell"><span class="cell-label" aria-hidden="true">기록 수</span><strong>{_num(_record_count(block))}</strong></td>
      <td role="cell"><span class="cell-label" aria-hidden="true">자동 단계</span><strong>{_num((block or {}).get("steps_auto"))}</strong></td>
      <td role="cell"><span class="cell-label" aria-hidden="true">보류 단계</span><strong>{_num((block or {}).get("steps_held"))}</strong></td>
      <td role="cell"><span class="cell-label" aria-hidden="true">audit_root</span>{root_display}</td>
    </tr>"""


def _scenario_summary(data: dict) -> str:
    rows = "".join(_scenario_row(name, data) for name in _SCENARIOS)
    return f"""<section class="card gallery-scenarios">
  <h2>시나리오 요약</h2>
  <div class="table-wrap">
    <table class="table" role="table">
      <caption>시나리오 요약</caption>
      <thead role="rowgroup"><tr role="row">
        <th scope="col" role="columnheader">시나리오</th>
        <th scope="col" role="columnheader">기록 수</th>
        <th scope="col" role="columnheader">자동 단계</th>
        <th scope="col" role="columnheader">보류 단계</th>
        <th scope="col" role="columnheader">audit_root</th>
      </tr></thead>
      <tbody role="rowgroup">{rows}</tbody>
    </table>
  </div>
</section>"""


def _screen_cards() -> str:
    approval_links = "".join(_link(href, visible(label)) for label, href in _APPROVAL_STATES)
    approval_links += _link("/demo/ui/plan", visible("계획 서명 요청"))
    session_links = "".join(
        _link(f"/demo/ui/session?scenario={name}", visible(name))
        for name in _SCENARIOS
    )
    audit_links = "".join(
        _link(f"/demo/ui/audit?scenario={name}", visible(name))
        for name in _SCENARIOS
    )
    mcp_links = _link("/demo/ui/mcp", visible("등록 목록")) + _link("/demo/ui/mcp?empty=1", visible("등록 0건"))
    cards = (
        (
            "승인", "shield", "",
            "서명 요청의 도구, 금액, 수취인, 위험 등급을 확인한다.",
            approval_links, False,
        ),
        (
            "세션·레이블", "layers", "info",
            "세션의 기밀·무결성 등급과 변경 이력을 확인한다.",
            session_links, False,
        ),
        (
            "감사 타임라인", "clock", "warn",
            "감사 기록의 연결 상태와 결정 내역을 확인한다.",
            audit_links, False,
        ),
        (
            "외부 MCP", "plug", "mute",
            "외부 도구의 등록 상태와 정의 변경을 확인한다.",
            mcp_links, True,
        ),
    )
    parts = []
    for title, icon_name, tone, purpose, links, sample in cards:
        parts.append(
            '<section class="card">'
            f'<header class="card-head"><span class="kpi-ic {tone}">{icon(icon_name)}</span>'
            f"<h2>{visible(title)}</h2>{'<span class=\"sample-badge\">예시</span>' if sample else ''}</header>"
            f'<p class="purpose">{visible(purpose)}</p>'
            f'<ul class="screen-links">{links}</ul>'
            "</section>"
        )
    return f'<div class="gallery-grid">{"".join(parts)}</div>'


def _summary(data: dict) -> str:
    blocks = [block for block in (_scenario_block(name, data) for name in _SCENARIOS) if block]
    stats = []
    if blocks:
        stats.append(kpi("시나리오", len(blocks), icon_name="layers"))
    seed = next((block["state"].get("seed") for block in blocks if isinstance(block.get("state"), dict)), None)
    if isinstance(seed, (int, str)) and not isinstance(seed, bool) and seed != "":
        stats.append(kpi("시드", seed, icon_name="key", tone="info"))
    stats.append(kpi("화면 수", len(NAV), icon_name="grid", tone="mute"))
    return f'<div class="gallery-overview"><div class="kpis">{"".join(stats)}</div></div>'


def render_gallery(data: dict) -> str:
    """네 화면과 상태 변형으로 가는 조회 전용 인덱스. `data`는 `{S1~S3: /demo/run 응답}`이다."""
    if not isinstance(data, dict):
        data = {}
    body = (
        f"{_summary(data)}"
        f"{_screen_cards()}"
        f"{_scenario_summary(data)}"
        '<footer class="page-foot"><p>이 화면은 표시 전용이다. 승인과 거부는 오너 CLI에서 서명한다.</p></footer>'
    )
    return page("화면 모음", body, screen="gallery", subtitle="승인, 세션, 감사 기록, 외부 도구를 둘러본다.",
                nav=True, extra_css=EXTRA_CSS)
