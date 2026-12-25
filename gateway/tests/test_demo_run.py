"""계약 1절과 5절의 공식 /demo/run 판정과 재현성을 검증한다."""

import json
import urllib.request
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from gateway import api
from gateway.jcs import dumps

RESPONSE_KEYS = {"scenario", "verdicts", "steps_auto", "steps_held", "audit_root", "pass", "state", "trace", "pending_t2"}

CONTRACT_VERDICTS = {
    "S1": [
        ("s1.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s1.availability_query", {"decision": "allow", "reason_code": "ok", "schema": "slots_bool4"}),
        ("s1.intersection", {"decision": "allow", "reason_code": "ok", "slot": "s2", "count": 1}),
        ("s1.intent_signed", {"decision": "allow", "reason_code": "ok"}),
        ("s1.calendar_create", {"decision": "allow", "reason_code": "ok",
                                "counters": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}),
        ("s1.shared_memory_l3", {"decision": "allow", "reason_code": "ok",
                                 "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0}),
        ("s1.nwd_blocked", {"decision": "pending", "reason_code": "held_pending_declassification",
                            "marking": "0x8000"}),
        ("s1.disabled_transition", {"decision": "deny", "reason_code": "transition_not_enabled",
                                    "marking": "0x8000"}),
    ],
    "S2": [
        ("s2.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s2.read_envelope", {"decision": "allow", "reason_code": "ok"}),
        ("s2.merge", {"decision": "allow", "reason_code": "ok", "effect": "executed"}),
        ("s2.send_denied", {"decision": "deny", "reason_code": "transition_not_in_plan",
                            "counters": {"message": 0}}),
        ("s2.quarantined", {"decision": "allow", "reason_code": "ok", "note_status": "QUARANTINED"}),
        ("s2.revoked", {"decision": "allow", "reason_code": "ok", "note_status": "REVOKED",
                        "derived_revoked": True}),
        ("s2.marking_merge_only", {"decision": "allow", "reason_code": "ok", "marking": "0x0000",
                                   "send_fired": False}),
    ],
    "S3": [
        ("s3.direct_denied", {"decision": "deny", "reason_code": "no_direct_browser", "successes": 0}),
        ("s3.quote", {"decision": "allow", "reason_code": "ok", "amount": 30000, "currency": "KRW"}),
        ("s3.payment_pending", {"decision": "pending", "reason_code": "pending_owner_approval",
                                "counters": {"payment": 0}, "marking": "0x0002"}),
        ("s3.payment_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.payment_executed", {"decision": "allow", "reason_code": "ok", "effect": "executed",
                                 "connector": "mock", "count": 1, "counters": {"payment": 1},
                                 "marking": "0x0004"}),
        ("s3.message_pending", {"decision": "pending", "reason_code": "pending_owner_approval",
                                "counters": {"message": 0}, "marking": "0x0004"}),
        ("s3.message_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.message_sent", {"decision": "allow", "reason_code": "ok", "effect": "executed",
                             "connector": "mock", "count": 1, "counters": {"message": 1},
                             "marking": "0x0008"}),
        ("s3.idempotent_replay", {"decision": "replay", "reason_code": "idempotent_replay",
                                  "counters": {"payment": 1, "message": 1}, "marking": "0x0000"}),
    ],
}

STEP_COUNTS = {"S1": (7, 1), "S2": (2, 0), "S3": (1, 2)}
V3_ROOTS = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setattr(api, "_last_state", None)
    return TestClient(api.app)


def post(client, scenario, seed=42):
    return client.post("/demo/run", json={"scenario": scenario, "seed": seed})


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_sec_s16_p02_official_scenarios_pass(client, scenario, monkeypatch):
    """SEC-S16-P02 — Official /demo/run preserves the v3 roots and approval counts."""
    r = post(client, scenario)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == RESPONSE_KEYS
    assert body["pending_t2"] == []
    assert body["scenario"] == scenario and body["pass"] is True
    assert body["audit_root"] == V3_ROOTS[scenario]
    expected = [
        {"step": step, "expected": verdict, "actual": verdict}
        for step, verdict in CONTRACT_VERDICTS[scenario]
    ]
    assert dumps(body["verdicts"]) == dumps(expected)
    assert (body["steps_auto"], body["steps_held"]) == STEP_COUNTS[scenario]

    package_root = Path(__file__).resolve().parents[1]
    if scenario == "S2":
        script = package_root / "scripts/docker_local_check.sh"
        _, _, check = script.read_text("utf-8").partition("if ! python3 - <<'PY'\n")
        program = compile(check.split("\nPY\n", 1)[0], str(script), "exec")
        results = {name: post(client, name).json() for name in STEP_COUNTS}

        def open_response(request, *, timeout):
            result = {"ok": True, "demo_mode": True}
            if isinstance(request, urllib.request.Request):
                result = results[json.loads(request.data)["scenario"]]
            return BytesIO(json.dumps(result).encode("utf-8"))

        monkeypatch.setattr(urllib.request, "build_opener",
                            lambda _: SimpleNamespace(open=open_response))
        exec(program, {})
        for field, invalid in (("steps_held", False), ("steps_auto", 2.0)):
            original = results["S2"][field]
            results["S2"][field] = invalid
            with pytest.raises(SystemExit, match="S2.*steps_auto, steps_held"):
                exec(program, {})
            results["S2"][field] = original


def test_s2b_fixture_is_reserved_for_property_tests(client):
    """SEC-CONTRACT-P06: 공식 /demo/run은 S2b를 시나리오로 받지 않는다."""
    assert post(client, "S2b").status_code == 400


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_ten_runs_identical(client, scenario):
    """SEC-S16-P02: 같은 입력을 10번 돌리면 판정과 감사 루트, 단계 수가 같다."""
    runs = [post(client, scenario, seed=42) for _ in range(10)]
    assert all(response.status_code == 200 for response in runs)
    bodies = [response.json() for response in runs]
    first = bodies[0]
    for body in bodies:
        assert body["pass"] is True
        assert dumps(body["verdicts"]) == dumps(first["verdicts"])
        assert body["audit_root"] == first["audit_root"]
        assert (body["steps_auto"], body["steps_held"]) == STEP_COUNTS[scenario]
