"""(속성 ID 없음) LIVE-P711 실제 AI 광장의 아바타·말풍선·시도 횟수와 시드 42 감사 루트를 확인한다."""

import json
import os
import selectors
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"
FAKE = ROOT / "scripts" / "fake_openai_server.py"
SIZES = ((1440, 900), (1920, 1080))

MEASURE = r"""(() => {
  const box = (node) => {
    if (!node || node.hidden) return null;
    const rect = node.getBoundingClientRect();
    return {l: rect.left, t: rect.top, r: rect.right, b: rect.bottom, w: rect.width, h: rect.height};
  };
  const clips = (style) => /(auto|hidden|scroll|clip)/.test(style.overflow + style.overflowY + style.overflowX);
  const full = (node) => {
    const raw = box(node);
    if (!raw || raw.w < 1 || raw.h < 1) return false;
    let top = raw.t, bottom = raw.b, left = raw.l, right = raw.r;
    let parent = node.parentElement;
    while (parent) {
      const style = getComputedStyle(parent);
      if (clips(style)) {
        const frame = parent.getBoundingClientRect();
        top = Math.max(top, frame.top);
        bottom = Math.min(bottom, frame.bottom);
        left = Math.max(left, frame.left);
        right = Math.min(right, frame.right);
      }
      parent = parent.parentElement;
    }
    const vt = Math.max(top, 0), vb = Math.min(bottom, innerHeight);
    const vl = Math.max(left, 0), vr = Math.min(right, innerWidth);
    return vr - vl + 0.6 >= raw.w && vb - vt + 0.6 >= raw.h
      && raw.t >= -0.5 && raw.b <= innerHeight + 0.5
      && raw.l >= -0.5 && raw.r <= innerWidth + 0.5;
  };
  const card = document.querySelector("#plaza-game .pg-card");
  const inCard = (node) => {
    const item = box(node), frame = box(card);
    if (!item || !frame) return false;
    return item.l >= frame.l - 0.6 && item.r <= frame.r + 0.6
      && item.t >= frame.t - 0.6 && item.b <= frame.b + 0.6;
  };
  const svg = document.querySelector("#plaza-game .pg-map");
  const userBox = (node) => {
    if (!node || !svg || !svg.getScreenCTM()) return null;
    const local = node.getBBox();
    const ctm = node.getScreenCTM();
    const inverse = svg.getScreenCTM().inverse();
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const [x, y] of [
      [local.x, local.y], [local.x + local.width, local.y],
      [local.x, local.y + local.height], [local.x + local.width, local.y + local.height],
    ]) {
      const point = svg.createSVGPoint();
      point.x = x;
      point.y = y;
      const mapped = point.matrixTransform(ctm).matrixTransform(inverse);
      minX = Math.min(minX, mapped.x);
      minY = Math.min(minY, mapped.y);
      maxX = Math.max(maxX, mapped.x);
      maxY = Math.max(maxY, mapped.y);
    }
    return {minX, minY, maxX, maxY};
  };
  const insideView = (bounds) => Boolean(
    bounds && bounds.minX >= -0.6 && bounds.minY >= -0.6 && bounds.maxX <= 360.6 && bounds.maxY <= 405.6
  );
  const bubble = document.querySelector("#plaza-game .pg-bubble");
  const body = bubble ? bubble.querySelector("rect") : null;
  const tail = bubble ? bubble.querySelector("path") : null;
  const label = bubble ? bubble.querySelector("text") : null;
  const bodyBox = userBox(body);
  const tailBox = userBox(tail);
  const labelBox = userBox(label);
  const proposal = document.querySelector("#plaza-game .pg-live-proposal");
  return {
    vw: innerWidth,
    vh: innerHeight,
    scrolls: {
      workspace: document.querySelector(".workspace")?.scrollTop ?? null,
      harness: document.querySelector("#harness")?.scrollTop ?? null,
      plaza: document.querySelector("#plaza-game")?.scrollTop ?? null,
    },
    avatars: [...document.querySelectorAll("#plaza-game .pg-avatar")].map((node) => ({
      name: node.querySelector(".pg-name")?.textContent || "",
      full: full(node),
      inCard: inCard(node),
      view: insideView(userBox(node)),
    })),
    bubbleFull: full(bubble),
    bubbleInCard: inCard(bubble),
    bubbleView: insideView(userBox(bubble)),
    tailClear: Boolean(bodyBox && tailBox && tailBox.minY + 0.4 >= bodyBox.maxY),
    textInside: Boolean(
      bodyBox && labelBox && labelBox.minY >= bodyBox.minY - 0.6 && labelBox.maxY <= bodyBox.maxY + 0.6
      && labelBox.minX >= bodyBox.minX - 0.6 && labelBox.maxX <= bodyBox.maxX + 0.6
    ),
    bubbleText: [...document.querySelectorAll("#plaza-game .pg-bubble tspan")].map((node) => node.textContent),
    proposalFull: full(proposal),
    proposalInCard: inCard(proposal),
    proposalText: proposal ? proposal.textContent : "",
    plazaGame: Boolean(window.PlazaGame && typeof window.PlazaGame.mount === "function" && typeof window.PlazaGame.update === "function"),
    plazaId: Boolean(document.getElementById("plaza-game")),
    badges: [...document.querySelectorAll("#steps .status-legend .badge")].map((node) => node.textContent),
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
      for (const node of document.querySelectorAll('.workspace, #harness, #plaza-game')) node.scrollTop = 0;
      window.scrollTo(0, 0);
      return true;
    })()""")


def test_live_p711_boxes(tmp_path, monkeypatch):
    """시드 42 실제 AI 1단계에서 아바타, 말풍선, 시도 횟수 줄이 카드와 뷰포트 안에 남는다."""
    layout = (STATIC / "plaza_layout.css").read_text(encoding="utf-8")
    plaza = (STATIC / "plaza_game.css").read_text(encoding="utf-8")
    lines = plaza.splitlines()
    assert lines[0] == '@import url("avatars.css");'
    assert lines[1] == ".pg-card {"
    assert "@media (min-width: 800px)" in layout
    assert "grid-column: 2" in layout
    assert "aspect-ratio: 360 / 405" in layout
    assert "#plaza-game .pg-detail" in layout and "flex: 0 0 auto" in layout
    assert "#harness > #live-banner" in layout
    assert "scaleY(0.9565)" in plaza
    assert "window.PlazaGame = { mount, update };" in (STATIC / "plaza_game.js").read_text(encoding="utf-8")

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    key = "sk-q865" + os.urandom(8).hex()
    proc, port = _start_fake(key)
    monkeypatch.setenv("OMNIROUTE_API_KEY", key)
    monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{port}/v1")
    monkeypatch.setenv("GATEWAY_LLM_MODEL", "plaza-q865")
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
            browser.wait("Boolean(window.PlazaGame)")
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
            browser.press("#advance", False)
            browser.wait("document.querySelector('#plaza-game .pg-progress')?.textContent === '1단계'")
            browser.wait(
                "document.querySelector('#plaza-game .pg-bubble')?.getAttribute('visibility') === 'visible'",
                check_alert=False,
            )
            count = browser.evaluate(
                """fetch('/plaza/api/state').then((response) => response.json()).then((state) => {
                  const step = (state.steps || []).find((item) => item.n === 1);
                  return step && step.live_ai_attempts ? step.live_ai_attempts.count : null;
                })""",
                await_promise=True,
            )
            assert isinstance(count, int) and count > 0
            expected = f"실제 AI · {count}회"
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
                    assert measured["plazaGame"] is True and measured["plazaId"] is True
                    assert measured["badges"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]
                    assert [item["name"] for item in measured["avatars"]] == ["주인 A", "주인 B", "주인 C"]
                    for avatar in measured["avatars"]:
                        assert avatar["full"] and avatar["inCard"] and avatar["view"]
                    assert measured["bubbleFull"] and measured["bubbleInCard"] and measured["bubbleView"]
                    assert measured["tailClear"] and measured["textInside"]
                    assert expected in measured["bubbleText"]
                    assert measured["proposalFull"] and measured["proposalInCard"]
                    assert measured["proposalText"].startswith(expected)
    finally:
        _stop_fake(proc)


def test_live_p711_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
