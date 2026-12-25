"""H1: DEMO_MODE는 '1' 또는 '0'만 허용한다. /demo/run은 1일 때만 존재한다.

기동은 GATEWAY_CONNECTION_TOKEN도 필요하며, 없거나 비어 있으면 거부한다.
MCP 서버(stdio와 `--http`)도 같은 규칙을 따른다.
"""

import pytest
from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.demo import require_explicit_demo_mode


STARTUP_CASES = (
    ("DEMO_MODE", "DEMO_MODE must be set to '1' or '0'", ("", "true", "false", "2")),
    ("GATEWAY_CONNECTION_TOKEN", "GATEWAY_CONNECTION_TOKEN is required", ("", "   ")),
)


@pytest.mark.parametrize("env_name,match,invalid", STARTUP_CASES)
def test_demo_mode_unset_refuses_startup(monkeypatch, env_name, match, invalid):
    """SEC-C1-P04 / SEC-LC-P01: DEMO_MODE와 GATEWAY_CONNECTION_TOKEN이 없거나 잘못되면 FastAPI 기동을 거부한다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv(env_name, raising=False)
    if env_name == "DEMO_MODE":
        with pytest.raises(RuntimeError, match=match):
            require_explicit_demo_mode()
    with pytest.raises(RuntimeError, match=match):
        create_app()
    for value in invalid:
        monkeypatch.setenv(env_name, value)
        with pytest.raises(RuntimeError, match=match):
            create_app()


def test_fastapi_live_scenario_refuses_startup(monkeypatch):
    """LIVE-P26 / FastAPI 계약 1절: LIVE를 지정하면 앱 생성을 거부한다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SCENARIO", "LIVE")
    with pytest.raises(RuntimeError, match="^LIVE는 MCP 서버에서만 연다$"):
        create_app()


def test_demo_mode_0_demo_run_is_404(monkeypatch):
    """SEC-LC-P01: DEMO_MODE=0이면 /demo/run은 404이고 /demo/health만 열린다."""
    monkeypatch.setenv("DEMO_MODE", "0")
    client = TestClient(create_app())
    response = client.post("/demo/run", json={"scenario": "S1", "seed": 42})
    assert response.status_code == 404
    health = client.get("/demo/health")
    assert health.status_code == 200
    assert health.json() == {"ok": True, "demo_mode": False}


@pytest.mark.parametrize("env_name,match,invalid", STARTUP_CASES)
def test_demo_mode_invalid_mcp_refuses_startup(monkeypatch, env_name, match, invalid):
    """SEC-C1-P04 / SEC-LC-P01: MCP 서버도 같은 기동 규칙을 따른다."""
    from adapters.mcp_server import main, prepare_gateway

    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv(env_name, raising=False)
    with pytest.raises(RuntimeError, match=match):
        prepare_gateway("S1")
    for value in invalid:
        monkeypatch.setenv(env_name, value)
        with pytest.raises(RuntimeError, match=match):
            prepare_gateway("S1")
        with pytest.raises(RuntimeError, match=match):
            main(["--http"])
