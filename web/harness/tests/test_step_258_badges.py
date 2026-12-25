"""LIVE-P703 2·5·8단계 배지를 공개 판정으로 확인한다."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from web.harness.api import RunStore
from web.harness.tests.test_ui import _attached_three, _model, _state

_JS = Path(__file__).resolve().parents[1] / "static" / "harness.js"
_ADAPTERS = ("openai", "anthropic", "mcp")
_PENDING = {2: "pending_owner_approval", 5: "pending_owner_approval", 8: "pending_owner_approval"}
_NODE = r"""
const assert = require("node:assert/strict");
const api = require(process.argv[1]);
const model = JSON.parse(require("fs").readFileSync(0, "utf8"));
const trace = api.traceFromDecisions(model.decisions);
const twice = api.traceFromDecisions(JSON.parse(JSON.stringify(model.decisions)));
assert.deepEqual(trace, model.trace);
assert.deepEqual(twice, trace);
for (const row of model.badges) {
  assert.deepEqual(api.badgeView(row.status, row.verdict), row.expect);
}
assert.deepEqual(api.traceFromDecisions(null), {});
assert.deepEqual(api.traceFromDecisions([]), {});
assert.deepEqual(api.traceFromDecisions(model.wired), {});
const markup = api.renderHarness(model.render);
for (const n of ["2", "5", "8"]) {
  const line = markup.split("\n").find((item) => item.includes('data-n="' + n + '"'));
  assert.ok(line);
  assert.ok(line.includes('data-status="done" data-mark="wait">⏳ 확인 대기'));
  assert.equal(line.includes("ℹ 마침"), false);
}
const plain = markup.split("\n").find((item) => item.includes('data-n="4"'));
assert.ok(plain.includes('data-status="done" data-mark="info">ℹ 마침'));
const allow = markup.split("\n").find((item) => item.includes('data-n="1"'));
assert.ok(allow.includes('data-mark="ok">✓ 허용'));
const deny = markup.split("\n").find((item) => item.includes('data-n="15"'));
assert.ok(deny.includes('data-mark="deny">✕ 거부'));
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


def test_live_p703_badge_view():
    """pending 완료는 ⏳ 확인 대기이고, 판정이 없는 완료는 ℹ 마침이다."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node가 없다")
    decisions = {
        "1": {"decision": "allow", "reason": "ok", "op": "private.write"},
        "2": {"decision": "pending", "reason": "pending_owner_approval", "op": "declassify.request"},
        "5": {"decision": "pending", "reason": "pending_owner_approval"},
        "8": {"decision": "pending", "reason": "pending_owner_approval"},
        "15": {"decision": "deny", "reason": "missing_owner_signature"},
        "00": {"decision": "pending", "reason": "pending_owner_approval"},
        "x": {"decision": "deny", "reason": "not_owner"},
        "19": {"decision": "nope", "reason": "not_owner"},
        "18": {"decision": "deny", "reason": "BAD"},
    }
    trace = {
        "1": {"decision": "allow", "reason": "ok", "op": "private.write"},
        "2": {"decision": "pending", "reason": "pending_owner_approval", "op": "declassify.request"},
        "5": {"decision": "pending", "reason": "pending_owner_approval", "op": ""},
        "8": {"decision": "pending", "reason": "pending_owner_approval", "op": ""},
        "15": {"decision": "deny", "reason": "missing_owner_signature", "op": ""},
        "0": {"decision": "pending", "reason": "pending_owner_approval", "op": ""},
        "18": {"decision": "deny", "reason": "", "op": ""},
    }
    badges = [
        {"status": "done", "verdict": {"decision": "pending", "reason": "pending_owner_approval"},
         "expect": {"status": "done", "mark": "wait", "text": "⏳ 확인 대기"}},
        {"status": "done", "verdict": {"decision": "allow", "reason": "ok"},
         "expect": {"status": "done", "mark": "ok", "text": "✓ 허용"}},
        {"status": "done", "verdict": {"decision": "deny", "reason": "not_owner"},
         "expect": {"status": "done", "mark": "deny", "text": "✕ 거부"}},
        {"status": "done", "verdict": None,
         "expect": {"status": "done", "mark": "info", "text": "ℹ 마침"}},
        {"status": "waiting_confirm", "verdict": {"decision": "pending", "reason": "pending_owner_approval"},
         "expect": {"status": "waiting_confirm", "mark": "wait", "text": "⏳ 확인 대기"}},
    ]
    steps = _state(0, False, {}, None)["steps"]
    render = _model(_state(len(steps), False, _attached_three(), None))
    render["trace"] = {key: value for key, value in trace.items() if key in {"1", "2", "5", "8", "15"}}
    payload = json.dumps({
        "decisions": decisions,
        "trace": trace,
        "badges": badges,
        "wired": {"step": {"decision": "pending", "reason": "pending_owner_approval"}},
        "render": render,
    }, ensure_ascii=False).encode()
    out = subprocess.check_output([node, "-e", _NODE, str(_JS)], input=payload)
    assert out == b"ok"


def test_live_p703_same_seed_audit_root(tmp_path):
    """시드 42의 두 실행은 2·5·8 공개 판정과 노드별 감사 루트가 같다."""
    from mesh.scenarios.m9_plaza import NODE_ORDER, verify_nodes

    found = []
    seen = []
    for name in ("first", "second"):
        store = RunStore(tmp_path / name)
        try:
            state, presentation, verified = drive(store)
            assert state["seed"] == 42 and state["done"] is True
            decisions = {int(number): item for number, item in presentation["decisions"].items()}
            public = {number: (item["decision"], item["reason"]) for number, item in decisions.items() if number in _PENDING}
            assert public == {number: ("pending", reason) for number, reason in _PENDING.items()}
            checked = verify_nodes(store._run.audit_dir())
            assert checked["ok"] is True
            assert verified["pin"] == {"owners": 3, "matches": True}
            found.append({node: checked["nodes"][node]["audit_root"] for node in NODE_ORDER})
            seen.append(public)
        finally:
            store.close()
    assert found[0] == found[1]
    assert seen[0] == seen[1]
    assert set(found[0]) == set(NODE_ORDER)


def _read_badges(browser):
    return browser.evaluate("""(() => {
      const wanted = ["1", "2", "5", "8", "15"];
      const rows = {};
      for (const n of wanted) {
        const item = document.querySelector('#steps li[data-n="' + n + '"] .badge');
        rows[n] = item ? [item.textContent, item.getAttribute("data-mark"), item.getAttribute("data-status")] : null;
      }
      const texts = [...document.querySelectorAll(".step-list .badge")].map((item) => item.textContent);
      return {
        rows,
        texts,
        steps: Boolean(document.getElementById("steps")),
        plaza: Boolean(document.getElementById("plaza-game")),
        game: Boolean(window.PlazaGame && window.PlazaGame.mount && window.PlazaGame.update),
      };
    })()""")


def test_live_p703_browser_steps(tmp_path):
    """진행 중과 새로고침 뒤 2·5·8단계 배지는 ⏳ 확인 대기이다."""
    from scripts.harness_browser_smoke import ADAPTERS, Chromium, find_chromium, serve

    executable = find_chromium()
    if not executable:
        pytest.skip("Chromium 실행 파일이 없다.")
    pending = ["⏳ 확인 대기", "wait", "done"]
    with serve(tmp_path) as url, Chromium(executable, tmp_path).open() as browser:
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            width=1440, height=900, deviceScaleFactor=1, mobile=False,
        )
        browser.navigate(url)
        if browser.evaluate("""(() => {
          const toggle = document.querySelector("#setup-toggle");
          return Boolean(toggle) && toggle.getAttribute("aria-expanded") === "false";
        })()"""):
            browser.press("#setup-toggle", False)
            browser.wait("document.querySelector('#setup-controls') && !document.querySelector('#setup-controls').hidden")
        for owner, adapter in ADAPTERS.items():
            browser.choose(owner, adapter, False)
            browser.press(f'button[data-action=attach][data-owner="{owner}"]', False)
            badge = f'.owner-column[data-owner="{owner}"] [data-state=attached]'
            browser.wait(f"Boolean(document.querySelector({json.dumps(badge)}))")
        browser.press("#advance", False)
        browser.wait("""(() => {
          const badge = document.querySelector('#steps li[data-n="2"] .badge');
          return Boolean(badge && badge.textContent === "⏳ 확인 대기" && badge.getAttribute("data-mark") === "wait" && badge.getAttribute("data-status") === "done");
        })()""")
        mid = _read_badges(browser)
        assert mid["rows"]["2"] == pending
        assert mid["rows"]["1"] == ["✓ 허용", "ok", "done"]
        assert "ℹ 마침" not in mid["texts"]
        action = browser.wait("""(() => {
          if (document.querySelector("#reset:disabled")) return null;
          const confirm = document.querySelector("button[data-action=confirm]:enabled");
          if (confirm) return confirm.dataset.owner;
          if (document.querySelector("#advance:enabled")) return "advance";
          return null;
        })()""")
        for _ in range(32):
            if action == "advance":
                browser.press("#advance", False)
            else:
                browser.press(f'button[data-action=confirm][data-owner="{action}"]', False)
            action = browser.wait("""(() => {
              if (document.querySelector("#reset:disabled")) return null;
              const steps = [...document.querySelectorAll(".step-list .badge")];
              if (steps.length && steps.every((badge) => badge.dataset.status === "done")) return "done";
              const confirm = document.querySelector("button[data-action=confirm]:enabled");
              if (confirm) return confirm.dataset.owner;
              if (document.querySelector("#advance:enabled")) return "advance";
              return null;
            })()""")
            if action == "done":
                break
        else:
            raise AssertionError("실행 단계 한도를 넘었다")
        done = _read_badges(browser)
        for number in ("2", "5", "8"):
            assert done["rows"][number] == pending
        assert done["rows"]["15"] == ["✕ 거부", "deny", "done"]
        assert "ℹ 마침" not in done["texts"]
        assert done["steps"] is True and done["plaza"] is True and done["game"] is True
        browser.navigate(url)
        browser.wait("""(() => {
          const ready = ["2", "5", "8"].every((n) => {
            const badge = document.querySelector('#steps li[data-n="' + n + '"] .badge');
            return Boolean(badge && badge.textContent === "⏳ 확인 대기" && badge.getAttribute("data-mark") === "wait");
          });
          return ready;
        })()""")
        again = _read_badges(browser)
        assert again["rows"] == done["rows"]
        assert "ℹ 마침" not in {again["rows"][n][0] for n in ("2", "5", "8")}
        assert again["steps"] is True and again["plaza"] is True and again["game"] is True
