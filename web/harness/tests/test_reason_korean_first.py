"""(속성 ID 없음) LIVE-P700의 사유 한글 우선과 시드 42 감사 루트를 확인한다."""

import json
import re
import shutil
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium
from web.harness import api


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
REASONS = {
    "waiting_confirm": "주인 확인을 기다림",
    "missing_owner_signature": "주인 서명이 없어 거부",
    "not_your_confirmation": "다른 주인의 확인 차례라 거부",
    "no_write_down": "더 낮은 등급에는 쓸 수 없어 거부",
    "not_owner": "주인이 아니라 거부",
}
BADGES = ("✓ 허용", "⏳ 확인 대기", "✕ 거부")
IDS = ("plaza-game", "steps", "audit", "advance", "reset", "theme-toggle")
NODES = ("gateway", "shared", "private-A", "private-B", "private-C")
ADAPTERS = ("openai", "anthropic", "mcp")
FIXTURE = """<!doctype html>
<html lang="ko" data-theme="dark">
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="harness-tokens.css">
  <link rel="stylesheet" href="harness.css">
  <link rel="stylesheet" href="plaza_game.css">
</head>
<body>
  <div class="step-scroll">
    <ol class="step-list">
      <li class="step-row" id="plain-row">
        <span class="badge" data-status="done" data-mark="deny">✕ 거부</span>
        <span class="reason-line"><span class="reason-code">missing_owner_signature</span> <span class="reason-ko">주인 서명이 없어 거부</span></span>
      </li>
      <li class="step-row is-current" id="current-row">
        <span class="badge" data-status="waiting_confirm" data-mark="wait">⏳ 확인 대기</span>
        <span class="reason-line"><span class="reason-code">waiting_confirm</span> <span class="reason-ko">주인 확인을 기다림</span></span>
      </li>
    </ol>
  </div>
  <section id="audit">
    <table><tbody><tr><td><span class="reason-code">not_owner</span> <span class="reason-ko">주인이 아니라 거부</span></td></tr></tbody></table>
  </section>
  <div class="pg-card"><div class="pg-detail"><div class="pg-reason"><span>다른 주인의 확인 차례라 거부</span> <code>not_your_confirmation</code></div></div></div>
</body>
</html>
"""
MEASURE = r"""
(() => {
  const hexOf = (color) => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 1;
    const context = canvas.getContext("2d", {willReadFrequently: true});
    context.fillStyle = color;
    context.fillRect(0, 0, 1, 1);
    const pixel = context.getImageData(0, 0, 1, 1).data;
    const hex = [...pixel.subarray(0, 3)].map((value) => value.toString(16).padStart(2, "0")).join("");
    return {hex: "#" + hex, alpha: pixel[3]};
  };
  const background = (element) => {
    for (let node = element; node; node = node.parentElement) {
      const parsed = hexOf(getComputedStyle(node).backgroundColor);
      if (parsed.alpha === 255) return parsed.hex;
    }
    return "";
  };
  const leads = (primary, secondary) => {
    const first = primary.getBoundingClientRect();
    const second = secondary.getBoundingClientRect();
    return first.top < second.top - 1 || (Math.abs(first.top - second.top) <= 1 && first.left <= second.left);
  };
  const pair = (primary, secondary) => {
    const primaryStyle = getComputedStyle(primary);
    const secondaryStyle = getComputedStyle(secondary);
    return {
      primarySize: parseFloat(primaryStyle.fontSize),
      secondarySize: parseFloat(secondaryStyle.fontSize),
      primaryWeight: parseInt(primaryStyle.fontWeight, 10),
      secondaryWeight: parseInt(secondaryStyle.fontWeight, 10),
      primaryColor: hexOf(primaryStyle.color).hex,
      secondaryColor: hexOf(secondaryStyle.color).hex,
      primaryBg: background(primary),
      secondaryBg: background(secondary),
      primaryFirst: leads(primary, secondary),
      order: primaryStyle.order,
    };
  };
  const plain = document.querySelector("#plain-row");
  const current = document.querySelector("#current-row");
  const audit = document.querySelector("#audit td");
  const plaza = document.querySelector(".pg-reason");
  return {
    theme: document.documentElement.dataset.theme,
    width: innerWidth,
    scroll: document.documentElement.scrollWidth <= document.documentElement.clientWidth,
    dom: [...plain.querySelectorAll(".reason-line > span")].map((node) => node.className),
    plain: pair(plain.querySelector(".reason-ko"), plain.querySelector(".reason-code")),
    current: pair(current.querySelector(".reason-ko"), current.querySelector(".reason-code")),
    audit: pair(audit.querySelector(".reason-ko"), audit.querySelector(".reason-code")),
    plaza: pair(plaza.querySelector("span"), plaza.querySelector("code")),
  };
})()
"""


def declarations(source, selector):
    match = re.search(rf"(?m)^{re.escape(selector)} \{{([^}}]+)\}}", source)
    assert match, selector
    return match.group(1)


def contrast_ratio(foreground, background):
    from ui_spec_check import contrast_ratio as ratio

    return ratio(foreground, background)


def test_live_p700_reading_order(tmp_path, monkeypatch):
    """한국어 설명이 앞에 있고 본문 크기와 4.5:1 대비를 만족한다."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    reasons = (STATIC / "reasons.js").read_text(encoding="utf-8")
    harness_css = (STATIC / "harness.css").read_text(encoding="utf-8")
    plaza_css = (STATIC / "plaza_game.css").read_text(encoding="utf-8")
    harness_js = (STATIC / "harness.js").read_text(encoding="utf-8")
    plaza_js = (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")

    found = dict(re.findall(r'^    (\w+): "([^"]+)",$', reasons, re.M))
    assert found == REASONS
    assert 'var LEAD = "ko";' in reasons
    assert all(len(text) <= 24 for text in REASONS.values())
    node = shutil.which("node")
    assert node
    sent = subprocess.run(
        [node, "-e", "const api=require(process.argv[1]); process.stdout.write(JSON.stringify({lead:api.LEAD,text:api.TEXT}))", str(STATIC / "reasons.js")],
        check=True, capture_output=True, text=True,
    )
    payload = json.loads(sent.stdout)
    assert payload == {"lead": "ko", "text": REASONS}

    ko = declarations(harness_css, ".reason-ko")
    code = declarations(harness_css, ".reason-code")
    assert "order: -1" in ko and "font-size: 16px" in ko
    assert "order: 1" in code and "font-size: 12px" in code and "color: var(--muted)" in code
    assert "color: inherit" in declarations(harness_css, ".step-row.is-current .reason-code")
    assert "float: left" in declarations(harness_css, "#audit td .reason-ko")
    opened = declarations(harness_css, "#audit .av-fold[open] p")
    assert "order: -1" in opened and "font-size: 16px" in opened
    assert "font-size: 12px" in declarations(harness_css, "#audit .av-fold[open] div code,\n#audit .av-fold[open] summary code")
    assert "font-size: 16px" in declarations(plaza_css, ".pg-reason span")
    assert "font-size: 12px" in declarations(plaza_css, ".pg-reason code")
    assert "order: -1" in declarations(plaza_css, ".pg-reason span")

    assert '<span class="reason-line"><span class="reason-code">${esc(clean)}</span>${koHtml}</span>' in harness_js
    assert '<span class="reason-code">${esc(reason)}</span>${ko ? ` <span class="reason-ko">${esc(ko)}</span>` : ""}' in harness_js
    for badge in BADGES:
        assert badge in harness_js
    for element_id in IDS:
        assert f'id="{element_id}"' in html
    assert 'id="plaza-game"' in html
    assert "window.PlazaGame" in plaza_js
    assert '<div class="pg-reason" hidden><span></span> <code></code></div>' in plaza_js
    for name in ("audit_view.js", "audit_view.css", "harness.js", "guide.js", "index.html"):
        assert (STATIC / name).is_file()

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    for filename in ("harness-tokens.css", "harness.css", "plaza_game.css"):
        shutil.copy(STATIC / filename, tmp_path / filename)
    (tmp_path / "fixture.html").write_text(FIXTURE, encoding="utf-8")

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(tmp_path)))
    worker = Thread(target=server.serve_forever)
    worker.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/fixture.html"
        with Chromium(executable, tmp_path).open() as browser:
            browser.call("Page.navigate", url=url)
            browser.wait("Boolean(document.querySelector('.reason-ko'))", check_alert=False)
            for width in (1440, 390):
                browser.call(
                    "Emulation.setDeviceMetricsOverride",
                    width=width, height=900, deviceScaleFactor=1, mobile=False,
                )
                for theme in ("dark", "light"):
                    browser.evaluate(f"document.documentElement.dataset.theme={json.dumps(theme)}")
                    measured = browser.evaluate(MEASURE)
                    assert measured["theme"] == theme
                    assert measured["width"] == width
                    assert measured["scroll"] is True
                    assert measured["dom"] == ["reason-code", "reason-ko"]
                    for name in ("plain", "current", "audit", "plaza"):
                        sample = measured[name]
                        assert sample["primaryFirst"] is True, (theme, width, name)
                        assert sample["primarySize"] >= 16, (theme, width, name, sample)
                        assert sample["secondarySize"] < sample["primarySize"]
                        assert sample["primaryWeight"] > sample["secondaryWeight"]
                        assert contrast_ratio(sample["primaryColor"], sample["primaryBg"]) >= 4.5
                        assert contrast_ratio(sample["secondaryColor"], sample["secondaryBg"]) >= 4.5
                    assert measured["plain"]["primaryColor"] != measured["plain"]["secondaryColor"]
                    assert measured["current"]["primaryColor"] == measured["current"]["secondaryColor"]
    finally:
        server.shutdown()
        worker.join()


def _request(store, operation, **fields):
    body = json.dumps(fields).encode() if fields else b""
    status, _, data = api.handle("POST", f"/plaza/api/{operation}", body, store)
    assert status == 200, data
    return json.loads(data)


def _roots(directory):
    store = api.RunStore(directory)
    try:
        state = store.state()
        assert state["seed"] == 42
        assert state["owners"] == ["owner-A", "owner-B", "owner-C"]
        for owner, adapter in zip(state["owners"], ADAPTERS, strict=True):
            _request(store, "attach", owner=owner, adapter=adapter)
        state = _request(store, "advance")["state"]
        while not state["done"]:
            current = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = current.get("confirm_by")
            update = _request(store, "confirm", owner=owner) if owner else _request(store, "advance")
            assert update["ok"] is True
            state = update["state"]
        checked = store.verify()
        assert checked["ok"] is True
        assert checked["pin"] == {"owners": 3, "matches": True}
        return {name: checked["chains"][name]["root"] for name in NODES}
    finally:
        store.close()


def test_live_p700_same_seed_audit_root(tmp_path):
    """시드 42의 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _roots(tmp_path / "first")
    second = _roots(tmp_path / "second")
    assert first == second
    assert all(re.fullmatch(r"sha256:[0-9a-f]{9}", root) for root in first.values())
