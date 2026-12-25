"""(속성 ID 없음) 광장 MCP의 주인 인증과 감사 재현성을 확인한다."""

import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest

from deploy.builder_app import build_app
from deploy.tests.test_builder_app import builder_env, request
from mesh.harness_plaza import _steps
from mesh.scenarios.m9_plaza import OWNERS
from mesh.tests.test_harness_integration import assert_no_private_text

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ("plaza_state", "plaza_attach", "plaza_advance",
         "plaza_confirm", "plaza_audit", "plaza_reset")
PROTOCOL = "2025-03-26"


@contextmanager
def loopback_plaza(directory, tokens, *, stateless):
    directory.mkdir()
    token_file = directory / "plaza-tokens.json"
    token_file.touch(mode=0o600)
    token_file.write_text(json.dumps(tokens), encoding="utf-8")
    env = {
        **{key: os.environ[key] for key in ("PATH", "LANG", "TMPDIR") if key in os.environ},
        "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
        "DEMO_MODE": "1",
        "BUILDER_SURFACE": "plaza",
        "BUILDER_PLAZA_TOKENS": str(token_file) if stateless else json.dumps(tokens),
        "BUILDER_MCP_STATELESS": str(int(stateless)),
        "BUILDER_REQUEST_LOG": "1",
    }
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    env["BUILDER_PORT"] = str(port)
    with (directory / "builder.log").open("w+b") as output:
        process = subprocess.Popen(
            [sys.executable, "-m", "deploy.builder_app"],
            cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
        )
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=30) as client:
                deadline = time.monotonic() + 10
                while process.poll() is None and time.monotonic() < deadline:
                    try:
                        ready = client.get("/healthz", timeout=0.5)
                    except httpx.TransportError:
                        time.sleep(0.05)
                        continue
                    if ready.status_code == 200:
                        break
                else:
                    pytest.fail("광장 빌더가 제한 시간 안에 기동하지 않았다.")
                yield client
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                raise
            output.seek(0)
            log = output.read()
            assert all(token.encode() not in log for token in tokens.values())
        assert process.returncode == 0


class PlazaClient:
    def __init__(self, http, tokens, stateless, record):
        self.http = http
        self.tokens = tokens
        self.stateless = stateless
        self.record = record
        self.sessions = {}
        self.request_id = 0

    def rpc(self, owner, method, params=None, *, status=200, headers=None, label=None):
        self.request_id += 1
        body = {"jsonrpc": "2.0", "method": method}
        if method != "notifications/initialized":
            body["id"] = self.request_id
        if params is not None:
            body["params"] = params
        outgoing = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": PROTOCOL}
        if owner is not None:
            outgoing["Authorization"] = f"Bearer {self.tokens.get(owner, 'invalid-test-token')}"
        if owner in self.sessions:
            outgoing["Mcp-Session-Id"] = self.sessions[owner]
        response = self.http.post("/mcp", headers={**outgoing, **(headers or {})}, json=body)
        assert all(token.encode() not in response.content for token in self.tokens.values())
        assert all(token not in str(response.headers) for token in self.tokens.values())
        assert_no_private_text(response.content)
        assert response.status_code == status, (method, response.text)
        if status == 401:
            assert response.headers["www-authenticate"] == "Bearer"
            result = response.json()["error"]["message"]
        elif status == 202:
            result = "초기화 알림 수락"
        elif status != 200:
            result = "다른 주인의 세션 거부"
        else:
            session = response.headers.get("Mcp-Session-Id")
            if method == "initialize" and not self.stateless:
                assert session
                self.sessions[owner] = session
            else:
                assert session is None or session == self.sessions.get(owner)
            if response.headers["content-type"].startswith("text/event-stream"):
                data, = (line[5:].strip() for line in response.text.splitlines() if line.startswith("data:"))
                reply = json.loads(data)
            else:
                reply = response.json()
            assert reply["id"] == self.request_id
            result = reply["result"]
        if method != "tools/call":
            if isinstance(result, dict):
                result_label = (
                    ", ".join(tool["name"] for tool in result["tools"])
                    if "tools" in result else f'{result["serverInfo"]["name"]} / {result["protocolVersion"]}'
                )
            else:
                result_label = result
            self.record(label or f"{method} {owner or '헤더 없음'}", status, result_label)
        return result

    def call(self, name, caller=OWNERS[0], **arguments):
        result = self.rpc(caller, "tools/call", {"name": name, "arguments": arguments})
        payload = result["structuredContent"]
        assert json.loads(result["content"][0]["text"]) == payload
        assert bool(result.get("isError")) == (payload.get("ok") is False or "error" in payload)
        if "reason" in payload:
            detail = payload["reason"]
        elif "steps" in payload and "status" in payload:
            outcomes = ", ".join(
                f'{step["n"]}:{step["reason_code"]}/{",".join(map(str, step["http"]))}'
                for step in payload["steps"]
            )
            detail = f'{payload["status"]}, 다음 {payload["state"]["next"]}, 판정 {outcomes or "대기"}'
        elif name == "plaza_audit":
            detail = f'검증 {payload["verification"]["ok"]}, 행 {len(payload["rows"])}, 링크 {payload["summary"]["links"]}'
        elif name == "plaza_attach":
            detail = f'{payload["owner"]} / {payload["adapter"]}'
        else:
            detail = f'시드 {payload["seed"]}, 다음 {payload["next"]}, 완료 {payload["done"]}'
        self.record(f"{name} {caller}", 200, detail)
        return payload


def run_flow(client):
    initial = client.call("plaza_state")
    assert initial["seed"] == 42 and initial["attached"] == {} and initial["next"] == 1
    assert client.call("plaza_advance")["reason"] == "blocked"
    assert client.call("plaza_attach", owner=OWNERS[1], adapter="openai") == {
        "ok": False, "reason": "not_your_attachment",
    }
    for owner, adapter in zip(OWNERS, ("openai", "anthropic", "mcp"), strict=True):
        attached = client.call("plaza_attach", caller=owner, owner=owner, adapter=adapter)
        assert (attached["owner"], attached["adapter"]) == (owner, adapter)

    steps = []
    state = client.call("plaza_state")
    while not state["done"]:
        current = state["steps"][state["next"] - 1]
        owner = current["confirm_by"]
        if owner is None:
            update = client.call("plaza_advance")
        else:
            if current["n"] == 3:
                denial = {"ok": False, "reason": "not_your_confirmation"}
                assert client.call("plaza_confirm", caller=OWNERS[1], owner=owner) == denial
                assert client.call("plaza_confirm", caller=OWNERS[1], owner=OWNERS[1]) == denial
                assert client.call("plaza_state") == state
            update = client.call("plaza_confirm", caller=owner, owner=owner)
        assert update["ok"]
        steps.extend(update["steps"])
        assert update["state"] != state
        state = update["state"]

    audit = client.call("plaza_audit")
    assert [(s["n"], s["decision"], s["reason_code"], s["http"]) for s in steps] == [
        (spec[0], *spec[7:10]) for spec in _steps(3)
    ]
    assert audit["summary"]["ok"] and audit["verification"]["ok"]
    assert audit["summary"]["rows"] == len(audit["rows"]) > 0
    full_result = {"ok": True, "state": state, "steps": steps, "audit": audit["verification"]}
    canonical = json.dumps(full_result, ensure_ascii=False, sort_keys=True).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
    assert digest == json.loads((ROOT / "scripts/harness_plaza_pin.json").read_text())["owners3"]
    assert client.call("plaza_reset") == initial
    assert client.call("plaza_audit")["rows"] == []
    return audit, digest


def verify_http(tmp_path, record=lambda *_: None):
    tokens = {owner: secrets.token_urlsafe(32) for owner in OWNERS}
    results = []
    for stateless in (False, True):
        mode = "stateless" if stateless else "stateful"
        with loopback_plaza(tmp_path / mode, tokens, stateless=stateless) as http:
            def setup_record(*values):
                record(mode, "준비", *values)

            for route, status, body in (
                ("/healthz", 200, b'{"ok":true,"mode":"demo-fixed"}'),
                ("/health", 200, b'{"ok":true}'),
                ("/plaza/api/state", 404, b'{"error":"not_found"}'),
                ("/demo/health", 404, b'{"error":"not_found"}'),
                ("/mcp/", 404, b'{"error":"not_found"}'),
            ):
                response = http.get(route)
                assert (response.status_code, response.content) == (status, body)
                setup_record(f"GET {route}", response.status_code, response.text)
            client = PlazaClient(http, tokens, stateless, setup_record)
            client.rpc(None, "tools/list", status=401)
            client.rpc("invalid", "tools/list", status=401)
            for owner in OWNERS:
                init = client.rpc(owner, "initialize", {
                    "protocolVersion": PROTOCOL, "capabilities": {},
                    "clientInfo": {"name": "plaza-test", "version": "1"},
                })
                assert init["protocolVersion"] == PROTOCOL
                client.rpc(owner, "notifications/initialized", status=202)
                tools = client.rpc(owner, "tools/list")["tools"]
                assert tuple(tool["name"] for tool in tools) == TOOLS
                for tool in tools:
                    assert re.search("[가-힣]", tool["description"])
                    for field in tool["inputSchema"]["properties"].values():
                        assert re.search("[가-힣]", field["description"])
            if not stateless:
                client.rpc(OWNERS[1], "tools/list", status=404,
                           headers={"Mcp-Session-Id": client.sessions[OWNERS[0]]},
                           label="다른 주인의 세션으로 tools/list")
            for number in range(1, 2 if stateless else 3):
                def run_record(*values):
                    record(mode, number, *values)

                client.record = run_record
                audit, digest = run_flow(client)
                results.append((audit, digest))
                record(mode, number, "전체 결과 SHA-256", "—", digest)
    assert results[0] == results[1] == results[2]


def test_live_p613_plaza_http_reproducibility(tmp_path):
    verify_http(tmp_path)


def test_live_p613_rejects_invalid_token_tables(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("BUILDER_SURFACE", "plaza")
    monkeypatch.setenv("GATEWAY_SCENARIO", "S1")
    for value in (
        "", "{}", json.dumps(dict(zip(OWNERS, ("one", "two", ""), strict=True))),
        json.dumps(dict.fromkeys(OWNERS, "duplicate")),
        '{"owner-A":"first","owner-A":"second","owner-B":"third","owner-C":"fourth"}',
    ):
        monkeypatch.setenv("BUILDER_PLAZA_TOKENS", value)
        with pytest.raises(SystemExit, match="BUILDER_PLAZA_TOKENS"):
            build_app()


def test_live_p613_existing_surfaces(builder_env, monkeypatch):
    monkeypatch.setenv("BUILDER_MCP_STATELESS", "1")
    monkeypatch.setenv("BUILDER_PLAZA_TOKENS", "unused")
    mcp = build_app()
    assert request(mcp, "GET", "/health").content == b'{"ok":true}'
    unauthorized = request(mcp, "POST", "/mcp", json={})
    assert unauthorized.status_code == 401
    assert unauthorized.content == (
        b'{"jsonrpc":"2.0","id":null,"error":{"code":-32001,"message":"authentication_failed"}}'
    )
    monkeypatch.setenv("BUILDER_SURFACE", "demo")
    demo = build_app()
    assert request(demo, "GET", "/demo/health").content == b'{"ok":true,"demo_mode":true}'
    assert request(demo, "POST", "/mcp", json={}).content == b'{"error":"not_found"}'
    for app in (mcp, demo):
        assert request(app, "GET", "/healthz").content == b'{"ok":true,"mode":"demo-fixed"}'
