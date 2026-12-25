"""이름으로 비서 어댑터 클래스를 등록하고 조회한다."""

from __future__ import annotations

from threading import Lock

from .anthropic_adapter import AnthropicAdapter
from .base import BaseAdapter
from .mcp_adapter import McpAdapter
from .openai_adapter import OpenAIAdapter
from .webhook_adapter import WebhookAdapter


class UnknownAdapterError(KeyError):
    """등록되지 않은 이름을 조회했다."""


class DuplicateAdapterError(ValueError):
    """이미 등록된 이름을 등록하려 했다."""


_adapters: dict[str, type[BaseAdapter]] = {
    "openai": OpenAIAdapter,
    "anthropic": AnthropicAdapter,
    "mcp": McpAdapter,
    "webhook": WebhookAdapter,
}
_lock = Lock()


def get_adapter(name: str) -> type[BaseAdapter]:
    """등록된 어댑터 클래스를 반환한다."""
    with _lock:
        if name == "gemini" and name not in _adapters:
            from .gemini_adapter import GeminiAdapter

            _adapters[name] = GeminiAdapter
        try:
            return _adapters[name]
        except KeyError:
            raise UnknownAdapterError(name) from None


def register_adapter(name: str, adapter_class: type[BaseAdapter]) -> None:
    """아직 사용되지 않은 이름에 어댑터 클래스를 등록한다."""
    with _lock:
        if name == "gemini" or name in _adapters:
            raise DuplicateAdapterError(name)
        _adapters[name] = adapter_class
