"""Additional validation for core-validated LIVE plans."""

import re

from .enforce import MOCK_PAGE_URL
from .jcs import dumps
from .plan_ir import TASKS, PlanIR
from .plan_summary import EXTERNAL_READ_TOOLS, low_variables
from .types import ReasonCode


IR_MAX_DEPTH = 64
JSON_SAFE_INTEGER_MAX = (1 << 53) - 1


def check_json_depth(raw: object, *, safe_integers: bool = False) -> None:
    """Check container depth and optionally the LIVE integer range without recursion."""
    stack = [(iter((raw,)), 0)]
    while stack:
        values, depth = stack[-1]
        for value in values:
            if isinstance(value, (dict, list)):
                if depth == IR_MAX_DEPTH:
                    raise ValueError(f"JSON exceeds maximum nesting depth of {IR_MAX_DEPTH}")
                children = value.values() if isinstance(value, dict) else value
                stack.append((iter(children), depth + 1))
                break
            if safe_integers and type(value) is int and abs(value) > JSON_SAFE_INTEGER_MAX:
                raise ValueError(f"JSON integer outside ±{JSON_SAFE_INTEGER_MAX}")
        else:
            stack.pop()


def load_live_ir(raw: dict) -> PlanIR:
    """Check LIVE JSON limits before the core copies or canonicalizes the IR."""
    check_json_depth(raw, safe_integers=True)
    return PlanIR(raw, allow_external=True)


def _chain(raw: dict) -> list[str]:
    """시작 노드에서 out[0]을 따라간 노드 id 순서. 분기가 없으므로 실행 순서와 같다."""
    nodes = {node["id"]: node for node in raw["nodes"]}
    flows = {flow["id"]: flow for flow in raw["flows"]}
    current = next(node for node in raw["nodes"] if node["kind"] == "startEvent")
    order: list[str] = []
    while current["id"] not in order:
        order.append(current["id"])
        out = current.get("out", [])
        if len(out) != 1:
            break
        current = nodes[flows[out[0]]["to"]]
    return order


def execution_steps(raw: dict, summary: dict) -> list[dict]:
    """Return the semantic task rows in LIVE flow order."""
    tasks = {node["id"]: node for node in summary["nodes"] if node["kind"] in TASKS}
    return [tasks[node_id] for node_id in _chain(raw) if node_id in tasks]


def _tool_args_ok(tool: str, args: dict) -> ReasonCode:
    """도구별 인자 계약. 키 집합이 다르면 ARGS_NOT_IN_PLAN, 값 형식이 틀리면 SCHEMA_VIOLATION."""
    if args.keys() != TOOL_ARG_KEYS[tool]:
        return ReasonCode.ARGS_NOT_IN_PLAN
    if tool == "gw.memory.read":
        if not isinstance(args["doc"], str) or not args["doc"]:
            return ReasonCode.SCHEMA_VIOLATION
    if tool == "gw.payment.create":
        amount, currency = args["amount"], args["currency"]
        if not (isinstance(amount, dict) or (type(amount) is int and amount >= 0)):
            return ReasonCode.SCHEMA_VIOLATION
        if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
            return ReasonCode.SCHEMA_VIOLATION
    return ReasonCode.OK

_PINNED_KEYS = frozenset({"url", "recipient", "payee", "dest"})
_REQUIRED_KEYS = {"gw.message.send": "recipient", "gw.payment.create": "payee"}
# 오너 레인은 토큰 배우(owner-A/B/C)와 "owner-"+lane 규칙 안에 둔다(review-1 M-4).
# "Gateway"는 게이트웨이 서비스 노드용이며 코어 load_ir가 serviceTask에만 허용한다.
_ROLE_KEYS = frozenset({"A", "B", "C", "Gateway"})
# 범용 경로가 받는 노드 키(종류별 닫힌 목록). 그 밖의 키는 SCHEMA_VIOLATION.
_TASK_KEYS = frozenset({"id", "kind", "role", "tool", "risk_tier", "args", "result", "taskId",
                        "name", "label", "inputs", "in", "out"})
_NODE_KEYS = {
    "startEvent": frozenset({"id", "kind", "out", "name", "label"}),
    "endEvent": frozenset({"id", "kind", "in", "outcome", "name", "label"}),
    "userTask": _TASK_KEYS,
    "serviceTask": _TASK_KEYS,
}
_NODE_KEYS["userTask"] = _TASK_KEYS | {"session"}
# LIVE에서 실행하는 도구와 서명된 인자 키 집합.
# 다른 도구는 TRANSITION_NOT_IN_PLAN.
TOOL_ARG_KEYS = {
    "gw.memory.read": frozenset({"doc"}),
    "gw.browser.act": frozenset({"url"}),
    "gw.payment.create": frozenset({"amount", "currency", "payee"}),
    "gw.message.send": frozenset({"recipient"}),
}
_EXTERNAL_URLS = frozenset({MOCK_PAGE_URL})
_IR_KEYS = frozenset({"version", "process", "roles", "variables", "nodes", "flows", "silent"})
_ELEMENT_KEYS = {
    "variables": frozenset({"name", "type"}),
    "roles": frozenset({"key", "label", "binding"}),
    "flows": frozenset({"id", "from", "to", "bit", "cond", "default"}),
}
_PROCESS_KEYS = frozenset({"id", "name"})
_CURRENCY = re.compile(r"[A-Z]{3}")


def is_printable_ascii(value: str) -> bool:
    return all(" " <= char <= "~" for char in value)


def _is_scalar(value: object) -> bool:
    if isinstance(value, str):
        return len(value.encode("utf-8")) <= 4096
    return value is None or type(value) in (int, bool)


def _is_arg(value: object) -> bool:
    if isinstance(value, list):
        return all(_is_scalar(item) for item in value)
    if isinstance(value, dict):
        return set(value) == {"var"} and isinstance(value["var"], str)
    return _is_scalar(value)


def _check_sessions(raw: dict) -> ReasonCode:
    session_presence = set()
    for node in raw["nodes"]:
        has_session = "session" in node
        if node["kind"] == "userTask":
            session_presence.add(has_session)
        if not has_session:
            continue
        if node["kind"] != "userTask":
            return ReasonCode.SCHEMA_VIOLATION
        session = node["session"]
        if not isinstance(session, str) or session not in ("read", "write"):
            return ReasonCode.SCHEMA_VIOLATION
        allowed_tiers = ("T0",) if session == "read" else ("T1", "T2")
        if node.get("risk_tier") not in allowed_tiers:
            return ReasonCode.SCHEMA_VIOLATION
    if len(session_presence) > 1:
        return ReasonCode.SCHEMA_VIOLATION
    return ReasonCode.OK


def validate_live_ir(raw: dict, external_tools=None) -> ReasonCode:
    if any(role["key"] not in _ROLE_KEYS for role in raw.get("roles", ())):
        return ReasonCode.LANE_MISMATCH

    nodes = raw["nodes"]
    for node in nodes:
        if "result" in node:
            result = node["result"]
            if not isinstance(result, dict):
                return ReasonCode.SCHEMA_VIOLATION
            if result.keys() - {"variable"}:
                return ReasonCode.LABEL_IN_IR
            if "variable" in result and not isinstance(result["variable"], str):
                return ReasonCode.SCHEMA_VIOLATION

    for node in nodes:
        allowed = _NODE_KEYS.get(node["kind"])
        tool = node.get("tool")
        if isinstance(tool, str) and tool.startswith("gw.external.") and node["kind"] == "userTask":
            allowed = allowed | {"external_binding"}
        if allowed is not None and node.keys() - allowed:
            return ReasonCode.SCHEMA_VIOLATION

    session_reason = _check_sessions(raw)
    if session_reason is not ReasonCode.OK:
        return session_reason

    for node in nodes:
        args = node.get("args", {})
        if not isinstance(args, dict):
            return ReasonCode.SCHEMA_VIOLATION
        tool = node.get("tool")
        if tool is not None and not isinstance(tool, str):
            return ReasonCode.SCHEMA_VIOLATION
        required = _REQUIRED_KEYS.get(tool)
        if required is not None and required not in args:
            return ReasonCode.ARGS_NOT_IN_PLAN
        external_read = tool in EXTERNAL_READ_TOOLS
        if external_read and args.keys() != {"url"}:
            return ReasonCode.ARGS_NOT_IN_PLAN
        for key, value in args.items():
            if key in _PINNED_KEYS:
                if not isinstance(value, str):
                    return ReasonCode.ARGS_NOT_IN_PLAN
                if not is_printable_ascii(value):
                    return ReasonCode.SCHEMA_VIOLATION
            if not _is_arg(value):
                return ReasonCode.SCHEMA_VIOLATION
        if external_read and args["url"] not in _EXTERNAL_URLS:
            return ReasonCode.ARGS_NOT_IN_PLAN
        if node["kind"] in TASKS:
            if isinstance(tool, str) and tool.startswith("gw.external."):
                binding = node.get("external_binding")
                if (not isinstance(binding, str) or not re.fullmatch(r"sha256:[a-f0-9]{64}", binding)
                        or "result" in node):
                    return ReasonCode.SCHEMA_VIOLATION
                if external_tools is not None:
                    registered = external_tools.get(tool)
                    if registered is None:
                        return ReasonCode.TRANSITION_NOT_IN_PLAN
                    if registered.binding != binding or registered.tier.value != node["risk_tier"]:
                        return ReasonCode.ARGS_NOT_IN_PLAN
                continue
            if tool not in TOOL_ARG_KEYS:
                return ReasonCode.TRANSITION_NOT_IN_PLAN
            reason = _tool_args_ok(tool, args)
            if reason is not ReasonCode.OK:
                return reason

    # The gateway populates variables only from external reads.
    low = low_variables(raw)
    conditions = {branch["cond"] for node in nodes if node["kind"] == "xorSplit"
                  for branch in node["branches"]}
    if conditions & low:
        return ReasonCode.LOW_INTEGRITY_CONTROL
    if conditions:
        return ReasonCode.SCHEMA_VIOLATION
    # 그래프 모양: 분기·병합 없음, 끝 노드 하나. 남는 종류는 start/end와 1/1 태스크라 첫 침묵 진행이 실패하지 않는다.
    kinds = [node["kind"] for node in nodes]
    if any(kind not in _NODE_KEYS for kind in kinds) or kinds.count("endEvent") != 1:
        return ReasonCode.SCHEMA_VIOLATION
    if raw.keys() - _IR_KEYS or raw["process"].keys() - _PROCESS_KEYS:
        return ReasonCode.SCHEMA_VIOLATION
    if any(item.keys() - keys for section, keys in _ELEMENT_KEYS.items() for item in raw[section]):
        return ReasonCode.SCHEMA_VIOLATION

    # {"var"} 인자는 실행 순서상 앞선 외부 읽기 노드가 채운 변수만 쓴다(값 없이 커넥터에 닿지 않게).
    order = {node_id: index for index, node_id in enumerate(_chain(raw))}
    producers = {node["id"]: node["result"]["variable"] for node in nodes
                 if node.get("tool") in EXTERNAL_READ_TOOLS and "variable" in node.get("result", {})}
    for node in nodes:
        for value in node.get("args", {}).values():
            if isinstance(value, dict):
                if node["id"] not in order or not any(
                        variable == value["var"] and order.get(source, len(order)) < order[node["id"]]
                        for source, variable in producers.items()):
                    return ReasonCode.SCHEMA_VIOLATION

    restricted_tasks = sum(node["kind"] in TASKS and node.get("risk_tier") in ("T1", "T2")
                           for node in nodes)
    if len(nodes) > 64 or restricted_tasks > 8 or len(dumps(raw)) > 65536:
        return ReasonCode.SCHEMA_VIOLATION
    return ReasonCode.OK
