"""채팅 화면에서 선택할 수 있는 비서 어댑터.

기본은 로컬 예시 어댑터다. 라이브 설정이 켜져 있으면 `openai`만 새 대화에서 실제 LLM을 쓴다.
"""

from collections.abc import Callable
from dataclasses import dataclass

import live
import view

DEFAULT_ASSISTANT = "openai"
LIVE_ASSISTANT = "openai"
WORKFLOWS = ("W1", "W2", "W3")


class UnknownAssistant(ValueError):
    """요청한 비서 식별자가 레지스트리에 없다."""


@dataclass(frozen=True)
class AssistantAdapter:
    call_tool: Callable[[str], dict]
    call_live: Callable[[str, str], dict] | None = None


def _example_tool(text: str) -> dict:
    scenario = text.strip()
    if scenario in WORKFLOWS:
        return {
            "text": f"예시 안내입니다. 재생 워크플로 {scenario} 화면을 엽니다.",
            "open_scenario": scenario,
        }
    return view.example_turn(text)


def _live_tool(conversation_id: str, text: str) -> dict:
    return live.REGISTRY.turn(conversation_id, text)


ADAPTERS: dict[str, AssistantAdapter] = {
    assistant_id: AssistantAdapter(_example_tool, _live_tool if assistant_id == LIVE_ASSISTANT else None)
    for assistant_id in (DEFAULT_ASSISTANT, "anthropic", "mcp")
}


def is_live(assistant_id: str) -> bool:
    adapter = ADAPTERS.get(assistant_id)
    return adapter is not None and adapter.call_live is not None and live.config().enabled


def catalog() -> list[dict[str, str]]:
    cfg = live.config()
    return [
        {"id": assistant_id, "role": f"실제 LLM · {cfg.model}" if is_live(assistant_id) else "로컬 예시"}
        for assistant_id in ADAPTERS
    ]


def adapter_for(assistant_id: object) -> AssistantAdapter:
    if not isinstance(assistant_id, str) or assistant_id not in ADAPTERS:
        raise UnknownAssistant
    return ADAPTERS[assistant_id]
