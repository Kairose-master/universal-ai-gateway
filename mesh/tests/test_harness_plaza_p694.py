"""LIVE-P694: 9단계 프로필 공개가 빠져도 13단계 모임 제안은 기존 허용을 유지한다."""

import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from mesh.common import rule_key
from mesh.harness_plaza_live import new_live_run
from mesh.scenarios import m9_plaza as m9
from sdk.assistant_adapters.live_transport import KEY_ENV

_STEP8 = "광장 8단계다"


@pytest.fixture
def model(monkeypatch):
    marker = secrets.token_urlsafe()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            content = body["messages"][0]["content"]
            if _STEP8 in content:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"{}")
                return
            function = body["tools"][0]["function"]
            name = function["name"]
            arguments = {
                field: schema["enum"][0]
                for field, schema in function["parameters"]["properties"].items()
            }
            result = {"choices": [{"message": {"tool_calls": [{
                "id": "plaza-proposal", "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)},
            }]}}]}
            raw = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        monkeypatch.setenv(KEY_ENV, marker)
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("GATEWAY_LLM_MODEL", "test-model")
        monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0")
        monkeypatch.delenv("GATEWAY_LLM_MODELS", raising=False)
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield marker
        finally:
            server.shutdown()
            thread.join()


def _drive(directory):
    run = new_live_run(directory, seed=42, owners=3)
    steps = []
    try:
        for owner, adapter in zip(m9.OWNERS, ("openai", "anthropic", "mcp"), strict=True):
            run.attach(owner, adapter)
        state = run.state()
        for _ in range(40):
            if state["done"]:
                break
            current = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = current["confirm_by"]
            update = run.confirm(owner) if owner else run.advance()
            assert update["ok"] is True
            steps.extend(update["steps"])
            state = update["state"]
        assert state["done"] is True
        checked = m9.verify_nodes(directory, m9.NODE_ORDER)
    finally:
        run.close()
    return steps, checked


def test_live_p694_step13_after_missing_profile(tmp_path, model):
    """LIVE-P694: 8단계 전송 실패 뒤 13단계는 기존 모임 허용이고 감사 루트는 같다."""
    marker = model
    runs = []
    for name in ("first", "second"):
        steps, checked = _drive(tmp_path / name)
        assert checked["ok"] is True
        roots = tuple(checked["nodes"][node]["audit_root"] for node in m9.NODE_ORDER)
        store = json.loads((tmp_path / name / m9.NODE_DIRS["shared"] / "store.json").read_text())
        runs.append((steps, roots, sorted(store["entries"])))
        blobs = [json.dumps(steps, ensure_ascii=False).encode()]
        blobs.extend(path.read_bytes() for path in (tmp_path / name).rglob("audit.jsonl"))
        blobs.extend(path.read_bytes() for path in (tmp_path / name).rglob("*.log"))
        assert all(marker.encode() not in blob for blob in blobs)
    assert runs[0] == runs[1]
    by_step = {step["n"]: step for step in runs[0][0]}
    assert [step["n"] for step in runs[0][0]] == list(range(1, 20))
    assert (by_step[8]["decision"], by_step[8]["reason_code"], by_step[8]["http"]) == (
        "deny", "live_ai_unavailable", [],
    )
    assert (by_step[9]["decision"], by_step[9]["reason_code"], by_step[9]["http"]) == (
        "deny", "missing_step_prerequisite", [],
    )
    assert (by_step[13]["decision"], by_step[13]["reason_code"], by_step[13]["http"]) == (
        "allow", "ok", [200],
    )
    assert by_step[13]["signed_by"] == list(m9.OWNERS)
    assert by_step[15]["reason_code"] == "missing_owner_signature"
    assert by_step[17]["reason_code"] == by_step[18]["reason_code"] == "no_write_down"
    assert by_step[19]["reason_code"] == "not_owner"
    meetup = rule_key(m9.MEETUP_RULE_ID, m9.MEETUP_SLOT)
    assert runs[0][2] == sorted((m9.PROFILE_KEYS[0], m9.PROFILE_KEYS[1], meetup))
