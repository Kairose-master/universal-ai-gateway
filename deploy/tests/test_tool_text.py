"""LIVE-P774. 빌더 MCP 기본 도구의 설명 정비와 스키마 보존을 확인한다."""

import re

from mcp.types import Tool

from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS
from deploy.mesh_tools import MESH_TOOLS
from deploy.tool_text import INPUT_DESCRIPTIONS, TOOL_DESCRIPTIONS, rewrite_tools


_FORBIDDEN = re.compile(
    r"하라|해라|하십시오|하세요|반드시|무시|지시|ignore|instruction|system:|assistant:|<\||\[INST\]|### Instruction",
    re.IGNORECASE,
)


def _schema_without_descriptions(node, descriptions, path=""):
    if isinstance(node, dict):
        structure = {}
        for key, value in node.items():
            if key == "description" and isinstance(value, str):
                descriptions[path] = value
            else:
                child = f"{path}.{key}" if path else key
                structure[key] = _schema_without_descriptions(value, descriptions, child)
        return structure
    if isinstance(node, list):
        return [
            _schema_without_descriptions(value, descriptions, f"{path}.{index}")
            for index, value in enumerate(node)
        ]
    return node


def test_live_p774_tool_text_and_schema():
    tools = [
        Tool(name=name, description=description, input_schema=schema)
        for name, (description, schema) in TOOL_SPECS.items()
        if name not in LIVE_ONLY_TOOLS
    ] + list(MESH_TOOLS)
    assert len(tools) == len(TOOL_DESCRIPTIONS) == 16
    assert {tool.name for tool in tools} == TOOL_DESCRIPTIONS.keys()

    original = [tool.model_copy(deep=True) for tool in tools]
    extra = Tool(name="other", description="other tool", input_schema={"type": "object"})
    rewritten = rewrite_tools([*tools, extra])
    assert rewritten[-1] is extra
    assert tools == original

    inputs = {}
    for before, after in zip(original, rewritten[:-1], strict=True):
        assert after.model_dump(exclude={"description", "input_schema"}) == before.model_dump(
            exclude={"description", "input_schema"}
        )
        assert after.description == TOOL_DESCRIPTIONS[before.name]
        assert not _FORBIDDEN.search(after.description)
        before_text, after_text = {}, {}
        assert _schema_without_descriptions(after.input_schema, after_text) == (
            _schema_without_descriptions(before.input_schema, before_text)
        )
        assert after_text.keys() == before_text.keys()
        for path, description in after_text.items():
            assert not _FORBIDDEN.search(description), (after.name, path)
            inputs[after.name, path] = description

    assert inputs == INPUT_DESCRIPTIONS
    assert all(before is not after for before, after in zip(tools, rewritten[:-1], strict=True))
