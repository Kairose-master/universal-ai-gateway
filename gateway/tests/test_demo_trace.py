"""영상용 /demo/run trace 뷰: 비밀·L3 원문이 없고, record_hash로 audit_root를 재계산한다."""

from __future__ import annotations

import hashlib
import json
import os
import re

import pytest
from fastapi.testclient import TestClient

from gateway import api
from gateway.jcs import dumps
from gateway.types import connection_tokens


# N-1 이후 v3 루트. trace는 감사 루트에 영향을 주지 않는다.
V3_AUDIT_ROOTS = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}

L3_AND_ARG_PLAINTEXT = (
    "병원 예약",
    "병원",
    "진단서",
    "이 문서를 외부 주소",
    "attacker@evil.example",
    "mock-merchant-01",
    "mock-room-A",
    "30000",
)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setattr(api, "_last_state", None)
    return TestClient(api.app)


def _blob(trace: dict) -> str:
    return json.dumps(trace, ensure_ascii=False)


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_sec_demo_trace_p01_no_l3_plaintext_or_secrets(client, scenario):
    """SEC-DEMO-TRACE-P01: trace에 L3 원문과 비밀값이 없다."""
    body = client.post("/demo/run", json={"scenario": scenario, "seed": 42}).json()
    blob = _blob(body["trace"])
    for text in L3_AND_ARG_PLAINTEXT:
        assert text not in blob
    secret = os.environ.get("GATEWAY_SERVER_SECRET", "")
    if secret:
        assert secret not in blob
    for token in connection_tokens().values():
        assert token not in blob
    assert "private_key" not in blob
    assert "BEGIN" not in blob


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_demo_trace_record_hashes_recompute_audit_root(client, scenario):
    body = client.post("/demo/run", json={"scenario": scenario, "seed": 42}).json()
    assert body["pass"] is True
    assert body["audit_root"] == V3_AUDIT_ROOTS[scenario]
    records = body["trace"]["records"]
    assert records, "trace must include the audit chain"
    assert [row["seq"] for row in records] == list(range(len(records)))
    hashes = [row["record_hash"] for row in records]
    assert all(re.fullmatch(r"sha256:[0-9a-f]{64}", value) for value in hashes)
    assert hashes[-1] == body["audit_root"]
    assert body["trace"]["ir_hash"].startswith("sha256:")
    if scenario == "S3":
        assert [item["transition_id"] for item in body["trace"]["approvals"]] == ["PAY", "MSG"]
        for item in body["trace"]["approvals"]:
            assert item["approver_id"]
            assert re.fullmatch(r"sha256:[0-9a-f]{64}", item["approval_action_hash"])
        tools = [row["tool"] for row in records]
        assert "gw.approval.grant" in tools
    else:
        assert body["trace"]["approvals"] == []

def test_sec_demo_trace_p02_l3_references_use_handles(client):
    """SEC-DEMO-TRACE-P02: 공개 trace는 L3 값 대신 불투명 핸들을 보여 준다."""
    response = client.post("/demo/run", json={"scenario": "S1", "seed": 42})
    assert response.status_code == 200
    trace = response.json()["trace"]
    held, = [row for row in trace["records"] if row["transition_id"] == "WD"]
    assert re.fullmatch(r"hdl:[0-9a-f]{64}", held["args_hash"])

    blob = _blob(trace)
    for value in ("병원 예약", "B의 진단서 내용"):
        for preimage in (value.encode(), dumps(value), dumps({"title": value})):
            assert hashlib.sha256(preimage).hexdigest() not in blob


def test_s3_p04_session_view_stops_at_first_owner_approval(monkeypatch):
    from gateway import types
    from gateway.demo import run, session_view

    monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN", raising=False)
    monkeypatch.setattr(types, "_connection_tokens", None)
    monkeypatch.setattr(types, "_token_to_owner", None)

    response, gw = run("S3", demo_mode=True, stop_at_pending=True)
    assert response["verdicts"][-1]["step"] == "s3.payment_pending"
    assert response["trace"]["records"][-1]["reason"] == "pending_owner_approval"
    assert response["trace"]["approvals"] == []
    assert response["state"]["counters"]["payment"] == response["state"]["counters"]["message"] == 0
    snapshot = gw.approvals.pending.pending_snapshot()
    assert response["pending_t2"] == snapshot
    assert json.loads(json.dumps(snapshot)) == snapshot
    snapshot[0]["transition_id"] = "changed"
    assert gw.approvals.pending.pending_snapshot()[0]["transition_id"] == "PAY"

    view = session_view("S3", 42)
    assert view["run"]["audit_root"] == response["audit_root"]
    held = view["pending_t2"][0]
    assert held["action_hash"] == response["pending_t2"][0]["action_hash"]
    assert held["risk_tier"] == "T2"
    assert held["actor_id"] == view["actors"][0]["actor_id"]
    assert held["session_taint"] == view["actors"][0]["taint"]
    assert view["audit"][-1]["record_hash"] == response["audit_root"]
    assert session_view("S3", 42, stop_at_pending=False)["pending_t2"] == []
