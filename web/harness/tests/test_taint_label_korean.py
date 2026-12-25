"""(속성 ID 없음) LIVE-P706의 단계 16 라벨 한글 설명과 시드 42 감사 루트를 확인한다."""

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
from mesh.scenarios.m9_plaza import STEPS


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
RAW = "비서 A가 개인 항목 읽기, owner-A taint L3"
KO = "비서 A가 개인 항목을 읽어 주인 A의 세션 오염도가 개인 기밀이 됨"
CODE = "owner-A taint L3"
BADGES = ("✓ 허용", "⏳ 확인 대기", "✕ 거부")
IDS = ("plaza-game", "steps", "audit", "advance", "reset", "theme-toggle")
NODES = ("gateway", "shared", "private-A", "private-B", "private-C")
ADAPTERS = ("openai", "anthropic", "mcp")
INTERNAL = re.compile(r"owner-[ABC]|taint|L3")
NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
process.stdout.write(api.renderHarness(model));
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
  const pair = (row) => {
    const primary = row.querySelector(".label-ko");
    const secondary = row.querySelector(".label-code");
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
      primaryText: primary.textContent,
      secondaryText: secondary.textContent,
    };
  };
  const plain = document.querySelector("#plain-row");
  const current = document.querySelector("#current-row");
  return {
    theme: document.documentElement.dataset.theme,
    width: innerWidth,
    scroll: document.documentElement.scrollWidth <= document.documentElement.clientWidth,
    dom: [...plain.querySelectorAll(".step-label > span")].map((node) => node.className),
    plain: pair(plain),
    current: pair(current),
  };
})()
"""


def contrast_ratio(foreground, background):
    from ui_spec_check import contrast_ratio as ratio

    return ratio(foreground, background)


def declarations(source, selector):
    match = re.search(rf"(?m)^{re.escape(selector)} \{{([^}}]+)\}}", source)
    assert match, selector
    return match.group(1)


def _render(model):
    node = shutil.which("node")
    assert node
    sent = subprocess.run(
        [node, "-e", NODE, str(STATIC / "harness.js")],
        input=json.dumps(model),
        check=True,
        capture_output=True,
        text=True,
    )
    return sent.stdout


def render_step():
    return _render({
        "state": {
            "seed": 42,
            "owners": ["owner-A", "owner-B", "owner-C"],
            "attached": {},
            "next": 17,
            "steps": [{
                "n": 16,
                "label": RAW,
                "kind": "read",
                "status": "done",
                "confirm_by": None,
            }],
        },
        "trace": {"16": {"decision": "allow", "reason": "ok", "op": "private.read"}},
    })


def render_card():
    return _render({
        "state": {
            "seed": 42,
            "owners": ["owner-A", "owner-B", "owner-C"],
            "attached": {},
            "next": 2,
            "steps": [{
                "n": 2,
                "label": "확인",
                "kind": "confirm",
                "status": "waiting_confirm",
                "confirm_by": "owner-A",
            }],
        },
    })


def test_live_p706_step16_label(tmp_path, monkeypatch):
    """단계 16 본문은 한글 설명이고 영문 코드는 더 작은 보조 글자다."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    raw = next(row[10] for row in STEPS if row[0] == 16)
    assert raw == RAW
    harness_js = (STATIC / "harness.js").read_text(encoding="utf-8")
    harness_css = (STATIC / "harness.css").read_text(encoding="utf-8")
    plaza_js = (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    reasons = (STATIC / "reasons.js").read_text(encoding="utf-8")
    assert 'var LEAD = "ko";' in reasons
    for badge in BADGES:
        assert badge in harness_js
    assert "주인 ${letter} 확인" in harness_js
    for element_id in IDS:
        assert f'id="{element_id}"' in html or f'id="{element_id}"' in harness_js
    assert 'id="plaza-game"' in harness_js
    assert "window.PlazaGame" in plaza_js
    assert "font-size: 16px" in declarations(harness_css, ".label-ko")
    assert "font-size: 12px" in declarations(harness_css, ".label-code")
    assert "color: var(--muted)" in declarations(harness_css, ".label-code")
    assert "color: inherit" in declarations(harness_css, ".step-row.is-current .label-code,\n.confirm-summary .label-code")

    markup = render_step()
    card_markup = render_card()
    card_at = card_markup.index('<article class="confirm-card"')
    card = card_markup[card_at:card_markup.index("</article>", card_at)]
    assert "주인 A 확인" in card
    row = next(line for line in markup.splitlines() if 'data-n="16"' in line)
    assert 'data-n="16"' in row and 'data-current="false"' in row
    assert 'data-status="done" data-mark="ok">✓ 허용' in row
    assert f'<span class="label-ko">{KO}</span> <span class="label-code">{CODE}</span>' in row
    body = re.search(r'<span class="label-ko">(.*?)</span>', row).group(1)
    code = re.search(r'<span class="label-code">(.*?)</span>', row).group(1)
    assert INTERNAL.search(body) is None
    assert code == CODE
    assert row.index("label-ko") < row.index("label-code")
    assert "data-label" not in row

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    for filename in ("harness-tokens.css", "harness.css", "plaza_game.css"):
        shutil.copy(STATIC / filename, tmp_path / filename)
    current = row.replace('class="step-row"', 'class="step-row is-current"', 1)
    fixture = f"""<!doctype html>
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
      <li id="plain-row"{row[len('<li'):]}
      <li id="current-row"{current[len('<li'):]}
    </ol>
  </div>
</body>
</html>
"""
    (tmp_path / "fixture.html").write_text(fixture, encoding="utf-8")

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
            browser.wait("Boolean(document.querySelector('.label-ko'))", check_alert=False)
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
                    assert measured["dom"] == ["label-ko", "label-code"]
                    for name in ("plain", "current"):
                        sample = measured[name]
                        assert sample["primaryText"] == KO
                        assert sample["secondaryText"] == CODE
                        assert sample["primaryFirst"] is True, (theme, width, name)
                        assert sample["primarySize"] >= 16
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
        step = next(item for item in state["steps"] if item["n"] == 16)
        assert step["label"] == RAW
        assert step["status"] == "done"
        checked = store.verify()
        assert checked["ok"] is True
        assert checked["pin"] == {"owners": 3, "matches": True}
        return {name: checked["chains"][name]["root"] for name in NODES}
    finally:
        store.close()


def test_live_p706_same_seed_audit_root(tmp_path):
    """시드 42의 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _roots(tmp_path / "first")
    second = _roots(tmp_path / "second")
    assert first == second
    assert all(re.fullmatch(r"sha256:[0-9a-f]{9}", root) for root in first.values())
