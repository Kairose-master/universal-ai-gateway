"""Expose the mesh assistant memory tools over stdio MCP."""

from __future__ import annotations

import json
import os
import stat
import sys
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import anyio
from jsonschema import ValidationError, validate
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .assistant import SHOW, message_ack_request, message_send_request, shared_write_request
from .common import call, is_loopback, read_json


def tool(name: str, description: str, properties: dict, *required: str) -> types.Tool:
    return types.Tool(name=name, description=description, input_schema={
        "type": "object", "properties": properties, "required": list(required),
        "additionalProperties": False,
    })


STRING = {"type": "string"}
KEYS = {"keys": {"type": "array", "items": STRING,
                 "description": "Entry keys. Omit to read all entries."}}
TOOLS = {
    spec.name: spec for spec in (
        tool("private_read", "Read your private memory. Reading can raise your owner's taint.", KEYS),
        tool("private_write", "Write a private memory entry.",
             {"key": STRING, "body": {
                 "type": "object",
                 "description": "Entry with text and optional day, start, end, and busy fields.",
             }}, "key", "body"),
        tool("shared_read", "Read shared memory.", KEYS),
        tool("shared_write", "Submit a signed Intent to write shared memory. Use a unique intent_id. "
             "When updating an existing entry, set expected_version to the version returned by shared_read.",
             {"key": STRING, "text": STRING, "intent_id": STRING,
              "expected_version": {"type": "integer", "minimum": 0}}, "key", "text", "intent_id"),
        tool("declass_request",
             "Ask the private node to declassify a slot. The result is the pending judgment and proposal_hash.",
             {"rule_id": STRING, "slot": STRING}, "rule_id", "slot"),
        tool("message_send", "Send a signed message to another assistant (for example assistant-B). "
             "Use a unique intent_id. Resending the same request returns duplicate.",
             {"to": STRING, "thread": STRING, "text": STRING, "intent_id": STRING},
             "to", "thread", "text", "intent_id"),
        tool("message_inbox", "Read messages sent to you. Reading raises your owner's taint to the message labels.",
             {"after_seq": {"type": "integer", "minimum": -1}}),
        tool("message_ack", "Acknowledge a message you received. Use a unique intent_id.",
             {"msg_id": STRING, "intent_id": STRING}, "msg_id", "intent_id"),
        tool("message_outbox", "List messages you sent and whether each was acknowledged.", {}),
    )
}
_COMMIT_SCHEMA = {
    "type": "object",
    "properties": {
        "proposal_hash": STRING,
        "approval_file": STRING,
        "approval": {"type": "object"},
        "approval_sig": STRING,
    },
    "required": ["proposal_hash"],
    "additionalProperties": False,
    "oneOf": [
        {"not": {"anyOf": [{"required": ["approval_file"]}, {"required": ["approval"]},
                           {"required": ["approval_sig"]}]}},
        {"required": ["approval_file"], "not": {"anyOf": [{"required": ["approval"]},
                                                          {"required": ["approval_sig"]}]}},
        {"required": ["approval", "approval_sig"], "not": {"required": ["approval_file"]}},
    ],
}
TOOLS["declass_commit"] = types.Tool(
    name="declass_commit",
    description=("Commit a declassification with the owner signature file from mesh.owner_cli "
                 "sign-declass, or with the approval object and signature."),
    input_schema=_COMMIT_SCHEMA,
)
ROUTES = {
    "private_read": ("private", "/v1/private/read"),
    "private_write": ("private", "/v1/private/write"),
    "shared_read": ("shared", "/v1/shared/read"),
    "shared_write": ("gateway", "/v1/memory/write"),
    "declass_request": ("private", "/v1/private/declassify/request"),
    "declass_commit": ("private", "/v1/private/declassify/commit"),
    "message_send": ("gateway", "/v1/message/send"),
    "message_inbox": ("gateway", "/v1/message/inbox"),
    "message_ack": ("gateway", "/v1/message/ack"),
    "message_outbox": ("gateway", "/v1/message/outbox"),
}


def node_address(value: str) -> dict:
    url = urlsplit(value)
    if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
            or url.path not in {"", "/"} or url.query or url.fragment):
        raise ValueError("expected an HTTP(S) origin")
    if url.scheme == "http" and not is_loopback(url.hostname):
        raise ValueError("non-loopback origins require HTTPS")
    return {"scheme": url.scheme, "host": url.hostname,
            "port": url.port if url.port is not None else (443 if url.scheme == "https" else 80)}


def result(payload: dict, *, error: bool = False) -> types.CallToolResult:
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))],
        structured_content=payload, is_error=error,
    )


_APPROVAL_MAX_BYTES = 64 * 1024


class _ApprovalRejected(Exception):
    """승인 파일 검사가 거절됐다. 인수는 비워 둔다."""


def _approval_root() -> Path | None:
    raw = os.environ.get("MESH_APPROVAL_DIR")
    if not raw:
        return None
    return Path(raw)


def _inside_approval_dir(path: Path, root: Path) -> bool:
    """resolve() 뒤 경로가 승인 폴더 아래에 있는지 본다."""
    try:
        resolved = path.resolve()
        base = root.resolve()
        resolved.relative_to(base)
    except (OSError, ValueError):
        return False
    return resolved != base


def _approval_metadata_ok(info: os.stat_result) -> bool:
    """일반 파일, 현재 사용자 소유, 그룹·기타 비트 0, 64KiB 이하."""
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return False
    if info.st_uid != os.getuid():
        return False
    if info.st_mode & 0o077 != 0:
        return False
    return info.st_size <= _APPROVAL_MAX_BYTES


def _read_approval_bytes(path: Path) -> bytes:
    """연 파일의 소유자·모드·크기를 다시 확인한 뒤 64KiB까지 읽는다."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    try:
        fd = os.open(path, flags)
    except OSError:
        raise _ApprovalRejected() from None
    try:
        if not _approval_metadata_ok(os.fstat(fd)):
            raise _ApprovalRejected()
        chunks: list[bytes] = []
        total = 0
        while total <= _APPROVAL_MAX_BYTES:
            block = os.read(fd, _APPROVAL_MAX_BYTES + 1 - total)
            if not block:
                break
            chunks.append(block)
            total += len(block)
        if total > _APPROVAL_MAX_BYTES:
            raise _ApprovalRejected()
        return b"".join(chunks)
    finally:
        os.close(fd)


def _load_approval_file(path: Path) -> Any:
    root = _approval_root()
    if root is not None and not _inside_approval_dir(path, root):
        raise _ApprovalRejected()
    try:
        info = os.lstat(path)
    except OSError:
        raise _ApprovalRejected() from None
    if not _approval_metadata_ok(info):
        raise _ApprovalRejected()
    try:
        return json.loads(_read_approval_bytes(path).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("bad_request") from None


def declass_commit_body(arguments: dict) -> dict:
    """비서 CLI declass-commit과 같은 본문. 승인 파일에서 proposal_hash, approval, approval_sig를 읽는다."""
    proposal_hash = arguments["proposal_hash"]
    if "approval_file" in arguments:
        doc = _load_approval_file(Path(arguments["approval_file"]))
        if not isinstance(doc, dict):
            raise ValueError("bad_request")
        body = {key: doc.get(key) for key in ("proposal_hash", "approval", "approval_sig")}
        body["proposal_hash"] = proposal_hash
        return body
    if "approval" in arguments or "approval_sig" in arguments:
        return {"proposal_hash": proposal_hash, "approval": arguments.get("approval"),
                "approval_sig": arguments.get("approval_sig")}
    return {"proposal_hash": proposal_hash}


def _status_result(status: int, response: dict) -> dict:
    """오류 응답. reason_code와 판정·HTTP 상태만 둔다."""
    return {"http": status, "decision": response.get("decision"), "reason_code": response.get("reason_code")}


def declass_request_result(status: int, response: dict) -> dict:
    proposal = response.get("proposal")
    if (response.get("decision") == "pending" and isinstance(proposal, dict)
            and isinstance(proposal.get("proposal_hash"), str)):
        return {"http": status, "decision": response["decision"], "reason_code": response.get("reason_code"),
                "proposal_hash": proposal["proposal_hash"]}
    return _status_result(status, response)


def declass_commit_result(status: int, response: dict) -> dict:
    if response.get("decision") != "allow":
        return _status_result(status, response)
    payload = {"http": status}
    payload.update({key: response[key] for key in SHOW if key in response})
    return payload


def invoke_tool(topo: dict, identity: dict, name: str, arguments: dict | None) -> tuple[dict, bool]:
    """도구 하나. 반환은 (응답, 전송 오류 여부). 토큰은 identity에서만 읽고 응답에 넣지 않는다."""
    if name not in TOOLS:
        return {"error": "unknown_tool"}, True
    incoming = arguments if arguments is not None else {}
    try:
        validate(incoming, TOOLS[name].input_schema)
    except ValidationError:
        return {"error": "invalid_tool_input"}, True

    node, path = ROUTES[name]
    body: Any = incoming
    if name == "shared_write":
        args = {"key": incoming["key"], "text": incoming["text"]}
        if "expected_version" in incoming:
            args["expected_version"] = incoming["expected_version"]
        body = shared_write_request(identity, topo["run_id"], incoming["intent_id"], args)
    elif name == "declass_request":
        body = {"rule_id": incoming["rule_id"], "slot": incoming["slot"]}
    elif name == "message_send":
        body = message_send_request(identity, topo["run_id"], incoming["intent_id"], incoming["to"],
                                    incoming["thread"], incoming["text"])
    elif name == "message_ack":
        body = message_ack_request(identity, topo["run_id"], incoming["intent_id"], incoming["msg_id"])
    elif name == "declass_commit":
        try:
            body = declass_commit_body(incoming)
        except _ApprovalRejected:
            return {"reason_code": "bad_request"}, True
        except (OSError, ValueError):
            return {"error": "invalid_tool_input"}, True

    token = identity.get("token")
    if not isinstance(token, str):
        token = None
    try:
        status, response = call(topo, node, "POST", path, body, token)
    except (OSError, HTTPException):
        return {"error": "node_unreachable"}, True
    if name == "declass_request":
        return declass_request_result(status, response), False
    if name == "declass_commit":
        return declass_commit_result(status, response), False
    if name == "message_inbox" and isinstance(response.get("messages"), list):
        response = {**response, "messages": [
            {k: v for k, v in item.items() if k != "intent_sig"} if isinstance(item, dict) else item
            for item in response["messages"]]}
    return {**response, "http": status}, False


async def serve(topo: dict, identity: dict) -> None:
    async def list_tools(_ctx: Any, _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=list(TOOLS.values()))

    async def call_tool(_ctx: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        payload, is_error = await anyio.to_thread.run_sync(
            invoke_tool, topo, identity, params.name, params.arguments,
        )
        return result(payload, error=is_error)

    server = Server("mesh-memory", on_list_tools=list_tools, on_call_tool=call_tool)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main() -> int:
    try:
        nodes = {
            node: node_address(os.environ[f"MESH_{node.upper()}_URL"])
            for node in ("private", "shared", "gateway")
        }
        topo = {"nodes": nodes, "run_id": os.environ["MESH_RUN_ID"]}
        identity = read_json(Path(os.environ["MESH_ASSISTANT_KEY_FILE"]))
        if not isinstance(identity, dict) or not all(
            isinstance(identity.get(field), str) and identity[field]
            for field in ("owner", "token", "intent_key")
        ):
            raise ValueError("invalid assistant credentials")
    except (KeyError, OSError, ValueError):
        print("mesh-memory: check MESH_*_URL, MESH_RUN_ID and MESH_ASSISTANT_KEY_FILE", file=sys.stderr)
        return 1
    anyio.run(serve, topo, identity)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
