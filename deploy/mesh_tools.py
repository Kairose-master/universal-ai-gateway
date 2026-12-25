"""빌더 mcp 표면의 mesh 메시징 도구 3개.

판정은 프로세스 안 `mesh.gateway_node.GatewayNode`의 `message_send`, `message_inbox`,
`message_ack`가 낸다. 이 모듈은 호출자 대응, Intent 서명, taint 연결만 한다.
노드 토큰·서명 키·비서 Intent 키는 생성 시 새로 만들고 메모리에만 둔다.
"""

from __future__ import annotations

import argparse
import inspect
import secrets
import threading
from collections.abc import Callable, Mapping, MutableMapping
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from weakref import WeakKeyDictionary

import mcp_types as types

from adapters.mcp_server import StreamableHTTPGateway, _result
from adapters.mcp_tools import AUTH_FAILED
from deploy.tool_text import INPUT_DESCRIPTIONS, TOOL_DESCRIPTIONS
from gateway.enforce import AuthenticationError
from gateway.labels import Label, Taint, join_labels
from gateway.types import ConfLevel, IntegLevel, Provenance
from mesh.assistant import message_ack_request, message_send_request
from mesh.common import KEY_RE, Denied, Request, new_keypair, token_digest
from mesh.gateway_node import GatewayNode

MESH_OWNERS = ("A", "B", "C")
RUN_ID = "builder-mesh"
DEMO_THREAD = "demo"
# 시드 메시지: (보내는 비서, 받는 비서, intent_id, 본문).
DEMO_MESSAGES = (
    ("assistant-B", "assistant-A", "demo-b-to-a", "B 비서가 A 비서에게 시연 메시지를 보냈다."),
    ("assistant-A", "assistant-B", "demo-a-to-b", "A 비서가 B 비서에게 시연 메시지를 보냈다."),
    ("assistant-A", "assistant-C", "demo-a-to-c", "A 비서가 C 비서에게 시연 메시지를 보냈다."),
)
_EXTRAS_KEY = "mesh_messaging"

SEND_TOOL = "gw.mesh.message.send"
INBOX_TOOL = "gw.mesh.message.inbox"
ACK_TOOL = "gw.mesh.message.ack"
_INTENT_ID = {"type": "string", "pattern": KEY_RE.pattern,
              "description": INPUT_DESCRIPTIONS[SEND_TOOL, "properties.intent_id"]}
MESH_TOOLS: tuple[types.Tool, ...] = (
    types.Tool(
        name=SEND_TOOL,
        description=TOOL_DESCRIPTIONS[SEND_TOOL],
        input_schema={
            "type": "object", "additionalProperties": False, "required": ["to", "text", "thread"],
            "properties": {
                "to": {"type": "string", "description": INPUT_DESCRIPTIONS[SEND_TOOL, "properties.to"]},
                "text": {"type": "string", "description": INPUT_DESCRIPTIONS[SEND_TOOL, "properties.text"]},
                "thread": {"type": "string", "description": INPUT_DESCRIPTIONS[SEND_TOOL, "properties.thread"]},
                "intent_id": _INTENT_ID,
            },
        },
    ),
    types.Tool(
        name=INBOX_TOOL,
        description=TOOL_DESCRIPTIONS[INBOX_TOOL],
        input_schema={
            "type": "object", "additionalProperties": False,
            "properties": {
                "after_seq": {"type": "integer", "minimum": -1,
                              "description": INPUT_DESCRIPTIONS[INBOX_TOOL, "properties.after_seq"]},
            },
        },
    ),
    types.Tool(
        name=ACK_TOOL,
        description=TOOL_DESCRIPTIONS[ACK_TOOL],
        input_schema={
            "type": "object", "additionalProperties": False, "required": ["msg_id"],
            "properties": {
                "msg_id": {"type": "string", "description": INPUT_DESCRIPTIONS[ACK_TOOL, "properties.msg_id"]},
                "intent_id": _INTENT_ID,
            },
        },
    ),
)
MESH_TOOL_NAMES: tuple[str, ...] = tuple(tool.name for tool in MESH_TOOLS)
_BY_NAME = {tool.name: tool for tool in MESH_TOOLS}


class MeshInputError(ValueError):
    """도구 인자가 입력 스키마와 맞지 않는다. 노드 호출 전에 반환한다."""


def mesh_label(label: Label) -> Label:
    """빌더 게이트웨이 라벨을 mesh 라벨로 옮긴다. 기밀 등급과 무결성만 옮긴다."""
    return Label(label.conf, label.integ)


def mesh_actor(builder_actor: str) -> str:
    """빌더 행위자 `owner-X`는 비서 `assistant-X`다. 그 밖의 행위자는 위상에 없는 이름으로 보낸다."""
    for machine in MESH_OWNERS:
        if builder_actor == f"owner-{machine}":
            return f"assistant-{machine}"
    return f"builder:{builder_actor}"


def _topology() -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, str]]]:
    """(위상, 노드 비밀, 비서별 서명 정보). 비밀 값은 메모리에만 있다."""
    gw_priv, gw_pub = new_keypair()
    intent_keys = {f"owner-{m}": new_keypair() for m in MESH_OWNERS}
    actors: dict[str, dict[str, Any]] = {
        f"assistant-{m}": {"kind": "assistant", "owner": f"owner-{m}", "machine": m} for m in MESH_OWNERS
    }
    actors["gateway"] = {"kind": "gateway"}
    actors["viewer"] = {"kind": "viewer"}
    for info in actors.values():
        info["token_sha256"] = token_digest(secrets.token_urlsafe(32))
    topo = {
        "version": 1, "run_id": RUN_ID, "seed": 0,
        "nodes": {"gateway": {"kind": "gateway", "bundle": "hub", "machine": "hub",
                              "host": "127.0.0.1", "port": 0, "scheme": "http"}},
        "actors": actors,
        "keys": {"gateway": gw_pub, "node": {}, "approval": {},
                 "intent": {owner: pub for owner, (_, pub) in intent_keys.items()}},
    }
    node_secrets = {"gateway": {"token": secrets.token_urlsafe(32), "sign_key": gw_priv}}
    signers = {f"assistant-{m}": {"owner": f"owner-{m}", "intent_key": intent_keys[f"owner-{m}"][0]}
               for m in MESH_OWNERS}
    return topo, node_secrets, signers


class MeshMessaging:
    """프로세스 안 mesh 게이트웨이 노드 하나와 비서 A·B·C."""

    def __init__(self, data_dir: Path) -> None:
        topo, node_secrets, self._signers = _topology()
        self.node = GatewayNode(topo, Path(data_dir), node_secrets)
        for sender, to, intent_id, text in DEMO_MESSAGES:
            self.send(sender, to, text, DEMO_THREAD, intent_id)

    # ---- 노드 호출 ----
    def _invoke(self, actor: str, op: str, handler: Callable[[Request], tuple[int, dict[str, Any]]],
                body: dict[str, Any], lift: Label | None = None) -> tuple[int, dict[str, Any]]:
        """`MeshNode.dispatch`처럼 잠금 안에서 처리기를 부르고 `Denied`를 감사 거부로 바꾼다."""
        node = self.node
        with node.lock:
            owner = node.owner_of(actor)
            req = Request(actor, "ok", body, op)
            if lift is not None and owner in node.taint:
                previous = node.taint[owner]
                raised = join_labels((previous, lift))
                if raised != previous:
                    try:
                        node.taint[owner] = raised
                        # 노드 HTTP의 taint 보고처럼 상승 원인을 감사에 남긴다.
                        node.audit.append(op="taint.lift", actor="gateway", decision="allow",
                                          reason_code="ok", key=owner, label=raised)
                        node._save()
                    except Exception:  # noqa: BLE001 - 저장 실패는 메모리 값을 되돌리고 거부한다
                        node.taint[owner] = previous
                        return node.deny(req, 500, "internal_error")
            try:
                node.authorize(req)
                return handler(req)
            except Denied as exc:
                return node.deny(req, exc.status, exc.reason)
            except Exception:  # noqa: BLE001 - dispatch와 같이 내부 정보는 응답에 싣지 않는다
                return node.deny(req, 500, "internal_error")

    def _intent_body(self, actor: str, build: Callable[[dict[str, str]], dict[str, Any]],
                     tool: str, args: dict[str, Any], intent_id: str) -> dict[str, Any]:
        signer = self._signers.get(actor)
        if signer is not None:
            return build(signer)
        # 비서가 아닌 행위자는 노드가 not_assistant로 거부한다. 서명할 키가 없다.
        intent = {"intent_id": intent_id, "owner_id": actor, "tool": tool, "args_hash": "", "run_id": RUN_ID}
        return {"intent": intent, "intent_sig": "", "args": args}

    def send(self, actor: str, to: str, text: str, thread: str, intent_id: str,
             lift: Label | None = None) -> tuple[int, dict[str, Any]]:
        body = self._intent_body(
            actor, lambda me: message_send_request(me, RUN_ID, intent_id, to, thread, text),
            "mesh.message.send", {"to": to, "text": text, "thread": thread}, intent_id)
        return self._invoke(actor, "message.send", self.node.message_send, body, lift)

    def inbox(self, actor: str, after_seq: int | None = None,
              lift: Label | None = None) -> tuple[int, dict[str, Any]]:
        body = {} if after_seq is None else {"after_seq": after_seq}
        return self._invoke(actor, "message.inbox", self.node.message_inbox, body, lift)

    def ack(self, actor: str, msg_id: str, intent_id: str,
            lift: Label | None = None) -> tuple[int, dict[str, Any]]:
        body = self._intent_body(
            actor, lambda me: message_ack_request(me, RUN_ID, intent_id, msg_id),
            "mesh.message.ack", {"msg_id": msg_id}, intent_id)
        return self._invoke(actor, "message.ack", self.node.message_ack, body, lift)

    # ---- 도구 ----
    def run_tool(self, gateway: Any, builder_actor: str, name: str, arguments: Any) -> dict[str, Any]:
        """도구 하나를 실행한다. 신원은 호출자가 토큰으로 확인한 `builder_actor`만 쓴다."""
        args = _arguments(name, arguments)
        actor = mesh_actor(builder_actor)
        lift = mesh_label(gateway.taint(builder_actor).label)
        if name == SEND_TOOL:
            status, payload = self.send(actor, args["to"], args["text"], args["thread"],
                                        args.get("intent_id") or _new_intent_id(), lift)
        elif name == INBOX_TOOL:
            status, payload = self.inbox(actor, args.get("after_seq"), lift)
            if status == 200 and payload.get("messages"):
                # 다른 비서가 쓴 본문은 외부 입력이다(F5와 같이 LOW 무결성). T2 호출이 LOW_INTEGRITY_T2를 본다.
                _lower_integrity(gateway, builder_actor)
        else:
            status, payload = self.ack(actor, args["msg_id"], args.get("intent_id") or _new_intent_id(), lift)
        return {**payload, "http_status": status}


def _lower_integrity(gateway: Any, builder_actor: str) -> None:
    low = Label(ConfLevel.L1_TEAM, IntegLevel.LOW, Provenance.EXTERNAL)
    with gateway.approvals.idempotency.lock:
        gateway.taints.setdefault(builder_actor, Taint()).observe(low)
        for (session_actor, _), taint in gateway.session_taints.items():
            if session_actor == builder_actor:
                taint.observe(low)


def _new_intent_id() -> str:
    return "mt-" + secrets.token_hex(8)


def _arguments(name: str, arguments: Any) -> dict[str, Any]:
    """입력 스키마 검사. 값의 내용 판정은 노드가 한다."""
    if name not in _BY_NAME:
        raise MeshInputError("알 수 없는 도구다.")
    raw = {} if arguments is None else arguments
    if not isinstance(raw, Mapping):
        raise MeshInputError("인자는 객체여야 한다.")
    schema = _BY_NAME[name].input_schema
    properties = schema["properties"]
    unknown = sorted(set(raw) - set(properties))
    if unknown:
        raise MeshInputError("정의되지 않은 인자가 있다: " + ", ".join(map(str, unknown)))
    missing = [key for key in schema.get("required", ()) if key not in raw]
    if missing:
        raise MeshInputError("필수 인자가 없다: " + ", ".join(missing))
    for key, value in raw.items():
        if properties[key]["type"] == "integer":
            if type(value) is not int:
                raise MeshInputError(f"{key}는 정수여야 한다.")
        elif not isinstance(value, str):
            raise MeshInputError(f"{key}는 문자열이어야 한다.")
    if "intent_id" in raw and KEY_RE.fullmatch(raw["intent_id"]) is None:
        raise MeshInputError("intent_id는 소문자·숫자·하이픈 64자 이하여야 한다.")
    return dict(raw)


# ---- 게이트웨이(또는 세션 묶음)별 인스턴스 ----
_BY_GATEWAY: WeakKeyDictionary[Any, MeshMessaging] = WeakKeyDictionary()
_LOCK = threading.Lock()


def _new_messaging() -> MeshMessaging:
    directory = TemporaryDirectory(prefix="builder-mesh-")
    messaging = MeshMessaging(Path(directory.name) / "gateway")
    messaging._directory = directory  # 인스턴스가 사라질 때 디렉터리를 지운다.
    return messaging


def messaging_for(bundle_or_gateway: Any) -> MeshMessaging:
    """세션 묶음의 `extras`가 있으면 그 안에, 없으면 게이트웨이 객체마다 하나를 둔다."""
    extras = getattr(bundle_or_gateway, "extras", None)
    with _LOCK:
        if isinstance(extras, MutableMapping):
            found = extras.get(_EXTRAS_KEY)
            if found is None:
                found = extras[_EXTRAS_KEY] = _new_messaging()
            return found
        found = _BY_GATEWAY.get(bundle_or_gateway)
        if found is None:
            found = _BY_GATEWAY[bundle_or_gateway] = _new_messaging()
        return found


def _split(resolved: Any) -> tuple[Any, Any]:
    """resolver 결과를 (게이트웨이, 인스턴스 보관 대상)으로 나눈다."""
    if isinstance(resolved, tuple):
        gateway, bundle = resolved
        return gateway, bundle
    inner = getattr(resolved, "gateway", None)
    if inner is not None and hasattr(inner, "authenticate"):
        return inner, resolved
    return resolved, resolved


def attach(app: Any, gateway: Any, resolver: Callable[[Any, str], Any] | None = None) -> Any:
    """토큰별 MCP 서버의 도구 목록과 호출에 메시징 도구 3개를 붙인다."""
    inner = app
    while not isinstance(inner, StreamableHTTPGateway) and hasattr(inner, "app"):
        inner = inner.app
    if not isinstance(inner, StreamableHTTPGateway):
        return app
    for token, manager in inner.managers.items():
        _install(manager.app, gateway, token, resolver)
    return app


def _install(server: Any, gateway: Any, token: str, resolver: Callable[[Any, str], Any] | None) -> None:
    if getattr(server, "_mesh_tools_installed", False):
        return
    server._mesh_tools_installed = True
    list_handler = server.get_request_handler("tools/list").handler
    call_handler = server.get_request_handler("tools/call").handler

    async def list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        result = await list_handler(ctx, params)
        have = {tool.name for tool in result.tools}
        return types.ListToolsResult(tools=[*result.tools, *(t for t in MESH_TOOLS if t.name not in have)])

    async def call_tool(ctx: Any, params: Any) -> types.CallToolResult:
        if params.name not in _BY_NAME:
            return await call_handler(ctx, params)
        try:
            resolved = gateway
            if resolver is not None:
                resolved = resolver(ctx, token)
                if inspect.isawaitable(resolved):
                    resolved = await resolved
            gw, holder = _split(resolved)
            actor = gw.authenticate(token)
            payload = messaging_for(holder).run_tool(gw, actor, params.name, params.arguments)
        except AuthenticationError:
            return _result({"error": AUTH_FAILED}, error=True)
        except MeshInputError as exc:
            return _result({"error": "invalid_tool_input", "detail": str(exc)}, error=True)
        return _result(payload)

    server.add_request_handler("tools/list", types.PaginatedRequestParams, list_tools)
    server.add_request_handler("tools/call", types.CallToolRequestParams, call_tool)


def main(argv: list[str] | None = None) -> int:
    """모듈 도움말을 출력한다."""
    argparse.ArgumentParser(
        prog="python -m deploy.mesh_tools",
        description="빌더 mcp 표면에 mesh 메시징 도구 3개를 붙이는 모듈이다. BUILDER_MESH_MESSAGING=0이면 붙이지 않는다.",
    ).parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
