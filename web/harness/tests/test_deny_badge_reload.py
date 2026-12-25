"""LIVE-P698 새로고침 뒤 거부 단계 배지를 확인한다."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from web.harness.api import RunStore

_LOGIC = Path(__file__).resolve().parents[1] / "static" / "plaza_game_logic.js"
_ADAPTERS = ("openai", "anthropic", "mcp")
_DENY = {
    15: "missing_owner_signature",
    17: "no_write_down",
    18: "no_write_down",
    19: "not_owner",
}
_NODE = r"""
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
const once = logic.recordedBadges(model.decisions);
const twice = logic.recordedBadges(JSON.parse(JSON.stringify(model.decisions)));
assert.deepEqual(once, twice);
assert.deepEqual(once, model.expect);
assert.deepEqual(logic.recordedBadges(model.wired), model.wiredExpect);
assert.deepEqual(logic.recordedBadges(null), []);
process.stdout.write("ok");
"""


def drive(store):
    owners = store.state()["owners"]
    for owner, adapter in zip(owners, _ADAPTERS, strict=True):
        assert store.attach(owner, adapter)["adapter"] == adapter
    while not store.state()["done"]:
        response = store.advance()
        if response.get("ok") is not True:
            raise AssertionError(response.get("reason"))
        while response.get("status") == "waiting_confirm":
            step = next(item for item in response["state"]["steps"] if item["status"] == "waiting_confirm")
            response = store.confirm(step["confirm_by"])
            if response.get("ok") is not True:
                raise AssertionError(response.get("reason"))
    return store.state(), store.presentation(), store.verify()


def test_live_p698_recorded_badges():
    """deny 판정은 ✕ 거부 배지로 두 번 계산해도 같다."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node가 없다")
    decisions = {
        "1": {"decision": "allow", "reason": "ok"},
        "2": {"decision": "pending", "reason": "pending_owner_approval"},
        "15": {"decision": "deny", "reason": "missing_owner_signature"},
        "17": {"decision": "deny", "reason": "no_write_down"},
        "x": {"decision": "deny", "reason": "not_owner"},
        "18": {"decision": "deny", "reason": "BAD"},
        "19": {"decision": "nope", "reason": "not_owner"},
    }
    expect = [
        {"n": "1", "decision": "allow", "mark": "ok", "text": "✓ 허용", "reason": ""},
        {"n": "15", "decision": "deny", "mark": "deny", "text": "✕ 거부", "reason": "missing_owner_signature"},
        {"n": "17", "decision": "deny", "mark": "deny", "text": "✕ 거부", "reason": "no_write_down"},
        {"n": "18", "decision": "deny", "mark": "deny", "text": "✕ 거부", "reason": ""},
    ]
    wired = json.loads(json.dumps({15: {"decision": "deny", "reason": "missing_owner_signature"}}))
    payload = json.dumps({
        "decisions": decisions,
        "expect": expect,
        "wired": wired,
        "wiredExpect": [{
            "n": "15", "decision": "deny", "mark": "deny", "text": "✕ 거부",
            "reason": "missing_owner_signature",
        }],
    }).encode()
    out = subprocess.check_output([node, "-e", _NODE, str(_LOGIC)], input=payload)
    assert out == b"ok"


def test_live_p698_same_seed_audit_root(tmp_path):
    """시드 42의 재현 실행 두 번은 노드별 감사 루트가 같다."""
    from mesh.scenarios.m9_plaza import NODE_ORDER, verify_nodes

    found = []
    for name in ("first", "second"):
        store = RunStore(tmp_path / name)
        try:
            state, presentation, verified = drive(store)
            assert state["seed"] == 42 and state["done"] is True
            decisions = {int(number): item for number, item in presentation["decisions"].items()}
            assert {number: item["reason"] for number, item in decisions.items() if item["decision"] == "deny"} == _DENY
            checked = verify_nodes(store._run.audit_dir())
            assert checked["ok"] is True
            assert verified["pin"] == {"owners": 3, "matches": True}
            found.append({node: checked["nodes"][node]["audit_root"] for node in NODE_ORDER})
        finally:
            store.close()
    assert found[0] == found[1]
    assert set(found[0]) == set(NODE_ORDER)


def test_live_p698_browser_reload(tmp_path):
    """같은 주소를 다시 열면 거부 단계 배지가 ✕ 거부로 남는다."""
    from scripts.harness_browser_smoke import Chromium, find_chromium, run_flow, serve

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    wanted = {
        "1": ("✓ 허용", "ok", "done", ""),
        "2": ("⏳ 확인 대기", "wait", "done", ""),
        "15": ("✕ 거부", "deny", "done", "missing_owner_signature"),
        "17": ("✕ 거부", "deny", "done", "no_write_down"),
        "18": ("✕ 거부", "deny", "done", "no_write_down"),
        "19": ("✕ 거부", "deny", "done", "not_owner"),
    }
    script = """(() => {
      const wanted = %s;
      const rows = {};
      for (const n of Object.keys(wanted)) {
        const item = document.querySelector('#steps li[data-n="' + n + '"]');
        const badge = item && item.querySelector('.badge');
        const reason = item && item.querySelector('.reason-code');
        rows[n] = [
          badge ? badge.textContent : '',
          badge ? badge.getAttribute('data-mark') : '',
          badge ? badge.getAttribute('data-status') : '',
          reason ? reason.textContent : '',
        ];
      }
      return {
        rows,
        steps: Boolean(document.getElementById('steps')),
        plaza: Boolean(document.getElementById('plaza-game')),
        game: Boolean(window.PlazaGame && window.PlazaGame.mount && window.PlazaGame.update),
      };
    })()""" % json.dumps(wanted)
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        run_flow(browser, url)
        before = browser.evaluate(script)
        assert before["rows"] == {key: list(value) for key, value in wanted.items()}
        assert before["steps"] is True and before["plaza"] is True and before["game"] is True
        browser.navigate(url)
        browser.wait("""(() => {
          const badge = document.querySelector('#steps li[data-n="15"] .badge');
          return Boolean(badge && badge.textContent === '✕ 거부' && badge.getAttribute('data-mark') === 'deny');
        })()""")
        after = browser.evaluate(script)
        assert after == before
        assert "ℹ 마침" not in {after["rows"][n][0] for n in ("15", "17", "18", "19")}
