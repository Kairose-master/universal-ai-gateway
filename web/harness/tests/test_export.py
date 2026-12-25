"""LIVE-P592 광장 실행 내보내기 계약과 재현성을 확인한다."""

import json

import pytest

from mesh.scenarios.m9_plaza import PRIVATE_TEXTS, verify_nodes
from web.harness.api import RunStore, handle
from web.harness.server import MockStore

EXPORT = "/plaza/api/export"


def test_live_p592_export_contract():
    store = MockStore()
    status, headers, data = handle("GET", EXPORT, b"", store)
    assert status == 200
    assert headers["Content-Disposition"] == 'attachment; filename="harness-plaza-run.json"'
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert headers["Content-Length"] == str(len(data))
    assert headers["Cache-Control"] == "no-store"
    expected = {
        "audit": {"rows": store.audit_rows(), "summary": store.audit_summary()},
        "seed": 42,
        "state": store.state(),
    }
    assert data == json.dumps(
        expected, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


@pytest.mark.parametrize("method", ["POST", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"])
def test_live_p592_export_rejects_other_methods(method):
    status, headers, data = handle(method, EXPORT, b"", None)
    assert (status, headers["Allow"], data) == (405, "GET", b'{"error":"method_not_allowed"}')


def _request(store, method, route, **payload):
    body = json.dumps(payload).encode("utf-8") if payload else b""
    status, _, data = handle(method, f"/plaza/api/{route}", body, store)
    assert status == 200
    return data


def _run(directory):
    store = RunStore(directory)
    try:
        def export():
            data = _request(store, "GET", "export")
            payload = json.loads(data)
            assert payload["state"] == json.loads(_request(store, "GET", "state"))
            assert payload["audit"] == json.loads(_request(store, "GET", "audit"))
            assert payload["seed"] == payload["state"]["seed"] == 42
            return data

        for owner, adapter in zip(store.state()["owners"], ("openai", "anthropic", "mcp"), strict=True):
            _request(store, "POST", "attach", owner=owner, adapter=adapter)
        update = json.loads(_request(store, "POST", "advance"))
        assert update["status"] == "waiting_confirm"
        pending = export()
        decisions = list(update["steps"])

        while not update["state"]["done"]:
            state = update["state"]
            current = state["steps"][state["next"] - 1]
            owner = current["confirm_by"]
            if owner:
                update = json.loads(_request(store, "POST", "confirm", owner=owner))
            else:
                update = json.loads(_request(store, "POST", "advance"))
            assert update["ok"] is True
            decisions.extend(update["steps"])
        audit = verify_nodes(store._run.audit_dir())
        assert audit["ok"] is True
        return pending, export(), decisions, audit["nodes"]
    finally:
        store._run.close()


def test_live_p592_real_run_reproducibility(tmp_path):
    first = _run(tmp_path / "first")
    second = _run(tmp_path / "second")
    pending, complete, decisions, roots = first
    assert (pending, complete) == second[:2]
    pending_doc, complete_doc = map(json.loads, (pending, complete))
    assert pending_doc["state"]["done"] is False
    assert pending_doc["state"]["steps"][pending_doc["state"]["next"] - 1]["confirm_by"] == "owner-A"
    assert complete_doc["state"]["done"] is True
    assert complete_doc["state"]["next"] is None
    assert roots == second[3]
    assert pending_doc["audit"]["summary"]["rows"] < complete_doc["audit"]["summary"]["rows"]
    assert {step["reason_code"] for step in decisions} >= {"missing_owner_signature", "no_write_down"}
    for data in (pending, complete):
        assert all(text.encode("utf-8") not in data for text in PRIVATE_TEXTS.values())
        assert str(tmp_path).encode("utf-8") not in data


def test_live_p592_export_summary_lists_all_run_nodes(tmp_path):
    store = RunStore(tmp_path)
    try:
        for owner, adapter in zip(store.state()["owners"], ("openai", "anthropic", "mcp"), strict=True):
            _request(store, "POST", "attach", owner=owner, adapter=adapter)
        _request(store, "POST", "advance")
        payload = json.loads(_request(store, "GET", "export"))
        assert "private-C" in payload["audit"]["summary"]["nodes"]
        assert payload["audit"]["summary"]["ok"] is True
    finally:
        store._run.close()
