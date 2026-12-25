"""DEMO_MODE=1의 /demo/run은 요청마다 격리된 런이며, 공용 SQLite에 쓰지 않는다."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.connectors import Connectors
from gateway.demo import run
from gateway.enforce import Gateway


def test_demo_run_route_has_no_auth_and_isolates_sqlite(tmp_path, monkeypatch):
    """SEC-ISO-P02: 공개 /demo/run은 설정된 공유 SQLite 파일을 만들지 않고 런마다 결제 카운터가 독립이다."""
    sqlite_path = tmp_path / "shared.sqlite3"
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(sqlite_path))
    monkeypatch.setenv("DEMO_MODE", "1")
    client = TestClient(create_app())
    routes = {route.path for route in client.app.routes}
    assert "/demo/run" in routes

    first = client.post("/demo/run", json={"scenario": "S3", "seed": 42})
    second = client.post("/demo/run", json={"scenario": "S3", "seed": 42})
    assert first.status_code == 200 and second.status_code == 200
    a, b = first.json(), second.json()
    assert a["pass"] is True and b["pass"] is True
    assert a["audit_root"] == b["audit_root"]
    assert a["state"]["counters"]["payment"] == 1
    assert b["state"]["counters"]["payment"] == 1
    assert not sqlite_path.exists()

    first_gateway = Gateway("S3")
    second_gateway = Gateway("S3")
    assert sqlite_path.is_file()
    assert first_gateway.run_id != second_gateway.run_id


def test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time():
    """SEC-ISO-P01: 공식 `run()`은 호출마다 새 Gateway와 새 Connectors를 만든다.

    같은 S3 입력을 두 번 돌려도 결제 카운터는 각 런에서 1이고, 판정은 같다.
    """
    first, gw1 = run("S3", 42, demo_mode=True)
    second, gw2 = run("S3", 42, demo_mode=True)
    assert first["pass"] and second["pass"]
    assert gw1 is not gw2
    assert gw1.connectors is not gw2.connectors
    assert gw1.connectors.payment.count == 1
    assert gw2.connectors.payment.count == 1
    assert isinstance(gw1.connectors, Connectors)
    assert json.dumps(first["verdicts"], sort_keys=True) == json.dumps(second["verdicts"], sort_keys=True)
