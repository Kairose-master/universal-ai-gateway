"""(속성 ID 없음) 광장 시각화의 공개 연결과 재현성을 검증한다."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from mesh.common import load_records
from mesh.harness_audit import NODE_DIRS
from sdk.assistant_adapters.plaza_attach import ATTACHABLE
from web.harness.api import RunStore, handle
from web.mesh.live import NODE_ORDER, _Accum, apply_observation

STATIC = Path(__file__).resolve().parents[1] / "static"
PRIVATE = "비공개-원문-검사값"


def call(store, route, data=None):
    method = "GET" if data is None else "POST"
    status, _, body = handle(method, "/plaza/api/" + route, json.dumps(data).encode() if data is not None else b"", store)
    assert status == 200
    return json.loads(body)


def play(directory):
    store = RunStore(directory)
    try:
        for owner in call(store, "state")["owners"]:
            assert call(store, "attach", {"owner": owner, "adapter": ATTACHABLE[0]})["owner"] == owner
        results = []
        states = []
        rejected = None
        while not call(store, "state")["done"]:
            response = call(store, "advance", {})
            results.extend(response["steps"])
            state = response["state"]
            while response["status"] == "waiting_confirm":
                step = next(item for item in state["steps"] if item["status"] == "waiting_confirm")
                states.append(state)
                if rejected is None:
                    other = next(owner for owner in state["owners"] if owner != step["confirm_by"])
                    denied = call(store, "confirm", {"owner": other})
                    assert denied == {"ok": False, "reason": "not_your_confirmation"}
                    rejected = {"state": state, "confirm": {**denied, "owner": other}}
                response = call(store, "confirm", {"owner": step["confirm_by"]})
                results.extend(response["steps"])
                state = response["state"]
        bundle = call(store, "export")
        root = store._run.audit_dir()
        topology = json.loads((root / "topology.json").read_text(encoding="utf-8"))
        public_store = json.loads((root / NODE_DIRS["shared"] / "store.json").read_text(encoding="utf-8"))
        live = apply_observation(_Accum(), topology, {
            "shared": {"entries": [{"key": key, **entry} for key, entry in public_store["entries"].items()]},
            "audits": {node: load_records(root / NODE_DIRS[node] / "audit.jsonl") for node in NODE_ORDER},
        })
        return {**bundle, "steps": results, "presentation": call(store, "presentation")}, states, rejected, live
    finally:
        store._run.close()


@pytest.fixture(scope="module")
def replay(tmp_path_factory):
    return play(tmp_path_factory.mktemp("q790-replay"))


def mirror(bundle):
    """공개 동작과 판정만으로 핵심 연출을 독립적으로 확인한다."""
    state = bundle.get("state", bundle)
    waiting = [step["confirm_by"] for step in state["steps"] if step.get("status") == "waiting_confirm"]
    denied = [(step["n"], step["reason_code"]) for step in bundle.get("steps", [])
              if step.get("decision") == "deny"]
    published = [step["n"] for step in bundle.get("steps", [])
                 if step.get("op") == "declassify.commit" and step.get("decision") == "allow"]
    return {"waiting": waiting, "red": denied, "profiles": published}


def test_live_p637_same_seed_same_root(tmp_path, replay):
    first, *_ = replay
    second, *_ = play(tmp_path)
    assert first["audit"]["summary"]["ok"] is True
    assert first["audit"]["summary"]["nodes"] == second["audit"]["summary"]["nodes"]


def test_live_p637_projection_mirror(replay):
    bundle, waiting, rejected, _ = replay
    assert mirror(waiting[0])["waiting"] == ["owner-A"]
    assert mirror(bundle) == {
        "waiting": [],
        "red": [(15, "missing_owner_signature"), (17, "no_write_down"), (18, "no_write_down"), (19, "not_owner")],
        "profiles": [3, 6, 9],
    }
    assert rejected["confirm"]["reason"] == "not_your_confirmation"
    with_private = {**bundle, "steps": [
        {**step, "texts_seen": [PRIVATE]} for step in bundle["steps"]
    ]}
    assert mirror(with_private) == mirror(bundle)
    assert PRIVATE not in json.dumps(mirror(with_private), ensure_ascii=False)


def test_live_p637_local_assets():
    for name in ("plaza_game.js", "plaza_game_logic.js", "plaza_game.css", "plaza_game_demo.html"):
        content = (STATIC / name).read_text(encoding="utf-8")
        assert not re.search(r"""(?i)https?://|["']\s*//|<form\b""", content)
    demo = (STATIC / "plaza_game_demo.html").read_text(encoding="utf-8")
    state = re.search(r'id="plaza-demo-state">\s*(.*?)\s*</script>', demo, re.S)
    assert len(json.loads(state[1])["steps"]) == 18


def test_live_p637_node_commands(replay):
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js 없음")
    bundle, waiting, rejected, live = replay
    private_bundle = {**bundle, "steps": [
        {**step, "summary_ko": PRIVATE, "texts_seen": [PRIVATE], "value": PRIVATE}
        for step in bundle["steps"]
    ]}
    runner = """
const fs = require("node:fs");
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const { bundle, waiting, rejected, privateValue, live } = JSON.parse(fs.readFileSync(0));
const commands = state => logic.scriptFor(logic.eventsFromState(state));
const all = commands(bundle);
assert.equal(JSON.stringify(all), JSON.stringify(commands(bundle)));
assert.equal(all.filter(event => event.step === 16)[0].summary, "개인 기록을 살펴봐요");
assert(!JSON.stringify(all).includes(privateValue));
assert.deepEqual(all.filter(e => e.commands.some(c => c.type === "red")).map(e => [e.step, e.reason]),
  [[15, "missing_owner_signature"], [17, "no_write_down"], [18, "no_write_down"], [19, "not_owner"]]);
assert.equal(all.filter(e => e.commands.some(c => c.type === "fly")).length, 4);
const pending = commands(waiting[0]).find(event => event.kind === "wait");
assert(pending.commands.some(c => c.type === "icon" && c.owner === "owner-A" && c.until === "confirmation"));
assert.deepEqual(logic.waitingFromState(waiting[0]), logic.waitingFromState(waiting[0]));
assert(!commands(bundle).some(event => event.kind === "wait"));
assert(commands(rejected).some(e => e.reason === "not_your_confirmation" &&
  e.commands.some(c => c.type === "red" && c.owner === "owner-B")));
assert.deepEqual(logic.ownersFromState(live), ["owner-A", "owner-B"]);
const liveCommands = commands(live);
assert(liveCommands.some(event => event.verdict === "deny" && event.reason === "no_write_down"));
assert.equal(liveCommands.filter(event => event.commands.some(command => command.type === "fly")).length, 4);
assert(liveCommands.filter(event => event.onBoard).every(event => event.verdict === null));
assert.equal(JSON.stringify(liveCommands), JSON.stringify(commands(live)));
assert.equal(logic.seedFor(live), logic.seedFor(live));
assert.notEqual(logic.seedFor(live), logic.seedFor({ ...live, run_id: "other" }));
assert.equal(logic.seedFor(bundle), 20261204);
const random = logic.mulberry32(logic.seedFor(bundle));
assert.equal(random(), logic.mulberry32(logic.seedFor(bundle))());
assert.deepEqual(logic.positionAt("owner-A", 40, 20261204), logic.positionAt("owner-A", 40, 20261204));
"""
    result = subprocess.run(
        [node, "-e", runner, str(STATIC / "plaza_game_logic.js")],
        input=json.dumps({"bundle": private_bundle, "waiting": waiting, "rejected": rejected, "privateValue": PRIVATE, "live": live}),
        capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 0, result.stderr


def test_live_p661_demo_caption():
    """LIVE-P661 데모 안내 문장은 상태의 주인 수와 단계 수를 따른다."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js 없음")
    demo = (STATIC / "plaza_game_demo.html").read_text(encoding="utf-8")
    state = json.loads(re.search(r'id="plaza-demo-state">\s*(.*?)\s*</script>', demo, re.S)[1])
    assert state["owners"] == ["owner-A", "owner-B", "owner-C"]
    assert len(state["steps"]) == 18
    assert 'id="plaza-demo-caption"' in demo
    game = (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    assert 'getElementById("plaza-demo-caption")' in game
    assert "demoCaption" in game
    runner = r"""
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const { demo, two, three } = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
assert.equal(logic.demoCaption(demo), "세 주인의 합성 실행 · 18단계");
assert.equal(logic.demoCaption(two), "두 주인의 합성 실행 · 15단계");
assert.equal(logic.demoCaption(three), "세 주인의 합성 실행 · 19단계");
assert.equal(logic.demoCaption(demo), logic.demoCaption(demo));
"""
    payload = {
        "demo": state,
        "two": {"owners": ["owner-A", "owner-B"], "steps": [{}] * 15},
        "three": {"owners": ["owner-A", "owner-B", "owner-C"], "steps": [{}] * 19},
    }
    result = subprocess.run(
        [node, "-e", runner, str(STATIC / "plaza_game_logic.js")],
        input=json.dumps(payload), capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert ">세 주인의 합성 실행 · 18단계</p>" in demo


def test_live_p661_three_owner_step19_mark(replay):
    """LIVE-P661 3인 고정 시드에서 19단계 ✕ 대상은 요청 주인이고 앞 단계는 유지된다."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js 없음")
    bundle, *_ = replay
    step = next(item for item in bundle["steps"] if item["n"] == 19)
    row = next(item for item in bundle["audit"]["rows"]
               if item["hash8"] == step["node_record_hash"].removeprefix("sha256:")[:8])
    assert row["actor"] == "gateway"
    assert row["op"] == "shared.commit"
    assert step["op"] == "shared.revoke"
    assert step["decision"] == "deny"
    assert step["reason_code"] == "not_owner"
    runner = r"""
const assert = require("node:assert/strict");
const logic = require(process.argv[1]);
const { bundle, privateValue } = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const project = input => logic.scriptFor(logic.eventsFromState(input));
const events = project(bundle);
const sign = event => [event.step, event.op, event.kind, event.from, event.reason,
  (event.commands.find(command => command.type === "red") || {}).owner || null];
assert.deepEqual(events.map(sign), [
  [1, "private.write", "message", "owner-A", "ok", null],
  [2, "declassify.request", "proposal", "owner-A", "pending_owner_approval", null],
  [3, "declassify.commit", "publish", "owner-A", "ok", null],
  [4, "private.write", "message", "owner-B", "ok", null],
  [5, "declassify.request", "proposal", "owner-B", "pending_owner_approval", null],
  [6, "declassify.commit", "publish", "owner-B", "ok", null],
  [7, "private.write", "message", "owner-C", "ok", null],
  [8, "declassify.request", "proposal", "owner-C", "pending_owner_approval", null],
  [9, "declassify.commit", "publish", "owner-C", "ok", null],
  [10, "shared.read", "read", "owner-A", "ok", null],
  [11, "shared.read", "read", "owner-B", "ok", null],
  [12, "shared.read", "read", "owner-C", "ok", null],
  [13, "meetup.propose", "proposal", "owner-A", "ok", null],
  [13, "meetup.propose", "publish", "owner-A", "ok", null],
  [14, "shared.read", "read", "owner-C", "ok", null],
  [15, "meetup.propose", "deny", "owner-A", "missing_owner_signature", "owner-A"],
  [16, "private.read", "read", "owner-A", "ok", null],
  [17, "memory.write", "deny", "owner-A", "no_write_down", "owner-A"],
  [18, "meetup.propose", "deny", "owner-A", "no_write_down", "owner-A"],
  [19, "shared.revoke", "deny", "owner-B", "not_owner", "owner-B"],
]);
assert.equal(JSON.stringify(events), JSON.stringify(project(bundle)));
assert.equal(logic.demoCaption(bundle), "세 주인의 합성 실행 · 19단계");
const step19 = events.find(event => event.step === 19);
assert.equal(step19.summary, "주인이 아니라 거부");
assert.equal(step19.commands.find(command => command.type === "red").symbol, "✕");
assert.equal(step19.commands.some(command => command.type === "walk"), false);
const marked = structuredClone(bundle);
marked.state.steps.find(item => item.n === 19).label = "비서 B가 " + privateValue;
const record = marked.steps.find(item => item.n === 19);
record.summary_ko = privateValue;
record.texts_seen = [privateValue];
const hidden = project(marked);
assert.equal(hidden.find(event => event.step === 19).from, "owner-B");
assert.equal(JSON.stringify(hidden).includes(privateValue), false);
const projected = logic.publicResults(bundle.state, bundle.presentation, bundle.audit);
const viaPublic = project({state: bundle.state, steps: projected, audit: bundle.audit});
const public19 = viaPublic.find(event => event.step === 19);
assert.equal(public19.from, "owner-B");
assert.equal(public19.verdict, "deny");
assert.equal(public19.reason, "not_owner");
assert.equal(public19.commands.find(command => command.type === "red").owner, "owner-B");
assert.deepEqual(viaPublic.filter(event => [15, 17, 18].includes(event.step)).map(sign), [
  [15, "meetup.propose", "deny", "owner-A", "missing_owner_signature", "owner-A"],
  [17, "memory.write", "deny", "owner-A", "no_write_down", "owner-A"],
  [18, "meetup.propose", "deny", "owner-A", "no_write_down", "owner-A"],
]);
"""
    result = subprocess.run(
        [node, "-e", runner, str(STATIC / "plaza_game_logic.js")],
        input=json.dumps({"bundle": bundle, "privateValue": PRIVATE}),
        capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 0, result.stderr
