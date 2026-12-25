"""(속성 ID 없음) LIVE-P739. 감사 표 op 칸의 동작 코드 전문과 시드 42 감사 루트를 확인한다."""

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
_HEADERS = (
    "상세", "전체 순번", "단계", "노드", "노드 내 순번", "actor", "op",
    "decision", "reason", "hash8", "peer8",
)
_BADGES = {"allow": "✓ 허용", "pending": "⏳ 확인 대기", "deny": "✕ 거부"}
_LONG_OPS = ("declassify.request", "declassify.commit")
_VIEWPORTS = ((1440, 810, False), (1440, 900, False), (1920, 1080, False), (390, 844, True))
_MEASURE = r"""
(async () => {
  await document.fonts.ready;
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const linesOf = (node) => {
    const range = document.createRange();
    range.selectNodeContents(node);
    return [...range.getClientRects()].filter((rect) => rect.width > 0 || rect.height > 0);
  };
  const inside = (rects, box) => rects.length > 0 && rects.every((rect) =>
    rect.left >= box.left - 1 && rect.right <= box.right + 1 &&
    rect.top >= box.top - 1 && rect.bottom <= box.bottom + 1
  );
  const wrap = document.querySelector(".av-table-wrap");
  const wrapBox = wrap.getBoundingClientRect();
  const headerCells = [...document.querySelectorAll(".av-table thead th")];
  const rows = [...document.querySelectorAll(".av-table tbody tr[data-av-key]")].map((row) => {
    const opCell = row.children[6];
    const reasonCell = row.children[8];
    const actorCell = row.children[5];
    const peerCell = row.children[10];
    const fold = opCell.querySelector(".av-fold");
    const code = fold ? fold.querySelector("div > code") : opCell.querySelector("code");
    const summary = fold ? fold.querySelector("summary") : null;
    const codeRects = linesOf(code);
    const codeStyle = getComputedStyle(code);
    const summaryBox = summary ? summary.getBoundingClientRect() : null;
    const opBox = opCell.getBoundingClientRect();
    const actorRects = linesOf(actorCell);
    const reasonFold = reasonCell.querySelector(".av-fold");
    const reasonCode = reasonFold ? reasonFold.querySelector("div > code") : reasonCell.querySelector("code");
    const reasonRects = reasonCode ? linesOf(reasonCode) : [];
    const reasonBox = reasonCell.getBoundingClientRect();
    const ko = reasonFold ? reasonFold.querySelector("p") : null;
    const koBox = ko ? ko.getBoundingClientRect() : null;
    const reasonCodeBox = reasonCode ? reasonCode.getBoundingClientRect() : null;
    const peerCode = peerCell.querySelector("code");
    const peerRects = peerCode ? linesOf(peerCode) : [];
    const peerBox = peerCell.getBoundingClientRect();
    return {
      key: row.dataset.avKey,
      op: code.textContent,
      folded: Boolean(fold),
      summaryText: summary ? summary.textContent : "",
      summaryW: summaryBox ? summaryBox.width : 0,
      summaryH: summaryBox ? summaryBox.height : 0,
      lines: codeRects.length,
      whiteSpace: codeStyle.whiteSpace,
      textOverflow: codeStyle.textOverflow,
      inside: inside(codeRects, opBox),
      cellOverflow: opCell.scrollWidth > opCell.clientWidth + 1,
      codeOverflow: code.scrollWidth > code.clientWidth + 1 || code.scrollHeight > code.clientHeight + 1,
      actor: actorCell.textContent,
      actorLines: actorRects.length,
      actorWhiteSpace: getComputedStyle(actorCell).whiteSpace,
      actorInside: inside(actorRects, actorCell.getBoundingClientRect()),
      reason: reasonCode ? reasonCode.textContent : "",
      reasonLines: reasonRects.length,
      reasonOverflow: reasonCode ? getComputedStyle(reasonCode).textOverflow : "",
      reasonInside: reasonCode ? inside(reasonRects, reasonBox) : false,
      reasonCodeOverflow: reasonCode ? reasonCode.scrollWidth > reasonCode.clientWidth + 1 : true,
      ko: ko ? ko.textContent : "",
      koFirst: Boolean(ko && reasonCodeBox && (
        koBox.top < reasonCodeBox.top - 1 ||
        (Math.abs(koBox.top - reasonCodeBox.top) <= 1 && koBox.left <= reasonCodeBox.left)
      )),
      peer: peerCode ? peerCode.textContent : "",
      peerLines: peerRects.length,
      peerWhiteSpace: peerCode ? getComputedStyle(peerCode).whiteSpace : "",
      peerInside: peerCode ? inside(peerRects, peerBox) : false,
      decision: row.querySelector(".av-decision").textContent,
      decisionKind: row.querySelector(".av-decision").dataset.decision,
    };
  });
  const peerHead = headerCells[10];
  const peerHeadRects = linesOf(peerHead);
  return {
    theme: document.documentElement.dataset.theme,
    width: window.innerWidth,
    docWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
    vw: window.innerWidth,
    wrapOverflow: wrap.scrollWidth - wrap.clientWidth,
    headers: headerCells.map((cell) => cell.textContent),
    headerLines: headerCells.map((cell) => linesOf(cell).length),
    peerHead: peerHead.textContent,
    peerHeadLines: peerHeadRects.length,
    peerHeadInside: inside(peerHeadRects, wrapBox),
    badges: [...document.querySelectorAll(".av-table .av-decision")].map((badge) => [badge.dataset.decision, badge.textContent]),
    ids: ["audit", "audit-view", "av-decision", "av-node"].map((id) => Boolean(document.getElementById(id))),
    rows,
  };
})()
"""


def test_live_p739_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _run(tmp_path / "first")
    second = _run(tmp_path / "second")
    assert first["roots"] == second["roots"] == ROOTS


def test_live_p739_op_code_full_text(tmp_path):
    """(속성 ID 없음) 네 크기에서 op 코드 전문이 칸 안에 있고 말줄임이 없다."""
    from scripts.harness_browser_smoke import Chromium, find_chromium

    if shutil.which("node") is None:
        pytest.skip("node가 없다")
    executable = find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")

    rows = [
        _row("gateway", 1, "allow", "ok", "91697228", op="state.read", actor="viewer", n=6),
        _row("private-A", 1, "pending", "pending_owner_approval", "f590782e", op="declassify.request", actor="assistant-A", n=7),
        _row("private-B", 1, "allow", "ok", "d99b4671", "91697228", op="declassify.commit", actor="assistant-B", n=8),
        _row("shared", 2, "deny", "missing_owner_signature", "aaaa0003", op="shared.read", actor="assistant-A", n=9),
        _row("gateway", 3, "allow", "ok", "bbbb0004", op="declassify", actor="viewer", n=10),
    ]
    audit = {
        "rows": rows,
        "summary": {
            "ok": True,
            "nodes": {
                "gateway": "sha256:f96a81c38",
                "private-A": "sha256:59f50bcb1",
                "private-B": "sha256:dff166413",
                "private-C": "sha256:f33bd93fc",
                "shared": "sha256:a7541534e",
            },
            "links": 1,
            "rows": len(rows),
        },
    }
    markup = _panel(audit)
    assert 'id="audit-view"' not in markup
    assert "<th scope=\"col\">op</th>" in markup
    assert "declassify.request" in markup
    assert "declassify.re…" in markup
    site = tmp_path / "site"
    site.mkdir()
    for name in ("harness.css", "harness-tokens.css", "audit_view.css", "plaza_layout.css"):
        (site / name).symlink_to(_STATIC / name)
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"ko\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<link rel=\"stylesheet\" href=\"harness-tokens.css\">"
        "<link rel=\"stylesheet\" href=\"harness.css\">"
        "<link rel=\"stylesheet\" href=\"audit_view.css\"></head><body>"
        "<div id=\"app\" class=\"app\"><nav id=\"sidebar\"></nav><div class=\"workspace\"><main id=\"harness\">"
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
            url = f"http://127.0.0.1:{server.server_port}/index.html"
            if browser.call("Page.navigate", url=url).get("errorText"):
                raise AssertionError("감사 표를 열 수 없다")
            browser.wait(
                "document.querySelectorAll('.av-table tbody tr[data-av-key]').length === 5",
                check_alert=False,
            )
            for theme in ("dark", "light"):
                for width, height, mobile in _VIEWPORTS:
                    browser.call(
                        "Emulation.setDeviceMetricsOverride",
                        width=width, height=height, deviceScaleFactor=1, mobile=mobile,
                    )
                    browser.evaluate(f"document.documentElement.dataset.theme = {json.dumps(theme)}")
                    seen = browser.evaluate(_MEASURE, await_promise=True)
                    assert seen["theme"] == theme and seen["width"] == width
                    assert seen["docWidth"] <= seen["vw"] + 1, (theme, width, seen["docWidth"], seen["vw"])
                    assert seen["wrapOverflow"] <= 1, (theme, width, seen["wrapOverflow"])
                    assert tuple(seen["headers"]) == _HEADERS
                    assert seen["ids"] == [True, True, True, True]
                    assert seen["peerHead"] == "peer8"
                    assert seen["peerHeadLines"] == 1, (theme, width, seen["peerHeadLines"])
                    assert seen["peerHeadInside"] is True, (theme, width)
                    if width < 600:
                        assert seen["headerLines"] == [1] * len(_HEADERS), (theme, width, seen["headerLines"])
                    assert {text for _, text in seen["badges"]} == set(_BADGES.values())
                    for decision, text in seen["badges"]:
                        assert text == _BADGES[decision]
                    folded = [row for row in seen["rows"] if row["folded"]]
                    assert {row["op"] for row in folded} == set(_LONG_OPS)
                    for row in seen["rows"]:
                        assert row["decision"] == _BADGES[row["decisionKind"]]
                        assert "…" not in row["op"]
                        assert row["inside"] is True, (theme, width, row["op"], row["lines"])
                        assert row["textOverflow"] == "clip", (theme, width, row["op"], row["textOverflow"])
                        assert row["cellOverflow"] is False, (theme, width, row)
                        assert row["codeOverflow"] is False, (theme, width, row["op"])
                        assert row["actorLines"] == 1, (theme, width, row["actor"], row["actorLines"])
                        assert row["actorWhiteSpace"] == "nowrap"
                        assert row["actorInside"] is True, (theme, width, row["actor"])
                        assert "…" not in row["reason"]
                        assert row["reasonInside"] is True, (theme, width, row["reason"])
                        assert row["reasonOverflow"] == "clip"
                        assert row["reasonCodeOverflow"] is False, (theme, width, row["reason"])
                        if row["ko"]:
                            assert row["koFirst"] is True, (theme, width, row["reason"])
                        if row["peer"]:
                            assert row["peerLines"] == 1, (theme, width, row["peer"], row["peerLines"])
                            assert row["peerWhiteSpace"] == "nowrap"
                            assert row["peerInside"] is True, (theme, width, row["peer"])
                        if row["folded"]:
                            assert len(row["op"]) > 14
                            assert row["summaryText"] == row["op"][:13] + "…"
                            assert row["summaryW"] <= 2 and row["summaryH"] <= 2, row
                            if width < 600:
                                assert row["whiteSpace"] == "nowrap", (theme, width, row["whiteSpace"])
                                assert row["lines"] == 1, (theme, width, row["op"], row["lines"])
                            else:
                                assert row["whiteSpace"] == "normal", (theme, width, row["whiteSpace"])
                        else:
                            assert row["lines"] == 1, (theme, width, row["op"], row["lines"])
                            assert row["whiteSpace"] == "nowrap"
    finally:
        server.shutdown()
        worker.join(timeout=5)
