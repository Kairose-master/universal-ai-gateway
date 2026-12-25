from pathlib import Path
import subprocess


MESH = Path(__file__).resolve().parents[1]


def test_live_p520_trio_columns_are_reproducible_and_partition_nodes():
    command = ["node", "-e", r"""
        const assert = require("node:assert/strict");
        const fs = require("node:fs");
        const { drawItems } = require(process.argv[1]);
        const state = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
        assert.ok(state.steps.length > 0);
        const expected = [
          ["left", ["private-A"]],
          ["shared", ["gateway", "shared"]],
          ["right", ["private-B", "private-C"]],
        ];
        const columnsByStep = state.steps.map(({ step, machine }) => {
          const { columns } = drawItems(state, step, "?view=trio");
          assert.deepEqual(columns.map(({ id, nodes }) => [
            id, nodes.map((node) => node.id),
          ]), expected);
          const nodes = columns.flatMap((column) => column.nodes);
          assert.deepEqual(nodes.map((node) => node.id).sort(),
            state.nodes.map((node) => node.id).sort());
          assert.deepEqual(nodes.filter((node) => node.active).map((node) => node.id),
            [`private-${machine}`]);
          return columns;
        });
        process.stdout.write(JSON.stringify(columnsByStep));
    """, str(MESH / "static/memory_map.js"), str(MESH / "fixtures/m9-state.json")]
    first = subprocess.run(command, capture_output=True, check=True).stdout
    second = subprocess.run(command, capture_output=True, check=True).stdout
    assert first == second
