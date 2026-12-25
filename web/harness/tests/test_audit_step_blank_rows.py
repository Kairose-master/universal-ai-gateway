"""(속성 ID 없음) LIVE-P712. 시드 42 세 주인 재현의 노드별 감사 루트를 확인한다."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from web.harness import api


ROOT = Path(__file__).resolve().parents[3]
JS = ROOT / "web/harness/static/audit_view.js"
NODES = ("gateway", "shared", "private-A", "private-B", "private-C")
ADAPTERS = ("openai", "anthropic", "mcp")
ROOTS = {
    "gateway": "sha256:f96a81c38",
    "shared": "sha256:a7541534e",
    "private-A": "sha256:59f50bcb1",
    "private-B": "sha256:dff166413",
    "private-C": "sha256:f33bd93fc",
}
_DOM = r"""
class El {
  constructor(tag, text) {
    this.tag = tag;
    this.className = "";
    this._text = text || "";
    this.children = [];
    this.parent = null;
  }
  get textContent() {
    return this.children.length ? this.children.map((child) => child.textContent).join("") : this._text;
  }
  set textContent(value) {
    this._text = String(value);
    this.children = [];
  }
  append(child) {
    child.parent = this;
    this.children.push(child);
    return child;
  }
  querySelector(selector) {
    const found = this.querySelectorAll(selector);
    return found.length ? found[0] : null;
  }
  querySelectorAll(selector) {
    if (selector === ":scope > .table-wrap") {
      return this.children.filter((child) => child.className === "table-wrap");
    }
    const out = [];
    const walk = (node) => {
      if (selector === "thead th" && node.tag === "th") out.push(node);
      if (selector === "tbody tr" && node.tag === "tr" && node.parent && node.parent.tag === "tbody") out.push(node);
      for (const child of node.children) walk(child);
    };
    for (const child of this.children) walk(child);
    return out;
  }
}
const view = require(process.argv[1]);
const payload = JSON.parse(process.argv[2]);
const section = new El("section");
const wrap = section.append(new El("div"));
wrap.className = "table-wrap";
const table = wrap.append(new El("table"));
const head = table.append(new El("thead")).append(new El("tr"));
for (const name of ["전체 순번", "단계", "노드", "노드 내 순번", "actor", "op", "decision", "reason", "hash8", "peer8"]) {
  head.append(new El("th", name));
}
const tbody = table.append(new El("tbody"));
payload.rows.forEach((row, index) => {
  const tr = tbody.append(new El("tr"));
  for (const value of [String(index + 1), "기록 없음", row.node, String(row.seq), row.actor, row.op, row.decision, row.reason]) {
    tr.append(new El("td", value));
  }
});
const orphan = tbody.append(new El("tr"));
for (const value of ["0", "기록 없음", "gateway", "999", "viewer", "state.read", "allow", "ok"]) {
  orphan.append(new El("td", value));
}
view.fillLegacySteps(section, payload.steps);
const legacy = tbody.querySelectorAll("tbody tr").map((tr) => ({
  step: tr.children[1].textContent,
  node: tr.children[2].textContent,
  seq: tr.children[3].textContent,
}));
const audit = {rows: payload.rows, summary: payload.summary, audit_steps: payload.steps};
const model = view.viewModel(audit, {node: "all", decision: "all"});
const omitted = JSON.parse(JSON.stringify(audit));
const sample = payload.rows.find((row) => row.op === "state.read");
delete omitted.audit_steps[sample.node + ":" + sample.seq];
const omittedModel = view.viewModel(omitted, {node: "all", decision: "all"});
const omittedRow = omittedModel.rows.find((row) => row.node === sample.node && row.seq === sample.seq);
process.stdout.write(JSON.stringify({
  legacy,
  panel: model.rows.map((row) => ({node: row.node, seq: row.seq, op: row.op, decision: row.decision, step: row.step})),
  omittedStep: omittedRow.step,
  markup: view.renderPanel(omittedModel, null),
  sample: {node: sample.node, seq: sample.seq},
}));
"""


def _request(store, operation, **fields):
    body = json.dumps(fields).encode() if fields else b""
    status, _, data = api.handle("POST", f"/plaza/api/{operation}", body, store)
    assert status == 200, data
    return json.loads(data)


def _run(directory):
    store = api.RunStore(directory)
    try:
        state = store.state()
        assert state["seed"] == 42
        assert state["owners"] == ["owner-A", "owner-B", "owner-C"]
        for owner, adapter in zip(state["owners"], ADAPTERS, strict=True):
            _request(store, "attach", owner=owner, adapter=adapter)
        state = _request(store, "advance")["state"]
        while not state["done"]:
            current = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = current.get("confirm_by")
            update = _request(store, "confirm", owner=owner) if owner else _request(store, "advance")
            assert update["ok"] is True
            state = update["state"]
        checked = store.verify()
        assert checked["ok"] is True
        assert checked["pin"] == {"owners": 3, "matches": True}
        status, _, raw = api.handle("GET", "/plaza/api/audit", b"", store)
        assert status == 200
        audit = json.loads(raw)
        assert audit["summary"]["rows"] == 55
        assert audit["summary"]["links"] == 17
        status, _, raw = api.handle("GET", "/plaza/api/presentation", b"", store)
        assert status == 200
        steps = json.loads(raw)["audit_steps"]
        return {
            "roots": {name: checked["chains"][name]["root"] for name in NODES},
            "rows": audit["rows"],
            "summary": audit["summary"],
            "steps": steps,
        }
    finally:
        store.close()


def _shown(rows, steps, summary):
    node = shutil.which("node")
    assert node
    payload = json.dumps({"rows": rows, "steps": steps, "summary": summary}, ensure_ascii=False)
    raw = subprocess.check_output([node, "-e", _DOM, str(JS), payload], text=True, timeout=20)
    body = json.loads(raw)
    legacy = {(item["node"], item["seq"]): item["step"] for item in body["legacy"]}
    assert legacy[("gateway", "999")] == "기록 없음"
    for row in rows:
        public = steps[f"{row['node']}:{row['seq']}"]
        assert type(public) is int and public > 0
        assert legacy[(row["node"], str(row["seq"]))] == str(public)
    panel = {(item["node"], item["seq"]): item for item in body["panel"]}
    for op in ("state.read", "private.write"):
        matched = [row for row in rows if row["op"] == op]
        assert matched
        for row in matched:
            assert panel[(row["node"], row["seq"])]["step"] == steps[f"{row['node']}:{row['seq']}"]
    denies = [row for row in rows if row["decision"] == "deny"]
    assert denies
    for row in denies:
        assert panel[(row["node"], row["seq"])]["step"] == steps[f"{row['node']}:{row['seq']}"]
    assert body["omittedStep"] is None
    sample = body["sample"]
    pattern = rf'data-av-key="{sample["node"]}-{sample["seq"]}"><td>.*?</td><td>[^<]*</td><td>([^<]*)</td>'
    assert re.search(pattern, body["markup"]).group(1) == "기록 없음"
    kept = next(row for row in rows if row["op"] == "private.write")
    kept_key = f"{kept['node']}-{kept['seq']}"
    kept_pattern = rf'data-av-key="{kept_key}"><td>.*?</td><td>[^<]*</td><td>([^<]*)</td>'
    assert re.search(kept_pattern, body["markup"]).group(1) == str(steps[f"{kept['node']}:{kept['seq']}"])


def test_live_p712_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42의 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _run(tmp_path / "first")
    _shown(first["rows"], first["steps"], first["summary"])
    second = _run(tmp_path / "second")
    assert first["roots"] == second["roots"] == ROOTS
