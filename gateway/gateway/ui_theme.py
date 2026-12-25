"""공용 화면 테마. 모든 사용자 화면(승인·세션·감사·외부 MCP)이 같은 토큰과 컴포넌트를 쓴다.

원칙
- 표시 전용이다. 승인 의미, 서명 바이트, 감사·행동 해시 값을 만들거나 바꾸지 않는다.
- 글꼴은 저장소에 포함된 Pretendard Variable 전체(OFL)와 JetBrains Mono 서브셋(OFL)을 같은 출처에서 읽고, 없으면 시스템 글꼴로 돌아간다. 외부 CDN·스크립트·이미지 요청이 없다. 페이지에는 `<script>`가 없다.
- 값은 항상 `escape`를 거치고, 제어 문자와 서식 문자는 `\\uXXXX` 형태로 눈에 보이게 바꾼다.
"""

from __future__ import annotations

from html import escape

# 제어 문자·서식 문자(U+202E 등)는 숨기지 않고 그대로 드러낸다. CLI `_terminal_text`와 같은 규칙이다.


def visible(value: object) -> str:
    """HTML 텍스트로 안전하게 바꾼다. 출력 불가 문자는 이스케이프 표기로 보인다."""
    out = []
    for char in str(value):
        if char.isprintable():
            out.append(escape(char))
        else:
            out.append(f'<span class="ctl">{escape(ascii(char)[1:-1])}</span>')
    return "".join(out)


def attr(value: object) -> str:
    """속성값용 이스케이프. 출력 불가 문자는 이스케이프 표기로 바꾼다."""
    return escape("".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value)), quote=True)


def code(value: object) -> str:
    return f"<code>{visible(value)}</code>"


def hash_short(value: str, *, head: int = 16) -> str:
    """해시 앞부분만 보이는 칩. 전체 값은 title에 둔다."""
    hex_part = str(value).removeprefix("sha256:")
    return f'<code class="hash" title="{attr(value)}">{visible(hex_part[:head])}…</code>'


def hash_full(value: str) -> str:
    """전체 해시. 클릭하면 한 번에 선택된다(복사는 브라우저 기본 동작)."""
    return f'<code class="hash-full">{visible(value)}</code>'


def hash_row(label: str, value: str | None) -> str:
    """라벨 + 축약 칩 + 펼침(전체 값). `details`/`summary`만 쓴다."""
    if not value:
        return f'<div class="hash-row"><dt>{visible(label)}</dt><dd class="muted">—</dd></div>'
    return (f'<div class="hash-row"><dt>{visible(label)}</dt><dd>{hash_short(value)}'
            f'<details class="hash-more"><summary>전체 보기</summary>{hash_full(value)}</details></dd></div>')


def root_block(roots: list[tuple[str, str]] | None) -> str:
    """감사 루트 블록. 첫 줄(`audit_root`)은 주 값으로 전체 해시를, 다음 줄은 흐린 보조 값으로 그린다."""
    rows = []
    for index, (label, value) in enumerate(roots or ()):
        cls = "primary" if index == 0 else "secondary"
        rows.append(f'<div class="root-line {cls}"><dt>{visible(label)}</dt><dd><code class="root-hash">{visible(value)}</code></dd></div>')
    return f'<dl class="roots">{"".join(rows)}</dl>' if rows else ""


_RISK = {"T0": ("t0", "조회"), "T1": ("t1", "기록"), "T2": ("t2", "승인 필요")}


def risk_badge(tier: str | None) -> str:
    cls, hint = _RISK.get(tier or "", ("t0", ""))
    return f'<span class="badge {cls}" title="{attr(hint)}">{visible(tier or "—")}</span>'


_CONF = {"L1_TEAM": ("c1", "L1 팀"), "L2_ACQUAINTANCE": ("c2", "L2 지인"), "L3_PRIVATE": ("c3", "L3 개인")}


def conf_badge(level: str | None) -> str:
    cls, text = _CONF.get(level or "", ("c0", level or "—"))
    return f'<span class="badge {cls}">{visible(text)}</span>'


def integ_badge(level: str | None) -> str:
    if level == "LOW":
        return '<span class="badge i-low">무결성 LOW · 외부</span>'
    if level == "HIGH":
        return '<span class="badge i-high">무결성 HIGH</span>'
    return '<span class="badge c0">—</span>'


_STATE = {
    "pending": ("s-pending", "승인 대기"), "approved": ("s-ok", "승인됨"), "denied": ("s-deny", "거부됨"),
    "expired": ("s-expired", "만료됨"), "allow": ("s-ok", "허용"), "deny": ("s-deny", "거부"),
    "replay": ("s-replay", "재생"), "held": ("s-pending", "보류"), "verified": ("s-ok", "정의 일치"),
    "changed": ("s-deny", "정의 변경됨"), "unregistered": ("s-expired", "미등록"),
    "pinned": ("s-ok", "고정"),
}


def state_badge(state: str, text: str | None = None) -> str:
    cls, default = _STATE.get(state, ("s-expired", state))
    return f'<span class="badge {cls}">{visible(text or default)}</span>'


def is_example_source(source: object) -> bool:
    """LIVE 예시 IR·임시 예시 레지스트리 출처이면 True."""
    text = source if isinstance(source, str) else ""
    return "examples" in text or "temporary demo registry" in text


NAV = (("approval", "승인", "/demo/ui/approval"), ("session", "세션·레이블", "/demo/ui/session"),
       ("audit", "감사 타임라인", "/demo/ui/audit"), ("mcp", "외부 MCP", "/demo/ui/mcp"))


_ICONS = {
    "shield": '<path d="M12 3l7 3v5c0 4.6-3 8.4-7 10-4-1.6-7-5.4-7-10V6l7-3z"/><path d="M9 12l2 2 4-4"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "plug": '<path d="M9 3v5M15 3v5"/><path d="M7 8h10v4a5 5 0 0 1-10 0V8z"/><path d="M12 17v4"/>',
    "grid": '<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/>',
    "terminal": '<path d="M5 8l5 4-5 4"/><path d="M13 17h6"/>',
    "wallet": '<path d="M4 7a2 2 0 0 1 2-2h11v4"/><rect x="4" y="7" width="16" height="12" rx="3"/><circle cx="16" cy="13" r="1"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "alert": '<path d="M12 4l9 16H3L12 4z"/><path d="M12 10v4M12 17.5v.01"/>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>',
    "hash": '<path d="M5 9h14M5 15h14M10 4L8 20M16 4l-2 16"/>',
    "send": '<path d="M21 3L3 11l7 3 3 7 8-18z"/>',
    "database": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14-4l-2 2M4 13a8 8 0 0 0 14 4l2-2"/><path d="M4 4v5h5M20 20v-5h-5"/>',
}


def icon(name: str) -> str:
    """고정 경로 인라인 아이콘. 사용자 입력은 들어가지 않는다."""
    return ('<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICONS[name]}</svg>')


def avatar(text: object, tone: str = "") -> str:
    """이름 앞글자로 만든 원형 아바타. 장식이므로 보조 기술에서는 숨긴다."""
    letters = "".join(c for c in str(text) if c.isalnum())[:2].upper() or "?"
    cls = f"avatar {tone}".strip()
    return f'<span class="{cls}" aria-hidden="true">{visible(letters)}</span>'


def kpi(label: str, value: object, *, sub: str = "", icon_name: str = "", tone: str = "", raw_value: bool = False) -> str:
    """큰 숫자와 작은 라벨. `sub`와 `value`(raw_value=False)는 이스케이프된다."""
    chip = f'<span class="kpi-ic {tone}">{icon(icon_name)}</span>' if icon_name else ""
    val = str(value) if raw_value else visible(value)
    subtext = f'<span class="kpi-sub">{visible(sub)}</span>' if sub else ""
    return (f'<div class="kpi">{chip}<div class="kpi-body"><span class="kpi-label">{visible(label)}</span>'
            f'<strong class="kpi-value">{val}</strong>{subtext}</div></div>')


def cmd_block(command: str, *, label: str = "") -> str:
    """복사용 명령 블록. 클릭하면 전체가 선택된다(스크립트 없음)."""
    title = f'<span class="cmd-label">{icon("terminal")}{visible(label)}</span>' if label else ""
    return f'<div class="cmd-block">{title}<code class="cmd">{visible(command)}</code></div>'


FONT_URL = "/demo/ui/assets/fonts/PretendardVariable.woff2"
MONO_URL = "/demo/ui/assets/fonts/JetBrainsMono-subset.woff2"


def page(title: str, body: str, *, screen: str = "", subtitle: str = "", nav: bool = False,
         extra_css: str = "", illustrative: bool = False) -> str:
    """완결된 HTML 문서. `nav=True`이면 사이드바로 서버가 제공하는 화면끼리 이동한다.

    `extra_css`는 화면 전용 규칙이다. 토큰(`var(--...)`)만 쓰고 색 값을 새로 만들지 않는다."""
    sub = f'<p class="lede">{visible(subtitle)}</p>' if subtitle else ""
    sample = '<span class="sample-badge">예시</span>' if illustrative else ""
    head = f'<header class="page-head"><div class="title-row"><h1>{visible(title)}</h1>{sample}</div>{sub}</header>'
    if nav:
        links = "".join(
            f'<li><a href="{href}"' + (' aria-current="page"' if key == screen else "") + f">{icon(ic)}<span>{label}</span></a></li>"
            for key, label, href, ic in NAV_ICONS)
        crumb = next((label for key, label, _, _ in NAV_ICONS if key == screen), "")
        crumb_html = f'<span class="crumb">범용 AI 게이트웨이 <span class="sep" aria-hidden="true">/</span> <strong>{visible(crumb)}</strong></span>' if crumb else '<span class="crumb">범용 AI 게이트웨이</span>'
        shell = f"""<div class="app">
<aside class="sidebar">
  <div class="brand"><span class="brand-mark" aria-hidden="true">{icon("shield")}</span><span class="brand-text">범용 AI 게이트웨이<small>오너 콘솔</small></span></div>
  <nav aria-label="화면 이동"><p class="nav-label">화면</p><ul class="nav">{links}</ul></nav>
  <div class="side-user">{avatar("오너", "dark")}<span class="side-user-text"><strong>오너</strong><small>조회 전용</small></span></div>
</aside>
<div class="main-col">
  <div class="topbar">{crumb_html}<span class="top-chip">{icon("eye")}조회 전용 · 데모 데이터</span></div>
  <main id="main" class="container">
{head}
{body}
  </main>
</div>
</div>"""
    else:
        shell = f"""<div class="app solo">
<div class="main-col">
  <div class="topbar"><span class="brand solo-brand"><span class="brand-mark" aria-hidden="true"></span>범용 AI 게이트웨이</span><span class="top-chip">조회 전용</span></div>
  <main id="main" class="container">
{head}
{body}
  </main>
</div>
</div>"""
    document = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{visible(title)} · 범용 AI 게이트웨이</title>
<style>{FONT_CSS}{CSS}{extra_css}</style>
</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
{shell}
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in document.split("\n"))


FONT_CSS = (
    '@font-face{font-family:"Pretendard UI";font-style:normal;font-weight:45 920;font-display:swap;'
    f'src:url({FONT_URL}) format("woff2");}}'
    '@font-face{font-family:"JetBrains Mono UI";font-style:normal;font-weight:100 800;font-display:swap;'
    f'src:url({MONO_URL}) format("woff2");}}'
)

NAV_ICONS = (("gallery", "화면 모음", "/demo/ui", "grid"), ("approval", "승인", "/demo/ui/approval", "shield"),
             ("session", "세션·레이블", "/demo/ui/session", "layers"), ("audit", "감사 타임라인", "/demo/ui/audit", "clock"),
             ("mcp", "외부 MCP", "/demo/ui/mcp", "plug"))


CSS = """
:root {
  color-scheme: light dark;
  --font-sans: "Pretendard UI", "Pretendard Variable", Pretendard, system-ui, -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", "Segoe UI", Roboto, sans-serif;
  --font-mono: "JetBrains Mono UI", ui-monospace, "SF Mono", "Cascadia Mono", "D2Coding", "Noto Sans Mono CJK KR", Menlo, Consolas, monospace;
  --fs-12: 0.75rem; --fs-13: 0.8125rem; --fs-14: 0.875rem; --fs-15: 0.9375rem; --fs-16: 1rem; --fs-18: 1.125rem;
  --fs-20: 1.25rem; --fs-24: 1.5rem; --fs-28: 1.75rem; --fs-40: 2.5rem; --fs-56: 3.5rem;
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 20px; --sp-6: 24px; --sp-8: 32px; --sp-10: 40px; --sp-12: 48px;
  --r-sm: 8px; --r-md: 12px; --r-lg: 20px; --r-pill: 999px;
  --shadow-1: 0 1px 2px rgb(16 24 40 / 4%), 0 4px 16px rgb(16 24 40 / 4%);
  --shadow-2: 0 8px 28px rgb(16 24 40 / 10%);
  --bg: #f4f5f8; --surface: #ffffff; --surface-2: #f7f8fa; --code-bg: #f0f2f6; --border: #eaecf1; --border-strong: #d3d8e0;
  --ink: #0e1218; --ink-2: #2e3643; --muted: #596374;
  --accent: #4338ca; --accent-ink: #ffffff; --accent-soft: #ecedfd;
  --focus: #4338ca;
  --t0-bg: #eef0f4; --t0-fg: #2e3643; --t0-bd: #d3d8e0;
  --t1-bg: #fff2cf; --t1-fg: #6e4300; --t1-bd: #ecd18b;
  --t2-bg: #fde8ea; --t2-fg: #a0101f; --t2-bd: #f2b4ba;
  --ok-bg: #e0f4e9; --ok-fg: #0b5d36; --ok-bd: #a8dcc0;
  --pending-bg: #fff2cf; --pending-fg: #6e4300; --pending-bd: #ecd18b;
  --deny-bg: #fde8ea; --deny-fg: #a0101f; --deny-bd: #f2b4ba;
  --expired-bg: #eef0f4; --expired-fg: #2e3643; --expired-bd: #d3d8e0;
  --info-bg: #ecedfd; --info-fg: #2f2a9a; --info-bd: #c4c7f3;
  --c1-bg: #dff3f1; --c1-fg: #0b5750; --c1-bd: #a2d6d1;
  --c2-bg: #fff2cf; --c2-fg: #6e4300; --c2-bd: #ecd18b;
  --c3-bg: #ece8fb; --c3-fg: #3f2a9c; --c3-bd: #c6bcf0;
  --low-bg: #fde8ea; --low-fg: #a0101f; --low-bd: #f2b4ba;
  --high-bg: #e0f4e9; --high-fg: #0b5d36; --high-bd: #a8dcc0;
}
@media (prefers-color-scheme: dark) {
  :root {
    --shadow-1: 0 1px 2px rgb(0 0 0 / 40%); --shadow-2: 0 8px 24px rgb(0 0 0 / 50%);
    --bg: #0b0e13; --surface: #141a22; --surface-2: #1a212b; --code-bg: #212935; --border: #262e3a; --border-strong: #3a4452;
    --ink: #eaedf2; --ink-2: #c4cbd6; --muted: #9aa5b4;
    --accent: #a5b4ff; --accent-ink: #0b0e13; --accent-soft: #1f2547; --focus: #b9c4ff;
    --t0-bg: #232a35; --t0-fg: #c4cbd6; --t0-bd: #3a4452;
    --t1-bg: #3a2c0b; --t1-fg: #f6d58b; --t1-bd: #6a5019;
    --t2-bg: #44151b; --t2-fg: #ffb4bb; --t2-bd: #7d2a33;
    --ok-bg: #0f3523; --ok-fg: #8fe0b5; --ok-bd: #1f6a45;
    --pending-bg: #3a2c0b; --pending-fg: #f6d58b; --pending-bd: #6a5019;
    --deny-bg: #44151b; --deny-fg: #ffb4bb; --deny-bd: #7d2a33;
    --expired-bg: #232a35; --expired-fg: #c4cbd6; --expired-bd: #3a4452;
    --info-bg: #1f2547; --info-fg: #c1ccff; --info-bd: #34457f;
    --c1-bg: #0f3532; --c1-fg: #8fe0d8; --c1-bd: #1f6a63;
    --c2-bg: #3a2c0b; --c2-fg: #f6d58b; --c2-bd: #6a5019;
    --c3-bg: #2a2150; --c3-fg: #cdc3ff; --c3-bd: #4b3d99;
    --low-bg: #44151b; --low-fg: #ffb4bb; --low-bd: #7d2a33;
    --high-bg: #0f3523; --high-fg: #8fe0b5; --high-bd: #1f6a45;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 400 var(--fs-15)/1.6 var(--font-sans); letter-spacing: -0.011em; font-feature-settings: "tnum" 1;
  word-break: keep-all; overflow-wrap: anywhere; -webkit-font-smoothing: antialiased;
}
a { color: var(--accent); text-underline-offset: 3px; }
:focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; border-radius: var(--r-sm); }
.skip { position: absolute; left: var(--sp-4); top: -64px; background: var(--accent); color: var(--accent-ink);
  padding: var(--sp-2) var(--sp-4); border-radius: var(--r-sm); z-index: 20; }
.skip:focus { top: var(--sp-3); }
.ic { width: 18px; height: 18px; flex: none; }

/* 앱 틀: 왼쪽 사이드바 + 본문 */
.app { display: grid; grid-template-columns: 252px minmax(0, 1fr); min-height: 100vh; }
.app.solo { grid-template-columns: minmax(0, 1fr); }
.sidebar { position: sticky; top: 0; height: 100vh; display: flex; flex-direction: column; gap: var(--sp-6);
  padding: var(--sp-6) var(--sp-4); background: var(--surface); border-right: 1px solid var(--border); }
.brand { display: flex; align-items: center; gap: var(--sp-3); color: var(--ink); text-decoration: none; padding: 0 var(--sp-2); }
.brand-mark { width: 36px; height: 36px; border-radius: 11px; background: var(--ink); color: var(--surface);
  display: grid; place-items: center; flex: none; }
.brand-mark .ic { width: 20px; height: 20px; }
.brand-text { display: grid; font-weight: 800; font-size: var(--fs-15); line-height: 1.25; letter-spacing: -0.02em; }
.brand-text small { color: var(--muted); font-weight: 500; font-size: var(--fs-12); letter-spacing: 0; }
.solo-brand { font-weight: 800; gap: var(--sp-2); padding: 0; }
.solo-brand .brand-mark { width: 22px; height: 22px; border-radius: 7px; box-shadow: inset 0 0 0 5px var(--surface), inset 0 0 0 11px var(--ink); background: var(--ink); }
.nav-label { margin: 0 0 var(--sp-2); padding: 0 var(--sp-3); color: var(--muted); font-size: var(--fs-12); font-weight: 600; }
.nav { list-style: none; display: grid; gap: 2px; margin: 0; padding: 0; }
.nav a { display: flex; align-items: center; gap: var(--sp-3); padding: 10px var(--sp-3); min-height: 44px; border-radius: var(--r-md);
  color: var(--ink-2); text-decoration: none; font-size: var(--fs-15); font-weight: 500; }
.nav a:hover { background: var(--surface-2); }
.nav a[aria-current="page"] { background: var(--ink); color: var(--surface); font-weight: 700; }
.side-user { margin-top: auto; display: flex; align-items: center; gap: var(--sp-3); padding: var(--sp-3); border-radius: var(--r-md);
  background: var(--surface-2); }
.side-user-text { display: grid; line-height: 1.3; font-size: var(--fs-14); }
.side-user-text small { color: var(--muted); font-size: var(--fs-12); }
.avatar { width: 36px; height: 36px; border-radius: 50%; display: inline-grid; place-items: center; flex: none;
  background: var(--accent-soft); color: var(--accent); font-weight: 700; font-size: var(--fs-13); letter-spacing: 0; }
.avatar.dark { background: var(--ink); color: var(--surface); }
.avatar.sm { width: 28px; height: 28px; font-size: var(--fs-12); }
.avatar.ok { background: var(--ok-bg); color: var(--ok-fg); }
.avatar.warn { background: var(--pending-bg); color: var(--pending-fg); }
.avatar.bad { background: var(--deny-bg); color: var(--deny-fg); }
.topbar { display: flex; align-items: center; justify-content: space-between; gap: var(--sp-3); padding: var(--sp-5) var(--sp-8) 0;
  max-width: 1240px; margin: 0 auto; }
.crumb { color: var(--muted); font-size: var(--fs-14); }
.crumb strong { color: var(--ink); font-weight: 600; }
.crumb .sep { margin: 0 var(--sp-1); }
.top-chip { display: inline-flex; align-items: center; gap: var(--sp-2); padding: 6px var(--sp-3); border-radius: var(--r-pill);
  background: var(--surface); color: var(--ink-2); font-size: var(--fs-13); font-weight: 500; box-shadow: var(--shadow-1); }
.top-chip .ic { width: 16px; height: 16px; }

/* 본문 */
.container { max-width: 1240px; margin: 0 auto; padding: var(--sp-6) var(--sp-8) var(--sp-12); }
.page-head { margin-bottom: var(--sp-6); }
.title-row { display: flex; align-items: center; gap: var(--sp-3); flex-wrap: wrap; }
.sample-badge { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: var(--r-pill);
  background: var(--info-bg); color: var(--info-fg); font: 600 var(--fs-12)/1.5 var(--font-sans); letter-spacing: 0; }
h1 { font-size: var(--fs-28); line-height: 1.25; letter-spacing: -0.03em; margin: 0; font-weight: 800; }
h2 { font-size: var(--fs-18); line-height: 1.4; margin: 0; font-weight: 700; letter-spacing: -0.02em; }
h3 { font-size: var(--fs-15); margin: 0; font-weight: 700; color: var(--ink); }
.lede { margin: var(--sp-1) 0 0; color: var(--muted); font-size: var(--fs-14); }
.muted { color: var(--muted); }
.stack { display: grid; gap: var(--sp-5); }
.grid-2 { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr); gap: var(--sp-5); align-items: start; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--sp-4); }

code, .mono { font-family: var(--font-mono); font-size: 0.88em; letter-spacing: 0; }
code { overflow-wrap: anywhere; word-break: break-all; color: var(--ink-2); }
code.hash { background: var(--code-bg); border-radius: 6px; padding: 2px 8px; color: var(--ink-2); cursor: text; }
.ctl { background: var(--deny-bg); color: var(--deny-fg); border-radius: 3px; padding: 0 3px; font-family: var(--font-mono); font-weight: 700; }

/* 카드 */
.card, section.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-lg);
  box-shadow: var(--shadow-1); padding: var(--sp-6); }
.card > h2, .card-head h2 { margin-bottom: var(--sp-4); }
.card-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--sp-2) var(--sp-4);
  margin-bottom: var(--sp-4); }
.card-head h2 { margin: 0; }
.card.risk-t2, .card.risk-t1, .card.risk-t0 { border-top: 1px solid var(--border); }

/* KPI 줄 */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--sp-4); }
.kpi { display: flex; align-items: center; gap: var(--sp-4); background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--r-lg); box-shadow: var(--shadow-1); padding: var(--sp-5) var(--sp-6); min-width: 0; }
.kpi-ic { width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center; flex: none;
  background: var(--accent-soft); color: var(--accent); }
.kpi-ic .ic { width: 22px; height: 22px; }
.kpi-ic.ok { background: var(--ok-bg); color: var(--ok-fg); }
.kpi-ic.warn { background: var(--pending-bg); color: var(--pending-fg); }
.kpi-ic.bad { background: var(--deny-bg); color: var(--deny-fg); }
.kpi-ic.info { background: var(--c1-bg); color: var(--c1-fg); }
.kpi-ic.mute { background: var(--t0-bg); color: var(--t0-fg); }
.kpi-body { display: grid; min-width: 0; line-height: 1.25; }
.kpi-label { color: var(--muted); font-size: var(--fs-13); font-weight: 500; }
.kpi-value { font-size: var(--fs-28); font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.kpi-value.sm { font-size: var(--fs-18); letter-spacing: -0.02em; }
.kpi-sub { color: var(--muted); font-size: var(--fs-12); }

/* 알약 탭 */
.tabs { display: inline-flex; flex-wrap: wrap; gap: var(--sp-1); padding: 4px; background: var(--surface); border-radius: var(--r-pill);
  box-shadow: var(--shadow-1); border: 1px solid var(--border); margin: 0 0 var(--sp-5); list-style: none; }
.tabs a { display: inline-flex; align-items: center; min-height: 36px; padding: 0 var(--sp-4); border-radius: var(--r-pill);
  color: var(--ink-2); text-decoration: none; font-size: var(--fs-14); font-weight: 500; }
.tabs a:hover { background: var(--surface-2); }
.tabs a[aria-current="page"] { background: var(--ink); color: var(--surface); font-weight: 700; }

/* 버튼 모양(실제 서명은 CLI에서 한다. 링크 표식만 쓴다) */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: var(--sp-2); min-height: 44px; padding: 0 var(--sp-5);
  border-radius: var(--r-pill); font-weight: 700; font-size: var(--fs-15); text-decoration: none; border: 1px solid transparent; }
.btn.primary { background: var(--ink); color: var(--surface); }
.btn.ghost { background: var(--surface); color: var(--ink); border-color: var(--border-strong); }
.btn.danger { background: var(--deny-bg); color: var(--deny-fg); }
.btn.is-off { opacity: 0.55; }

/* 섹션 */
.section-head { margin: var(--sp-8) 0 var(--sp-3); }
.section-head h2 { font-size: var(--fs-18); }
.section-head p { margin: 2px 0 0; color: var(--muted); font-size: var(--fs-14); }
.eyebrow { color: var(--muted); font-size: var(--fs-12); font-weight: 600; }

/* 히어로 */
.hero { padding: var(--sp-6) var(--sp-8); }
.hero-top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--sp-2) var(--sp-4); }
.hero-top .tool { color: var(--muted); font-size: var(--fs-14); }
.hero-top .tool h2 { font-size: var(--fs-18); color: var(--ink); margin-bottom: 2px; }
.hero-top .tool code { color: var(--muted); font-weight: 500; }
.hero-badges { display: inline-flex; gap: var(--sp-2); flex-wrap: wrap; }
.hero .amount { margin: var(--sp-5) 0; }
.hero .amount-value { font-size: var(--fs-56); }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: var(--sp-4) var(--sp-6);
  margin: 0; padding-top: var(--sp-5); border-top: 1px solid var(--border); }
.facts > div { min-width: 0; }
.facts dt { font-size: var(--fs-13); color: var(--muted); font-weight: 500; }
.facts dd { margin: 2px 0 0; font-size: var(--fs-16); font-weight: 600; overflow-wrap: anywhere; }
.facts dd code { font-size: 0.95em; color: var(--ink); }
.facts dd.plain { font-family: var(--font-sans); }

/* 다음 단계 */
.next { list-style: none; margin: var(--sp-3) 0 0; padding: 0; display: grid; gap: var(--sp-3); counter-reset: next; }
.next > li { counter-increment: next; position: relative; padding-left: 40px; font-size: var(--fs-14); color: var(--ink-2); }
.next > li::before { content: counter(next); position: absolute; left: 0; top: 0; width: 28px; height: 28px; border-radius: 50%;
  background: var(--accent-soft); color: var(--accent); font: 700 var(--fs-13)/28px var(--font-sans); text-align: center; }
.next > li strong { color: var(--ink); }
.decision .lede:last-child { margin-top: var(--sp-4); }

/* 출처 사슬 */
.chain { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2); margin: var(--sp-2) 0; }
.chain .node { padding: var(--sp-1) var(--sp-3); border-radius: var(--r-md); background: var(--surface-2); font-size: var(--fs-13); border: 1px solid var(--border); }
.chain .node.low { border-color: var(--low-bd); background: var(--low-bg); color: var(--low-fg); }
.chain .arrow { color: var(--muted); }

/* 키-값 */
dl { margin: 0; }
.kv { display: grid; grid-template-columns: minmax(7.5rem, 10rem) minmax(0, 1fr); gap: var(--sp-3) var(--sp-4); align-items: baseline; }
.kv > div, .hash-row { display: contents; }
.kv dt, dt { color: var(--muted); font-size: var(--fs-14); font-weight: 500; }
.kv dd, dd { margin: 0; min-width: 0; }
.meta { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-6); margin: 0 0 var(--sp-4); }
.meta > div { display: flex; gap: var(--sp-2); align-items: baseline; }

/* 금액 */
.amount { margin: var(--sp-2) 0 var(--sp-4); }
.amount-label { color: var(--muted); font-size: var(--fs-14); font-weight: 500; }
.amount-value { display: block; font-size: var(--fs-40); font-weight: 800; letter-spacing: -0.04em; line-height: 1.1;
  font-variant-numeric: tabular-nums; }
.amount-unit { font-size: var(--fs-20); font-weight: 700; margin-left: var(--sp-1); color: var(--muted); letter-spacing: -0.01em; }

/* 배지 */
.badge { display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: var(--r-pill);
  font: 600 var(--fs-12)/1.5 var(--font-sans); letter-spacing: 0; border: 0; white-space: nowrap; }
.badge::before { font-size: 0.85em; }
.badge.t0 { background: var(--t0-bg); color: var(--t0-fg); }
.badge.t0::before { content: "○"; }
.badge.t1 { background: var(--t1-bg); color: var(--t1-fg); }
.badge.t1::before { content: "◆"; }
.badge.t2 { background: var(--t2-bg); color: var(--t2-fg); }
.badge.t2::before { content: "▲"; }
.badge.s-ok { background: var(--ok-bg); color: var(--ok-fg); }
.badge.s-ok::before { content: "✓"; }
.badge.s-pending { background: var(--pending-bg); color: var(--pending-fg); }
.badge.s-pending::before { content: "●"; }
.badge.s-deny { background: var(--deny-bg); color: var(--deny-fg); }
.badge.s-deny::before { content: "✕"; }
.badge.s-expired { background: var(--expired-bg); color: var(--expired-fg); }
.badge.s-expired::before { content: "◌"; }
.badge.s-replay { background: var(--info-bg); color: var(--info-fg); }
.badge.s-replay::before { content: "↺"; }
.badge.c1 { background: var(--c1-bg); color: var(--c1-fg); }
.badge.c2 { background: var(--c2-bg); color: var(--c2-fg); }
.badge.c3 { background: var(--c3-bg); color: var(--c3-fg); }
.badge.c0 { background: var(--t0-bg); color: var(--t0-fg); }
.badge.i-low { background: var(--low-bg); color: var(--low-fg); }
.badge.i-low::before { content: "▼"; }
.badge.i-high { background: var(--high-bg); color: var(--high-fg); }
.badge.i-high::before { content: "▲"; }
.external { color: var(--low-fg); font-weight: 600; }

/* 해시 */
.hash-full { display: block; margin-top: var(--sp-2); padding: var(--sp-2) var(--sp-3); user-select: all; line-height: 1.5;
  background: var(--surface-2); border-radius: var(--r-md); font-size: var(--fs-13); }
.roots { margin: 0; display: grid; gap: var(--sp-2); }
.root-line { display: grid; gap: 2px; }
.root-line dt { color: var(--muted); font-size: var(--fs-12); font-weight: 600; }
.root-line dd { margin: 0; }
.root-hash { display: block; font-family: var(--font-mono, ui-monospace, monospace); font-size: var(--fs-13); line-height: 1.5;
  overflow-wrap: anywhere; user-select: all; color: var(--ink); font-weight: 600; }
.root-line.secondary .root-hash { color: var(--muted); font-weight: 400; font-size: var(--fs-12); }
.hash-more { display: inline-block; margin-left: var(--sp-2); vertical-align: middle; }
.hash-more summary { cursor: pointer; color: var(--accent); font-size: var(--fs-13); font-weight: 500; list-style: none; display: inline-block;
  padding: 2px 6px; border-radius: var(--r-sm); min-height: 24px; }
.hash-more summary::-webkit-details-marker { display: none; }
.hash-more summary:hover { background: var(--accent-soft); }
.hash-more[open] { display: block; margin: var(--sp-1) 0 0; }

/* 콜아웃 */
.callout { border-radius: var(--r-md); padding: var(--sp-3) var(--sp-4); background: var(--surface-2); font-size: var(--fs-14); }
.callout strong { display: block; margin-bottom: 2px; }
.callout.info { background: var(--info-bg); color: var(--info-fg); }
.callout.warn { background: var(--pending-bg); color: var(--pending-fg); }
.callout.danger { background: var(--deny-bg); color: var(--deny-fg); }
.callout.ok { background: var(--ok-bg); color: var(--ok-fg); }
.callout p { margin: 0; }

/* 단계 목록(계획 서명) */
.steps { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--sp-3); counter-reset: step; }
.steps > li { counter-increment: step; position: relative; background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--r-lg); padding: var(--sp-5) var(--sp-5) var(--sp-5) 64px; box-shadow: var(--shadow-1); }
.steps > li::before { content: counter(step); position: absolute; left: var(--sp-5); top: var(--sp-5); width: 30px; height: 30px;
  border-radius: 50%; background: var(--ink); color: var(--surface); font: 700 var(--fs-13)/30px var(--font-sans); text-align: center; }
.steps > li.t2::before { background: var(--t2-fg); }
.step-head { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2) var(--sp-3); }
.step-head h3 code { font-weight: 700; color: var(--ink); }
.args { width: 100%; border-collapse: collapse; margin-top: var(--sp-3); font-size: var(--fs-14); }
.args caption { text-align: left; color: var(--muted); font-size: var(--fs-13); padding-bottom: var(--sp-1); }
.args th, .args td { text-align: left; padding: var(--sp-2) var(--sp-3) var(--sp-2) 0; vertical-align: top; border-top: 1px solid var(--border); }
.args th { font-weight: 500; color: var(--muted); white-space: nowrap; width: 1%; }

/* 요약 막대 */
.summary-bar { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-8); align-items: center; padding: var(--sp-4) var(--sp-6);
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-lg); box-shadow: var(--shadow-1); margin-bottom: var(--sp-4); }
.stat { display: inline-flex; gap: var(--sp-2); align-items: baseline; }
.stat strong { font-size: var(--fs-24); font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
.stat span { color: var(--muted); font-size: var(--fs-14); }

/* 타임라인 */
.timeline { list-style: none; margin: 0; padding: 0; position: relative; }
.timeline > li { position: relative; padding: 0 0 var(--sp-4) 44px; }
.timeline > li::before { content: ""; position: absolute; left: 13px; top: 30px; bottom: 0; width: 2px; background: var(--border); }
.timeline > li:last-child::before { display: none; }
.tl-dot { position: absolute; left: 0; top: 4px; width: 28px; height: 28px; border-radius: 50%; border: 2px solid var(--border-strong);
  background: var(--surface); display: grid; place-items: center; font: 700 var(--fs-12)/1 var(--font-sans); color: var(--ink-2); }
.timeline > li.d-allow .tl-dot { border-color: var(--ok-fg); color: var(--ok-fg); }
.timeline > li.d-deny .tl-dot { border-color: var(--deny-fg); color: var(--deny-fg); background: var(--deny-bg); }
.timeline > li.d-pending .tl-dot { border-color: var(--pending-fg); color: var(--pending-fg); background: var(--pending-bg); }
.timeline > li.d-replay .tl-dot { border-color: var(--info-fg); color: var(--info-fg); }
.tl-card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); padding: var(--sp-3) var(--sp-4); box-shadow: var(--shadow-1); }
.tl-head { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2) var(--sp-3); }

/* 표 */
.table-wrap { overflow-x: auto; border-radius: var(--r-md); background: var(--surface); }
.table { width: 100%; border-collapse: collapse; font-size: var(--fs-14); }
.table th, .table td { text-align: left; padding: 14px var(--sp-4); border-bottom: 1px solid var(--border); vertical-align: middle; }
.table thead th { background: var(--surface-2); color: var(--muted); font-weight: 600; font-size: var(--fs-13); position: sticky; top: 0; }
.table thead th:first-child { border-top-left-radius: var(--r-md); }
.table thead th:last-child { border-top-right-radius: var(--r-md); }
.table tbody tr:hover { background: var(--surface-2); }
.table tr:last-child td { border-bottom: 0; }

/* 빈 상태 */
.empty { text-align: center; padding: var(--sp-10) var(--sp-6); color: var(--muted); border: 1px dashed var(--border-strong);
  border-radius: var(--r-lg); background: var(--surface); }
.empty strong { display: block; color: var(--ink); font-size: var(--fs-18); margin-bottom: var(--sp-1); }

/* 명령 블록 */
.cmd-block { display: grid; gap: var(--sp-2); }
.cmd-label { display: inline-flex; align-items: center; gap: var(--sp-2); color: var(--muted); font-size: var(--fs-13); font-weight: 600; }
.cmd-label .ic { width: 16px; height: 16px; }
.cmd { display: block; padding: var(--sp-4) var(--sp-5); background: #10141b; color: #e9edf3; border: 0; border-radius: var(--r-md);
  font-size: var(--fs-13); line-height: 1.7; user-select: all; white-space: pre-wrap; }

footer.page-foot { margin-top: var(--sp-8); padding-top: var(--sp-4); border-top: 1px solid var(--border); color: var(--muted); font-size: var(--fs-13); }

/* 모바일: 사이드바는 위쪽 막대로 */
@media (max-width: 960px) {
  .app { grid-template-columns: minmax(0, 1fr); }
  .sidebar { position: static; height: auto; flex-direction: row; flex-wrap: wrap; align-items: center; gap: var(--sp-2) var(--sp-4);
    padding: var(--sp-3) var(--sp-4); border-right: 0; border-bottom: 1px solid var(--border); }
  .sidebar nav { order: 3; width: 100%; }
  .nav-label, .side-user { display: none; }
  .nav { display: flex; overflow-x: auto; gap: var(--sp-1); padding-bottom: 2px; scrollbar-width: none; }
  .nav::-webkit-scrollbar { display: none; }
  .nav a { white-space: nowrap; padding: 6px var(--sp-3); min-height: 44px; }
  .brand-text small { display: none; }
  .topbar { padding: var(--sp-4) var(--sp-4) 0; }
  .container { padding: var(--sp-4) var(--sp-4) var(--sp-10); }
}
@media (max-width: 760px) {
  .hero { padding: var(--sp-5); }
  .hero .amount-value { font-size: 2.75rem; }
  .section-head { margin-top: var(--sp-6); }
  h1 { font-size: var(--fs-24); }
  .grid-2, .grid-3 { grid-template-columns: minmax(0, 1fr); }
  .card, section.card { padding: var(--sp-5); border-radius: var(--r-md); }
  .kpi { padding: var(--sp-4); }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .kpi { flex-direction: column; align-items: flex-start; gap: var(--sp-3); }
  .kv { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .kv dt { margin-top: var(--sp-3); font-size: var(--fs-13); }
  .steps > li { padding: 56px var(--sp-4) var(--sp-4); }
  .steps > li::before { left: var(--sp-4); top: var(--sp-4); }
  .timeline > li { padding-left: 36px; }
  .top-chip { font-size: var(--fs-12); }
}
@media (prefers-reduced-motion: no-preference) {
  .nav a, .tabs a, .hash-more summary { transition: background-color 120ms ease-out; }
}
@media print { .sidebar, .skip, .topbar { display: none; } .app { display: block; } body { background: #fff; } }
"""
