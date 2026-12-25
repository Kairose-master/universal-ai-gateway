import json
from pathlib import Path
import subprocess

import pytest


MESH = Path(__file__).resolve().parents[1]
RENDER = r"""
const assert = require("node:assert/strict");
const { layout, renderPlazaSummary, trioOwnerColumn } = require(process.argv[1]);
const { state, counts, expectedSteps } = JSON.parse(require("node:fs").readFileSync(0, "utf8"));

class Element {
  constructor(tag) {
    this.tag = tag;
    this.attributes = {};
    this.dataset = {};
    this.children = [];
    this.classList = { add: (name) => { this.className = [this.className, name].filter(Boolean).join(" "); } };
  }
  setAttribute(key, value) { this.attributes[key] = value; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
}
global.document = { createElement: (tag) => new Element(tag) };

const view = layout(state, 1, "?view=trio");
const summary = document.createElement("dl");
renderPlazaSummary(summary, state);
assert.deepEqual(summary.children.map(({ children }) => children.map(({ textContent }) => textContent)), [
  ["응답 중 노드", String(counts[0])], ["오래된 노드", String(counts[1])],
  ["이벤트 총수", String(counts[2])],
]);
const [left, , right] = view.columns;
const groups = [
  trioOwnerColumn(view, left, ["A"], state, "owner-a"),
  trioOwnerColumn(view, right, ["B", "C"], state, "owner-a"),
];
const cards = groups.flatMap(({ children }) => children);
assert.deepEqual(cards.map(({ id }) => id), ["owner-a", "owner-b", "owner-c"]);
assert.equal(cards.filter(({ open }) => open).length, 1);
for (const card of cards) {
  assert.equal(card.tag, "details");
  assert.equal(card.attributes.name, "plaza-owners");
  const [toggle, panel] = card.children;
  assert.equal(toggle.tag, "summary");
  assert.equal(panel.attributes.role, "region");
  assert.equal(panel.attributes["aria-labelledby"], toggle.id);
}
const panel = cards[0].children[1];
if (expectedSteps.length) {
  const events = panel.children.find(({ tag }) => tag === "ol").children;
  assert.deepEqual(events.map(({ children }) => children[0].children[0].textContent),
    expectedSteps.map((step) => `${String(step).padStart(2, "0")} ▸ 시연 이벤트`));
  for (const { children } of events) {
    assert.equal(children[1].className, "event-type event-read");
    assert.equal(children[1].children[0].textContent, "↗");
    assert.equal(children[1].children[1], "읽기");
  }
  const time = panel.children[0].children[0];
  assert.equal(time.tag, "time");
  assert.equal(time.dateTime, "2026-12-04T03:00:00.000Z");
} else {
  assert.ok(panel.children.some(({ textContent }) => textContent === "등록된 노드가 없다."));
  assert.ok(panel.children.some(({ textContent }) => textContent === "기록된 이벤트가 없다."));
  assert.deepEqual(panel.children[0].children, ["시각 미기록"]);
}
process.stdout.write(JSON.stringify([summary, ...groups]));
"""


@pytest.mark.parametrize("event_count", [0, 1, 3, 225])
def test_live_p549_owner_panels(event_count):
    state = json.loads((MESH / "fixtures/m9-state.json").read_bytes())
    if event_count <= 1:
        state["nodes"] = state["nodes"][:event_count]
    if event_count:
        state["nodes"][0]["last_response_at"] = "2026-12-04T03:00:00Z"
    state["stale_nodes"] = [{"node": "private-B", "failures": 2, "last_step": 1}] if event_count > 200 else []
    state["steps"] = [
        {"step": step, "machine": "ABC"[(step - 1) % 3], "kind": "read",
         "from": "assistant-A", "to": "shared", "decision": "allow",
         "summary_ko": "시연 이벤트", "reason_code": "ok"}
        for step in range(event_count, 0, -1)
    ]
    stale = len(state["stale_nodes"])
    payload = json.dumps({
        "state": state,
        "counts": [len(state["nodes"]) - stale, stale, event_count],
        "expectedSteps": list(range(1, event_count + 1, 3))[-20:],
    }).encode()
    command = ["node", "-e", RENDER, str(MESH / "static/memory_map.js")]
    first, second = [
        subprocess.run(command, input=payload, capture_output=True, check=True, timeout=10).stdout
        for _ in range(2)
    ]
    assert first == second
