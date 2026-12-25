"""UI-P02: /demo/ui/mcp 응답은 등록 명령의 HOME 절대 경로를 담지 않는다."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from gateway.api import create_app
from gateway.external_mcp import definition_hash


def test_ui_p02_demo_mcp_response_omits_home_command_paths(monkeypatch):
    """등록된 외부 MCP 명령에 HOME 아래 절대 경로가 있으면 응답 본문의 HOME 경로 문자열은 0건이다."""
    home = Path.home()
    with TemporaryDirectory(prefix="gw-demo-mcp-", dir=home) as directory:
        root = Path(directory)
        root.chmod(0o700)
        executable = root / "peer.py"
        executable.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
        executable.chmod(0o700)
        call_log = root / "calls.log"
        call_log.write_text("", encoding="utf-8")
        call_log.chmod(0o600)
        command = [str(executable), str(call_log), "--stdio"]
        definition = {"name": "lookup", "description": "local", "inputSchema": {"type": "object"}}
        tool = {
            "name": "gw.external.lookup",
            "upstream_name": "lookup",
            "definition_hash": definition_hash(definition, command),
            "tier": "T0",
            "conf": "L1_TEAM",
            "integ": "LOW",
            "cedar_action": "external.lookup",
        }
        registry = root / "external_tools.json"
        registry.write_text(
            json.dumps({"servers": [{"transport": "stdio", "command": command, "tools": [tool]}]}),
            encoding="utf-8",
        )
        registry.chmod(0o600)
        monkeypatch.setenv("DEMO_MODE", "1")
        monkeypatch.setenv("GATEWAY_EXTERNAL_TOOLS", str(registry))
        home_text = str(home)
        with TestClient(create_app(warmup=False)) as client:
            html = client.get("/demo/ui/mcp")
            payload = client.get("/demo/ui/mcp", headers={"Accept": "application/json"})

        assert html.status_code == 200
        assert html.headers["content-type"].startswith("text/html")
        assert payload.status_code == 200
        assert payload.headers["content-type"].startswith("application/json")
        for response in (html, payload):
            assert response.text.count(home_text) == 0
        body = payload.json()
        shown = body["servers"][0]["command"]
        assert shown == [executable.name, str(len(command) - 1)]
        assert executable.name in html.text
        assert "--stdio" not in html.text and "--stdio" not in payload.text
        assert call_log.name not in payload.text
