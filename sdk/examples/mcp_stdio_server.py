"""FakeTransport로 동작하는 로컬 MCP stdio 예제."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable
from itertools import chain
from pathlib import Path
from typing import TextIO

if __name__ == "__main__" and sys.argv[1:] in (["--help"], ["-h"]):
    print("Usage: python mcp_stdio_server.py")
    print(__doc__)
    print("MCP 클라이언트에서 이 명령을 시작하고 표준 입력으로 줄 단위 JSON-RPC를 보낸다.")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "gateway")]

from assistant_adapters import (  # noqa: E402
    AssistantSession,
    FakeTransport,
    McpAdapter,
    ScriptedGateway,
)
from gateway.types import ConfLevel  # noqa: E402

PROTOCOL_VERSION = "2025-03-26"
PLAN_HASH = "sha256:" + "ab" * 32
TOOL = {
    "name": "gw.memory.read",
    "description": "Submit a demo memory-read Intent to a scripted gateway.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "transition_id": {"type": "string"},
            "args": {
                "type": "object",
                "properties": {
                    "doc": {"type": "string"},
                    "ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["doc", "ids"],
            },
        },
        "required": ["transition_id", "args"],
    },
}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _dispatch(request, session: AssistantSession) -> dict | None:
    if (
        not isinstance(request, dict)
        or request.get("jsonrpc") != "2.0"
        or not isinstance(request.get("method"), str)
    ):
        return _error(None, -32600, "Invalid Request")

    if "id" not in request:
        return None

    request_id = request["id"]
    if type(request_id) not in (str, int):
        return _error(None, -32600, "Invalid Request")

    method = request["method"]
    params = request.get("params", {})
    if not isinstance(params, dict):
        return _error(request_id, -32602, "Invalid params")

    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "assistant-adapters-demo", "version": "0.1.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        if params.get("name") != TOOL["name"]:
            return _error(request_id, -32602, "Unknown tool")
        adapter = McpAdapter(session, FakeTransport(request))
        return adapter.run(request)[0]
    else:
        return _error(request_id, -32601, "Method not found")

    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def serve(session: AssistantSession, stdin: Iterable[str], stdout: TextIO) -> None:
    """한 줄에 JSON-RPC 메시지 하나를 읽고 응답을 즉시 내보낸다."""
    for line in stdin:
        try:
            request = json.loads(line)
        except ValueError:
            response = _error(None, -32700, "Parse error")
        else:
            response = _dispatch(request, session)
        if response is not None:
            print(json.dumps(response, ensure_ascii=True), file=stdout, flush=True)


def main() -> None:
    first_line = sys.stdin.readline()
    if not first_line:
        print("표준 입력이 닫힐 때까지 MCP 요청을 받지 못했다.", file=sys.stderr)
        print("조치로 MCP 클라이언트에 이 서버 명령을 등록한 뒤 연결한다.", file=sys.stderr)
        raise SystemExit(1)

    port = ScriptedGateway.pending("owner-A", PLAN_HASH)
    session = AssistantSession(port, clearance=ConfLevel.L1_TEAM)
    serve(session, chain((first_line,), sys.stdin), sys.stdout)


if __name__ == "__main__":
    main()
