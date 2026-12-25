"""공통 픽스처. 구현이 채워진 뒤 모듈 import가 동작해야 한다.

테스트는 운영 비밀 디렉터리의 연결 토큰이나 서명키를 쓰지 않는다.
토큰 표와 서명키는 세션마다 실행 중에 만든다.
세션이 시작할 때 `GATEWAY_CONNECTION_TOKEN`이 이미 설정돼 있어도 합성 표로 덮어 쓴다.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pytest

# 테스트 수집 중 gateway.api를 불러도 기동 검사를 통과하도록 기본값을 둔다.
os.environ.setdefault("DEMO_MODE", "1")

_TOKEN_OWNERS = ("owner-A", "owner-B", "owner-C", "orchestrator")
_OPERATOR_SECRETS = Path("/workspace/kakao-gateway-secrets")
_EPHEMERAL_ROOTS: list[Path] = []


def _write_ephemeral_tokens(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = {owner: "tok_test_" + secrets.token_hex(16) for owner in _TOKEN_OWNERS}
    path.write_text(json.dumps(table) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    return path


def _install_session_token_table(root: Path) -> Path:
    """Always replace GATEWAY_CONNECTION_TOKEN with a fresh synthetic table.

    An xdist worker inherits the controller's GATEWAY_CONNECTION_TOKEN. If
    gateway.types was imported and read that table before this point, the
    cache would no longer match the new file, so it is dropped here.
    """
    path = _write_ephemeral_tokens(root / "tokens.json")
    os.environ["GATEWAY_CONNECTION_TOKEN"] = str(path)
    types = sys.modules.get("gateway.types")
    if types is not None:
        types._connection_tokens = None
        types._token_to_owner = None
    return path


@contextmanager
def connection_token_guard() -> Iterator[None]:
    """Restore the token cache and GATEWAY_CONNECTION_TOKEN on exit.

    A None cache stays None, so the next lookup reads the restored env value.
    """
    from gateway import types

    saved_tokens = types._connection_tokens
    saved_owners = types._token_to_owner
    saved_env = os.environ.get("GATEWAY_CONNECTION_TOKEN")
    try:
        yield
    finally:
        if saved_env is None:
            os.environ.pop("GATEWAY_CONNECTION_TOKEN", None)
        else:
            os.environ["GATEWAY_CONNECTION_TOKEN"] = saved_env
        types._connection_tokens = saved_tokens
        types._token_to_owner = saved_owners


def pytest_configure(config: pytest.Config) -> None:
    from tests.sign_helpers import prepare_ephemeral_fixtures

    factory = getattr(config, "_tmp_path_factory", None)
    if factory is not None:
        root = factory.mktemp("gw-ephemeral")
    else:
        root = Path(os.environ.get("TMPDIR", "/tmp")) / f"gw-test-{os.getpid()}"
        root.mkdir(parents=True, exist_ok=True)
        _EPHEMERAL_ROOTS.append(root)
    _install_session_token_table(root)
    tree = root / "fixtures"
    prepare_ephemeral_fixtures(tree)
    os.environ["GATEWAY_TEST_FIXTURES"] = str(tree)
    # Unit tests that omit fixtures= use the ephemeral tree. Official
    # gateway.demo.run passes _official_demo=True and keeps package fixtures.
    from gateway.enforce import Gateway
    from tests.sign_helpers import TEST_FIXTURES

    real_init = Gateway.__init__

    def _init(self, *args, **kwargs):
        if not kwargs.get("_official_demo") and "fixtures" not in kwargs:
            kwargs["fixtures"] = TEST_FIXTURES
        real_init(self, *args, **kwargs)

    Gateway.__init__ = _init  # type: ignore[method-assign]


@pytest.fixture(autouse=True)
def isolate_connection_tokens():
    """Undo token table changes a test leaves behind.

    Defined before the other autouse fixtures so its teardown runs after
    monkeypatch undo and wins over any value monkeypatch saved mid-test.
    """
    with connection_token_guard():
        yield


@pytest.fixture(autouse=True)
def isolate_key_registry():
    """Restore the process-wide key registry a test leaves behind.

    `MemoryStore()` without `key_registry=` and `crypto.public_key_hex` outside
    `use_key_registry` read `crypto._default_registry`. A test that sets it
    (directly, via `configure_key_registry`, or lazily under DEMO_MODE=0 and
    GATEWAY_OWNER_PUBKEYS) used to leak it to whatever ran next on the same
    xdist worker. Defined before the module autouse fixtures so its teardown
    runs after theirs and after monkeypatch undo.
    """
    from gateway import crypto

    saved = crypto._default_registry
    token = crypto._active_registry.set(crypto._active_registry.get())
    try:
        yield
    finally:
        crypto._active_registry.reset(token)
        crypto._default_registry = saved


@pytest.fixture(autouse=True)
def gateway_sqlite_path(monkeypatch, tmp_path):
    if "GATEWAY_SQLITE_PATH" not in os.environ:
        monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite3"))


def pytest_sessionfinish(session, exitstatus) -> None:
    for root in _EPHEMERAL_ROOTS:
        shutil.rmtree(root, ignore_errors=True)
    _EPHEMERAL_ROOTS.clear()


@pytest.fixture(autouse=True)
def clear_send_environment(monkeypatch):
    monkeypatch.delenv("GATEWAY_SEND_CONNECTOR", raising=False)
    for name in tuple(os.environ):
        if name.startswith("GATEWAY_MAIL_"):
            monkeypatch.delenv(name, raising=False)
