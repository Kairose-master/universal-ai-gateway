"""Review-2 A-M1 and A-L1 regression tests for the public demo endpoint.

SEC-AM1-P01: the body cap (1024 bytes) is enforced before JSON parsing.
SEC-AM1-P02: the official /demo/run body is cached by (scenario, seed); a cache hit returns the
same bytes as the first 200 response.
SEC-AM1-P03: concurrent first requests for one (scenario, seed) share a single run(); only
distinct in-flight computations take a slot, and the third distinct one gets 429.
SEC-AM1-P04: a timed-out worker keeps its slot until it finishes (504 for the waiter, 429 for
other computations meanwhile, 408 for a slow body).
SEC-AM1-P05: only a finished 200 body is cached; 4xx and 5xx results are not cached.
SEC-AM1-P08: DEMO_MODE=1 startup prefills S1–S3 (seed 42); after health is ok, concurrent
official requests are all 200 and the response bytes match per scenario.
"""

import asyncio
import json
import threading

import httpx
import pytest
from fastapi.testclient import TestClient

from gateway import api


@pytest.fixture(autouse=True)
def fresh_cache(monkeypatch):
    """Each test starts with an empty response cache and no in-flight computation."""
    monkeypatch.setattr(api, "_response_cache", {})
    monkeypatch.setattr(api, "_in_flight", {})
    monkeypatch.setattr(api, "_last_state", None)


def _client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=api.create_app(warmup=False)), base_url="http://test")


def test_sec_am1_p01_body_cap_precedes_json_parsing():
    """SEC-AM1-P01"""
    client = TestClient(api.create_app(warmup=False))
    deep = b"[" * 100_000 + b"]" * 100_000
    assert client.post("/demo/run", content=deep).status_code == 413
    assert client.post("/demo/run", content=iter((deep[:600], deep[600:]))).status_code == 413
    assert client.post("/demo/run", content=b'{"scenario":').status_code == 400


def test_am1_p02_cached_demo_run_bytes_match_first_response():
    """SEC-AM1-P02: same input, same bytes. The cache-hit body equals the first S1 200 body."""
    client = TestClient(api.create_app(warmup=False))
    first = client.post("/demo/run", json={"scenario": "S1", "seed": 42})
    assert first.status_code == 200
    assert ("S1", 42) in api._response_cache
    second = client.post("/demo/run", json={"scenario": "S1", "seed": 42})
    assert second.status_code == 200
    assert first.content and second.content
    assert second.content == first.content == api._response_cache[("S1", 42)][0]


def test_sec_am1_p03_single_flight_and_distinct_computations_share_two_slots(monkeypatch):
    """SEC-AM1-P03"""
    release = threading.Event()
    calls: list[str] = []
    calls_lock = threading.Lock()
    real_run = api.run

    def blocked_run(scenario, seed, **kwargs):
        with calls_lock:
            calls.append(scenario)
        release.wait(3)
        return real_run(scenario, seed, **kwargs)

    monkeypatch.setattr(api, "run", blocked_run)
    monkeypatch.setattr(api, "_run_slots", threading.BoundedSemaphore(2))

    async def check():
        async with _client() as client:
            async def post(scenario):
                return await client.post("/demo/run", json={"scenario": scenario, "seed": 42})

            s1 = [asyncio.create_task(post("S1")) for _ in range(12)]
            s2 = asyncio.create_task(post("S2"))
            try:
                for _ in range(200):
                    if len(calls) == 2 and len(api._in_flight) == 2:
                        break
                    await asyncio.sleep(0.01)
                assert sorted(calls) == ["S1", "S2"]
                # Both slots are held by distinct computations: a third distinct one is busy.
                busy = await post("S3")
                assert busy.status_code == 429
                assert busy.json() == {"error": "demo is busy"}
            finally:
                release.set()
            s1_responses = await asyncio.gather(*s1)
            s2_response = await s2
            assert [r.status_code for r in s1_responses] == [200] * 12
            assert s2_response.status_code == 200
            assert len({r.content for r in s1_responses}) == 1
            assert sorted(calls) == ["S1", "S2"]  # one run() per (scenario, seed)
            assert api._in_flight == {}
            # Slots are free again, and the cached S1 does not take one.
            assert (await post("S3")).status_code == 200
            assert (await post("S1")).content == s1_responses[0].content
            assert sorted(calls) == ["S1", "S2", "S3"]

    asyncio.run(check())


def test_sec_am1_p05_failed_run_is_not_cached(monkeypatch):
    """SEC-AM1-P05: only a finished 200 body is cached; 4xx/5xx results are not."""
    def failing_run(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(api, "run", failing_run)
    client = TestClient(api.create_app(warmup=False), raise_server_exceptions=False)
    assert client.post("/demo/run", json={"scenario": "S2", "seed": 42}).status_code == 500
    assert client.post("/demo/run", json={"scenario": "S9", "seed": 42}).status_code == 400
    assert client.post("/demo/run", json={"scenario": "S2", "seed": 43}).status_code == 400
    assert api._response_cache == {} and api._in_flight == {}


def test_sec_am1_p04_limit_keeps_timed_out_worker_in_its_slot(monkeypatch):
    """SEC-AM1-P04"""
    entered = threading.Event()
    finish = threading.Event()

    def blocked_run(*args, **kwargs):
        entered.set()
        finish.wait(3)
        return {"state": {}}, None

    monkeypatch.setattr(api, "run", blocked_run)
    monkeypatch.setattr(api, "_run_slots", threading.BoundedSemaphore(1))
    monkeypatch.setattr(api, "REQUEST_TIMEOUT_SECONDS", 0.2)

    async def check():
        async with _client() as client:
            async def post(scenario="S1"):
                return await client.post("/demo/run", json={"scenario": scenario, "seed": 42})

            first = asyncio.create_task(post())
            try:
                assert await asyncio.to_thread(entered.wait, 2)
                assert (await client.get("/demo/health")).status_code == 200
                # The blocked S1 worker holds the only slot; a distinct computation is busy.
                assert (await post("S2")).status_code == 429
                assert (await first).status_code == 504
                # The timed-out worker still holds its slot.
                assert (await post("S2")).status_code == 429
            finally:
                finish.set()
                await first

            async def slow_body():
                yield b"{"
                await asyncio.sleep(2)
            response = await client.post("/demo/run", content=slow_body())
            assert response.status_code == 408
            # Wait for the worker to relinquish its slot.
            for _ in range(200):
                if api._run_slots.acquire(blocking=False):
                    api._run_slots.release()
                    break
                await asyncio.sleep(0.01)
            else:
                raise AssertionError("worker kept its slot after finishing")
            assert api._in_flight == {}

    asyncio.run(check())


def test_am1_p06_slot_and_timeout_constants_are_pinned():
    """SEC-AM1-P06: the live constants are 2 slots and 5 seconds, not a monkeypatched stand-in."""
    assert api.REQUEST_TIMEOUT_SECONDS == 5
    assert api.MAX_BODY_BYTES == 1024
    slots = api._run_slots
    assert isinstance(slots, threading.BoundedSemaphore)
    # A fresh BoundedSemaphore(n)._value is n in CPython.
    assert getattr(slots, "_initial_value", None) in (2, None)
    acquired = 0
    try:
        while slots.acquire(blocking=False):
            acquired += 1
            if acquired > 4:
                break
        assert acquired == 2
    finally:
        for _ in range(acquired):
            slots.release()


def test_am1_p07_recursion_error_during_json_parse_is_400(monkeypatch):
    """SEC-AM1-P07: RecursionError during JSON parse becomes 400, not 500.

    A body under the 1024-byte cap cannot actually reach CPython's default
    recursion limit, so this test drives the except clause directly.
    """
    client = TestClient(api.create_app(warmup=False))

    def boom(_raw):
        raise RecursionError("synthetic nesting")

    monkeypatch.setattr(api, "_parse_json_body", boom)
    response = client.post("/demo/run", content=b'{"scenario":"S1","seed":42}',
                           headers={"content-type": "application/json"})
    assert response.status_code == 400
    assert response.json() == {"error": "body must be JSON"}


def test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match():
    """SEC-AM1-P08: after DEMO_MODE=1 startup warmup, concurrent official
    /demo/run requests are all 200 with identical bytes (and v3 roots)."""
    from tests.test_demo_run import STEP_COUNTS, V3_ROOTS

    application = api.create_app()
    assert api._demo_cache_ready is True
    for scenario in ("S1", "S2", "S3"):
        assert (scenario, 42) in api._response_cache

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application), base_url="http://test"
        ) as client:
            health = await client.get("/demo/health")
            assert health.status_code == 200
            assert health.json() == {"ok": True, "demo_mode": True}

            async def post(scenario: str):
                return await client.post("/demo/run", json={"scenario": scenario, "seed": 42})

            tasks = [asyncio.create_task(post(s)) for s in ("S1", "S2", "S3") * 16]
            responses = await asyncio.gather(*tasks)
            assert all(r.status_code == 200 for r in responses)
            for scenario in ("S1", "S2", "S3"):
                bodies = [r.content for r, s in zip(responses, ("S1", "S2", "S3") * 16) if s == scenario]
                assert len(bodies) == 16
                assert len(set(bodies)) == 1
                assert bodies[0] == api._response_cache[(scenario, 42)][0]
                payload = json.loads(bodies[0])
                assert payload["pass"] is True
                assert payload["audit_root"] == V3_ROOTS[scenario]
                assert (payload["steps_auto"], payload["steps_held"]) == STEP_COUNTS[scenario]

    asyncio.run(check())
