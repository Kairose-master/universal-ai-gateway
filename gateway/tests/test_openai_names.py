"""OpenAI 함수 별칭: 밑줄 이름이 정규식을 따르고 계약 ID와 왕복으로 닫힌다."""

import json
import re
from pathlib import Path

import pytest

from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS
from adapters.openai_names import to_contract_id, to_openai_name

OPENAI_NAME = re.compile(r"^[a-zA-Z0-9_-]+$")
TOOLS_JSON = Path(__file__).resolve().parents[1] / "adapters/openai_tools.json"


def _json_names() -> list[str]:
    return [entry["function"]["name"] for entry in json.loads(TOOLS_JSON.read_text(encoding="utf-8"))]


def test_sec_contract_p02_openai_aliases_round_trip_to_mcp_contract_ids():
    """SEC-CONTRACT-P02: OpenAI 별칭은 밑줄 이름이고 MCP 계약 ID와 왕복으로 닫히며, 모르는 이름은 거부한다."""
    names = _json_names()
    assert len(names) == len(set(names)) == 13
    for alias in names:
        assert OPENAI_NAME.fullmatch(alias)
        contract_id = to_contract_id(alias)
        assert alias == contract_id.replace(".", "_")
        assert to_openai_name(contract_id) == alias

    # 공식 서버 목록: LIVE 전용 도구(gw.plan.prepare·gw.plan.load)는 빠진다(review-1 M-1/R12).
    assert {to_contract_id(alias) for alias in names} == set(TOOL_SPECS) - LIVE_ONLY_TOOLS

    for bad in ("gw.plan.propose", "gw_unknown_tool", ""):
        with pytest.raises(KeyError):
            to_contract_id(bad)
