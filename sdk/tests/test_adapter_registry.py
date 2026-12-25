"""비서 어댑터 등록 목록의 LIVE-P87 계약을 검증한다."""

import pytest

from assistant_adapters import AnthropicAdapter, McpAdapter, OpenAIAdapter, registry
from assistant_adapters.base import BaseAdapter
from assistant_adapters.gemini_adapter import GeminiAdapter
from assistant_adapters.registry import (
    DuplicateAdapterError,
    UnknownAdapterError,
    get_adapter,
    register_adapter,
)
from assistant_adapters.webhook_adapter import WebhookAdapter


class SyntheticAdapter(BaseAdapter):
    pass


@pytest.mark.parametrize(
    ("name", "expected_class"),
    [
        ("openai", OpenAIAdapter),
        ("anthropic", AnthropicAdapter),
        ("gemini", GeminiAdapter),
        ("mcp", McpAdapter),
        ("webhook", WebhookAdapter),
    ],
    ids=["openai", "anthropic", "gemini", "mcp", "webhook"],
)
def test_live_p87_builtin_name_returns_same_class(name, expected_class):
    """LIVE-P87 기본 이름을 반복 조회하면 등록된 클래스 객체를 반환한다."""
    assert get_adapter(name) is expected_class
    assert get_adapter(name) is expected_class


def test_live_p87_registered_name_returns_same_class(monkeypatch):
    """LIVE-P87 합성 어댑터를 등록하면 반복 조회에서 같은 클래스 객체를 반환한다."""
    monkeypatch.setattr(registry, "_adapters", registry._adapters.copy())
    register_adapter("synthetic", SyntheticAdapter)
    assert get_adapter("synthetic") is SyntheticAdapter
    assert get_adapter("synthetic") is SyntheticAdapter


def test_live_p87_unknown_name_is_rejected():
    """LIVE-P87 미등록 이름을 정해진 예외로 거절한다."""
    with pytest.raises(UnknownAdapterError) as error:
        get_adapter("unregistered")
    assert error.value.args == ("unregistered",)


@pytest.mark.parametrize("adapter_class", [OpenAIAdapter, SyntheticAdapter], ids=["same", "different"])
def test_live_p87_duplicate_name_is_rejected(adapter_class):
    """LIVE-P87 중복 등록을 거절하고 기존 클래스 객체를 유지한다."""
    with pytest.raises(DuplicateAdapterError) as error:
        register_adapter("openai", adapter_class)
    assert error.value.args == ("openai",)
    assert get_adapter("openai") is OpenAIAdapter


def test_live_p87_gemini_name_is_reserved_before_lookup(monkeypatch):
    monkeypatch.setattr(registry, "_adapters", {
        name: adapter for name, adapter in registry._adapters.items() if name != "gemini"
    })
    with pytest.raises(DuplicateAdapterError) as error:
        register_adapter("gemini", SyntheticAdapter)
    assert error.value.args == ("gemini",)
    assert get_adapter("gemini") is GeminiAdapter
