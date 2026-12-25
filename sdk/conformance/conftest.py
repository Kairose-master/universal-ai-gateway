"""SDK 적합성 시험의 패키지 경로와 공통 세션 팩토리."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT / "sdk", ROOT / "gateway"):
    path = str(entry)
    if path not in sys.path:
        sys.path.insert(0, path)

from assistant_adapters import AssistantSession, ScriptedGateway
from gateway.types import ConfLevel


@pytest.fixture
def make_session():
    def create(owner, plan_hash, outcome):
        port = ScriptedGateway(owner, plan_hash, outcome)
        return AssistantSession(port, clearance=ConfLevel.L1_TEAM), port

    return create


def _gemini_body(session):
    from assistant_adapters import FakeTransport
    from assistant_adapters.registry import get_adapter

    message = {"candidates": [{"content": {"role": "model", "parts": [{
        "functionCall": {
            "name": "gw_memory_read",
            "args": {"transition_id": "READ", "args": {"doc": "doc-1", "ids": ["section-1"]}},
        },
    }]}}]}
    response, = get_adapter("gemini")(session, FakeTransport(message)).run({})
    return response["parts"][0]["functionResponse"]["response"]


@pytest.hookimpl(tryfirst=True)
def pytest_generate_tests(metafunc):
    if (metafunc.module.__name__, metafunc.function.__name__) != (
        "test_adapter_contract", "test_p85_intent_and_verdict_contract",
    ):
        return

    # Extend the contract's invoke matrix while keeping its verdict cases and assertions.
    for marker in metafunc.definition.iter_markers("parametrize"):
        if marker.args[0] == "invoke":
            metafunc.definition.own_markers.remove(marker)
            metafunc.parametrize("invoke", [*marker.args[1], pytest.param(_gemini_body, id="gemini")])
            break
