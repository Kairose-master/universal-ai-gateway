"""`/demo/ui` 라우트: 조회 전용이며 공식 응답과 감사 루트에 영향이 없다."""

import json

import pytest
from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.demo_views import DEMO_CSP, mcp_view, plan_view

PAGES = ["/demo/ui", "/demo/ui/approval", "/demo/ui/plan", "/demo/ui/session", "/demo/ui/audit", "/demo/ui/mcp",
         "/demo/ui/mcp?empty=1"]


def test_ui_p01_routes_exist_only_in_demo_mode(monkeypatch):
    """UI-P01: DEMO_MODE=0이면 /demo/ui 경로가 없다."""
    monkeypatch.setenv("DEMO_MODE", "0")
    routes = {route.path for route in create_app().routes}
    assert not any(path.startswith("/demo/ui") for path in routes)


def test_ui_p01_pages_are_read_only_html():
    """UI-P01: 화면은 GET만 받고 스크립트·폼 없이 CSP로 모든 외부 요청을 막는다."""
    with TestClient(create_app(warmup=False)) as client:
        for path in PAGES:
            response = client.get(path)
            assert response.status_code == 200, path
            assert response.headers["content-type"].startswith("text/html")
            assert response.headers["content-security-policy"] == DEMO_CSP
            assert "default-src 'self'" in DEMO_CSP
            assert "style-src 'self' 'unsafe-inline'" in DEMO_CSP
            assert response.headers["x-content-type-options"] == "nosniff"
            lowered = response.text.lower()
            assert "<script" not in lowered and "<form" not in lowered and "<button" not in lowered
            assert client.post(path).status_code == 405
        assert client.get("/demo/ui/approval?state=bogus").status_code == 400
        assert client.get("/demo/ui/audit?scenario=S9").status_code == 400


def test_ui_p03_viewing_pages_does_not_change_official_response():
    """UI-P03: 화면 조회 전후 /demo/run 본문이 같은 바이트이고 audit_root가 q94 값이다."""
    with TestClient(create_app(warmup=False)) as client:
        before = client.post("/demo/run", json={"scenario": "S3", "seed": 42})
        for path in PAGES:
            client.get(path)
        after = client.post("/demo/run", json={"scenario": "S3", "seed": 42})
    assert before.content == after.content
    assert json.loads(after.content)["audit_root"] == \
        "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0"


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_ui_p05_same_request_same_bytes(scenario):
    """UI-P05: 같은 요청은 같은 바이트를 돌려준다."""
    with TestClient(create_app(warmup=False)) as client:
        for path in (f"/demo/ui/session?scenario={scenario}", f"/demo/ui/audit?scenario={scenario}"):
            assert client.get(path).content == client.get(path).content


def test_ui_pages_do_not_change_demo_state():
    """화면 조회는 X-Demo-Read-Only로 /demo/state를 바꾸지 않는다."""
    with TestClient(create_app(warmup=False)) as client:
        assert client.post("/demo/run", json={"scenario": "S1", "seed": 42}).status_code == 200
        saved = client.get("/demo/state").content
        for path in PAGES + ["/demo/ui/session?scenario=S3", "/demo/ui/audit?scenario=S3",
                             "/demo/ui/approval?state=denied", "/demo/ui/plan?scenario=S1"]:
            response = client.get(path)
            assert response.status_code == 200, path
        assert client.get("/demo/state").content == saved


def test_ui_plan_mcp_json_html_branch_and_unknown_scenario():
    """Accept·format으로 JSON과 HTML을 나누고, 알 수 없는 scenario는 400이다."""
    with TestClient(create_app(warmup=False)) as client:
        html = client.get("/demo/ui/plan")
        assert html.status_code == 200
        assert html.headers["content-type"].startswith("text/html")
        assert html.headers["content-security-policy"] == DEMO_CSP
        assert "sample-badge" in html.text.split("<main")[1]
        official = client.get("/demo/ui/plan?scenario=S1")
        assert official.status_code == 200
        assert official.headers["content-type"].startswith("text/html")
        assert "sample-badge" not in official.text.split("<main")[1]

        payload = client.get("/demo/ui/plan", headers={"Accept": "application/json"})
        assert payload.status_code == 200
        assert payload.headers["content-type"].startswith("application/json")
        body = payload.json()
        assert body == plan_view(None)
        assert list(body) == sorted(body)
        for key in ("source", "scenario", "ir_hash", "summary_hash", "process",
                    "roles", "variables", "nodes", "flows", "lines"):
            assert key in body
        assert body["scenario"] == "LIVE"
        s1 = client.get("/demo/ui/plan?scenario=S1&format=json").json()
        assert s1 == plan_view("S1") and s1["scenario"] == "S1"

        unknown = client.get("/demo/ui/plan?scenario=S9")
        assert unknown.status_code == 400 and unknown.json() == {"error": "unknown scenario"}
        unknown_json = client.get("/demo/ui/plan?scenario=S9", headers={"Accept": "application/json"})
        assert unknown_json.status_code == 400 and unknown_json.json() == {"error": "unknown scenario"}

        mcp_html = client.get("/demo/ui/mcp")
        assert mcp_html.status_code == 200
        assert mcp_html.headers["content-type"].startswith("text/html")
        assert mcp_html.headers["content-security-policy"] == DEMO_CSP
        mcp_body = client.get("/demo/ui/mcp", headers={"Accept": "application/json"}).json()
        assert mcp_body == mcp_view()
        assert list(mcp_body) == sorted(mcp_body)
        assert {"source", "loaded", "servers"} <= set(mcp_body)
        if mcp_body["source"] and "examples" in mcp_body["source"]:
            assert "sample-badge" in mcp_html.text.split("<main")[1]
        if mcp_body["loaded"] and mcp_body["servers"]:
            server = mcp_body["servers"][0]
            assert {"transport", "command", "executable_hash", "tools"} <= set(server)
            tool = server["tools"][0]
            for key in ("name", "upstream_name", "tier", "conf", "integ", "cedar_action",
                        "definition_hash", "external_binding", "status"):
                assert key in tool
            assert tool["status"] == "pinned"


def test_ui_plan_and_mcp_registered_once():
    """ /demo/ui/plan 과 /demo/ui/mcp 는 한 경로당 한 핸들러만 등록된다."""
    paths = [route.path for route in create_app(warmup=False).routes]
    assert paths.count("/demo/ui/plan") == 1
    assert paths.count("/demo/ui/mcp") == 1
