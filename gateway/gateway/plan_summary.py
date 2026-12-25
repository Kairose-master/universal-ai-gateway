"""Semantic summaries for signed LIVE plans."""

from copy import deepcopy
from json import dumps as json_dumps

from .crypto import hash_json
from .external_mcp import load_external_tools
from .plan_ir import TASKS

EXTERNAL_READ_TOOLS = frozenset({"gw.browser.act"})
# 요약에 넣는 태스크 필드. start/end 등 다른 종류는 id·kind만 넣는다.
_TASK_FIELDS = ("id", "kind", "role", "tool", "risk_tier")
_TASK_FIELDS += ("session",)


def _external_sources(raw: dict) -> dict[str, str]:
    sources = {}
    for node in sorted(raw["nodes"], key=lambda node: node["id"]):
        tool = node.get("tool")
        if isinstance(tool, str) and tool in EXTERNAL_READ_TOOLS:
            result = node.get("result")
            variable = result.get("variable") if isinstance(result, dict) else None
            if isinstance(variable, str) and variable:
                sources.setdefault(variable, node["id"])
    return sources


def low_variables(raw: dict) -> frozenset[str]:
    return frozenset(_external_sources(raw))


def _arg_text(value: object) -> str:
    encoded = json_dumps(value, ensure_ascii=True, sort_keys=True)
    if isinstance(value, str):
        return encoded[1:-1]
    return encoded


def external_details(node: dict, external_tools=None) -> dict:
    binding = node.get("external_binding")
    if binding is None:
        return {}
    if external_tools is None:
        external_tools = load_external_tools()
    tool = external_tools.get(node["tool"])
    if tool is None or tool.binding != binding:
        raise ValueError("external MCP registry differs from the signed node")
    return {
        "command": list(tool.command),
        "upstream_name": tool.upstream_name,
        "conf": tool.conf.value,
        "integ": tool.integ.value,
        "compensation": tool.compensation,
    }


def task_line(row: dict) -> str:
    args = ", ".join(f"{key}={_arg_text(value)}"
                     for key, value in sorted(row.get("args", {}).items()))
    tier = row.get("risk_tier")
    tool = row["tool"]
    role = row["role"]
    line = f"{tier} {tool}" if tier is not None else tool
    line += f" 레인 {role}"
    if session := row.get("session"):
        line += f" 세션 {session}"
    if binding := row.get("external_binding"):
        line += f" 등록 지문 {binding}"
        for key, value in row.get("external", {}).items():
            line += f" · {key}={_arg_text(value) if value is not None else '없음'}"
    return f"{line}: {args}" if args else line


def summarize(ir: dict, external_tools=None) -> dict:
    sources = _external_sources(ir)
    nodes = []
    tasks = []
    # 노드·흐름은 IR 배열 순서 그대로 둔다. 순서를 바꾸면 요약 해시도 바뀐다.
    for node in ir["nodes"]:
        task = node["kind"] in TASKS
        row = {key: node[key] for key in (_TASK_FIELDS if task else ("id", "kind")) if key in node}
        if task and "external_binding" in node:
            if external_tools is None:
                external_tools = load_external_tools()
            row["external_binding"] = node["external_binding"]
            row["external"] = external_details(node, external_tools)
        if task and "args" in node:
            row["args"] = {}
            for key, value in node["args"].items():
                if isinstance(value, dict) and set(value) == {"var"}:
                    variable = value["var"]
                    value = {"var": variable}
                    if variable in sources:
                        value["source"] = f"{sources[variable]}:EXTERNAL/LOW"
                row["args"][key] = value
        result = node.get("result")
        if task and isinstance(result, dict) and "variable" in result:
            row["result"] = {"variable": result["variable"]}
        nodes.append(row)
        if task:
            tasks.append((node["taskId"], task_line(row)))

    return deepcopy({
        "process": ir["process"]["id"],
        "roles": sorted(role["key"] for role in ir["roles"]),
        "variables": [{"name": var["name"], "type": var["type"]}
                      for var in sorted(ir["variables"], key=lambda var: var["name"])],
        "nodes": nodes,
        "flows": [{key: flow[key] for key in ("id", "from", "to", "cond", "default") if key in flow}
                  for flow in ir["flows"]],
        "lines": [line for _, line in sorted(tasks)],
    })


def summary_hash(ir: dict, external_tools=None) -> str:
    return hash_json(summarize(ir, external_tools))
