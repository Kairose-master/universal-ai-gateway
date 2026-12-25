import json
import shutil
import subprocess
from pathlib import Path

import pytest


STATIC = Path(__file__).resolve().parents[1] / "static"
NODE = shutil.which("node")

CALCULATE = """
const {replayState, shortcuts} = require(process.argv[1]);
const events = Array.from({length: Number(process.argv[2])}, (_, index) => {
  const write = index % 3 === 0;
  return Object.freeze({
    step: index + 1, kind: write ? "declassify" : "read",
    op: write ? "declassify.commit" : "shared.read", to: "shared",
    decision: write && index % 2 ? "deny" : "allow",
    taint_after: Object.freeze({"owner-A": {conf: `L${index + 1}`}}),
  });
});
Object.freeze(events);
const count = events.length;
const frames = [0, Math.floor(count / 2), count, -1, count + 1]
  .map((step) => replayState(events, step));
process.stdout.write(JSON.stringify({shortcuts, frames}));
"""


def test_live_p560_replay_markup():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '<link rel="stylesheet" href="/replay.css">' in html
    assert '<script src="/replay.js" defer></script>' in html
    assert '<section id="mesh-replay" aria-labelledby="replay-title" hidden>' in html
    for action in ("play", "pause", "previous", "next", "restart"):
        assert f'data-action="{action}"' in html
    for key in ("Space", "ArrowLeft", "ArrowRight"):
        assert f'aria-keyshortcuts="{key}"' in html
    for speed in (1, 2, 4):
        assert f'data-speed="{speed}"' in html


@pytest.mark.skipif(NODE is None, reason="Node가 필요하다.")
@pytest.mark.parametrize("count", [0, 1, 30])
def test_live_p560_replay_reproducibility(count):
    command = [NODE, "-e", CALCULATE, str(STATIC / "replay.js"), str(count)]
    first = subprocess.check_output(command)
    assert subprocess.check_output(command) == first
    result = json.loads(first)
    assert result["shortcuts"] == {" ": "toggle", "ArrowLeft": "previous", "ArrowRight": "next"}
    for frame, step in zip(result["frames"], [0, count // 2, count, 0, count], strict=True):
        assert frame["step"] == step
        assert [event["step"] for event in frame["steps"]] == list(range(1, step + 1))
        assert frame["taint"] == ({"owner-A": {"conf": f"L{step}"}} if step else {})
        assert frame["sharedCommitCount"] == (step + 5) // 6
