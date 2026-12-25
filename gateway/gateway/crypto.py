"""검증 전용 해시·Ed25519 검증. 런타임에는 개인키와 서명 기능이 없다."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from threading import RLock

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .jcs import dumps
from . import retired as _retired
from .types import AUDIT_PREFIX

_FIXTURE_KEYS = Path(__file__).resolve().parents[1] / "fixtures" / "keys"

_demo_public: dict[str, str] = {}
_loaded_demo = False
# Every public key ever loaded from a fixtures/keys directory (official or a
# test copy). Used to reject fixture keys when DEMO_MODE is off.
_fixture_public_values: set[str] = set()


def sha256(data: bytes) -> str:
    return AUDIT_PREFIX + hashlib.sha256(data).hexdigest()


def hash_json(value: object) -> str:
    return sha256(dumps(value))


def H(seed: int, scenario_id: str, seq: int | str) -> str:
    return hash_json({"seed": seed, "scenario_id": scenario_id, "seq": seq})


def _read_public_key_file(path: Path) -> tuple[str, str]:
    data = json.loads(path.read_text("utf-8"))
    if "private_key_hex" in data:
        raise ValueError(f"private key material is not allowed in {path}")
    owner = data["owner_id"]
    public = data["public_key_hex"]
    if data.get("algorithm") != "Ed25519" or not isinstance(owner, str) or not isinstance(public, str):
        raise ValueError(f"invalid public key record: {path}")
    return owner, public


def load_demo_public_keys(directory: Path | None = None) -> dict[str, str]:
    global _demo_public, _loaded_demo
    if directory is None and _loaded_demo:
        return dict(_demo_public)
    keys: dict[str, str] = {}
    source = directory or _FIXTURE_KEYS
    for path in sorted(source.glob("*.json")):
        owner, public = _read_public_key_file(path)
        if is_retired_public_key(public):
            raise RuntimeError(f"retired public key in {path}")
        keys[owner] = public
    _fixture_public_values.update(keys.values())
    if directory is None:
        _demo_public = keys
        _loaded_demo = True
    return dict(keys)


def demo_public_key_set() -> set[str]:
    load_demo_public_keys()
    return set(_fixture_public_values) | set(_demo_public.values())


def is_demo_public_key(public_hex: str | None) -> bool:
    return isinstance(public_hex, str) and public_hex in demo_public_key_set()


def _owner_pubkeys_from_env() -> dict[str, str]:
    raw = os.environ.get("GATEWAY_OWNER_PUBKEYS")
    if not raw:
        return {}
    path = Path(raw)
    data = json.loads(path.read_text("utf-8") if path.is_file() else raw)
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        raise RuntimeError("GATEWAY_OWNER_PUBKEYS must be a JSON object of owner_id to public_key_hex")
    return dict(data)


def is_retired_public_key(public_hex: str | None) -> bool:
    return isinstance(public_hex, str) and _retired.is_retired_public_key(public_hex)


class KeyRegistry:
    """Gateway 인스턴스별 신뢰 공개키 집합(review-2 N-5).

    - 데모 공개키(`fixtures/keys`)는 `demo_mode=True`일 때만 신뢰한다. 비DEMO 레지스트리는
      환경 변수·`extra_pubkeys`로 들어온 데모 공개키도 걸러낸다.
    - 옛 공개키(`gateway.retired.RETIRED_PUBLIC_KEY_HASHES`)가 어느 출처로든 들어오면 생성을 거부한다.
    - 오너 키 관리자가 이 인스턴스의 용도별 활성 키를 갱신한다.
    """

    def __init__(self, *, demo_mode: bool, extra_pubkeys: Mapping[str, str] | None = None,
                 use_env: bool = True, fixture_keys: Path | None = None) -> None:
        if not isinstance(demo_mode, bool):
            raise TypeError("demo_mode must be a bool")
        demo_public = load_demo_public_keys(fixture_keys)
        candidates: dict[str, str] = {}
        if demo_mode:
            candidates.update(demo_public)
        if use_env:
            candidates.update(_owner_pubkeys_from_env())
        if extra_pubkeys:
            candidates.update(extra_pubkeys)
        retired = sorted(owner for owner, key in candidates.items() if is_retired_public_key(key))
        if retired:
            raise RuntimeError(f"retired public key configured for {retired}")
        if not demo_mode:
            demo_set = {key.strip().lower() for key in demo_public.values()}
            candidates = {owner: key for owner, key in candidates.items() if key.strip().lower() not in demo_set}
        self._demo_mode = demo_mode
        self._demo_keys = frozenset(key.strip().lower() for key in demo_public.values())
        self._keys = {"plan": dict(candidates), "approval": dict(candidates)}
        self._changed_owners: set[str] = set()
        self._owner_key_lock = RLock()
        self._owner_key_version = 0
        self._owner_key_path: Path | None = None

    @property
    def demo_mode(self) -> bool:
        return self._demo_mode

    def demo_keys_trusted(self) -> bool:
        return self._demo_mode

    def owners(self) -> frozenset[str]:
        return frozenset(self._keys["plan"])

    def public_key_hex(self, owner_id: str) -> str:
        return self._keys["plan"][owner_id]

    def approval_public_key_hex(self, owner_id: str) -> str:
        return self._keys["approval"][owner_id]

    def key_state_changed(self, owner_id: str) -> bool:
        return owner_id in self._changed_owners

    def _set_active(self, owner_id: str, purpose: str, public: str | None) -> None:
        keys = self._keys[purpose].copy()
        if public is None:
            keys.pop(owner_id, None)
        else:
            keys[owner_id] = public
        self._keys[purpose] = keys
        self._changed_owners.add(owner_id)

    def is_trusted(self, public_hex: str | None) -> bool:
        if not isinstance(public_hex, str) or is_retired_public_key(public_hex):
            return False
        normalized = public_hex.strip().lower()
        return any(normalized == key.strip().lower()
                   for keys in self._keys.values() for key in keys.values())

    def verify(self, public_hex: str, message: bytes, signature_hex: str) -> bool:
        """이 레지스트리가 신뢰하는 공개키로만 검증한다. 옛 공개키·미등록 키는 False."""
        if not self.is_trusted(public_hex):
            return False
        return verify(public_hex, message, signature_hex)

    def verify_owner(self, owner_id: str, message: bytes, signature_hex: str) -> bool:
        try:
            public = self.public_key_hex(owner_id)
        except KeyError:
            return False
        return verify(public, message, signature_hex)


# ---- 호환 shim ------------------------------------------------------------------------
# policy.py·plan_ir.py·approval.py·intent.py·cedar_runtime.py는 아직 모듈 함수(public_key_hex 등)를
# 부른다. 이 함수들은 `use_key_registry`로 활성화한 레지스트리(컨텍스트 변수: 스레드·태스크마다 따로)를
# 먼저 쓰고, 없을 때만 마지막으로 설정한 기본 레지스트리(프로세스 전역)에 위임한다.
# Gateway는 집행 경로를 `use_key_registry(self.key_registry)` 안에서 돌린다.
_default_registry: KeyRegistry | None = None
_active_registry: ContextVar[KeyRegistry | None] = ContextVar("gateway_key_registry", default=None)


@contextmanager
def use_key_registry(registry: KeyRegistry) -> Iterator[KeyRegistry]:
    """이 컨텍스트 안의 모듈 함수 호출이 `registry`만 쓰게 한다. 중첩되면 안쪽이 이기고 끝나면 복원한다."""
    if not isinstance(registry, KeyRegistry):
        raise TypeError("use_key_registry requires a KeyRegistry")
    token = _active_registry.set(registry)
    try:
        yield registry
    finally:
        _active_registry.reset(token)


def active_key_registry() -> KeyRegistry | None:
    return _active_registry.get()


def configure_key_registry(*, demo_mode: bool, extra_pubkeys: dict[str, str] | None = None,
                           fixture_keys: Path | None = None) -> KeyRegistry:
    """기본(전역) 레지스트리를 새 KeyRegistry로 바꾸고 그 인스턴스를 반환한다."""
    global _default_registry
    _default_registry = KeyRegistry(demo_mode=demo_mode, extra_pubkeys=extra_pubkeys,
                                    fixture_keys=fixture_keys)
    return _default_registry


def default_key_registry() -> KeyRegistry:
    """활성 레지스트리(`use_key_registry`)가 있으면 그것, 없으면 기본 레지스트리."""
    active = _active_registry.get()
    if active is not None:
        return active
    if _default_registry is None:
        # 기동 규칙과 같다: DEMO_MODE는 정확히 '0' 또는 '1'이어야 한다(미설정·기타 값은 거부).
        from .demo import demo_mode_from_env  # 순환 import를 피하려고 지연 import

        configure_key_registry(demo_mode=demo_mode_from_env())
    assert _default_registry is not None
    return _default_registry


def demo_keys_trusted() -> bool:
    registry = _active_registry.get() or _default_registry
    return registry is not None and registry.demo_keys_trusted()


def public_key_hex(owner_id: str) -> str:
    return default_key_registry().public_key_hex(owner_id)


def approval_public_key_hex(owner_id: str) -> str:
    return default_key_registry().approval_public_key_hex(owner_id)


def verify(public_hex: str, message: bytes, signature_hex: str) -> bool:
    if is_retired_public_key(public_hex):
        return False
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))
        key.verify(bytes.fromhex(signature_hex), message)
    except (InvalidSignature, ValueError, TypeError):
        return False
    return True
