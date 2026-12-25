"""Host 허용 목록: 서빙 진입점(`gateway.api.served_app`)은 허용 Host만 통과시키고 나머지는 400이다."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def served(monkeypatch):
    from gateway.api import served_app

    monkeypatch.delenv("GATEWAY_ALLOWED_HOSTS", raising=False)  # 기본 목록 localhost,127.0.0.1
    with TestClient(served_app(), base_url="http://127.0.0.1:8000") as client:
        yield client


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "LOCALHOST:8000", "127.0.0.1:8765"])
def test_allowed_host_passes(served, host):
    response = served.get("/demo/health", headers={"host": host})
    assert response.status_code == 200
    assert response.json()["ok"] is True


@pytest.mark.parametrize("host", [
    "evil.example", "evil.example:8000", "localhost.evil.example", "127.0.0.1.evil.example",
    "localhost:abc", "[::1]", "",
])
def test_unlisted_host_rejected(served, host):
    response = served.get("/demo/health", headers={"host": host})
    assert response.status_code == 400
    assert response.json() == {"error": "invalid_host"}
