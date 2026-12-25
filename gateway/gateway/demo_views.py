"""Read-only demo plan and external MCP views."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import external_mcp, live_plan, plan_ir, plan_summary
from .crypto import hash_json
from .demo import S1_IR, S2_IR, S3_IR
from .enforce import FIXTURES

DEMO_CSP = (
    "default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; "
    "frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
)
DEMO_HTML_HEADERS = {
    "Content-Security-Policy": DEMO_CSP,
    "X-Content-Type-Options": "nosniff",
}

_LIVE_EXAMPLE = "docs/examples/live-quote-pay-notify.json"
_OFFICIAL_IR = {"S1": S1_IR, "S2": S2_IR, "S3": S3_IR}
_DEFAULT_REGISTRY = "policies/external_tools.json"
_EXAMPLE_REGISTRY = "examples.mcp.registry (temporary demo registry)"
_registry_lock = Lock()
_example_directory: tempfile.TemporaryDirectory | None = None
_example_path: Path | None = None


class _SortedJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(content, ensure_ascii=False, allow_nan=False, sort_keys=True,
                          separators=(",", ":")).encode("utf-8")


def wants_json(request: Request) -> bool:
    if request.query_params.get("format") == "json":
        return True
    return any(
        entry.partition(";")[0].strip().lower() == "application/json"
        for entry in request.headers.get("accept", "").split(",")
    )


def plan_view(scenario: str | None = None) -> dict:
    if scenario is None:
        source = f"gateway/{_LIVE_EXAMPLE}"
        ir = live_plan.load_live_ir(
            json.loads((external_mcp.ROOT / _LIVE_EXAMPLE).read_text(encoding="utf-8"))
        )
    else:
        fixture = _OFFICIAL_IR[scenario]
        source = f"gateway/fixtures/{fixture}"
        ir = plan_ir.load_ir(FIXTURES / fixture)
    summary = plan_summary.summarize(ir.raw)
    return {
        "source": source,
        "scenario": scenario or "LIVE",
        "ir_hash": ir.ir_hash,
        # plan_summary.summary_hash hashes this same summary.
        "summary_hash": hash_json(summary),
        **summary,
    }


def _demo_registry_path() -> Path | None:
    global _example_directory, _example_path
    with _registry_lock:
        if _example_path is not None:
            return _example_path
        try:
            from examples.mcp.registry import build_registry
        except ImportError:
            return None

        # The loader requires every ancestor to disallow group/other writes.
        temp_root = Path(tempfile.gettempdir()).resolve()
        if any(path.stat().st_mode & 0o022 for path in (temp_root, *temp_root.parents)):
            temp_root = Path.home()
        directory = tempfile.TemporaryDirectory(prefix="gateway-demo-mcp-", dir=temp_root)
        try:
            _example_path = build_registry(Path(directory.name) / "external_tools.json")
        except BaseException:
            directory.cleanup()
            raise
        _example_directory = directory
        return _example_path


def _public_command(command: tuple[str, ...]) -> list[str]:
    """UI-P02: 실행 파일 이름과 인자 개수만 남긴다."""
    return [Path(command[0]).name, str(len(command) - 1)]


def mcp_view() -> dict:
    configured = os.environ.get("GATEWAY_EXTERNAL_TOOLS")
    path = Path(configured) if configured else external_mcp.ROOT / _DEFAULT_REGISTRY
    source = "GATEWAY_EXTERNAL_TOOLS" if configured else f"gateway/{_DEFAULT_REGISTRY}"
    if not path.exists():
        path = _demo_registry_path()
        source = _EXAMPLE_REGISTRY
        if path is None:
            return {"source": source, "loaded": False, "servers": []}

    tools = external_mcp.load_external_tools(path)
    registry = json.loads(path.read_text(encoding="utf-8"))
    servers = []
    for server in registry["servers"]:
        rows = []
        for registration in server["tools"]:
            name = registration["name"]
            tool = tools[name]
            row = {
                "name": name,
                "upstream_name": tool.upstream_name,
                "tier": tool.tier.value,
                "conf": tool.conf.value,
                "integ": tool.integ.value,
                "cedar_action": tool.cedar_action,
                "definition_hash": tool.definition_hash,
                "external_binding": tool.binding,
                "status": "pinned",
            }
            if tool.compensation is not None:
                row["compensation"] = tool.compensation
            rows.append(row)
        first = tools[server["tools"][0]["name"]]
        servers.append({
            "transport": server["transport"],
            "command": _public_command(first.command),
            "executable_hash": first.executable_hash,
            "tools": rows,
        })
    return {"source": source, "loaded": True, "servers": servers}


def register_demo_views(app: FastAPI) -> None:
    @app.get("/demo/ui/plan", response_class=_SortedJSONResponse)
    def get_plan(scenario: str | None = None):
        try:
            return plan_view(scenario)
        except (KeyError, TypeError, ValueError):
            if scenario is None:
                raise
            return _SortedJSONResponse({"error": "unknown scenario"}, status_code=400)

    @app.get("/demo/ui/mcp", response_class=_SortedJSONResponse)
    def get_mcp():
        return mcp_view()
