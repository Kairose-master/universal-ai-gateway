"""(속성 ID 없음) LIVE-P749. 감사 표 op·사유 영문 코드의 줄바꿈 위치와 시드 42 감사 루트를 확인한다."""

import json
import re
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
_VIEWPORTS = ((1440, 810, False), (1440, 900, False), (1920, 1080, False), (390, 844, True))
_REASON_BREAKS = (
    "pending_owner_approval",
    "missing_owner_signature",
    "forward_gateway",
    "no_write_down",
    "live_ai_unavailable",
)
_MEASURE = r"""
(async () => {
  await document.fonts.ready;
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const partsOf = (node) => {
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    const parts = [];
    let current = "";
    let last = null;
    while (walker.nextNode()) {
      const textNode = walker.currentNode;
      for (let i = 0; i < textNode.data.length; i++) {
        range.setStart(textNode, i);
        range.setEnd(textNode, i + 1);
        const top = range.getBoundingClientRect().top;
        if (last !== null && top - last > 4) {
          parts.push(current);
          current = "";
        }
        current += textNode.data[i];
        last = top;
      }
    }
    if (current) parts.push(current);
    return parts;
  };
  const linesOf = (node) => {
    const range = document.createRange();
    range.selectNodeContents(node);
    return [...range.getClientRects()].filter((rect) => rect.width > 0 || rect.height > 0);
  };
  const inside = (rects, box) => rects.length > 0 && rects.every((rect) =>
    rect.left >= box.left - 1 && rect.right <= box.right + 1 &&
    rect.top >= box.top - 1 && rect.bottom <= box.bottom + 1
  );
  const read = (cell) => {
    const fold = cell.querySelector(".av-fold");
    const code = fold ? fold.querySelector("div > code") : cell.querySelector("code");
    const box = cell.getBoundingClientRect();
    const rects = linesOf(code);
    const style = getComputedStyle(code);
    return {
      text: code.textContent,
      parts: partsOf(code),
      lines: rects.length,
      inside: inside(rects, box),
      whiteSpace: style.whiteSpace,
      overflowWrap: style.overflowWrap,
      wordBreak: style.wordBreak,
      cellW: box.width,
    };
  };
  const wrap = document.querySelector(".av-table-wrap");
  const headerCells = [...document.querySelectorAll(".av-table thead th")];
  const rows = [...document.querySelectorAll(".av-table tbody tr[data-av-key]")].map((row) => {
    const actor = row.children[5];
    const hashCode = row.children[9].querySelector("code");
    const peerCode = row.children[10].querySelector("code");
    return {
      key: row.dataset.avKey,
      op: read(row.children[6]),
      reason: read(row.children[8]),
      actor: actor.textContent,
      actorLines: linesOf(actor).length,
      hash: hashCode ? hashCode.textContent : "",
      hashLines: hashCode ? linesOf(hashCode).length : 0,
      peer: peerCode ? peerCode.textContent : "",
      peerLines: peerCode ? linesOf(peerCode).length : 0,
      decision: row.querySelector(".av-decision").textContent,
      decisionKind: row.querySelector(".av-decision").dataset.decision,
    };
  });
  return {
    theme: document.documentElement.dataset.theme,
    width: window.innerWidth,
    docWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
    wrapOverflow: wrap.scrollWidth - wrap.clientWidth,
    headers: headerCells.map((cell) => cell.textContent),
    peerHeadLines: linesOf(headerCells[10]).length,
    badges: [...document.querySelectorAll(".av-table .av-decision")].map((badge) => [badge.dataset.decision, badge.textContent]),
    ids: ["audit", "audit-view", "av-decision", "av-node"].map((id) => Boolean(document.getElementById(id))),
    rows,
  };
})()
"""


def _with_breaks(value):
    return re.sub(r"[._]", lambda match: match.group(0) + "<wbr>", value)


def test_live_p749_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _run(tmp_path / "first")
    second = _run(tmp_path / "second")
    assert first["roots"] == second["roots"] == ROOTS


def test_live_p749_op_reason_break_at_sep(tmp_path):
    """(속성 ID 없음) 네 크기에서 op·사유 영문 코드는 점이나 밑줄에서만 줄을 바꾸거나 한 줄이다."""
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
        _row("shared", 2, "deny", "missing_owner_signature", "aaaa0003", op="meetup.propose", actor="assistant-A", n=9),
        _row("gateway", 3, "allow", "forward_gateway", "bbbb0004", op="shared.read", actor="gateway", n=10),
        _row("gateway", 4, "deny", "no_write_down", "cccc0005", op="memory.write", actor="assistant-A", n=11),
        _row("harness", 0, "deny", "live_ai_unavailable", "dddd0006", op="private.write", actor="assistant-A", n=12),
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
    assert "<th scope=\"col\">op</th>" in markup
    assert "<th scope=\"col\">reason</th>" in markup
    assert "declassify.re…" in markup
    assert "<code>declassify.request</code>" in markup
    assert "<code>declassify.commit</code>" in markup
    assert "declassify.<wbr>" not in markup
    for value in _REASON_BREAKS:
        assert f'<code title="{value}">{_with_breaks(value)}</code>' in markup
    assert "<code>meetup.propose</code>" in markup
    assert "meetup.<wbr>" not in markup
    assert "<code>state.read</code>" in markup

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
                "document.querySelectorAll('.av-table tbody tr[data-av-key]').length === 7",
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
                    assert seen["docWidth"] <= seen["width"] + 1, (theme, width, seen["docWidth"])
                    assert seen["wrapOverflow"] <= 1, (theme, width, seen["wrapOverflow"])
                    assert tuple(seen["headers"]) == _HEADERS
                    assert seen["peerHeadLines"] == 1, (theme, width)
                    assert seen["ids"] == [True, True, True, True]
                    assert {text for _, text in seen["badges"]} == set(_BADGES.values())
                    for decision, text in seen["badges"]:
                        assert text == _BADGES[decision]
                    for row in seen["rows"]:
                        assert row["decision"] == _BADGES[row["decisionKind"]]
                        assert row["actorLines"] == 1, (theme, width, row["actor"])
                        if row["actor"] == "assistant-A":
                            assert "\n" not in row["actor"]
                        if row["hash"]:
                            assert row["hashLines"] == 1, (theme, width, row["hash"])
                        if row["peer"]:
                            assert row["peerLines"] == 1, (theme, width, row["peer"])
                        for kind in ("op", "reason"):
                            item = row[kind]
                            assert "…" not in item["text"]
                            assert "".join(item["parts"]) == item["text"], (theme, width, kind, item)
                            assert item["inside"] is True, (theme, width, kind, item)
                            if item["text"] in _REASON_BREAKS:
                                assert item["overflowWrap"] == "normal", (theme, width, kind, item)
                            assert re.fullmatch(r"[A-Za-z0-9._]+", item["text"]), item["text"]
                            for part in item["parts"][:-1]:
                                assert part.endswith((".", "_")), (theme, width, kind, item["parts"])
                            if kind == "op":
                                assert len(item["parts"]) == 1, (theme, width, item)
                                assert item["lines"] == 1, (theme, width, item)
                            if kind == "op" and width < 600:
                                assert item["whiteSpace"] == "nowrap", (theme, width, item)
                                assert item["lines"] == 1, (theme, width, item)
                                assert len(item["parts"]) == 1, (theme, width, item)
                            if kind == "op" and width >= 600 and len(item["text"]) > 14:
                                assert item["whiteSpace"] == "normal", (theme, width, item)
    finally:
        server.shutdown()
        worker.join(timeout=5)
