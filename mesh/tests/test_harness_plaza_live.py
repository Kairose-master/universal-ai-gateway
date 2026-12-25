"""LIVE-P627 실제 단계기와 루프백 모델 응답을 연결한다."""

import json
import secrets
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from mesh.harness_audit import verify
from mesh.harness_plaza_live import KEY_ENV
from scripts.harness_plaza_pin_check import PINS, run_hash
from web.harness.api import RunStore, handle


@pytest.fixture
def model(monkeypatch):
    marker = secrets.token_urlsafe()
    requests = []
    rejected = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization") == "Bearer " + marker, body))
            function = body["tools"][0]["function"]
            name = function["name"]
            args = {field: schema["enum"][0] for field, schema in function["parameters"]["properties"].items()}
            variant = rejected.get(len(requests))
            if variant == "unavailable":
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"provider failure response")
                return
            if variant == "slot":
                args["slot"] = "outside-stage"
            elif variant == "tool":
                name = "memory_write"
            elif variant == "extra":
                args["extra"] = marker
            result = {"choices": [{"message": {"content": marker, "tool_calls": [{
                "id": marker, "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }]}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        monkeypatch.setenv(KEY_ENV, marker)
        monkeypatch.setenv("GATEWAY_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("GATEWAY_LLM_MODEL", "test-model")
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield marker, requests, rejected
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("bad", [False, True])
def test_live_p627_steps(tmp_path, capfd, model, bad):
    marker, requests, rejected = model
    if bad:
        rejected.update({1: "slot", 10: "tool", 11: "extra"})
    store = RunStore(tmp_path)
    status, _, data = handle("POST", "/plaza/api/run", b'{"assistant_mode":"live"}', store)
    assert status == 200
    assert json.loads(data)["live_ai"] == {"enabled": True, "model": "test-model"}
    outputs = [data]
    try:
        for owner, adapter in zip(("owner-A", "owner-B", "owner-C"),
                                  ("openai", "anthropic", "mcp"), strict=True):
            store.attach(owner, adapter)
        results = []
        wrong_confirmation = False
        for _ in range(40):
            state = store.state()
            if state["done"]:
                break
            step = next(step for step in state["steps"] if step["n"] == state["next"])
            owner = step["confirm_by"]
            if owner and not wrong_confirmation:
                exchange = store.confirm("owner-B" if owner != "owner-B" else "owner-C")
                assert exchange == {"ok": False, "reason": "not_your_confirmation"}
                assert store.state() == state
                wrong_confirmation = True
            result = store.confirm(owner) if owner else store.advance()
            results.extend(result["steps"])
            outputs.append(json.dumps(result).encode())
        assert store.state()["done"]
        assert wrong_confirmation
        assert [item["n"] for item in results] == list(range(1, 20))
        assert len(requests) == 19
        assert all(path == "/v1/chat/completions" and authorized for path, authorized, _ in requests)
        assert not any(marker in json.dumps(body) for _, _, body in requests)
        reasons = {step["n"]: step["reason_code"] for step in results}
        assert reasons[15] == "missing_owner_signature"
        if bad:
            assert {reasons[n] for n in (1, 10, 11)} == {"invalid_ai_proposal"}
            assert results[0]["decision"] == "deny"
            assert reasons[3] == reasons[17] == reasons[18] == "missing_step_prerequisite"
        else:
            assert reasons[17] == reasons[18] == "no_write_down"
            assert results[12]["signed_by"] == ["owner-A", "owner-B", "owner-C"]
        assert store.verify()["pin"]["matches"] is None
        outputs.extend(handle("GET", path, b"", store)[2] for path in (
            "/plaza/api/state", "/plaza/api/audit", "/plaza/api/export", "/plaza/api/presentation",
        ))
        outputs.extend(path.read_bytes() for path in tmp_path.rglob("audit.jsonl"))
        outputs.extend(path.read_bytes() for path in tmp_path.rglob("*.log"))
        outputs.extend(value.encode() for value in capfd.readouterr())
        assert all(marker.encode() not in value for value in outputs)
    finally:
        store._run.close()


def test_live_p627_replay_pin():
    expected = json.loads(PINS.read_text())["owners3"]
    assert run_hash(3) == run_hash(3) == expected


def test_live_p696_denials_have_deterministic_audit(tmp_path, monkeypatch, model):
    marker, requests, rejected = model
    monkeypatch.delenv("GATEWAY_LLM_MODELS", raising=False)
    monkeypatch.setenv("GATEWAY_LLM_RETRY_SCALE", "0")
    # 2단계와 10단계의 세 번 요청에 각각 503을 반환한다.
    rejected.update(dict.fromkeys((2, 3, 4, 12, 13, 14), "unavailable"))

    def execute(workdir):
        requests.clear()
        store = RunStore(workdir)

        def request(method, path, body=None):
            data = b"" if body is None else json.dumps(body).encode()
            status, _, payload = handle(method, f"/plaza/api/{path}", data, store)
            assert status == 200
            return json.loads(payload)

        try:
            state = request("POST", "run", {"assistant_mode": "live"})
            assert state["seed"] == 42
            for owner, adapter in zip(state["owners"], ("openai", "anthropic", "mcp"), strict=True):
                request("POST", "attach", {"owner": owner, "adapter": adapter})
            results = {}
            for _ in range(40):
                state = request("GET", "state")
                if state["done"]:
                    break
                step = next(step for step in state["steps"] if step["n"] == state["next"])
                owner = step["confirm_by"]
                update = request("POST", "confirm", {"owner": owner}) if owner else request("POST", "advance")
                results.update((step["n"], step) for step in update["steps"])

            assert list(results) == list(range(1, 20))
            assert len(requests) == 23
            for step in (2, 10):
                assert results[step]["decision"] == "deny"
                assert results[step]["reason_code"] == "live_ai_unavailable"
                assert results[step]["live_ai_attempts"] == {"count": 3, "errors": ["http_503"] * 3}
            assert results[3]["reason_code"] == "missing_step_prerequisite"
            audit = request("GET", "audit")
            step_map = request("GET", "presentation")["audit_steps"]
            denials = Counter(
                (step_map[f"{row['node']}:{row['seq']}"], row["reason"])
                for row in audit["rows"] if row["decision"] == "deny"
            )
            expected = {(step, result["reason_code"]) for step, result in results.items()
                        if result["decision"] == "deny"}
            assert expected <= denials.keys()
            assert all(denials[step, results[step]["reason_code"]] == 1 for step in (2, 3, 10))
            assert audit["summary"]["ok"]
            verified = request("GET", "verify")
            assert verified["ok"]
            assert verified["pin"]["matches"] is None
            chain = store._run.audit_dir() / "work" / "proposal-audit.jsonl"
            content = chain.read_bytes()
            records = [json.loads(line) for line in content.splitlines()]
            assert len(records) == 3
            for record in records:
                fields = record["fields"]
                assert all(fields[name] is None for name in ("key", "label", "content_hash", "peer_record_hash"))
            if marker.encode() in content:
                pytest.fail("제안 거부 감사에 인증 정보가 포함됐다.")
            assert b"provider failure response" not in content
            assert all(body["messages"][0]["content"].encode() not in content for _, _, body in requests)
            checked = verify(store._run.audit_dir())
            assert checked["ok"]
            assert verified["chains"]["harness"]["root"] == records[-1]["record_hash"][:16]
            return {node: info["audit_root"] for node, info in checked["nodes"].items()}
        finally:
            store._run.close()

    assert execute(tmp_path / "first") == execute(tmp_path / "second")
