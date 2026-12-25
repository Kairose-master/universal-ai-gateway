"""(속성 ID 없음) LIVE-P731 1440×810 공용 메모리 첫 카드 요약과 시드 42 감사 루트를 확인한다."""

import json
import os
import selectors
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"
FAKE = ROOT / "scripts" / "fake_openai_server.py"
SIZES = ((1440, 810), (1920, 1080))
MIN_MAP_W = 160
MIN_MAP_H = 180

MEASURE = r"""(() => {
  const box = (node) => {
    if (!node) return null;
    const rect = node.getBoundingClientRect();
    return {l: rect.left, t: rect.top, r: rect.right, b: rect.bottom, w: rect.width, h: rect.height};
  };
  const clips = (style) => /(auto|hidden|scroll|clip)/.test(style.overflow + style.overflowY + style.overflowX);
  const seen = (node, frame) => {
    if (!frame) return null;
    let top = frame.t, bottom = frame.b, left = frame.l, right = frame.r;
    let parent = node ? node.parentElement : null;
    while (parent) {
      const style = getComputedStyle(parent);
      if (clips(style)) {
        const outer = parent.getBoundingClientRect();
        top = Math.max(top, outer.top);
        bottom = Math.min(bottom, outer.bottom);
        left = Math.max(left, outer.left);
        right = Math.min(right, outer.right);
      }
      parent = parent.parentElement;
    }
    const vt = Math.max(top, 0);
    const vb = Math.min(bottom, innerHeight);
    const vl = Math.max(left, 0);
    const vr = Math.min(right, innerWidth);
    return {
      t: frame.t, b: frame.b, l: frame.l, r: frame.r, h: frame.h, w: frame.w,
      visH: vb - vt,
      full: frame.h > 8 && (vb - vt) + 0.5 >= frame.h && frame.t >= -0.5 && frame.b <= innerHeight + 0.5
        && (vr - vl) + 0.5 >= frame.w && frame.l >= -0.5 && frame.r <= innerWidth + 0.5,
    };
  };
  const textFrame = (node) => {
    if (!node) return null;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((item) => item.width > 0.5 && item.height > 0.5);
    if (!rects.length) return box(node);
    const l = Math.min(...rects.map((item) => item.left));
    const t = Math.min(...rects.map((item) => item.top));
    const r = Math.max(...rects.map((item) => item.right));
    const b = Math.max(...rects.map((item) => item.bottom));
    return {l, t, r, b, w: r - l, h: b - t};
  };
  const pad = (node) => {
    if (!node) return null;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    const top = parseFloat(style.borderTopWidth) || 0;
    const right = parseFloat(style.borderRightWidth) || 0;
    const bottom = parseFloat(style.borderBottomWidth) || 0;
    const left = parseFloat(style.borderLeftWidth) || 0;
    return {
      l: rect.left + left, t: rect.top + top, r: rect.right - right, b: rect.bottom - bottom,
      w: rect.width - left - right, h: rect.height - top - bottom,
    };
  };
  const inside = (inner, outer) => Boolean(
    inner && outer && inner.t >= outer.t - 0.5 && inner.b <= outer.b + 0.5
    && inner.l >= outer.l - 0.5 && inner.r <= outer.r + 0.5 && inner.h > 8
  );
  const mem = document.querySelector("#shared-memory");
  const title = document.querySelector("#shared-title");
  const card = document.querySelector("#shared-memory .memory-card");
  const summary = card ? card.querySelector("dd") : null;
  const row = card ? card.querySelector("div") : null;
  const svg = document.querySelector("#plaza-game .pg-map");
  const map = box(svg);
  const plaza = box(document.querySelector("#plaza-game .pg-card"));
  const mapStyle = svg ? getComputedStyle(svg) : null;
  const memStyle = mem ? getComputedStyle(mem) : null;
  const cardStyle = card ? getComputedStyle(card) : null;
  const memPad = pad(mem);
  const summarySeen = seen(summary, textFrame(summary));
  const titleSeen = seen(title, textFrame(title));
  const rowSeen = seen(row, box(row));
  const cardSeen = seen(card, box(card));
  return {
    vw: innerWidth,
    vh: innerHeight,
    map,
    mapRatio: map && map.h ? map.w / map.h : null,
    viewBox: svg ? svg.getAttribute("viewBox") : "",
    flex: mapStyle ? mapStyle.flex : "",
    aspect: mapStyle ? mapStyle.aspectRatio : "",
    mapInCard: Boolean(map && plaza && map.l >= plaza.l - 0.6 && map.r <= plaza.r + 0.6
      && map.t >= plaza.t - 0.6 && map.b <= plaza.b + 0.6),
    memMax: memStyle ? memStyle.maxHeight : "",
    memPad: memStyle ? memStyle.padding : "",
    memGap: memStyle ? memStyle.gap : "",
    cardPad: cardStyle ? cardStyle.padding : "",
    scrollTop: mem ? mem.scrollTop : null,
    cardCount: document.querySelectorAll("#shared-memory .memory-card").length,
    firstSummary: summary ? summary.textContent : "",
    titleText: title ? title.textContent : "",
    title: titleSeen,
    summary: summarySeen,
    row: rowSeen,
    card: cardSeen,
    titleInRegion: inside(titleSeen, memPad),
    summaryInRegion: inside(summarySeen, memPad),
    rowInRegion: inside(rowSeen, memPad),
    cardInRegion: inside(cardSeen, memPad),
    scrolls: {
      workspace: document.querySelector(".workspace")?.scrollTop ?? null,
      harness: document.querySelector("#harness")?.scrollTop ?? null,
      plaza: document.querySelector("#plaza-game")?.scrollTop ?? null,
    },
    names: [...document.querySelectorAll("#plaza-game .pg-avatar .pg-name")].map((node) => node.textContent),
    badges: [...document.querySelectorAll("#steps .status-legend .badge")].map((node) => node.textContent),
    plazaGame: Boolean(window.PlazaGame && typeof window.PlazaGame.mount === "function" && typeof window.PlazaGame.update === "function"),
    plazaId: Boolean(document.getElementById("plaza-game")),
  };
})()"""


def _start_fake(key: str):
    env = os.environ.copy()
    env["OMNIROUTE_API_KEY"] = key
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [sys.executable, "-u", "-B", str(FAKE), "--port", "0", "--fault", "none", "--seed", "42"],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    try:
        if not selector.select(8):
            raise RuntimeError("fake server silent")
        line = proc.stdout.readline().strip()
        return proc, int(line.rsplit(" ", 1)[1])
    except Exception:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
        raise
    finally:
        selector.close()


def _stop_fake(proc) -> None:
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=3)


def _reset_scroll(browser) -> None:
    browser.evaluate("""(() => {
      for (const node of document.querySelectorAll('.workspace, #harness, #steps, .step-scroll, #plaza-game, #shared-memory')) {
        node.scrollTop = 0;
      }
      window.scrollTo(0, 0);
      return true;
    })()""")


def _action(browser):
    return browser.evaluate("""(() => {
      if (document.querySelector('#reset:disabled')) return '';
      const confirm = document.querySelector('button[data-action=confirm]:enabled');
      if (confirm) return confirm.dataset.owner;
      const advance = document.querySelector('#advance');
      if (advance && !advance.disabled) return 'advance';
      return '';
    })()""")


def _wait_action(browser):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        action = _action(browser)
        if action:
            return action
        time.sleep(0.05)
    raise AssertionError("다음 조작이 나타나지 않았다")


def test_live_p731_summary_visible(tmp_path, monkeypatch):
    """1440×810에서 공용 메모리 제목과 첫 카드 요약이 영역 안에 있다."""
    css = (STATIC / "harness.css").read_text(encoding="utf-8")
    layout = (STATIC / "plaza_layout.css").read_text(encoding="utf-8")
    short = css[css.index("@media (min-width: 800px) and (max-height: 849px)"):]
    assert "padding: var(--gap);" in short
    assert "gap: var(--gap);" in short
    assert "#shared-memory .memory-card" in short
    assert "grid-template-rows: minmax(0, 1fr) 96px;" in layout
    assert "max-height: 96px;" in layout
    assert "grid-template-rows: minmax(0, 1fr) 240px;" in layout
    assert "max-height: 240px;" in layout
    assert "aspect-ratio: 360 / 405" in layout
    assert "flex: 0 1 auto" in layout
    assert "window.PlazaGame = { mount, update };" in (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    assert 'id="plaza-game"' in (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="shared-memory"' in (STATIC / "index.html").read_text(encoding="utf-8")

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    key = "sk-q885" + os.urandom(8).hex()
    proc, port = _start_fake(key)
    monkeypatch.setenv("OMNIROUTE_API_KEY", key)
    monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{port}/v1")
    monkeypatch.setenv("GATEWAY_LLM_MODEL", "plaza-q885")
    monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0")
    try:
        with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
            browser.call(
                "Emulation.setEmulatedMedia",
                features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
            )
            browser.call(
                "Emulation.setDeviceMetricsOverride",
                width=1440, height=900, deviceScaleFactor=1, mobile=False,
            )
            browser.navigate(url)
            browser.evaluate("""(() => {
              const speed = document.querySelector('.pg-speed select');
              speed.value = 'fast';
              speed.dispatchEvent(new Event('change', {bubbles: true}));
              return true;
            })()""")
            browser.press("#setup-toggle", False)
            browser.wait("document.querySelector('#setup-controls') && !document.querySelector('#setup-controls').hidden")
            browser.evaluate(
                "(() => { const node = document.querySelector('#assistant-mode');"
                " node.value = 'live'; node.dispatchEvent(new Event('change', {bubbles: true})); return true; })()"
            )
            browser.wait("Boolean(document.querySelector('#live-banner'))")
            for owner, adapter in (("owner-A", "openai"), ("owner-B", "anthropic"), ("owner-C", "mcp")):
                browser.choose(owner, adapter, False)
                browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
                browser.wait(
                    "Boolean(document.querySelector("
                    + json.dumps(f'.owner-column[data-owner="{owner}"] [data-state=attached]')
                    + "))"
                )
            confirmed = set()
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                action = _wait_action(browser)
                if action == "owner-C" and {"owner-A", "owner-B"} <= confirmed:
                    break
                if action.startswith("owner-"):
                    browser.press(f'button[data-action=confirm][data-owner="{action}"]', False)
                    confirmed.add(action)
                    continue
                assert action == "advance"
                browser.press("#advance", False)
            else:
                raise AssertionError("주인 C 확인 대기에 도달하지 못했다")
            caught = False
            watch = time.monotonic() + 45
            while time.monotonic() < watch:
                text = browser.evaluate(
                    """(() => [...document.querySelectorAll('#plaza-game .pg-bubble tspan')].map((node) => node.textContent).join(' '))()"""
                ) or ""
                if "실제 AI" in text and "제안 일치" in text:
                    caught = True
                    break
                time.sleep(0.05)
            assert caught
            browser.evaluate("""(() => {
              const id = setInterval(() => {}, 1000000);
              for (let i = 1; i <= id; i += 1) clearInterval(i);
              const toggle = document.querySelector('#setup-toggle');
              if (toggle && toggle.getAttribute('aria-expanded') === 'true') toggle.click();
              return true;
            })()""")
            browser.wait("document.querySelector('#setup-controls')?.hidden === true", check_alert=False)
            for width, height in SIZES:
                browser.call(
                    "Emulation.setDeviceMetricsOverride",
                    width=width, height=height, deviceScaleFactor=1, mobile=False,
                )
                for theme in ("dark", "light"):
                    browser.evaluate(
                        "document.documentElement.dataset.theme = "
                        + json.dumps(theme)
                        + "; localStorage.setItem('kg-theme', "
                        + json.dumps(theme)
                        + "); true"
                    )
                    _reset_scroll(browser)
                    measured = browser.evaluate(MEASURE)
                    assert measured["vw"] == width and measured["vh"] == height
                    assert measured["scrolls"] == {"workspace": 0, "harness": 0, "plaza": 0}
                    assert measured["scrollTop"] == 0
                    assert measured["plazaGame"] is True and measured["plazaId"] is True
                    assert measured["badges"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]
                    assert measured["names"] == ["주인 A", "주인 B", "주인 C"]
                    assert measured["viewBox"] == "0 0 360 405"
                    assert measured["flex"] == "0 1 auto"
                    assert measured["aspect"] == "360 / 405"
                    assert measured["mapInCard"] is True
                    assert measured["titleText"] == "하네스 공용 메모리"
                    assert measured["firstSummary"] == "보드게임 관심 있음"
                    assert measured["cardCount"] >= 2
                    assert measured["titleInRegion"] is True and measured["title"]["full"] is True
                    area = measured["map"]
                    assert abs(measured["mapRatio"] - (360 / 405)) < (0.02 if height == 810 else 0.01)
                    if height == 810:
                        assert area["w"] >= MIN_MAP_W and area["h"] >= MIN_MAP_H
                        assert measured["memMax"] == "96px"
                        assert measured["memPad"] == "8px"
                        assert measured["memGap"] == "8px"
                        assert measured["cardPad"] == "8px"
                        assert measured["summaryInRegion"] is True and measured["summary"]["full"] is True
                        assert measured["rowInRegion"] is True and measured["row"]["full"] is True
                    else:
                        assert area["w"] > 200 and area["h"] > 200
                        assert measured["memMax"] == "240px"
                        assert measured["memPad"] == "16px"
                        assert measured["memGap"] == "12px"
                        assert measured["cardPad"] == "16px"
                        assert measured["cardInRegion"] is True and measured["card"]["full"] is True
                        assert measured["summaryInRegion"] is True and measured["summary"]["full"] is True
    finally:
        _stop_fake(proc)


def test_live_p731_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
