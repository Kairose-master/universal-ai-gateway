"""LIVE-P90 공식 시나리오 메모리 패널 계약."""

from __future__ import annotations

import copy
import json
import threading
from urllib.request import urlopen

from test_screen import OFFICIAL_ROOTS, ROOT, _CardParser, _post, server, view

from memory_panel import memory_panel


def test_live_p90_get_displays_run_memory_without_write(monkeypatch):
    """LIVE-P90 GET은 공식 런의 메모리 상태를 표시하고 POST는 값을 바꾸지 않는다."""
    with server.make_server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        host, port = httpd.server_address
        base = f"http://{host}:{port}"
        try:
            monkeypatch.setattr(view, "_CACHE", {})
            for scenario, root in OFFICIAL_ROOTS.items():
                url = f"{base}/api/sessions/{scenario}"
                _post(url, {"memory": {"shared": []}}, expect=404)
                _post(base + "/api/messages", {"conversation_id": scenario, "text": "메모리 변경"})
                assert scenario not in view._CACHE
                with urlopen(url) as response:
                    before = response.read()
                screen = json.loads(before)
                assert screen["roots"][0]["value"] == root
                snapshot = view.session_view(scenario, view.SEED_ONLY, stop_at_pending=False)
                chunks = snapshot["run"]["state"]["memory"]["shared"]
                expected = sorted(
                    (chunk["id"], chunk["status"]) for chunk in chunks if chunk["conf"] == "L1_TEAM"
                )
                panel = screen["panel"]["memory"]
                assert [(entry["key"], entry["value"]) for entry in panel["entries"]] == expected
                assert screen["end_panel"]["memory"] == panel
                assert all(message["cursor"]["memory"] == panel for message in screen["messages"])
                _post(url, {"memory": {"shared": []}}, expect=404)
                _post(base + "/api/messages", {"conversation_id": scenario, "text": "메모리 변경"})
                with urlopen(url) as response:
                    assert response.read() == before
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def test_live_p90_projection_omits_plaintext_and_escapes_keys():
    """LIVE-P90 JSON과 HTML은 원문을 생략하고 키를 이스케이프한다."""
    snapshot = {"shared": [
        {"id": "<input>", "conf": "L1_TEAM", "status": "REVOKED", "body": "team-raw-marker"},
        {"id": "private-id", "conf": "L3_PRIVATE", "status": "ACTIVE", "body": "l3-raw-marker"},
    ]}
    before = copy.deepcopy(snapshot)
    panel = memory_panel(snapshot)
    assert snapshot == before
    assert panel["readonly"] is True
    assert panel["entries"] == [{"key": "<input>", "value": "REVOKED"}]
    serialized = json.dumps(panel)
    for hidden in ("team-raw-marker", "l3-raw-marker", "private-id"):
        assert hidden not in serialized
    assert "&lt;input&gt;" in panel["html"]
    parser = _CardParser()
    parser.feed(panel["html"])
    assert set(parser.tags) == {"section", "h3", "dl", "dt", "dd", "code"}
    assert parser.bad_attrs == []


def test_live_p90_browser_mounts_memory_html():
    """LIVE-P90 브라우저 오른쪽 패널은 메모리 HTML을 붙인다."""
    source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    render_panel = source.split("function renderPanel(", 1)[1].split("\nfunction ", 1)[0]
    assert 'state.screen = await getJSON("/api/sessions/" + scenario)' in source
    assert 'async function getJSON(url) {\n  const response = await fetch(url);' in source
    assert "const root = els.panelBody" in render_panel
    assert "const memoryHtml = cursor.memory?.html" in render_panel
    assert 'document.createElement("template")' in render_panel
    assert "template.innerHTML = memoryHtml" in render_panel
    assert "root.append(template.content)" in render_panel
    assert "fetch(" not in render_panel
    assert "sendJSON(" not in render_panel
