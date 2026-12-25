import json
from pathlib import Path
import subprocess

from web.mesh.live import GENESIS, _Accum, apply_observation


MESH = Path(__file__).resolve().parents[1]


def test_live_p534_observed_nodes_have_one_reproducible_trio_column():
    topo = {
        "run_id": "trio-live",
        "seed": 42,
        "nodes": {node: {} for node in ("private-A", "gateway", "shared", "private-B")},
    }
    observation = {"gateway_state": {"run_id": "trio-live"}, "shared": {"entries": []}}
    recorded = {
        **observation,
        "audits": {"private-A": [{
            "seq": 0, "node": "private-A", "run_id": "trio-live",
            "op": "private.read", "actor": "assistant-A", "decision": "allow",
            "reason_code": "ok", "key": "slot-a", "label": None,
            "content_hash": None, "peer_record_hash": None, "prev_hash": GENESIS,
        }]},
    }
    command = ["node", "-e", r"""
        const assert = require("node:assert/strict");
        const { drawItems } = require(process.argv[1]);
        const states = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
        const result = states.map((state) => {
          const { columns } = drawItems(state, 1, "?view=trio&live=1");
          assert.deepEqual(columns.map(({ id, nodes }) => [
            id, nodes.map((node) => node.id),
          ]), [
            ["left", ["private-A"]],
            ["shared", ["gateway", "shared"]],
            ["right", ["private-B"]],
          ]);
          const nodes = columns.flatMap((column) => column.nodes);
          assert.deepEqual(nodes.map(({ id }) => id).sort(),
            state.nodes.map(({ id }) => id).sort());
          assert.deepEqual(nodes.filter(({ failures }) => failures).map(({ id, failures }) =>
            [id, failures]), [["shared", 2]]);
          assert.deepEqual(nodes.filter(({ active }) => active).map(({ id }) => id),
            state.steps.length ? ["private-A"] : []);
          return columns;
        });
        process.stdout.write(JSON.stringify(result));
    """, str(MESH / "static/memory_map.js")]

    def column_bytes():
        accum = _Accum()
        states = [apply_observation(accum, topo, sample) for sample in (observation, recorded)]
        assert [len(state["steps"]) for state in states] == [0, 1]
        for state in states:
            state["stale_nodes"] = [{"node": "shared", "failures": 2, "last_step": 0}]
        return subprocess.run(
            command, input=json.dumps(states).encode(), capture_output=True, check=True,
        ).stdout

    assert column_bytes() == column_bytes()
