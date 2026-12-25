import re

from fastapi.testclient import TestClient


def test_demo_approval_has_restrictive_csp(monkeypatch):
    from gateway.api import create_app

    monkeypatch.setenv("DEMO_MODE", "1")
    with TestClient(create_app(warmup=False)) as client:
        response = client.get("/demo/approval")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["x-content-type-options"] == "nosniff"
    policy = response.headers["content-security-policy"]
    directives = {parts[0]: parts[1:] for parts in
                  (directive.split() for directive in policy.split(";"))}
    assert directives["frame-ancestors"] == ["'none'"]
    assert "default-src" in directives
    assert "'unsafe-eval'" not in policy
    assert all("'unsafe-inline'" not in sources for name, sources in directives.items()
               if name == "default-src" or name.startswith("script-src"))
    assert not re.search(r"https?:", policy, re.IGNORECASE)
    assert not re.search(r"<script\b|https?://", response.text, re.IGNORECASE)
    assert "<style>" in response.text.lower()
