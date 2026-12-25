"""주인 두 명의 광장 연출과 LIVE-P661 19단계 거부 대상을 확인한다."""

import json
import shutil
import subprocess

import pytest

from sdk.assistant_adapters.plaza_attach import ATTACHABLE
from web.harness.api import RunStore, handle
from web.harness.tests.test_plaza_game import STATIC

_ABSENT = ("주인 C", "owner-C", "assistant-C", "private-C")


def call(store, route, data=None):
    method = "GET" if data is None else "POST"
    body = b"" if data is None else json.dumps(data).encode()
    status, _, payload = handle(method, "/plaza/api/" + route, body, store)
    assert status == 200, (route, status, payload)
    return json.loads(payload)


def play(directory):
    store = RunStore(directory, owners=2)
    try:
        state = call(store, "state")
        for owner in state["owners"]:
            assert call(store, "attach", {"owner": owner, "adapter": ATTACHABLE[0]})["owner"] == owner
        results = []
        waiting = []
        rejected = None
        while not call(store, "state")["done"]:
            response = call(store, "advance", {})
            results.extend(response["steps"])
            state = response["state"]
            while response["status"] == "waiting_confirm":
                step = next(item for item in state["steps"] if item["status"] == "waiting_confirm")
                waiting.append(state)
                if rejected is None:
                    other = next(owner for owner in state["owners"] if owner != step["confirm_by"])
                    denied = call(store, "confirm", {"owner": other})
                    assert denied == {"ok": False, "reason": "not_your_confirmation"}
                    rejected = {"state": state, "confirm": {**denied, "owner": other, "step": step["n"]}}
                response = call(store, "confirm", {"owner": step["confirm_by"]})
                results.extend(response["steps"])
                state = response["state"]
        bundle = call(store, "export")
        bundle = {**bundle, "steps": results, "presentation": call(store, "presentation")}
        audit = call(store, "audit")
        return {
            "bundle": bundle,
            "waiting": waiting,
            "rejected": rejected,
            "summary": audit["summary"],
            "verify": call(store, "verify"),
        }
    finally:
        store._run.close()


@pytest.fixture(scope="module")
def pair(tmp_path_factory):
    first = play(tmp_path_factory.mktemp("q814-a"))
    second = play(tmp_path_factory.mktemp("q814-b"))
    return first, second


def project(payload):
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js 없음")
    runner = r"""
const fs = require("node:fs");
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const game = fs.readFileSync(process.argv[2], "utf8");
const { bundle, waiting, rejected } = JSON.parse(fs.readFileSync(0, "utf8"));
const project = input => logic.scriptFor(logic.eventsFromState(input));
const events = project(bundle);
const owners = logic.ownersFromState(bundle);
const labels = owners.map(owner => "주인 " + owner.slice(-1));
assert.deepEqual(owners, ["owner-A", "owner-B"]);
assert.deepEqual(logic.ownersFromState(waiting[0]), ["owner-A", "owner-B"]);
assert.deepEqual(labels, ["주인 A", "주인 B"]);
assert.equal(owners.length, 2);
assert(game.includes('avatar("ABC".indexOf(owner.slice(-1)))'));
assert(game.includes('주인 ${"ABC"[index]}'));
assert(game.includes("공용 게시판"));
assert(game.includes("✕ 거부") && game.includes("✓ 허용") && game.includes("⏳ 확인 대기"));
const blob = JSON.stringify(events);
for (const needle of ["주인 C", "owner-C", "assistant-C", "private-C"]) {
  assert(!blob.includes(needle), needle);
  assert(!JSON.stringify(labels).includes(needle), needle);
}
assert.equal(JSON.stringify(events), JSON.stringify(project(bundle)));
assert.equal(logic.seedFor(bundle), 20261204);
assert.equal(logic.seedFor(bundle), logic.seedFor(bundle));
assert.deepEqual(logic.positionAt("owner-A"), logic.positionAt("owner-A"));
assert.deepEqual(logic.positionAt("owner-B"), logic.positionAt("owner-B"));
assert.equal(events.filter(event => event.commands.some(command => command.type === "fly")).length, 3);
assert(events.every(event => event.commands.some(command => command.type === "bubble" && /[가-힣]/.test(command.text))));
assert(events.filter(event => event.commands.some(command => command.type === "fly")).every(event =>
  event.from === "owner-A" || event.from === "owner-B"));
const placed = events.filter(event => event.commands.some(command => command.type === "red" && command.owner));
assert.deepEqual(placed.map(event => [event.step, event.from, event.reason]), [
  [15, "owner-A", "missing_owner_signature"],
  [17, "owner-A", "no_write_down"],
  [18, "owner-A", "no_write_down"],
  [19, "owner-B", "not_owner"],
]);
const pending = project(waiting[0]);
assert(pending.some(event => event.kind === "wait" && event.from === "owner-A" &&
  event.commands.some(command => command.type === "icon" && command.symbol === "⏳") &&
  event.commands.some(command => command.type === "bubble")));
assert(project(rejected).some(event => event.reason === "not_your_confirmation" &&
  event.commands.some(command => command.type === "red" && command.owner === "owner-B")));
const step19 = events.find(event => event.step === 19);
assert.equal(step19.reason, "not_owner");
assert.equal(step19.verdict, "deny");
assert.equal(step19.op, "shared.revoke");
assert.equal(logic.demoCaption(bundle), "두 주인의 합성 실행 · 15단계");
assert.equal(bundle.state.steps.length, 15);
process.stdout.write(JSON.stringify({
  from: step19.from,
  redOwner: (step19.commands.find(command => command.type === "red") || {}).owner,
}));
"""
    result = subprocess.run(
        [node, "-e", runner, str(STATIC / "plaza_game_logic.js"), str(STATIC / "plaza_game.js")],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_live_p658_same_seed_same_audit_root(pair):
    first, second = pair
    assert first["summary"]["ok"] is True
    assert first["summary"] == second["summary"]
    assert first["verify"]["ok"] is True
    assert first["verify"]["chains"] == second["verify"]["chains"]
    assert first["verify"]["pin"] == second["verify"]["pin"] == {"owners": 2, "matches": True}
    assert set(first["summary"]["nodes"]) == {"gateway", "private-A", "private-B", "shared"}
    assert json.dumps(first["bundle"], sort_keys=True) == json.dumps(second["bundle"], sort_keys=True)


def test_live_p658_two_avatars_without_owner_c(pair):
    first, _ = pair
    rendered = json.dumps(
        {"bundle": first["bundle"], "waiting": first["waiting"], "rejected": first["rejected"]},
        ensure_ascii=False,
    )
    for needle in _ABSENT:
        assert needle not in rendered
    assert first["bundle"]["state"]["owners"] == ["owner-A", "owner-B"]
    assert first["rejected"]["confirm"]["reason"] == "not_your_confirmation"
    project({"bundle": first["bundle"], "waiting": first["waiting"], "rejected": first["rejected"]})


def test_live_p658_step19_deny_on_owner_b(pair):
    first, _ = pair
    step = next(item for item in first["bundle"]["steps"] if item["n"] == 19)
    row = next(item for item in first["bundle"]["audit"]["rows"]
               if item["hash8"] == step["node_record_hash"].removeprefix("sha256:")[:8])
    assert row["actor"] == "gateway"
    assert row["op"] == "shared.commit"
    assert step["decision"] == "deny"
    assert step["reason_code"] == "not_owner"
    mark = project({"bundle": first["bundle"], "waiting": first["waiting"], "rejected": first["rejected"]})
    assert mark == {"from": "owner-B", "redOwner": "owner-B"}
