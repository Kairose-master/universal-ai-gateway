from pathlib import Path
import subprocess


MESH = Path(__file__).resolve().parents[1]


def test_live_p461_meetup_multisign_reason_display():
    subprocess.run(
        ["node", "-e", r"""
            const assert = require("node:assert/strict");
            const { layout } = require(process.argv[1]);
            const state = require(process.argv[2]);
            const deniedStep = state.steps.find((step) => step.decision === "deny");
            deniedStep.reason_code = "meetup_multisign_only";

            const view = layout(state, deniedStep.step);
            assert.equal(view.reason, "모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요");
            assert.notEqual(view.reason, "사유 확인 필요");
        """, str(MESH / "static/memory_map.js"), str(MESH / "fixtures/m9-state.json")],
        check=True,
    )
