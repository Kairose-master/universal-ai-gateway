"""시연용 MCP 도구 6개.

호출은 `Gateway.call`만 사용한다. `approval_link`와 `audit_link`는 대기 목록과 감사 로그만 읽는다.
주인 확인과 서명은 이 모듈에서 적용하지 않는다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import inspect
import re
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import urlsplit
from weakref import WeakKeyDictionary

import mcp_types as types

from adapters.mcp_server import StreamableHTTPGateway, _result
from adapters.mcp_tools import AUTH_FAILED
from deploy import builder_messages as messages
from deploy.link_routes import AUDIT_PATH, CONFIRM_PREFIX
from deploy.mcp_alias import MCPAlias
from gateway.enforce import AuthenticationError, Gateway
from gateway.enforce_types import owner_of_role
from gateway.types import ReasonCode

# 게이트웨이 객체마다 따로 둔다. 세션 묶음의 게이트웨이는 run_id가 같다.
_CACHE: WeakKeyDictionary[Gateway, dict[tuple[str, str, str, str], dict[str, Any]]] = WeakKeyDictionary()
_CLAIM = ("owner", "actor", "lane", "label", "integrity")
_IGNORED_OBJECTS = ("approval", "declassification")
_ENVELOPE_KEYS = ("id", "conf", "integ", "provenance", "content_hash")
_PAY_FIELDS = ("amount", "currency", "payee")
_DECISIONS = ("allow", "deny", "pending", "replay")

class DemoInputError(ValueError):
    """시연 도구 인자의 형식 오류. 게이트웨이 호출 전에 반환한다."""


def _claim_schema() -> dict[str, Any]:
    claim = {
        key: {"type": "string", "description": messages.INPUT_DESCRIPTIONS["claim"]}
        for key in _CLAIM
    }
    for key in _IGNORED_OBJECTS:
        claim[key] = {"type": "object", "description": messages.INPUT_DESCRIPTIONS[key]}
    return claim


def _tool(name: str, **properties: dict[str, Any]) -> types.Tool:
    return types.Tool(
        name=name,
        description=messages.TOOL_DESCRIPTIONS[name],
        input_schema={"type": "object", "properties": {**properties, **_claim_schema()}},
    )


def _field(kind: str, description: str, **schema: Any) -> dict[str, Any]:
    return {"type": kind, "description": messages.INPUT_DESCRIPTIONS[description], **schema}


DEMO_TOOLS: tuple[types.Tool, ...] = (
    _tool("plaza_schedule"),
    _tool(
        "plaza_share_doc",
        action=_field("string", "share_action"),
        doc=_field("string", "doc"),
        ids=_field("array", "ids", items={"type": "string"}),
        value_ref=_field("string", "value_ref"),
    ),
    _tool(
        "plaza_pay",
        action=_field("string", "pay_action"),
        amount=_field("integer", "amount"),
        currency=_field("string", "currency"),
        payee=_field("string", "payee"),
    ),
    _tool("plaza_message", recipient=_field("string", "recipient")),
    _tool("approval_link"),
    _tool("audit_link"),
)
_BY_NAME = {tool.name: tool for tool in DEMO_TOOLS}


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _public(payload: dict[str, Any]) -> dict[str, Any]:
    return json.loads(_canonical(payload))


def _summary_text(reason: str) -> str:
    return messages.REASON_MESSAGES.get(reason, messages.TOOL_MESSAGES["other_reason"])


def _stable(actor: str, demo_name: str, gateway_tool: str, args: dict[str, Any]) -> str:
    raw = f"{actor}\n{demo_name}\n{gateway_tool}\n{_canonical(args)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _arguments(arguments: Any) -> dict[str, Any]:
    if arguments is None:
        raw: Any = {}
    elif isinstance(arguments, dict):
        raw = arguments
    elif isinstance(arguments, Mapping):
        raw = dict(arguments)
    else:
        raise DemoInputError(messages.INPUT_ERRORS["object"])
    for key in _CLAIM:
        if key in raw and not isinstance(raw[key], str):
            raise DemoInputError(messages.INPUT_ERRORS["claim"])
    for key in _IGNORED_OBJECTS:
        if key in raw and not isinstance(raw[key], dict):
            raise DemoInputError(messages.INPUT_ERRORS["approval"])
    return raw


def _optional_str(raw: dict[str, Any], key: str) -> str | None:
    if key not in raw:
        return None
    value = raw[key]
    if not isinstance(value, str):
        raise DemoInputError(messages.INPUT_ERRORS["string"].format(field=key))
    return value


def _optional_int(raw: dict[str, Any], key: str) -> int | None:
    if key not in raw:
        return None
    value = raw[key]
    if isinstance(value, bool) or type(value) is not int:
        raise DemoInputError(messages.INPUT_ERRORS["integer"].format(field=key))
    return value


def _action(raw: dict[str, Any], allowed: frozenset[str], default: str) -> str:
    value = _optional_str(raw, "action")
    if value is None:
        return default
    if value not in allowed:
        raise DemoInputError(messages.INPUT_ERRORS["action"])
    return value


def _ids(raw: dict[str, Any]) -> list[str] | None:
    if "ids" not in raw:
        return None
    value = raw["ids"]
    if not isinstance(value, list) or any(type(item) is not str for item in value):
        raise DemoInputError(messages.INPUT_ERRORS["ids"])
    return list(value)


def _recognized(name: str, arguments: Any) -> dict[str, Any]:
    raw = _arguments(arguments)
    if name == "plaza_share_doc":
        found: dict[str, Any] = {"action": _action(raw, frozenset({"read", "share"}), "read")}
        doc = _optional_str(raw, "doc")
        found["doc"] = "doc-1" if doc is None else doc
        ids = _ids(raw)
        if ids is not None:
            found["ids"] = ids
        value_ref = _optional_str(raw, "value_ref")
        if value_ref is not None:
            found["value_ref"] = value_ref
        return found
    if name == "plaza_pay":
        found = {"action": _action(raw, frozenset({"quote", "request"}), "quote")}
        amount = _optional_int(raw, "amount")
        if amount is not None:
            found["amount"] = amount
        for key in ("currency", "payee"):
            value = _optional_str(raw, key)
            if value is not None:
                found[key] = value
        return found
    if name == "plaza_message":
        found = {}
        recipient = _optional_str(raw, "recipient")
        if recipient is not None:
            found["recipient"] = recipient
        return found
    if name in _BY_NAME:
        return {}
    raise DemoInputError(messages.INPUT_ERRORS["unknown"])


def _origin() -> str | None:
    raw = os.environ.get("BUILDER_PUBLIC_BASE_URL", "")
    if not raw or any(char.isspace() for char in raw):
        return None
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        return None
    if parts.query or parts.fragment or parts.path not in ("", "/"):
        return None
    if "@" in parts.netloc:
        return None
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    authority = host if port is None else f"{host}:{port}"
    return f"https://{authority}"


def _confirm_for(action_hash: str, origin: str | None) -> str | None:
    if type(action_hash) is not str or not action_hash:
        return None
    digest = hashlib.sha256(action_hash.encode("utf-8")).hexdigest()
    return f"{origin or ''}{CONFIRM_PREFIX}{digest}"


def _caller_pending(gateway: Gateway, actor: str) -> tuple[list[dict[str, str]], list[str]]:
    mine: list[dict[str, str]] = []
    others: list[str] = []
    for item in gateway.approvals.pending.pending_snapshot():
        owner = item.get("resource_owner")
        if owner == actor:
            mine.append(item)
        elif type(owner) is str:
            others.append(owner)
    return mine, sorted(set(others))


def _node_owners(gateway: Gateway, tool: str) -> list[str]:
    ir = gateway.ir
    if ir is None:
        return []
    silent = set(getattr(ir, "silent", ()) or ())
    owners: list[str] = []
    for node in ir.nodes.values():
        if node.get("tool") != tool or node.get("id") in silent:
            continue
        owner = owner_of_role(node.get("role"))
        if owner:
            owners.append(owner)
    return owners


def _caller_constants(gateway: Gateway, actor: str, tool: str) -> dict[str, Any]:
    ir = gateway.ir
    if ir is None:
        return {}
    for node in ir.nodes.values():
        if node.get("tool") != tool or owner_of_role(node.get("role")) != actor:
            continue
        constants: dict[str, Any] = {}
        for name, value in (node.get("args") or {}).items():
            if isinstance(value, dict):
                continue
            constants[name] = value
        return constants
    return {}


def _filled(recognized: Mapping[str, Any], constants: Mapping[str, Any], names: tuple[str, ...]) -> dict[str, Any]:
    args: dict[str, Any] = {}
    for name in names:
        if name in recognized:
            args[name] = recognized[name]
        elif name in constants:
            args[name] = constants[name]
    return args


def _needs_from_call(gateway: Gateway, actor: str, tool: str, outcome: Any) -> dict[str, Any] | None:
    owners: list[str] = []
    if outcome.reason is ReasonCode.LANE_MISMATCH:
        owner_id = outcome.record.get("owner_id")
        if type(owner_id) is str and owner_id != actor:
            owners.append(owner_id)
        if not owners:
            owners.extend(owner for owner in _node_owners(gateway, tool) if owner != actor)
    elif tool == "gw.calendar.availability" and outcome.reason is ReasonCode.OK:
        submitted = set(gateway.availability)
        owners.extend(owner for owner in _node_owners(gateway, tool) if owner != actor and owner not in submitted)
    cleaned = sorted(set(owners))
    if not cleaned:
        return None
    return {"owners": cleaned}


def _call(gateway: Gateway, token: str, actor: str, demo_name: str, tool: str, args: dict[str, Any]) -> Any:
    key = _stable(actor, demo_name, tool, args)
    return gateway.call(token, tool, args=args, intent_id=key, idempotency_key=key)


def _call_view(tool: str, outcome: Any) -> dict[str, str]:
    return {"tool": tool, "decision": outcome.decision.value, "reason_code": outcome.reason.value}


def _remember(gateway: Gateway, actor: str, name: str, recognized: Mapping[str, Any],
              primary: Any, payload: dict[str, Any]) -> dict[str, Any]:
    cache = _CACHE.setdefault(gateway, {})
    cache_key = (gateway.run_id, actor, name, _canonical(dict(recognized)))
    if primary.reason is ReasonCode.IDEMPOTENT_REPLAY and cache_key in cache:
        return _public(cache[cache_key])
    public = _public(payload)
    if primary.reason is not ReasonCode.IDEMPOTENT_REPLAY:
        cache[cache_key] = public
    return _public(public)


def _shell(name: str, owner: str, status: str, reason_code: str | None, summary: str,
           needs: dict[str, Any] | None, detail: dict[str, Any],
           pending_items: list[dict[str, str]]) -> dict[str, Any]:
    origin = _origin()
    confirm = _confirm_for(pending_items[0]["action_hash"], origin) if pending_items else None
    if name in {"plaza_pay", "plaza_message"}:
        summary = " ".join((summary, messages.OWNER_CONFIRMATION))
    if origin is None:
        if confirm:
            summary += f"\n{messages.CONFIRM_LINK} {confirm}"
        summary += f"\n{messages.AUDIT_LINK} {AUDIT_PATH}"
    return {
        "tool": name,
        "owner": owner,
        "status": status,
        "reason_code": reason_code,
        "summary": summary,
        "needs_other_owner": needs,
        "confirm_url": confirm if origin else None,
        "audit_url": f"{origin}{AUDIT_PATH}" if origin else None,
        "detail": detail,
    }


def _envelopes(outcome: Any) -> list[dict[str, Any]]:
    data = outcome.data if isinstance(outcome.data, dict) else {}
    raw = data.get("envelope")
    documents: list[dict[str, Any]] = []
    if not isinstance(raw, list):
        return documents
    for item in raw:
        if isinstance(item, dict):
            documents.append({key: item[key] for key in _ENVELOPE_KEYS if key in item})
    return documents


def _quote_view(outcome: Any) -> dict[str, Any] | None:
    data = outcome.data if isinstance(outcome.data, dict) else {}
    amount, currency = data.get("amount"), data.get("currency")
    if type(amount) is int and type(currency) is str:
        return {"amount": amount, "currency": currency}
    return None


def _schedule(gateway: Gateway, token: str, actor: str, recognized: Mapping[str, Any]) -> dict[str, Any]:
    outcome = _call(gateway, token, actor, "plaza_schedule", "gw.calendar.availability", {})
    needs = _needs_from_call(gateway, actor, "gw.calendar.availability", outcome)
    summary = _summary_text(outcome.reason.value)
    if needs is not None and outcome.reason is ReasonCode.OK:
        summary = " ".join((summary, messages.TOOL_MESSAGES["schedule_waiting"]))
    data = outcome.data if isinstance(outcome.data, dict) else {}
    slots = data.get("slots") if data.get("schema") == "slots_bool4" and isinstance(data.get("slots"), list) else None
    pending, _others = _caller_pending(gateway, actor)
    payload = _shell(
        "plaza_schedule", actor, "submitted" if outcome.reason is ReasonCode.OK else "blocked",
        outcome.reason.value, summary, needs,
        {
            "calls": [_call_view("gw.calendar.availability", outcome)],
            "slots": slots,
            "slot": gateway.slot,
            "slot_count": gateway.slot_count,
            "submitted_owners": sorted(gateway.availability),
        },
        pending,
    )
    return _remember(gateway, actor, "plaza_schedule", recognized, outcome, payload)


def _share(gateway: Gateway, token: str, actor: str, recognized: Mapping[str, Any]) -> dict[str, Any]:
    action = str(recognized["action"])
    if action == "share":
        args: dict[str, Any] = {}
        if "value_ref" in recognized:
            args["value_ref"] = recognized["value_ref"]
        outcome = _call(gateway, token, actor, "plaza_share_doc", "gw.memory.write", args)
        gateway_tool = "gw.memory.write"
    else:
        args = {"doc": recognized["doc"]}
        if "ids" in recognized:
            args["ids"] = recognized["ids"]
        outcome = _call(gateway, token, actor, "plaza_share_doc", "gw.memory.read", args)
        gateway_tool = "gw.memory.read"
    documents = _envelopes(outcome)
    ids = recognized.get("ids")
    blocked: list[dict[str, str]] = []
    if action == "read" and isinstance(ids, list):
        have = {item.get("id") for item in documents}
        blocked = [{"id": item, "reason": messages.TOOL_MESSAGES["blocked_document"]} for item in ids if item not in have]
    if outcome.reason in (ReasonCode.PENDING_OWNER_APPROVAL, ReasonCode.HELD_PENDING_DECLASSIFICATION):
        status = "pending"
    elif outcome.reason is not ReasonCode.OK:
        status = "blocked"
    elif action == "share":
        status = "submitted"
    elif isinstance(ids, list) and ids and not documents:
        status = "blocked"
    else:
        status = "read"
    summary = _summary_text(outcome.reason.value)
    if status == "blocked" and outcome.reason is ReasonCode.OK:
        summary = messages.TOOL_MESSAGES["blocked_documents"]
    needs = _needs_from_call(gateway, actor, gateway_tool, outcome)
    pending, _others = _caller_pending(gateway, actor)
    payload = _shell(
        "plaza_share_doc", actor, status, outcome.reason.value, summary, needs,
        {"calls": [_call_view(gateway_tool, outcome)], "documents": documents, "blocked": blocked},
        pending,
    )
    return _remember(gateway, actor, "plaza_share_doc", recognized, outcome, payload)


def _continue_after_quote(outcome: Any) -> bool:
    if outcome.reason is ReasonCode.OK:
        return True
    return outcome.reason is ReasonCode.IDEMPOTENT_REPLAY and _quote_view(outcome) is not None


def _pay(gateway: Gateway, token: str, actor: str, recognized: Mapping[str, Any]) -> dict[str, Any]:
    action = str(recognized["action"])
    quote = _call(gateway, token, actor, "plaza_pay", "gw.payment.quote", {})
    create = None
    if action == "request" and _continue_after_quote(quote):
        args = _filled(recognized, _caller_constants(gateway, actor, "gw.payment.create"), _PAY_FIELDS)
        create = _call(gateway, token, actor, "plaza_pay", "gw.payment.create", args)
    primary = create if create is not None else quote
    if action == "quote" and quote.reason is ReasonCode.OK:
        status = "quoted"
    elif primary.reason in (ReasonCode.PENDING_OWNER_APPROVAL, ReasonCode.HELD_PENDING_DECLASSIFICATION):
        status = "pending"
    elif primary.reason is ReasonCode.OK and create is not None:
        status = "submitted"
    else:
        status = "blocked"
    needs = _needs_from_call(gateway, actor, "gw.payment.create" if create is not None else "gw.payment.quote", primary)
    calls = [_call_view("gw.payment.quote", quote)]
    if create is not None:
        calls.append(_call_view("gw.payment.create", create))
    quote_detail = _quote_view(quote)
    summary = _summary_text(primary.reason.value)
    if quote_detail is not None:
        currency = quote_detail["currency"]
        if re.fullmatch(r"[A-Z]{3}", currency):
            amount = messages.format_amount(quote_detail["amount"], currency)
            summary = " ".join((summary, messages.TOOL_MESSAGES["quote"].format(amount=amount)))
    pending, _others = _caller_pending(gateway, actor)
    payload = _shell(
        "plaza_pay", actor, status, primary.reason.value, summary, needs,
        {"calls": calls, "quote": quote_detail},
        pending,
    )
    return _remember(gateway, actor, "plaza_pay", recognized, primary, payload)


def _message(gateway: Gateway, token: str, actor: str, recognized: Mapping[str, Any]) -> dict[str, Any]:
    args = _filled(recognized, _caller_constants(gateway, actor, "gw.message.send"), ("recipient",))
    outcome = _call(gateway, token, actor, "plaza_message", "gw.message.send", args)
    if outcome.reason in (ReasonCode.PENDING_OWNER_APPROVAL, ReasonCode.HELD_PENDING_DECLASSIFICATION):
        status = "pending"
    elif outcome.reason is ReasonCode.OK:
        status = "submitted"
    else:
        status = "blocked"
    needs = _needs_from_call(gateway, actor, "gw.message.send", outcome)
    pending, _others = _caller_pending(gateway, actor)
    payload = _shell(
        "plaza_message", actor, status, outcome.reason.value, _summary_text(outcome.reason.value), needs,
        {"calls": [_call_view("gw.message.send", outcome)]},
        pending,
    )
    return _remember(gateway, actor, "plaza_message", recognized, outcome, payload)


def _approval(gateway: Gateway, actor: str) -> dict[str, Any]:
    mine, others = _caller_pending(gateway, actor)
    status = "pending" if mine else "empty"
    summary = messages.TOOL_MESSAGES["approval_pending" if mine else "approval_empty"]
    needs = {"owners": others} if others else None
    if others:
        summary = " ".join((summary, messages.TOOL_MESSAGES["approval_others"]))
    origin = _origin()
    detail_items = [{
        "tool": item["tool"],
        "transition_id": item["transition_id"],
        "kind": item["kind"],
        "confirm_url": _confirm_for(item["action_hash"], origin) if origin else None,
    } for item in mine]
    return _public(_shell(
        "approval_link", actor, status, None, summary, needs, {"pending": detail_items}, mine,
    ))


def _audit(gateway: Gateway, actor: str) -> dict[str, Any]:
    records = list(gateway.audit.records)
    counts = {name: 0 for name in _DECISIONS}
    for record in records:
        decision = record.get("decision")
        if type(decision) is str:
            counts[decision] = counts.get(decision, 0) + 1
    recent = [{
        "seq": record.get("seq"),
        "tool": record.get("tool"),
        "transition_id": record.get("transition_id"),
        "decision": record.get("decision"),
        "reason_code": record.get("reason_code"),
    } for record in records[-8:]]
    pending, _others = _caller_pending(gateway, actor)
    return _public(_shell(
        "audit_link", actor, "summary", None, messages.TOOL_MESSAGES["audit_count"].format(count=len(records)), None,
        {"record_count": len(records), "audit_root": gateway.audit.audit_root,
         "decisions": counts, "recent": recent},
        pending,
    ))


def run_tool(gateway: Gateway, token: str | None, name: str, arguments: Any = None) -> dict[str, Any]:
    """시연 도구 하나를 실행하고 공개 응답을 돌려준다."""
    if name not in _BY_NAME:
        raise DemoInputError(messages.INPUT_ERRORS["unknown"])
    actor = gateway.authenticate(token)
    assert token is not None
    recognized = _recognized(name, arguments)
    if name == "plaza_schedule":
        return _schedule(gateway, token, actor, recognized)
    if name == "plaza_share_doc":
        return _share(gateway, token, actor, recognized)
    if name == "plaza_pay":
        return _pay(gateway, token, actor, recognized)
    if name == "plaza_message":
        return _message(gateway, token, actor, recognized)
    if name == "approval_link":
        return _approval(gateway, actor)
    return _audit(gateway, actor)


def _gateway_of(resolved: Any) -> Gateway:
    """resolver 결과에서 게이트웨이를 꺼낸다. `mesh_tools._split`과 같은 규칙이다."""
    if isinstance(resolved, tuple):
        return resolved[0]
    inner = getattr(resolved, "gateway", None)
    if inner is not None and hasattr(inner, "authenticate"):
        return inner
    return resolved


def attach(app: Any, gateway: Gateway, resolver: Callable[[Any, str], Any] | None = None) -> Any:
    """토큰별 MCP 서버의 도구 목록과 호출에 시연 도구를 붙인다.

    `resolver`가 있으면 `resolver(ctx, token)`이 돌려주는 세션 묶음의 게이트웨이를 쓴다.
    """
    inner = app
    while isinstance(inner, MCPAlias):
        inner = inner.app
    if not isinstance(inner, StreamableHTTPGateway):
        return app
    for token, manager in inner.managers.items():
        _install(manager.app, gateway, token, resolver)
    return app


def _install(server: Any, gateway: Gateway, token: str,
             resolver: Callable[[Any, str], Any] | None = None) -> None:
    if getattr(server, "_demo_tools_installed", False):
        return
    server._demo_tools_installed = True
    list_handler = server.get_request_handler("tools/list").handler
    call_handler = server.get_request_handler("tools/call").handler

    async def list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        result = await list_handler(ctx, params)
        have = {tool.name for tool in result.tools}
        extra = [tool for tool in DEMO_TOOLS if tool.name not in have]
        return types.ListToolsResult(tools=[*result.tools, *extra])

    async def call_tool(ctx: Any, params: Any) -> types.CallToolResult:
        if params.name not in _BY_NAME:
            return await call_handler(ctx, params)
        try:
            target = gateway
            if resolver is not None:
                resolved = resolver(ctx, token)
                if inspect.isawaitable(resolved):
                    resolved = await resolved
                target = _gateway_of(resolved)
            payload = run_tool(target, token, params.name, params.arguments)
        except AuthenticationError:
            return _result({"error": AUTH_FAILED}, error=True)
        except DemoInputError as exc:
            detail = str(exc)
            if params.name in {"plaza_pay", "plaza_message"}:
                detail = " ".join((detail, messages.OWNER_CONFIRMATION))
            return _result({"error": "invalid_tool_input", "detail": detail}, error=True)
        return _result(payload)

    server.add_request_handler("tools/list", types.PaginatedRequestParams, list_tools)
    server.add_request_handler("tools/call", types.CallToolRequestParams, call_tool)


class _HelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix="Usage: ")


def main(argv: list[str] | None = None) -> int:
    """시연 도구 모듈의 도움말을 출력한다."""
    parser = argparse.ArgumentParser(
        prog="python deploy/demo_tools.py",
        description="빌더 mcp 표면에 시연 도구 6개를 붙이는 모듈이다. BUILDER_DEMO_TOOLS=1일 때 동작한다.",
        formatter_class=_HelpFormatter,
    )
    parser.parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
