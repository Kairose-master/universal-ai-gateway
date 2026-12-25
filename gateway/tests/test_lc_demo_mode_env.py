"""SEC-LC-P01: 기동 외 경로의 DEMO_MODE 해석도 기동 규칙('0' 또는 '1')과 같아야 한다."""

from __future__ import annotations

import pytest

import gateway.crypto as crypto
from gateway.enforce import Gateway

def test_lc_explicit_demo_mode_ignores_env(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    assert Gateway("S1", 42, demo_mode=False).demo_mode is False
    assert Gateway("S1", 42, demo_mode=True).demo_mode is True


@pytest.fixture
def fresh_default_registry(monkeypatch):
    monkeypatch.setattr(crypto, "_default_registry", None)
    token = crypto._active_registry.set(None)
    try:
        yield
    finally:
        crypto._active_registry.reset(token)


@pytest.fixture
def factory(request):
    if request.param is crypto.default_key_registry:
        request.getfixturevalue("fresh_default_registry")
    return request.param


construction_paths = pytest.mark.parametrize(
    "factory",
    [lambda: Gateway("S1", 42), crypto.default_key_registry],
    ids=["gateway", "default_key_registry"],
    indirect=True,
)


@construction_paths
@pytest.mark.parametrize("value", [None, "", "true", " 1"])
def test_lc_demo_mode_rejects_unset_or_invalid_env(monkeypatch, factory, value):
    if value is None:
        monkeypatch.delenv("DEMO_MODE", raising=False)
    else:
        monkeypatch.setenv("DEMO_MODE", value)
    with pytest.raises(RuntimeError, match="DEMO_MODE"):
        factory()
    if factory is crypto.default_key_registry:
        assert crypto._default_registry is None


@construction_paths
@pytest.mark.parametrize(("value", "expected"), [("0", False), ("1", True)])
def test_lc_demo_mode_reads_strict_env(monkeypatch, factory, value, expected):
    monkeypatch.setenv("DEMO_MODE", value)
    target = factory()
    assert target.demo_mode is expected
    if isinstance(target, Gateway):
        assert target.key_registry.demo_mode is expected
