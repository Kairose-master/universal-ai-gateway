"""LIVE-P574 빌더 광장 위임과 배포 파일 경계를 확인한다."""

import asyncio
import json
import sys
from threading import Event
from types import ModuleType

import httpx
import pytest

from deploy.builder_app import BuilderApp
from deploy.tests.test_builder_app import builder, builder_env, demo_builder, request
from deploy.tests.test_dockerfile_copy_imports import _copy_image_files
from gateway.host_check import HostCheck, allowed_hosts


class MockStore:
    def __init__(self, workdir):
        self.attached = {}


def mock_handle(method, path, body, store):
    headers = {"Content-Type": "application/json", "Cache-Control": "no-store"}
    status = 200
    if path == "/plaza/api/state" and method == "GET":
        payload = {"seed": 42, "attached": store.attached, "done": False}
    elif path == "/plaza/api/attach" and method == "POST":
        try:
            payload = json.loads(body)
        except ValueError:
            status, payload = 400, {"error": "invalid_json"}
        else:
            store.attached[payload["owner"]] = payload["adapter"]
    elif path == "/plaza/api/state":
        headers["Allow"] = "GET"
        status, payload = 405, {"error": "method_not_allowed"}
    else:
        status, payload = 404, {"error": "not_found"}
    return status, headers, json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()


@pytest.fixture
def plaza_api(monkeypatch):
    module = ModuleType("web.harness.api")
    module.handle = mock_handle
    module.RunStore = MockStore
    monkeypatch.setitem(sys.modules, module.__name__, module)
    return module


def test_live_p574_demo_route(demo_builder, plaza_api):
    state = request(demo_builder, "GET", "/plaza/api/state?probe=1")
    assert state.status_code == 200
    assert state.content == b'{"attached":{},"done":false,"seed":42}'
    assert state.headers["cache-control"] == "no-store"
    assert state.headers["content-type"] == "application/json"
    attachment = b'{"adapter":"openai","owner":"owner-A"}'
    attached = request(demo_builder, "POST", "/plaza/api/attach", content=attachment)
    assert (attached.status_code, attached.content) == (200, attachment)
    assert request(demo_builder, "GET", "/plaza/api/state").json()["attached"] == {
        "owner-A": "openai"
    }
    invalid = request(demo_builder, "POST", "/plaza/api/attach", content=b"{")
    assert (invalid.status_code, invalid.content) == (400, b'{"error":"invalid_json"}')
    wrong_method = request(demo_builder, "POST", "/plaza/api/state")
    assert wrong_method.status_code == 405
    assert wrong_method.headers["allow"] == "GET"
    for path in ("/plaza", "/plaza-other/api/state", "/plaza/missing"):
        assert request(demo_builder, "GET", path).status_code == 404


def test_live_p574_surface_and_host(builder, demo_builder, plaza_api, monkeypatch):
    def unexpected(*args):
        pytest.fail("광장 API가 호출됐다.")

    monkeypatch.setattr(plaza_api, "handle", unexpected)
    for method, path in (("GET", "/plaza/api/state"), ("POST", "/plaza/api/attach")):
        missing = request(builder, method, path, content=b"x" * 4097)
        assert (missing.status_code, missing.content) == (404, b'{"error":"not_found"}')
        guarded = HostCheck(demo_builder, allowed_hosts(None))
        rejected = request(guarded, method, path, headers={"Host": "outside.invalid"})
        assert (rejected.status_code, rejected.content) == (400, b'{"error":"invalid_host"}')


@pytest.mark.parametrize("max_body_bytes", [32, 65536])
@pytest.mark.parametrize("streamed", [False, True])
def test_live_p574_body_limit(demo_builder, plaza_api, max_body_bytes, streamed):
    demo_builder.max_body_bytes = max_body_bytes
    payload = b'{"adapter":"openai","owner":"owner-A"}' if max_body_bytes > 32 else b"{"
    limit = min(max_body_bytes, 4096)
    exact = payload.ljust(limit, b" ")

    async def chunks():
        yield exact
        yield b"x"

    oversized = request(
        demo_builder, "POST", "/plaza/api/attach",
        content=chunks() if streamed else exact + b"x",
    )
    assert (oversized.status_code, oversized.content) == (413, b'{"error":"body_too_large"}')
    accepted = request(demo_builder, "POST", "/plaza/api/attach", content=exact)
    assert accepted.status_code == (200 if max_body_bytes > 32 else 400)


def test_live_p574_post_timeout(demo_builder, plaza_api, monkeypatch):
    release = Event()

    def slow_handle(*args):
        release.wait(5)
        return mock_handle(*args)

    monkeypatch.setattr(plaza_api, "handle", slow_handle)
    demo_builder.timeout_seconds = 0.1

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=demo_builder), base_url="http://test",
        ) as client:
            try:
                response = await client.post("/plaza/api/attach", content=b"{")
                assert (response.status_code, response.content) == (
                    504, b'{"error":"request_timeout"}',
                )
            finally:
                release.set()

    asyncio.run(exercise())


def test_live_p574_missing_api_and_legacy(demo_builder, monkeypatch):
    monkeypatch.setitem(sys.modules, "web.harness.api", None)
    for method in ("GET", "POST"):
        missing = request(demo_builder, method, "/plaza/api/state", content=b"x" * 4097)
        assert (missing.status_code, missing.content) == (404, b'{"error":"not_found"}')

    baseline = BuilderApp(demo_builder.app, demo_builder.paths)
    cases = (
        ("GET", "/healthz", b""), ("HEAD", "/healthz", b""),
        ("GET", "/demo/health", b""), ("GET", "/demo/approval", b""),
        ("POST", "/demo/run", b'{"scenario":"S1","seed":42}'), ("GET", "/demo/state", b""),
        ("GET", "/demo/run", b""), ("POST", "/demo/run", b"{"),
        ("POST", "/demo/run", b"x" * 1025), ("GET", "/missing", b""),
    )
    for method, path, data in cases:
        before = request(baseline, method, path, content=data)
        after = request(demo_builder, method, path, content=data)
        assert (before.status_code, before.headers, before.content) == (
            after.status_code, after.headers, after.content,
        )


def test_live_p574_image_file_rules(tmp_path):
    _copy_image_files(tmp_path)
    secret_names = (
        "secret", "cookie", "vault", "token", "credential",
        "api_key", "api-key", "private_key", "private-key",
    )
    for path in tmp_path.rglob("*"):
        if path.is_file():
            name = path.name.lower()
            assert "tests" not in path.relative_to(tmp_path).parts
            assert not name.startswith(("test_", ".env"))
            assert path.suffix.lower() not in {".pem", ".key"}
            assert not any(
                part in name for part in secret_names
                if part != "token" or path.relative_to(tmp_path).as_posix() != "deploy/token_policy.py"
            )
