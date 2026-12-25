from pathlib import Path
import re
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest


MESH = Path(__file__).resolve().parents[1]
STATE = MESH / "fixtures/m2-state.json"
M1 = MESH / "fixtures/m1-state.json"
STATIC = MESH / "static"


def run_layout_assertions(script):
    subprocess.run(
        ["node", "-e", """
            const assert = require("node:assert/strict");
            const fs = require("node:fs");
            const { layout } = require(process.argv[1]);
            const state = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
        """ + script, str(STATIC / "memory_map.js"), str(STATE), str(M1)],
        check=True,
    )


def test_LIVE_P120_decisions_follow_state():
    run_layout_assertions("""
        const verdicts = {
            allow: ["ok", "✓ 허용"],
            deny: ["deny", "✕ 거부"],
            pending: ["pending", "⏳ 확인 대기"],
            unexpected: ["unknown", "? 판정 확인 필요"],
        };
        for (const item of state.steps) {
            for (const decision of [item.decision, ...Object.keys(verdicts)]) {
                const modified = {
                    ...state,
                    steps: state.steps.map((row) => row === item ? { ...row, decision } : row),
                };
                const [color, status] = verdicts[decision];
                const view = layout(modified, item.step);
                const arrow = view.arrows.at(-1);
                assert.equal(view.current.decision, decision);
                assert.equal(view.current.icon, status.split(" ")[0]);
                assert.equal(arrow.color, color);
                assert.equal(arrow.status, status);
            }
        }
        const confirmed = state.steps.find((item) => layout(state, item.step).meeting);
        assert.equal(confirmed.op, "shared.read");
        assert.equal(layout(state, confirmed.step - 1).meeting, null);
        assert.equal(layout(state, confirmed.step).meeting, "✓ 회의 성사: 화요일 15:00 A·B");
        const { meeting_confirmed, ...withoutFlag } = state.checks;
        for (const checks of [withoutFlag, { ...withoutFlag, meeting_confirmed: false }]) {
            for (const item of state.steps) {
                assert.equal(layout({ ...state, checks }, item.step).meeting, null);
            }
        }
    """)


def test_LIVE_P120_static_is_read_only():
    forbidden = re.compile(
        r"<\s*(?:form|input|textarea|select)\b|"
        r"<\s*a\b[^>]*\bhref\s*=\s*[\"']?http|"
        r"""\b(?:element|createElement)\s*\(\s*["'](?:form|input|textarea|select)["']|"""
        r"\b(?:innerHTML|insertAdjacentHTML|eval)\b|"
        r"<\s*style\b|<\s*(?:script\b(?![^>]*\bsrc=)|\w+\b[^>]*\s(?:style|on\w+)\s*=)|"
        r"<\s*(?:script|link)\b[^>]*\b(?:src|href)\s*=\s*[\"']?(?:https?:)?//|"
        r"\bfetch\s*\([^;]*\bmethod\s*:\s*[\"']POST",
        re.IGNORECASE,
    )
    for file in STATIC.iterdir():
        assert not forbidden.search(file.read_text(encoding="utf-8")), file.name


def test_LIVE_P120_server_csp_and_path_containment():
    csp = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    with subprocess.Popen(
        [sys.executable, str(MESH / "server.py"), "--port", "0"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    ) as server:
        try:
            address = server.stdout.readline()
            port = int(re.search(r", (\d+)\)", address)[1])
            base = f"http://127.0.0.1:{port}"
            for path in ("/", "/memory_map.js", "/memory_map.css", "/api/state"):
                with urlopen(base + path, timeout=3) as response:
                    assert response.headers["Content-Security-Policy"] == csp
                    assert response.headers["X-Content-Type-Options"] == "nosniff"
                    if path == "/api/state":
                        assert response.read() == STATE.read_bytes()
            for path in ("/../server.py", "/%2e%2e%2ffixtures/m1-state.json", "/fixtures/m1-state.json"):
                with pytest.raises(HTTPError) as error:
                    urlopen(base + path, timeout=3)
                assert error.value.code == 404
                assert error.value.headers["Content-Security-Policy"] == csp
        finally:
            server.terminate()
            server.wait(timeout=5)


def test_LIVE_P121_layout_is_deterministic():
    run_layout_assertions("""
        for (const { step } of state.steps) {
            for (const search of ["", "?view=split"]) {
                const first = layout(state, step, search);
                assert.equal(JSON.stringify(first), JSON.stringify(layout(state, step, search)));
                assert.equal(first.split, search !== "");
                assert.deepEqual(first.arrows, layout(state, step).arrows);
            }
        }
    """)


def test_LIVE_P127_step_count_follows_state():
    run_layout_assertions("""
        const m1 = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
        for (const scenario of [m1, state]) {
            const total = scenario.steps.length;
            for (const { step, summary_ko } of scenario.steps) {
                const view = layout(scenario, step);
                assert.equal(view.total, total);
                assert.equal(view.title, `단계 ${step}/${total} · ${summary_ko}`);
            }
            assert.equal(layout(scenario, total + 1).number, total);
        }
    """)
