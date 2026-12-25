"""LIVE-P693 새로 연 화면의 단계 배지와 처음부터의 비서 선택을 확인한다."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from mesh.scenarios.m9_plaza import NODE_ORDER, verify_nodes
from web.harness.api import RunStore, handle

_JS = Path(__file__).resolve().parents[1] / "static" / "harness.js"
_LIVE = {
    "OMNIROUTE_API_KEY": "q810-inert-credential-000000000001",
    "GATEWAY_LLM_BASE_URL": "http://127.0.0.1:1/v1",
    "GATEWAY_LLM_MODEL": "q810-test-model",
}
_STATE_KEYS = {"attached", "done", "next", "owners", "run_id", "seed", "steps"}
_ROUTES = [
    ("GET", "/plaza/api/state"),
    ("POST", "/plaza/api/attach"),
    ("POST", "/plaza/api/advance"),
    ("POST", "/plaza/api/confirm"),
    ("GET", "/plaza/api/audit"),
    ("POST", "/plaza/api/reset"),
    ("POST", "/plaza/api/run"),
]
_DEMO = {
    1: "allow", 2: "pending", 3: "allow", 4: "allow", 5: "pending", 6: "allow",
    7: "allow", 8: "pending", 9: "allow", 10: "allow", 11: "allow", 12: "allow",
    13: "allow", 14: "allow", 15: "deny", 16: "allow", 17: "deny", 18: "deny", 19: "deny",
}
_BADGE = {
    "allow": ("ok", "✓ 허용"),
    "deny": ("deny", "✕ 거부"),
    "pending": ("info", "ℹ 마침"),
}
_ROW = re.compile(
    r'<li class="step-row[^"]*" data-n="(\d+)"[^>]*>'
    r'.*?<span class="badge" data-status="([^"]+)" data-mark="([^"]+)">([^<]*)</span>(.*?)</li>'
)
_NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
const trace = api.traceFromDecisions(model.presentation);
const html = api.renderHarness({ state: model.state, audit: {}, trace });
const again = api.renderHarness({ state: model.state, audit: {}, trace });
const bare = api.renderHarness({ state: model.state, audit: {}, trace: {} });
const waitingTrace = api.traceFromDecisions(model.waiting.presentation);
const waiting = api.renderHarness({ state: model.waiting.state, audit: {}, trace: waitingTrace });
process.stdout.write(JSON.stringify({ trace, html, again, bare, waiting, waitingTrace }));
"""
_RESET_NODE = r"""
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(model.map((item) => api.resetRequest(item[0], item[1]))));
"""


def drive(store):
    for owner in store.state()["owners"]:
        record = store.attach(owner, "openai")
        assert record["adapter"] == "openai"
    waiting = None
    while not store.state()["done"]:
        response = store.advance()
        if response.get("ok") is not True:
            raise AssertionError(response.get("reason"))
        while response.get("status") == "waiting_confirm":
            if waiting is None:
                waiting = {"state": response["state"], "presentation": store.presentation()}
            step = next(item for item in response["state"]["steps"] if item["status"] == "waiting_confirm")
            response = store.confirm(step["confirm_by"])
            if response.get("ok") is not True:
                raise AssertionError(response.get("reason"))
    return store.state(), store.presentation(), waiting


def rows(html):
    block = re.search(r'<ol class="step-list">(.*?)</ol>', html, re.S)
    assert block
    return {
        int(number): {"status": status, "mark": mark, "text": text, "rest": rest}
        for number, status, mark, text, rest in _ROW.findall(block.group(1))
    }


def wire(value):
    return json.loads(json.dumps(value))


def node_render(state, presentation, waiting):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node가 없다")
    payload = json.dumps({
        "state": state,
        "presentation": wire(presentation),
        "waiting": {"state": waiting["state"], "presentation": wire(waiting["presentation"])},
    }).encode()
    out = subprocess.check_output([node, "-e", _NODE, str(_JS)], input=payload)
    return json.loads(out)


def call(store, method, path, body=b""):
    status, _, data = handle(method, path, body, store)
    return status, data


def test_live_p693_reload_badges(tmp_path):
    """완료 실행의 서버 판정이 새 화면의 배지로 유지된다."""
    js = _JS.read_text(encoding="utf-8")
    assert re.findall(r'\["(GET|POST)", "(/plaza/api/[a-z]+)"\]', js) == _ROUTES
    assert js.count("fetch(") == 1
    assert 'const PRESENTATION_PATH = "/plaza/api/presentation";' in js

    store = RunStore(tmp_path)
    try:
        state, presentation, waiting = drive(store)
        decisions = {int(number): item for number, item in presentation["decisions"].items()}
        assert {number: item["decision"] for number, item in decisions.items()} == _DEMO
        assert waiting is not None
        rendered = node_render(state, presentation, waiting)
    finally:
        store.close()

    assert rendered["html"] == rendered["again"]
    assert set(rendered["trace"]) == {str(number) for number in _DEMO}
    for number, item in decisions.items():
        traced = rendered["trace"][str(number)]
        assert traced["decision"] == item["decision"]
        assert traced["reason"] == item["reason"]
        assert traced["op"] == ""

    painted = rows(rendered["html"])
    assert set(painted) == set(_DEMO)
    for number, decision in _DEMO.items():
        mark, text = _BADGE[decision]
        assert painted[number]["status"] == "done"
        assert painted[number]["mark"] == mark
        assert painted[number]["text"] == text
        if decision == "deny":
            assert decisions[number]["reason"] in painted[number]["rest"]
    for marker in ('id="steps"', 'id="reset"', 'id="assistant-mode"'):
        assert marker in rendered["html"]

    bare = rows(rendered["bare"])
    assert {row["text"] for row in bare.values()} == {"ℹ 마침"}

    waiting_rows = rows(rendered["waiting"])
    waiting_steps = [step for step in waiting["state"]["steps"] if step["status"] == "waiting_confirm"]
    assert waiting_steps
    for step in waiting_steps:
        assert waiting_rows[step["n"]]["text"] == "⏳ 확인 대기"
        assert waiting_rows[step["n"]]["mark"] == "wait"
    assert rendered["waiting"] == node_render(state, presentation, waiting)["waiting"]


def test_live_p693_reset_keeps_mode(tmp_path, monkeypatch):
    """처음부터는 요청한 비서 모드를 유지하고, 쓸 수 없으면 기존 실행을 남긴다."""
    monkeypatch.delenv("HARNESS_ALLOWED_HOSTS", raising=False)
    for name in _LIVE:
        monkeypatch.delenv(name, raising=False)
    replay = RunStore(tmp_path / "replay")
    try:
        initial = replay.state()
        assert set(initial) == _STATE_KEYS
        assert replay.reset() == initial
        assert handle("POST", "/plaza/api/reset", b"", replay)[0] == 200
        assert json.loads(handle("POST", "/plaza/api/reset", b"", replay)[2]) == initial
    finally:
        replay.close()

    for name, value in _LIVE.items():
        monkeypatch.setenv(name, value)
    store = RunStore(tmp_path / "live")
    try:
        status, data = call(store, "POST", "/plaza/api/run", json.dumps({"assistant_mode": "live"}).encode())
        assert status == 200
        assert json.loads(data)["assistant_mode"] == "live"
        status, data = call(store, "POST", "/plaza/api/reset", b"")
        assert status == 200
        body = json.loads(data)
        assert set(body) == _STATE_KEYS
        assert body["done"] is False
        status, data = call(store, "GET", "/plaza/api/state?mode=details")
        assert json.loads(data)["assistant_mode"] == "live"

        status, _ = call(store, "POST", "/plaza/api/reset", json.dumps({"assistant_mode": "replay"}).encode())
        assert status == 200
        status, data = call(store, "GET", "/plaza/api/state?mode=details")
        assert json.loads(data)["assistant_mode"] == "replay"

        status, _ = call(store, "POST", "/plaza/api/run", json.dumps({"assistant_mode": "live", "owners": 3}).encode())
        assert status == 200
        monkeypatch.delenv("OMNIROUTE_API_KEY")
        status, before = call(store, "GET", "/plaza/api/state?mode=details")
        assert status == 200
        generation = store._generation
        status, data = call(store, "POST", "/plaza/api/reset", json.dumps({"assistant_mode": "live"}).encode())
        assert status == 409
        assert json.loads(data) == {"error": "live ai unavailable"}
        status, after = call(store, "GET", "/plaza/api/state?mode=details")
        assert after == before
        assert store._generation == generation
        status, data = call(store, "POST", "/plaza/api/reset", b"")
        assert status == 409
        assert json.loads(data) == {"error": "live ai unavailable"}
        assert call(store, "GET", "/plaza/api/state?mode=details")[1] == before
        status, data = call(store, "POST", "/plaza/api/reset", json.dumps({"assistant_mode": "missing"}).encode())
        assert status == 400
        assert json.loads(data) == {"error": "invalid_input"}
        assert call(store, "GET", "/plaza/api/state?mode=details")[1] == before
        assert store._generation == generation
    finally:
        store.close()

    node = shutil.which("node")
    if node is None:
        pytest.skip("node가 없다")
    payload = json.dumps([["live", 3], ["replay", 2], ["other", 5]]).encode()
    sent = json.loads(subprocess.check_output([node, "-e", _RESET_NODE, str(_JS)], input=payload))
    assert sent == [
        {"assistant_mode": "live", "owners": 3},
        {"assistant_mode": "replay", "owners": 2},
        {"assistant_mode": "replay", "owners": 3},
    ]


def test_live_p693_same_seed_audit_root(tmp_path):
    """시드 42의 재현 실행 두 번은 노드별 감사 루트가 같다."""
    found = []
    for name in ("first", "second"):
        store = RunStore(tmp_path / name)
        try:
            state, _, _ = drive(store)
            assert state["seed"] == 42 and state["done"] is True
            checked = verify_nodes(store._run.audit_dir())
            assert checked["ok"] is True
            assert store.verify()["pin"] == {"owners": 3, "matches": True}
            found.append({node: checked["nodes"][node]["audit_root"] for node in NODE_ORDER})
        finally:
            store.close()
    assert found[0] == found[1]
    assert set(found[0]) == set(NODE_ORDER)


def test_live_p693_browser_reload(tmp_path, monkeypatch):
    """브라우저에서 새로 연 배지와 처음부터 뒤의 비서 선택이 유지된다."""
    from scripts.harness_browser_smoke import Chromium, find_chromium, run_flow, serve

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    monkeypatch.delenv("HARNESS_ALLOWED_HOSTS", raising=False)
    for name, value in _LIVE.items():
        monkeypatch.setenv(name, value)

    badge_text = "[...document.querySelectorAll('.step-list .badge')].map((badge) => badge.textContent).join('\\n')"
    fresh = (
        "document.querySelector('#assistant-mode').value === 'live' && "
        "!document.querySelector('#reset').disabled && "
        "document.querySelectorAll('.step-list .badge[data-status=blocked]').length === 19"
    )
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        run_flow(browser, url)
        before = browser.evaluate(badge_text)
        assert "✓ 허용" in before and "✕ 거부" in before and "ℹ 마침" in before
        browser.navigate(url)
        browser.wait(f"({badge_text}) === {json.dumps(before)}")
        assert browser.evaluate("document.querySelector('#assistant-mode').value") == "replay"
        assert browser.evaluate("['steps','reset','assistant-mode'].every((id) => document.getElementById(id))") is True

        browser.evaluate("""(() => {
            const select = document.querySelector('#assistant-mode');
            select.value = 'live';
            select.dispatchEvent(new Event('change', {bubbles: true}));
            return true;
        })()""")
        browser.wait(fresh)
        browser.navigate(url)
        browser.wait(fresh)

        browser.evaluate("""(() => {
            const orig = window.fetch.bind(window);
            window.__q847Reset = 0;
            window.fetch = (url, options) => {
                if (String(url).endsWith('/plaza/api/reset')) window.__q847Reset += 1;
                return orig(url, options);
            };
            return true;
        })()""")
        browser.press("#reset", False)
        browser.wait(f"window.__q847Reset === 1 && {fresh}")
        monkeypatch.delenv("OMNIROUTE_API_KEY")
        browser.press("#reset", False)
        browser.wait(
            "window.__q847Reset === 2 && "
            "document.body.textContent.includes('키가 없어 실제 AI를 쓸 수 없다.') && " + fresh,
            check_alert=False,
        )
