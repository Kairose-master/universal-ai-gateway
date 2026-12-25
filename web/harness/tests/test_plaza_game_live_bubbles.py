"""(속성 ID 없음) 실제 AI 제안 표시와 재현 연출을 검증한다."""

import json
import secrets
import shutil
import subprocess
from threading import Thread

import pytest

from scripts.fake_openai_server import OWNERS, Server
from web.harness.api import RunStore
from web.harness.tests.test_plaza_game import STATIC, call, play


@pytest.fixture
def live_provider(monkeypatch):
    key = secrets.token_urlsafe(32)
    with Server(0, "none", 0, 42, key) as server:
        monkeypatch.setenv("OMNIROUTE_API_KEY", key)
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("GATEWAY_LLM_MODEL", "plaza-test")
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def live_batch(directory, provider):
    store = RunStore(directory)
    try:
        call(store, "run", {"assistant_mode": "live"})
        for owner, adapter in OWNERS:
            call(store, "attach", {"owner": owner, "adapter": adapter})
        first = call(store, "advance", {})
        pending = next(step for step in first["state"]["steps"] if step["status"] == "waiting_confirm")
        confirmation = call(store, "confirm", {"owner": pending["confirm_by"]})
        provider.fault = "wrong-tool"
        rejected = call(store, "advance", {})
        return {
            "state": rejected["state"],
            "steps": first["steps"] + confirmation["steps"] + rejected["steps"],
            "presentation": call(store, "presentation"),
            "audit": call(store, "audit"),
            "pending": first["state"],
            "progress": [first, confirmation, rejected],
            "queried_state": call(store, "state"),
        }
    finally:
        store.close()


@pytest.fixture
def node():
    binary = shutil.which("node")
    if binary is None:
        pytest.skip("Node.js가 필요하다")
    return binary


def project(node, bundle, *, public=False):
    runner = """
const logic = require(process.argv[1]);
const input = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
if (process.argv[2] === "public") {
  input.steps = logic.publicResults(input.state, input.presentation, input.audit);
}
process.stdout.write(JSON.stringify(logic.scriptFor(logic.eventsFromState(input))));
"""
    result = subprocess.run(
        [node, "-e", runner, str(STATIC / "plaza_game_logic.js"), "public" if public else "result"],
        input=json.dumps(bundle), capture_output=True, text=True, check=True, timeout=10,
    )
    return json.loads(result.stdout)


@pytest.fixture
def live_bundle(tmp_path, live_provider):
    return live_batch(tmp_path, live_provider)


def test_live_p676_bubbles(node, live_bundle, live_provider):
    bundle = live_bundle
    events = {event["step"]: event for event in project(node, bundle)}
    for step in bundle["steps"]:
        event = events[step["n"]]
        assert event["verdict"] == step["decision"]
        proposal = event["liveProposal"]
        assert proposal["attempts"] == "실제 AI · 1회"
        expected = "제안 불일치로 거부" if step["reason_code"] == "invalid_ai_proposal" else "제안 일치"
        assert proposal["summary"] == expected
        assert len(proposal["summary"]) <= 24
    assert events[1]["from"] == "owner-A"
    assert events[19]["from"] == "owner-B"
    wait = next(event for event in project(node, {"state": bundle["pending"]}) if event["kind"] == "wait")
    assert wait["verdict"] is None and "liveProposal" not in wait
    if live_provider.key in json.dumps([bundle, events], ensure_ascii=False):
        pytest.fail("공개 실행 정보에 인증 값이 포함됐다", pytrace=False)


def test_live_p676_public_attempts(node, live_bundle):
    bundle = live_bundle
    decisions = bundle["presentation"]["decisions"]
    completed = {}
    for response in bundle["progress"]:
        assert response["steps"]
        for step in response["steps"]:
            attempts = step["live_ai_attempts"]
            errors = ["invalid_ai_proposal"] if step["reason_code"] == "invalid_ai_proposal" else []
            assert attempts == {"count": 1, "errors": errors}
            assert decisions[str(step["n"])] == {
                "decision": step["decision"],
                "reason": step["reason_code"],
                "live_ai_attempts": attempts,
            }
            completed[step["n"]] = attempts
        for step in response["state"]["steps"]:
            if step["n"] in completed:
                assert step["live_ai_attempts"] == completed[step["n"]]
            else:
                assert "live_ai_attempts" not in step

    assert bundle["queried_state"] == bundle["state"]
    events = project(node, bundle, public=True)
    mismatches = [event for event in events if event["reason"] == "invalid_ai_proposal"]
    assert mismatches
    for event in mismatches:
        assert event["verdict"] == "deny"
        assert event["liveProposal"]["summary"] == "제안 불일치로 거부"
        assert event["liveProposal"]["attempts"] == "실제 AI · 1회"
    matched = next(event for event in events if event["step"] == 1)
    assert matched["liveProposal"]["summary"] == "제안 일치"
    assert matched["liveProposal"]["attempts"] == "실제 AI · 1회"


def test_replay_bubbles_same_seed(tmp_path, node):
    first, *_ = play(tmp_path / "first")
    second, *_ = play(tmp_path / "second")
    assert first["audit"]["summary"]["ok"]
    assert first["audit"]["summary"]["nodes"] == second["audit"]["summary"]["nodes"]
    original = project(node, first)
    assert original == project(node, second)
    first["state"]["assistant_mode"] = "replay"
    for step in first["steps"]:
        step["live_ai_attempts"] = {"count": 3}
    assert project(node, first) == original
