"""(속성 ID 없음) LIVE-P720 1920 광장 지도 비율과 시드 42 감사 루트를 확인한다."""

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
SIZES = ((1440, 900), (1920, 1080))

MEASURE = r"""(() => {
  const box = (node) => {
    if (!node) return null;
    const rect = node.getBoundingClientRect();
    return {l: rect.left, t: rect.top, r: rect.right, b: rect.bottom, w: rect.width, h: rect.height};
  };
  const svg = document.querySelector("#plaza-game .pg-map");
  const userBox = (node) => {
    if (!node || !svg || !svg.getScreenCTM() || !node.getScreenCTM()) return null;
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
  const area = (a, b) => {
    if (!a || !b) return null;
    const w = Math.max(0, Math.min(a.maxX, b.maxX) - Math.max(a.minX, b.minX));
    const h = Math.max(0, Math.min(a.maxY, b.maxY) - Math.max(a.minY, b.minY));
    return w * h;
  };
  const screenArea = (a, b) => {
    if (!a || !b) return null;
    const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l));
    const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
    return w * h;
  };
  const inside = (bounds) => Boolean(
    bounds && bounds.minX >= -0.6 && bounds.minY >= -0.6 && bounds.maxX <= 360.6 && bounds.maxY <= 405.6
  );
  const card = document.querySelector("#plaza-game .pg-card");
  const cardBox = box(card);
  const inCard = (item) => Boolean(
    item && cardBox && item.l >= cardBox.l - 0.6 && item.r <= cardBox.r + 0.6
    && item.t >= cardBox.t - 0.6 && item.b <= cardBox.b + 0.6
  );
  const bubble = document.querySelector("#plaza-game .pg-bubble");
  const body = bubble ? bubble.querySelector("rect") : null;
  const tail = bubble ? bubble.querySelector("path") : null;
  const bodyUser = userBox(body);
  const tailUser = userBox(tail);
  const bodyScreen = box(body);
  const tailScreen = box(tail);
  const unionUser = (bodyUser && tailUser) ? {
    minX: Math.min(bodyUser.minX, tailUser.minX),
    minY: Math.min(bodyUser.minY, tailUser.minY),
    maxX: Math.max(bodyUser.maxX, tailUser.maxX),
    maxY: Math.max(bodyUser.maxY, tailUser.maxY),
  } : null;
  const names = [...document.querySelectorAll("#plaza-game .pg-avatar")].map((node) => {
    const plate = node.querySelector(".pg-nameplate");
    return {
      name: node.querySelector(".pg-name")?.textContent || "",
      avatarUser: userBox(node),
      plateUser: userBox(plate),
      avatarScreen: box(node),
      plateScreen: box(plate),
      inCard: inCard(box(node)),
    };
  });
  const map = box(svg);
  return {
    vw: innerWidth,
    vh: innerHeight,
    progress: document.querySelector("#plaza-game .pg-progress")?.textContent || "",
    event: document.querySelector("#plaza-game .pg-event")?.textContent || "",
    proposal: document.querySelector("#plaza-game .pg-live-proposal")?.textContent || "",
    proposalHidden: Boolean(document.querySelector("#plaza-game .pg-live-proposal")?.hidden),
    bubbleVisible: bubble?.getAttribute("visibility") || "",
    bubbleText: [...document.querySelectorAll("#plaza-game .pg-bubble tspan")].map((node) => node.textContent),
    bodyUser, tailUser, bodyScreen, tailScreen,
    bubbleInCard: inCard(bodyScreen) && inCard(tailScreen),
    bubbleView: inside(bodyUser) && inside(tailUser) && inside(unionUser),
    tailClear: Boolean(bodyUser && tailUser && tailUser.minY + 0.4 >= bodyUser.maxY),
    mapRatio: map && map.h ? map.w / map.h : null,
    map,
    card: cardBox,
    viewBox: svg?.getAttribute("viewBox") || "",
    names,
    overlapUser: names.map((item) => ({
      name: item.name,
      plate: area(unionUser, item.plateUser),
      avatar: area(unionUser, item.avatarUser),
    })),
    overlapScreen: names.map((item) => ({
      name: item.name,
      plate: screenArea(bodyScreen, item.plateScreen) + screenArea(tailScreen, item.plateScreen),
      avatar: screenArea(bodyScreen, item.avatarScreen) + screenArea(tailScreen, item.avatarScreen),
    })),
    plazaGame: Boolean(window.PlazaGame && typeof window.PlazaGame.mount === "function" && typeof window.PlazaGame.update === "function"),
    plazaId: Boolean(document.getElementById("plaza-game")),
    badges: [...document.querySelectorAll("#steps .status-legend .badge")].map((node) => node.textContent),
    scrolls: {
      workspace: document.querySelector(".workspace")?.scrollTop ?? null,
      harness: document.querySelector("#harness")?.scrollTop ?? null,
      plaza: document.querySelector("#plaza-game")?.scrollTop ?? null,
    },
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


def _map_rule(layout: str) -> str:
    start = layout.index("#plaza-game .pg-map {")
    return layout[start:layout.index("}", start)]


def test_live_p720_map_ratio(tmp_path, monkeypatch):
    """주인 C 확인 대기에서 1440과 1920 지도 상자 비율은 360:405이다."""
    layout = (STATIC / "plaza_layout.css").read_text(encoding="utf-8")
    plaza = (STATIC / "plaza_game.css").read_text(encoding="utf-8")
    lines = plaza.splitlines()
    rule = _map_rule(layout)
    assert lines[0] == '@import url("avatars.css");'
    assert "scaleY(0.9565)" in plaza
    assert "@media (min-width: 800px)" in layout
    assert "grid-column: 2" in layout
    assert "min-width: 800px" in layout
    assert "flex: 0 1 auto" in rule
    assert "margin-bottom: auto" in rule
    assert "aspect-ratio: 360 / 405" in rule
    assert "window.PlazaGame = { mount, update };" in (STATIC / "plaza_game.js").read_text(encoding="utf-8")

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    key = "sk-q874" + os.urandom(8).hex()
    proc, port = _start_fake(key)
    monkeypatch.setenv("OMNIROUTE_API_KEY", key)
    monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{port}/v1")
    monkeypatch.setenv("GATEWAY_LLM_MODEL", "plaza-q874")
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
            _reset_scroll(browser)
            idle = browser.evaluate(MEASURE)
            assert idle["event"] == "기록 없음"
            assert idle["proposalHidden"] is True
            assert "1회" not in idle["event"] and "1회" not in idle["proposal"]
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
            _reset_scroll(browser)
            caught = None
            watch = time.monotonic() + 45
            while time.monotonic() < watch:
                measured = browser.evaluate(MEASURE)
                text = " ".join(measured["bubbleText"])
                if (
                    measured["bubbleVisible"] == "visible"
                    and measured["progress"] in {"7단계", "8단계"}
                    and "실제 AI" in text
                    and "제안 일치" in text
                ):
                    caught = measured
                    break
                time.sleep(0.05)
            assert caught is not None
            browser.evaluate("""(() => {
              const id = setInterval(() => {}, 1000000);
              for (let i = 1; i <= id; i += 1) clearInterval(i);
              return true;
            })()""")
            state = browser.evaluate(
                """fetch('/plaza/api/state').then((response) => response.json())""",
                await_promise=True,
            )
            step_number = int(caught["progress"].replace("단계", ""))
            step = next(item for item in state["steps"] if item["n"] == step_number)
            count = step["live_ai_attempts"]["count"]
            expected = f"실제 AI · {count}회"
            assert isinstance(count, int) and count > 0
            waiting = next(item for item in state["steps"] if item["status"] == "waiting_confirm")
            assert waiting["confirm_by"] == "owner-C"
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
                    assert [item["name"] for item in measured["names"]] == ["주인 A", "주인 B", "주인 C"]
                    assert expected in measured["bubbleText"]
                    assert measured["proposal"].startswith(expected)
                    assert measured["bubbleInCard"] and measured["bubbleView"] and measured["tailClear"]
                    for item in measured["names"]:
                        assert item["inCard"]
                    for item in measured["overlapUser"] + measured["overlapScreen"]:
                        assert item["plate"] <= 0.5
                        assert item["avatar"] <= 0.5
                    frame = measured["card"]
                    area = measured["map"]
                    assert area["l"] >= frame["l"] - 0.6 and area["r"] <= frame["r"] + 0.6
                    assert area["t"] >= frame["t"] - 0.6 and area["b"] <= frame["b"] + 0.6
                    assert measured["viewBox"] == "0 0 360 405"
                    assert abs(measured["mapRatio"] - (360 / 405)) < 0.01
    finally:
        _stop_fake(proc)


def test_live_p720_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
