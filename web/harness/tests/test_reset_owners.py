"""LIVE-P593 초기화 입력과 실제 빌더의 두 주인 흐름을 확인한다."""

import asyncio
import json
import shutil
import subprocess

import httpx
import pytest

from deploy.builder_app import BuilderApp
from web.harness.api import STATIC, RunStore, handle


def test_live_p593_reset_owners(tmp_path):
    store = RunStore(tmp_path, owners=2)
    path = "/plaza/api/reset"
    state = store.state()
    assert state["owners"] == ["owner-A", "owner-B"]
    store.attach("owner-A", "openai")
    attached = store.state()
    for body in (b'{"owners":1}', b'{"owners":4}', b'{"owners":null}', b'{"owners":"2"}',
                 b'{"owners":2.0}', b'{"owners":true}', b'{"owners":[]}', b'[]', b'{'):
        assert handle("POST", path, body, store)[0] == 400
        assert store.state() == attached
    status, _, payload = handle("POST", path, b'{"owners":2}', store)
    assert status == 200 and json.loads(payload) == state
    status, _, three = handle("POST", path, b'{"owners":3}', store)
    assert status == 200 and json.loads(three)["owners"] == ["owner-A", "owner-B", "owner-C"]
    assert set(json.loads(three)) == set(state)
    for body in (b"", b"{}"):
        assert handle("POST", path, body, store)[2] == three


def test_live_p593_builder_repeat():
    async def exercise():
        async def fallback(scope, receive, send):
            pytest.fail("빌더가 광장 요청을 전달하지 않았다.")

        app = BuilderApp(fallback, set(), plaza_enabled=True)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            async def trace():
                payloads = []

                async def call(method, route, **kwargs):
                    response = await client.request(method, f"/plaza/api/{route}", **kwargs)
                    assert response.status_code == 200
                    payloads.append(response.content)
                    return response.json()

                state = await call("POST", "reset", json={"owners": 2})
                assert state["owners"] == ["owner-A", "owner-B"]
                for owner, adapter in (("owner-A", "openai"), ("owner-B", "anthropic")):
                    assert (await call("POST", "attach", json={"owner": owner, "adapter": adapter}))["owner"] == owner
                unknown = {"ok": False, "reason": "unknown_owner"}
                assert await call("POST", "attach", json={"owner": "owner-C", "adapter": "mcp"}) == unknown
                assert await call("POST", "confirm", json={"owner": "owner-C"}) == unknown

                confirmations = []
                while not state["done"]:
                    current = next(step for step in state["steps"] if step["n"] == state["next"])
                    owner = current["confirm_by"]
                    if owner:
                        confirmations.append((current["n"], owner))
                        wrong = "owner-B" if owner == "owner-A" else "owner-A"
                        assert await call("POST", "confirm", json={"owner": wrong}) == {
                            "ok": False, "reason": "not_your_confirmation",
                        }
                        assert await call("GET", "state") == state
                        update = await call("POST", "confirm", json={"owner": owner})
                    else:
                        update = await call("POST", "advance")
                    assert update["ok"] and update["state"] != state
                    state = update["state"]
                assert confirmations == [
                    (3, "owner-A"), (6, "owner-B"), (13, "owner-A"), (13, "owner-B"),
                    (15, "owner-A"), (18, "owner-A"), (18, "owner-B"),
                ]
                audit = await call("GET", "audit")
                assert audit["summary"]["ok"] and audit["summary"]["links"] == 13
                assert audit["summary"]["rows"] == len(audit["rows"])
                return payloads

            try:
                for path, name in (("/plaza/", "index.html"), ("/plaza/static/harness.js", "harness.js")):
                    response = await client.get(path)
                    assert response.status_code == 200
                    assert response.content == (STATIC / name).read_bytes()
                assert await trace() == await trace()
            finally:
                if app._plaza_store is not None:
                    await client.post("/plaza/api/reset")
                    app._plaza_directory.cleanup()

    asyncio.run(exercise())


@pytest.fixture
def two_owner_advance_enabled(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js가 필요하다.")
    store = RunStore(tmp_path, owners=2)
    store.attach("owner-A", "openai")
    store.attach("owner-B", "anthropic")
    check = """
const ui = require(process.argv[1]);
const state = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(ui.advanceEnabled(state)));
"""
    result = subprocess.run(
        [node, "-e", check, str(STATIC / "harness.js")],
        input=json.dumps(store.state()), text=True, capture_output=True, check=True, timeout=10,
    )
    return json.loads(result.stdout)


def test_live_p593_two_owner_ui_advance(two_owner_advance_enabled):
    assert two_owner_advance_enabled is True
