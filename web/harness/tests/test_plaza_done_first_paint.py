"""(속성 ID 없음) LIVE-P741 끝난 실행의 첫 그리기 단계와 시드 42 감사 루트를 확인한다."""

import json
import time
import urllib.request
from pathlib import Path

import pytest

from scripts.harness_browser_smoke import Chromium, find_chromium, serve


ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "scripts"

TRACE = r"""
(() => {
  window.__q896 = [];
  const snap = () => {
    const progress = document.querySelector("#plaza-game .pg-progress")?.textContent || "";
    const event = document.querySelector("#plaza-game .pg-event")?.textContent || "";
    const badge = document.querySelector("#plaza-game .pg-badge")?.textContent || "";
    const bubble = document.querySelector("#plaza-game .pg-bubble");
    const bubbleVis = bubble ? bubble.getAttribute("visibility") || "" : "";
    const waiting = document.querySelector("#plaza-game .pg-waiting");
    const waitText = waiting && !waiting.hidden ? waiting.textContent.trim() : "";
    const count = document.querySelector("#plaza-game .pg-count")?.textContent || "";
    const key = [progress, event, badge, bubbleVis, waitText, count].join("|");
    const last = window.__q896[window.__q896.length - 1];
    if (last && last.key === key) return;
    window.__q896.push({ t: Math.round(performance.now()), key, progress, event, badge, bubbleVis, waitText, count });
  };
  const arm = () => {
    new MutationObserver(snap).observe(document.documentElement, {
      subtree: true, childList: true, characterData: true, attributes: true,
    });
    snap();
  };
  if (document.documentElement) arm();
  document.addEventListener("DOMContentLoaded", arm);
})();
"""


def _api(base, method, path, body=None):
    origin = base.split("/plaza/")[0]
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(origin + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def _drive(base):
    state = _api(base, "GET", "/plaza/api/state")
    for owner in state["owners"]:
        _api(base, "POST", "/plaza/api/attach", {"owner": owner, "adapter": "anthropic"})
    for _ in range(80):
        state = _api(base, "GET", "/plaza/api/state")
        if state["done"] is True:
            return state
        waiting = next((step for step in state["steps"] if step["status"] == "waiting_confirm"), None)
        if waiting:
            _api(base, "POST", "/plaza/api/confirm", {"owner": waiting["confirm_by"]})
        else:
            _api(base, "POST", "/plaza/api/advance", {})
    raise AssertionError("19단계 완료에 도달하지 못했다")


def _arm(browser):
    browser.call("Page.enable")
    browser.call("Page.addScriptToEvaluateOnNewDocument", source=TRACE)
    browser.call(
        "Emulation.setDeviceMetricsOverride",
        width=1440, height=900, deviceScaleFactor=1, mobile=False,
    )


def _wait_trace(browser):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        trace = browser.evaluate("window.__q896 || []")
        if any(row.get("progress") == "19단계" for row in trace):
            return trace
        time.sleep(0.05)
    return browser.evaluate("window.__q896 || []")


def _assert_last_step(trace):
    steps = [row["progress"] for row in trace if row.get("progress")]
    assert steps == ["19단계"] or set(steps) == {"19단계"}
    assert steps[0] == "19단계"
    first = next(row for row in trace if row["progress"] == "19단계")
    assert first["t"] < 8000
    last = trace[-1]
    assert last["progress"] == "19단계"
    assert last["badge"] == "✕ 거부"
    assert last["event"] == "주인이 아니라 거부"
    assert last["bubbleVis"] == "hidden"
    assert last["count"] == "4건"
    assert last["waitText"] == ""


def test_live_p741_done_refresh_starts_at_last_step(tmp_path):
    """완료된 시드 42 실행을 새로 열고 새로고침하면 첫 단계 문구는 19단계이다."""
    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        state = _drive(url)
        assert state["seed"] == 42 and state["done"] is True
        assert len(state["steps"]) == 19
        assert all(step["status"] == "done" for step in state["steps"])
        _arm(browser)
        browser.navigate(url)
        _assert_last_step(_wait_trace(browser))
        browser.call("Page.reload")
        browser.wait("Boolean(document.querySelector('#plaza-game .pg-map'))")
        _assert_last_step(_wait_trace(browser))
        contract = browser.evaluate(
            """(() => ({
              id: Boolean(document.getElementById("plaza-game")),
              mount: typeof window.PlazaGame.mount,
              update: typeof window.PlazaGame.update,
              names: [...document.querySelectorAll("#plaza-game .pg-name")].map((node) => node.textContent),
              badges: [...document.querySelectorAll(".status-legend .badge")].map((node) => node.textContent),
            }))()"""
        )
        assert contract["id"] is True
        assert contract["mount"] == "function" and contract["update"] == "function"
        assert contract["names"] == ["주인 A", "주인 B", "주인 C"]
        assert contract["badges"] == ["✓ 허용", "ℹ 준비", "⏳ 확인 대기", "ℹ 막힘"]


def test_live_p741_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
