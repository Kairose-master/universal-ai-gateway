"""(속성 ID 없음) LIVE-P740. 안내 띠가 감사 표 머리글과 첫 행을 가리지 않는지, 시드 42 감사 루트를 확인한다."""

import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from web.harness.tests.test_audit_step_blank_rows import ROOTS, _run
from web.harness.tests.test_audit_view import _panel, _row


_STATIC = Path(__file__).resolve().parents[1] / "static"
_VIEWPORTS = ((1440, 810), (1920, 1080), (1440, 900))
_GUIDE_TEXT = "13번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다."
_MEASURE = r"""
(() => {
  const rect = (node) => {
    const box = node.getBoundingClientRect();
    return {x: box.x, y: box.y, w: box.width, h: box.height, top: box.top, right: box.right, bottom: box.bottom, left: box.left};
  };
  const area = (a, b) => {
    if (!a || !b) return 0;
    const w = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
    const h = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
    return Math.round(w * h * 100) / 100;
  };
  const clipOf = (node) => {
    const box = rect(node);
    let top = Math.max(box.top, 0);
    let bottom = Math.min(box.bottom, window.innerHeight);
    let left = Math.max(box.left, 0);
    let right = Math.min(box.right, window.innerWidth);
    let parent = node.parentElement;
    while (parent && parent !== document.documentElement) {
      const style = getComputedStyle(parent);
      if (/auto|scroll|hidden|clip/.test(style.overflowY + style.overflow)) {
        const parentBox = parent.getBoundingClientRect();
        top = Math.max(top, parentBox.top);
        bottom = Math.min(bottom, parentBox.bottom);
        left = Math.max(left, parentBox.left);
        right = Math.min(right, parentBox.right);
      }
      parent = parent.parentElement;
    }
    return {top, bottom, left, right};
  };
  const guide = document.querySelector("#guide");
  const th = document.querySelector("#audit .av-table thead th");
  const row = document.querySelector("#audit .av-table tbody tr[data-av-key]");
  const wrap = document.querySelector("#audit .av-table-wrap");
  const harness = document.querySelector("#harness");
  const g = rect(guide);
  const header = rect(th);
  const first = rect(row);
  const headerVis = clipOf(th);
  const rowVis = clipOf(row);
  return {
    guide: g,
    header: header,
    row: first,
    overlapHeader: area(g, header),
    overlapRow: area(g, first),
    overlapHeaderVis: area(g, headerVis),
    overlapRowVis: area(g, rowVis),
    rowVisTop: rowVis.top,
    headerBelow: header.top >= g.bottom - 0.5,
    rowBelow: first.top >= g.bottom - 0.5,
    rowVisBelow: rowVis.top >= g.bottom - 0.5,
    scrollMargin: getComputedStyle(document.querySelector("#audit")).scrollMarginTop,
    thScrollMargin: getComputedStyle(th).scrollMarginTop,
    rowScrollMargin: getComputedStyle(row).scrollMarginTop,
    openScrollMargin: getComputedStyle(document.querySelector("#audit .av-open")).scrollMarginTop,
    stickyTop: getComputedStyle(th).top,
    guideText: document.querySelector("#guide-message").textContent,
    toggle: document.querySelector("#guide-toggle").textContent,
    wrapScroll: [wrap.scrollTop, wrap.scrollHeight, wrap.clientHeight],
    harnessScroll: [harness.scrollTop, harness.scrollHeight, harness.clientHeight],
    rows: document.querySelectorAll("#audit .av-table tbody tr[data-av-key]").length,
  };
})()
"""
_PIN = r"""
(() => {
  const harness = document.querySelector("#harness");
  const wrap = document.querySelector("#audit .av-table-wrap");
  wrap.scrollTop = 0;
  harness.scrollTop += wrap.getBoundingClientRect().top - harness.getBoundingClientRect().top;
})()
"""


def test_live_p740_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _run(tmp_path / "first")
    second = _run(tmp_path / "second")
    assert first["roots"] == second["roots"] == ROOTS


def test_live_p740_guide_clears_audit_rows(tmp_path):
    """(속성 ID 없음) 1440×810, 1920×1080, 1440×900에서 안내 띠가 감사 표 머리글과 첫 행을 가리지 않는다."""
    from scripts.harness_browser_smoke import Chromium, find_chromium

    if shutil.which("node") is None:
        pytest.skip("node가 없다")
    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")

    rows = [
        _row("gateway", seq, "allow", "ok", f"{seq:08x}", op="state.read", actor="viewer", n=seq)
        for seq in range(1, 25)
    ]
    audit = {
        "rows": rows,
        "summary": {
            "ok": True,
            "nodes": {"gateway": "sha256:17496893e"},
            "links": 0,
            "rows": len(rows),
        },
    }
    markup = _panel(audit)
    site = tmp_path / "site"
    site.mkdir()
    for name in ("harness.css", "harness-tokens.css", "audit_view.css", "plaza_layout.css", "guide.css"):
        (site / name).symlink_to(_STATIC / name)
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"ko\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<link rel=\"stylesheet\" href=\"harness-tokens.css\">"
        "<link rel=\"stylesheet\" href=\"harness.css\">"
        "<link rel=\"stylesheet\" href=\"guide.css\">"
        "<link rel=\"stylesheet\" href=\"audit_view.css\"></head><body>"
        "<div class=\"app\"><nav id=\"sidebar\"></nav><div class=\"workspace\">"
        "<div id=\"guide-root\"><aside id=\"guide\" class=\"guide\" data-guide-enabled=\"true\" "
        "data-guide-step=\"confirm\" aria-label=\"심사 안내\">"
        "<p id=\"guide-message\" class=\"guide-message\" role=\"status\">"
        f"<span class=\"guide-badge\">안내</span> <span class=\"guide-text\">{_GUIDE_TEXT}</span></p>"
        "<button type=\"button\" id=\"guide-toggle\" class=\"guide-toggle\" aria-controls=\"guide-message\">안내 끄기</button>"
        "</aside></div><main id=\"harness\"><section class=\"stage\"></section>"
        "<section id=\"audit\" class=\"av-on\"><h2 id=\"audit-title\">감사</h2>"
        f"<div id=\"audit-view\" class=\"av\">{markup}</div></section></main></div></div></body></html>",
        encoding="utf-8",
    )
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with Chromium(executable, tmp_path).open() as browser:
            browser.call("Page.enable")
            url = f"http://127.0.0.1:{server.server_port}/index.html#audit"
            if browser.call("Page.navigate", url=url).get("errorText"):
                raise AssertionError("감사 표를 열 수 없다")
            browser.wait(
                "document.querySelector('#guide') && document.querySelectorAll('#audit tr[data-av-key]').length === 24",
                check_alert=False,
            )
            for theme in ("dark", "light"):
                for width, height in _VIEWPORTS:
                    browser.call(
                        "Emulation.setDeviceMetricsOverride",
                        width=width, height=height, deviceScaleFactor=1, mobile=False,
                    )
                    browser.call(
                        "Emulation.setEmulatedMedia",
                        features=[{"name": "prefers-color-scheme", "value": theme}],
                    )
                    browser.evaluate(
                        f"document.documentElement.dataset.theme = {json.dumps(theme)};"
                        "document.querySelector('#audit').scrollIntoView({block:'start', behavior:'instant'});"
                    )
                    arrive = browser.evaluate(_MEASURE)
                    browser.evaluate(_PIN)
                    pinned = browser.evaluate(_MEASURE)
                    browser.evaluate("document.querySelector('#audit .av-table-wrap').scrollTop = 160")
                    scrolled = browser.evaluate(_MEASURE)
                    label = (theme, width, height)
                    for seen in (arrive, pinned, scrolled):
                        assert _GUIDE_TEXT in seen["guideText"], label
                        assert seen["toggle"] == "안내 끄기", label
                        assert seen["scrollMargin"] == "58px", label
                        assert seen["thScrollMargin"] == "58px", label
                        assert seen["rowScrollMargin"] == "58px", label
                        assert seen["openScrollMargin"] == "58px", label
                        assert seen["stickyTop"] == "0px", label
                        assert seen["rows"] == 24, label
                        assert seen["overlapHeader"] == 0, label
                        assert seen["overlapHeaderVis"] == 0, label
                        assert seen["overlapRowVis"] == 0, label
                        assert seen["headerBelow"] is True, (label, seen["header"], seen["guide"])
                        assert seen["rowVisBelow"] is True, (label, seen["rowVisTop"], seen["guide"])
                    assert arrive["overlapRow"] == 0, (label, arrive["row"], arrive["guide"])
                    assert arrive["rowBelow"] is True, label
                    assert pinned["overlapRow"] == 0, (label, pinned["row"], pinned["guide"])
                    assert pinned["rowBelow"] is True, (label, pinned["row"], pinned["guide"])
                    assert scrolled["wrapScroll"][0] == 160, label
                    assert scrolled["wrapScroll"][1] > scrolled["wrapScroll"][2], label
    finally:
        server.shutdown()
        worker.join(timeout=5)


_CLICK = r"""
(() => {
  const rect = (node) => {
    const box = node.getBoundingClientRect();
    return {top: box.top, right: box.right, bottom: box.bottom, left: box.left, height: box.height};
  };
  const area = (a, b) => {
    const w = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
    const h = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
    return Math.round(w * h * 100) / 100;
  };
  const clipH = (node) => {
    const box = rect(node);
    let top = Math.max(box.top, 0);
    let bottom = Math.min(box.bottom, window.innerHeight);
    let parent = node.parentElement;
    while (parent && parent !== document.documentElement) {
      const style = getComputedStyle(parent);
      if (/auto|scroll|hidden|clip/.test(style.overflowY + style.overflow)) {
        const parentBox = parent.getBoundingClientRect();
        top = Math.max(top, parentBox.top);
        bottom = Math.min(bottom, parentBox.bottom);
      }
      parent = parent.parentElement;
    }
    return Math.max(0, bottom - top);
  };
  const guide = document.querySelector("#guide");
  const row = document.querySelector("#audit .av-table tbody tr[data-av-key]");
  const hash = row.querySelector(".av-hash code");
  const reason = row.querySelector("td:nth-child(9) code");
  const close = document.querySelector("#av-detail .av-close");
  const status = document.querySelector("#statusbar");
  const g = rect(guide);
  const h = rect(hash);
  const r = rect(reason);
  return {
    guideBottom: g.bottom,
    hashTop: h.top,
    hashH: h.height,
    hashClip: clipH(hash),
    hashOverlap: area(g, h),
    reasonTop: r.top,
    reasonH: r.height,
    reasonClip: clipH(reason),
    reasonOverlap: area(g, r),
    hashText: hash.textContent,
    reasonText: reason.textContent,
    closeBottom: rect(close).bottom,
    limit: status ? rect(status).top : window.innerHeight,
    focus: document.activeElement && document.activeElement.id,
    rowScrollMargin: getComputedStyle(row).scrollMarginTop,
    openScrollMargin: getComputedStyle(row.querySelector(".av-open")).scrollMarginTop,
    guideText: document.querySelector("#guide-message").textContent,
    toggle: document.querySelector("#guide-toggle").textContent,
  };
})()
"""


def test_live_p740_view_click_clears_first_row(tmp_path):
    """(속성 ID 없음) 세 크기에서 첫 행 보기를 누르면 해시와 사유가 안내 띠 아래에 남는다."""
    from scripts.harness_browser_smoke import Chromium, find_chromium

    if shutil.which("node") is None:
        pytest.skip("node가 없다")
    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")

    rows = [
        _row("private-A", 0, "allow", "ok", "c46b063c", op="private.write", actor="assistant-A", n=0),
    ]
    rows.extend(
        _row("private-A", seq, "allow", "ok", f"{seq:08x}", op="state.read", actor="assistant-A", n=seq)
        for seq in range(1, 24)
    )
    audit = {
        "rows": rows,
        "summary": {"ok": True, "nodes": {"private-A": "sha256:59f50bcb1"}, "links": 0, "rows": len(rows)},
    }
    site = tmp_path / "site"
    site.mkdir()
    for name in ("harness.css", "harness-tokens.css", "audit_view.css", "plaza_layout.css", "guide.css", "audit_view.js"):
        (site / name).symlink_to(_STATIC / name)
    payload = json.dumps(audit, ensure_ascii=False)
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"ko\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<link rel=\"stylesheet\" href=\"harness-tokens.css\">"
        "<link rel=\"stylesheet\" href=\"harness.css\">"
        "<link rel=\"stylesheet\" href=\"guide.css\">"
        "<link rel=\"stylesheet\" href=\"plaza_layout.css\">"
        "<link rel=\"stylesheet\" href=\"audit_view.css\"></head><body>"
        "<div class=\"app\"><nav id=\"sidebar\"></nav><div class=\"workspace\">"
        "<div id=\"guide-root\"><aside id=\"guide\" class=\"guide\" data-guide-enabled=\"true\" "
        "data-guide-step=\"confirm\" aria-label=\"심사 안내\">"
        "<p id=\"guide-message\" class=\"guide-message\" role=\"status\">"
        f"<span class=\"guide-badge\">안내</span> <span class=\"guide-text\">{_GUIDE_TEXT}</span></p>"
        "<button type=\"button\" id=\"guide-toggle\" class=\"guide-toggle\" aria-controls=\"guide-message\">안내 끄기</button>"
        "</aside></div><main id=\"harness\"><section class=\"stage\"></section>"
        "<section id=\"audit\" class=\"av-on\"><h2 id=\"audit-title\">감사</h2>"
        "<div id=\"audit-view\" class=\"av\"></div></section></main></div></div>"
        "<footer id=\"statusbar\" class=\"statusbar\" aria-label=\"상태 표시줄\">상태</footer>"
        "<script>window.__fetches = 0; const audit = "
        + payload
        + "; window.fetch = (url) => { window.__fetches += 1; const path = String(url);"
        " if (path.includes('/plaza/api/audit')) return Promise.resolve({ok:true, json: async () => audit});"
        " if (path.includes('/plaza/api/presentation')) return Promise.resolve({ok:true, json: async () => ({})});"
        " return Promise.resolve({ok:false, json: async () => null}); };</script>"
        "<script src=\"audit_view.js\"></script></body></html>",
        encoding="utf-8",
    )
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with Chromium(executable, tmp_path).open() as browser:
            browser.call("Page.enable")
            url = f"http://127.0.0.1:{server.server_port}/index.html#audit"
            if browser.call("Page.navigate", url=url).get("errorText"):
                raise AssertionError("감사 표를 열 수 없다")
            browser.wait(
                "window.__fetches >= 2 && document.querySelector('#audit .av-hash code')?.textContent === 'c46b063c'",
                check_alert=False,
            )
            for theme in ("dark", "light"):
                for width, height in _VIEWPORTS:
                    browser.call(
                        "Emulation.setDeviceMetricsOverride",
                        width=width, height=height, deviceScaleFactor=1, mobile=False,
                    )
                    browser.call(
                        "Emulation.setEmulatedMedia",
                        features=[{"name": "prefers-color-scheme", "value": theme}],
                    )
                    browser.evaluate(
                        f"document.documentElement.dataset.theme = {json.dumps(theme)};"
                        "(() => { const button = document.querySelector('#audit .av-open');"
                        " if (button && button.getAttribute('aria-expanded') === 'true') button.click();"
                        " document.querySelector('#audit').scrollIntoView({block:'start', behavior:'instant'});"
                        " document.querySelector('#audit .av-open').click(); })()"
                    )
                    seen = browser.evaluate(_CLICK)
                    label = (theme, width, height, seen)
                    assert _GUIDE_TEXT in seen["guideText"], label
                    assert seen["toggle"] == "안내 끄기", label
                    assert seen["hashText"] == "c46b063c", label
                    assert seen["reasonText"] == "ok", label
                    assert seen["rowScrollMargin"] == "58px", label
                    assert seen["openScrollMargin"] == "58px", label
                    assert seen["focus"] == "av-detail", label
                    assert seen["hashOverlap"] == 0, label
                    assert seen["reasonOverlap"] == 0, label
                    assert seen["hashTop"] >= seen["guideBottom"] - 0.5, label
                    assert seen["reasonTop"] >= seen["guideBottom"] - 0.5, label
                    assert seen["hashClip"] >= seen["hashH"] - 0.5, label
                    assert seen["reasonClip"] >= seen["reasonH"] - 0.5, label
                    assert seen["closeBottom"] <= seen["limit"] + 0.5, label
    finally:
        server.shutdown()
        worker.join(timeout=5)
