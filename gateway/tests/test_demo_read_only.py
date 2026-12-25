from fastapi.testclient import TestClient


def test_demo_gets_and_read_only_runs_preserve_state(monkeypatch):
    from gateway import api

    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setattr(api, "_last_state", None)
    with TestClient(api.create_app()) as client:
        assert client.post("/demo/run", json={"scenario": "S1", "seed": 42}).status_code == 200
        saved = client.get("/demo/state").content
        request = {"scenario": "S3", "seed": 42}
        response = client.post("/demo/run", json=request, headers={"X-Demo-Read-Only": "1"})
        assert response.status_code == 200
        assert response.json()["audit_root"] == (
            "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0"
        )
        assert client.get("/demo/state").content == saved

        for path in ("/demo/state", "/demo/health", "/demo/approval", "/demo/ui/plan", "/demo/ui/mcp"):
            assert client.get(path).status_code == 200
        assert client.get("/demo/state").content == saved

        assert client.post("/demo/run", json=request).content == response.content
        updated = client.get("/demo/state")
        assert updated.content != saved
        assert updated.json() == response.json()["state"]
