"""SEC-S14-P01: 감사와 승인 어디에도 L3 값의 해시가 없다."""

import hashlib
import json

from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.audit import verify_chain
from gateway.demo import FIXTURES, S1_DECLASS_APPROVAL, run
from gateway.jcs import dumps


def test_official_demo_roots_without_server_secret(monkeypatch):
    """SEC-S14-P02: GATEWAY_SERVER_SECRET가 없어도 공식 /demo/run의 감사 루트가 같다."""
    monkeypatch.delenv("GATEWAY_SERVER_SECRET", raising=False)
    monkeypatch.delenv("GATEWAY_SQLITE_PATH", raising=False)
    monkeypatch.setenv("DEMO_MODE", "1")
    client = TestClient(create_app())
    expected, gateway = run("S1", 42, demo_mode=True)
    assert expected["pass"]
    assert verify_chain(gateway.audit.records) == expected["audit_root"]
    for _ in range(10):
        response = client.post("/demo/run", json={"scenario": "S1", "seed": 42})
        assert response.status_code == 200
        assert response.json()["pass"]
        assert response.json()["audit_root"] == expected["audit_root"]


def test_sec_s14_p01_l3_values_have_opaque_handles():
    _, gateway = run("S1", 42, demo_mode=True)
    held = next(record for record in gateway.audit.records
                if record["reason_code"] == "held_pending_declassification")
    pending = gateway.approvals.pending.get(held["approval_action_hash"])
    approval = json.loads((FIXTURES / S1_DECLASS_APPROVAL).read_text())
    assert held["args_hash"].startswith("hdl:")
    assert pending.caveats["value_hash"].startswith("hdl:")
    assert approval["value_hash"] == pending.caveats["value_hash"]
    assert approval["action_hash"] == pending.action_hash

    audit_and_approvals = [
        json.dumps(gateway.audit.records, ensure_ascii=False),
        json.dumps(pending.caveats, default=str, ensure_ascii=False),
        *(path.read_text() for path in (FIXTURES / "approvals").glob("*.json")),
    ]
    for value in ("병원 예약", "B의 진단서 내용", "다른 개인 일정"):
        for preimage in (value.encode(), dumps(value), dumps({"title": value})):
            digest = hashlib.sha256(preimage).hexdigest()
            assert all(digest not in text for text in audit_and_approvals)
        assert all(value not in text for text in audit_and_approvals)
