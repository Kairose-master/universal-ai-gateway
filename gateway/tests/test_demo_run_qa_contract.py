"""TestClient coverage for the /demo/run QA contract."""

import pytest
from fastapi.testclient import TestClient

from gateway import api


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setattr(api, "_response_cache", {})
    monkeypatch.setattr(api, "_in_flight", {})
    monkeypatch.setattr(api, "_last_state", None)
    return TestClient(api.create_app(warmup=False))


def test_qa_5_sec_iso_p02_sec_am1_p02_s2_p15_run_state_is_isolated(client):
    """QA-5, SEC-ISO-P02, SEC-AM1-P02, S2-P15: prior S3 state cannot affect S2."""
    request = {"scenario": "S2", "seed": 42}
    baseline = client.post("/demo/run", json=request).raise_for_status().json()

    client.post("/demo/run", json={"scenario": "S3", "seed": 42}).raise_for_status()
    # Exercise a fresh S2 computation followed by the normal cached request.
    api._response_cache.pop(("S2", 42))
    first = client.post("/demo/run", json=request).raise_for_status().json()
    second = client.post("/demo/run", json=request).raise_for_status().json()

    assert first == second == baseline
    assert client.get("/demo/state").raise_for_status().json() == second["state"]


@pytest.mark.parametrize("seed", [0, -1, 41, 44, 42.0, "42", True, None])
def test_qa_6_non_contract_seed_returns_400(client, seed):
    """QA-6: the seed must be the integer 42."""
    assert client.post("/demo/run", json={"scenario": "S2", "seed": seed}).status_code == 400


def test_qa_10_top_level_response_fields_match_contract(client):
    """QA-10: the response has exactly the nine listed top-level fields."""
    body = client.post("/demo/run", json={"scenario": "S1", "seed": 42}).raise_for_status().json()
    assert set(body) == {
        "scenario", "verdicts", "steps_auto", "steps_held", "audit_root",
        "pass", "state", "trace", "pending_t2",
    }


def test_qa_1_s1_p07_shared_memory_has_no_records(client):
    """QA-1, S1-P07: S1 leaves no shared-memory records after the held WD."""
    # test_demo_run.py covers the exact WD verdict under SEC-S16-P02.
    body = client.post("/demo/run", json={"scenario": "S1", "seed": 42}).raise_for_status().json()
    assert body["state"]["memory"]["shared"] == []
