"""(속성 ID 없음) LIVE-P650의 공개 문구, 이동, 재현을 확인한다."""

import json
import re
import shutil
import subprocess

import pytest

from web.harness.tests.test_plaza_game import STATIC, replay  # noqa: F401


def test_live_p650_polish(replay):
    bundle, waiting, rejected, _ = replay
    node = shutil.which("node")
    if node is None:
        check_mirror(bundle, waiting, rejected)
        return

    runner = """
const assert = require("node:assert/strict");
const { bundle, waiting, rejected } = JSON.parse(require("node:fs").readFileSync(0));
const logic = require(process.argv[1] + "/plaza_game_logic.js");
const reasons = require(process.argv[1] + "/reasons.js").TEXT;
const project = input => logic.scriptFor(logic.eventsFromState(input));
const events = project(bundle);
const projected = logic.publicResults(bundle.state, bundle.presentation, bundle.audit);
assert.deepEqual(projected.map(e => e.n), bundle.steps.map(e => e.n));
for (const step of bundle.steps) {
  const event = events.find(e => e.step === step.n);
  assert(event, step.kind + ": " + step.op);
  assert.equal(event.op, step.op);
  assert.equal(event.verdict, step.decision);
  assert.equal(event.reason, step.reason_code);
}
for (const [reason, text] of Object.entries(reasons)) {
  assert.equal(logic.reasonText(reason), text);
  assert(Array.from(text).length <= 24);
}
for (const alias of ["pending_owner_approval", "pending_owner_signatures"]) {
  assert.equal(logic.reasonText(alias), reasons.waiting_confirm);
}
const pending = waiting.flatMap(project);
assert(pending.length > 0 && pending.every(e => e.kind === "wait" && e.reason === "waiting_confirm"));
assert.deepEqual(pending.map(e => [e.step, e.from]),
  waiting.flatMap(state => state.steps.filter(step => step.status === "waiting_confirm")
    .map(step => [step.n, step.confirm_by])));
const denied = project(rejected).find(e => e.kind === "deny");
assert.equal(denied.summary, reasons.not_your_confirmation);
const allEvents = [...events, ...pending, denied];
let walking = 0;
const obstacles = [
  [120, 84, 240, 151],
  [29, 62, 77, 116], [285, 62, 333, 116],
  [31, 322, 71, 369], [288, 322, 328, 369],
  [31, 155, 74, 179], [286, 155, 329, 179],
];
for (const event of allEvents) {
  const bubble = event.commands.find(c => c.type === "bubble");
  assert(/[가-힣]/.test(bubble.text), event.id);
  assert(Array.from(bubble.text).length <= 24, bubble.text);
  const walk = event.commands.find(c => c.type === "walk");
  if (!walk) continue;
  walking++;
  assert.equal(walk.ticks, 3 * Math.max(...walk.paths.map(path => path.points.length - 1)));
  const homes = ["owner-A", "owner-B", "owner-C"];
  for (let t = 0; t <= walk.ticks; t++) {
    const centers = homes.map(owner => {
      const path = walk.paths.find(path => path.owner === owner);
      if (!path) return logic.positionAt(owner);
      const i = Math.min(Math.floor(t / 3), path.points.length - 1);
      const a = path.points[i];
      const b = path.points[i + 1] || a;
      if (a !== b) assert.equal(Math.abs(a.x - b.x) + Math.abs(a.y - b.y), 54);
      const f = (t % 3) / 3;
      return {x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f};
    });
    for (const [i, {x, y}] of centers.entries()) {
      assert(x === 180 || y === 252);
      assert(!obstacles.some(([l, t, r, b]) => x + 19 > l && x - 19 < r && y + 5 > t && y - 41 < b));
      for (const peer of centers.slice(i + 1)) {
        assert(Math.abs(x - peer.x) >= 40 || Math.abs(y - peer.y) >= 46);
      }
    }
  }
}
assert(walking > 0);
const meeting = denied.commands.find(c => c.type === "walk");
assert.equal(meeting.paths.length, 2);
assert.equal(meeting.paths[0].points.at(-1).x - meeting.paths[1].points.at(-1).x, 54);
const saved = JSON.stringify(events);
assert.equal(JSON.stringify(project(bundle)), saved);
for (const [speed, interval] of [["slow", 150], ["normal", 100], ["fast", 55], ["other", 100]]) {
  assert.equal(logic.tickInterval(speed), interval);
  assert.equal(JSON.stringify(project({...bundle, speed})), saved);
}
"""
    result = subprocess.run(
        [node, "-e", runner, str(STATIC)],
        input=json.dumps({"bundle": bundle, "waiting": waiting, "rejected": rejected}),
        text=True, capture_output=True, timeout=10, check=False,
    )
    assert result.returncode == 0, result.stderr


def check_mirror(bundle, waiting, rejected):
    """공개 실행을 바탕으로 Node가 없는 환경에서 계약을 확인한다."""
    logic = (STATIC / "plaza_game_logic.js").read_text()
    reasons = dict(re.findall(r'^    (\w+): "([^"]+)",$', (STATIC / "reasons.js").read_text(), re.M))
    actions = {
        op: (kind, text) for op, kind, text in
        re.findall(r'^    \["([\w.]+)", \["(\w+)", "([^"]+)"\]\],$', logic, re.M)
    }
    assert all(len(text) <= 24 for text in reasons.values())
    assert waiting and "waiting_confirm" in reasons
    assert rejected["confirm"]["reason"] in reasons
    assert ("declassify.commit" in actions and "shared.revoke" in actions)

    def commands(input):
        rows = {row["hash8"]: row for row in input["audit"]["rows"]}
        output = []
        for step in input["steps"]:
            kind, text = actions[step["op"]]
            reason = step["reason_code"]
            if reason.startswith("pending_owner_"):
                reason = "waiting_confirm"
            if reason != "ok":
                text = reasons[reason]
            assert 1 <= len(text) <= 24
            row = rows.get(step["node_record_hash"].removeprefix("sha256:")[:8], {})
            actor = row.get("actor", "")
            route = []
            if actor in ("assistant-A", "assistant-B", "assistant-C") and (
                kind == "publish" and step["decision"] == "allow" or step["op"] == "shared.read"
            ):
                route = {
                    "A": [(72, 252), (126, 252)],
                    "B": [(288, 252), (234, 252)],
                    "C": [(180, 360), (180, 306)],
                }[actor[-1]] + [(180, 252), (180, 198)]
            assert all((x == 180 or y == 252) and y >= 198 for x, y in route)
            output.append((step["n"], text, route, 3 * max(0, len(route) - 1)))
        return output

    expected = commands(bundle)
    assert any(route for _, _, route, _ in expected)
    assert expected == commands(bundle)
    assert all(expected == commands({**bundle, "speed": speed}) for speed in ("slow", "normal", "fast"))


@pytest.mark.xfail(strict=True, reason="19단계 공개 감사 행은 철회 요청자의 비서 대신 gateway를 기록한다")
def test_live_p650_step_19_public_actor(replay):
    bundle, *_ = replay
    step = next(step for step in bundle["steps"] if step["n"] == 19)
    row = next(row for row in bundle["audit"]["rows"] if row["hash8"] == step["node_record_hash"][7:15])
    assert row["actor"] == "assistant-B"
