"""N-5 인스턴스별 키 레지스트리와 옛 키·토큰 차단 목록. review-2 N-5, §6, N-7.

SEC-N5-P01  같은 프로세스에서 DEMO 레지스트리는 데모 공개키를 신뢰하고 비DEMO 레지스트리는 거부한다.
            만드는 순서와 모듈 전역 설정(`configure_key_registry`)이 인스턴스에 영향을 주지 않는다.
SEC-N5-P02  레지스트리를 주입한 MemoryStore는 그 레지스트리로만 오너 청크 서명을 신뢰한다.
SEC-N5-P03  `use_key_registry` 안에서는 모듈 함수(plan_ir·policy 등이 쓰는 public_key_hex)가 그 레지스트리만 쓴다.
SEC-N5-P04  같은 프로세스에서 DEMO Gateway를 만든 뒤에도 비DEMO Gateway는 데모 키 서명 IR을 거부한다(C1.c).
SEC-RET-P01 옛 공개키(`RETIRED_PUBLIC_KEY_HASHES`)는 어느 출처로 들어와도 레지스트리 생성을 거부하고 검증에 쓰이지 않는다.
SEC-RET-P02 옛 데모 토큰(`RETIRED_TOKEN_HASHES`)이 토큰 표에 있으면 `load_connection_tokens`가 기동을 거부한다.

차단 목록은 해시만 저장소에 둔다. 테스트는 원문 대신 합성 값의 해시를 차단 목록에 끼워 넣어 검사한다.
"""

import hashlib
import json
from pathlib import Path

import pytest

from gateway import crypto, retired, types
from gateway.audit import verify_chain
from gateway.crypto import KeyRegistry, configure_key_registry, load_demo_public_keys
from gateway.memory import MemoryStore
from gateway.retired import is_retired_public_key, is_retired_token
from gateway.types import IntegLevel

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
SYNTHETIC_RETIRED_KEYS = ("ab" * 32, "cd" * 32)
SYNTHETIC_RETIRED_TOKENS = ("tok_synthetic_retired_owner", "tok_synthetic_retired_canary")


def _h(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@pytest.fixture
def retired_keys(monkeypatch):
    monkeypatch.setattr(retired, "RETIRED_PUBLIC_KEY_HASHES",
                        retired.RETIRED_PUBLIC_KEY_HASHES | {_h(k) for k in SYNTHETIC_RETIRED_KEYS})
    return SYNTHETIC_RETIRED_KEYS


@pytest.fixture
def retired_tokens(monkeypatch):
    monkeypatch.setattr(retired, "RETIRED_TOKEN_HASHES",
                        retired.RETIRED_TOKEN_HASHES | {_h(t) for t in SYNTHETIC_RETIRED_TOKENS})
    return SYNTHETIC_RETIRED_TOKENS
OWNERS = ("owner-A", "owner-B", "owner-C", "orchestrator", "demo-approver")


def ir_signature(stem="s3-payment"):
    bundle = json.loads((FIXTURES / f"sigs/{stem}.sig.json").read_text("utf-8"))
    sig = bundle["signatures"][0]
    return sig["owner_id"], sig["public_key_hex"], bundle["ir_hash"].encode(), sig["signature_hex"]


@pytest.fixture(autouse=True)
def _restore_default_registry(monkeypatch):
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS", raising=False)
    yield
    configure_key_registry(demo_mode=True)


# ---- SEC-N5-P01 ---------------------------------------------------------------------------
@pytest.mark.parametrize("demo_first", [True, False])
def test_sec_n5_p01_demo_and_non_demo_registries_coexist(demo_first):
    owner, public, message, signature = ir_signature()
    assert load_demo_public_keys()[owner] == public
    if demo_first:
        demo, strict = KeyRegistry(demo_mode=True), KeyRegistry(demo_mode=False)
    else:
        strict, demo = KeyRegistry(demo_mode=False), KeyRegistry(demo_mode=True)

    assert demo.public_key_hex(owner) == public
    assert demo.verify(public, message, signature) and demo.verify_owner(owner, message, signature)
    assert demo.demo_keys_trusted() is True

    with pytest.raises(KeyError, match=owner):
        strict.public_key_hex(owner)
    assert strict.verify(public, message, signature) is False
    assert strict.verify_owner(owner, message, signature) is False
    assert strict.owners() == frozenset() and strict.demo_keys_trusted() is False


def test_sec_n5_p01_module_default_does_not_leak_into_instances():
    owner, public, message, signature = ir_signature()
    strict = KeyRegistry(demo_mode=False)
    configure_key_registry(demo_mode=True)  # C1.c: 뒤에 만든 DEMO 설정이 앞의 비DEMO를 바꾸던 경로
    assert crypto.public_key_hex(owner) == public
    assert strict.verify_owner(owner, message, signature) is False
    demo = KeyRegistry(demo_mode=True)
    configure_key_registry(demo_mode=False)
    with pytest.raises(KeyError):
        crypto.public_key_hex(owner)
    assert demo.verify_owner(owner, message, signature) is True


def test_sec_n5_p01_non_demo_filters_demo_keys_from_env_and_extra(monkeypatch):
    """SEC-N5-P01 — Non-demo registries reject demo fixture keys in any hex case."""
    demo_keys = load_demo_public_keys()
    env_key = demo_keys["owner-A"].upper()
    extra_key = " " + demo_keys["owner-B"].upper() + " "
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-A": env_key}))
    strict = KeyRegistry(demo_mode=False, extra_pubkeys={"owner-B": extra_key})
    assert strict.owners() == frozenset()
    assert not strict.is_trusted(env_key)
    assert not strict.is_trusted(extra_key)
    operator = "ab" * 32
    strict = KeyRegistry(demo_mode=False, extra_pubkeys={"owner-A": operator})
    assert strict.public_key_hex("owner-A") == operator
    assert strict.is_trusted(" " + operator.upper() + " ")
    assert KeyRegistry(demo_mode=True, use_env=False).owners() == frozenset(OWNERS)


def test_sec_n5_p01_demo_mode_must_be_bool():
    for bad in (None, 1, "1"):
        with pytest.raises(TypeError):
            KeyRegistry(demo_mode=bad)


# ---- SEC-N5-P02 ---------------------------------------------------------------------------
@pytest.mark.parametrize("demo_mode,integ", [(True, IntegLevel.HIGH), (False, IntegLevel.LOW)])
def test_sec_n5_p02_memory_store_uses_injected_registry(demo_mode, integ):
    configure_key_registry(demo_mode=not demo_mode)  # 전역은 반대 모드로 둔다
    store = MemoryStore(key_registry=KeyRegistry(demo_mode=demo_mode))
    store.load_fixture(FIXTURES / "mem/s2.json")
    assert store.shared["doc-1-c1"].integ is integ
    assert store.shared["doc-1-c2"].integ is integ
    assert store.shared["doc-1-n1"].integ is IntegLevel.LOW


# ---- SEC-RET-P01 --------------------------------------------------------------------------
def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("demo_mode", [True, False])
def test_sec_ret_p01_retired_public_keys_rejected_everywhere(monkeypatch, demo_mode):
    # 합성 공개키 헥스. 옛 키 원문은 테스트에도 두지 않는다.
    synthetic = "ab" * 32
    monkeypatch.setattr("gateway.retired.RETIRED_PUBLIC_KEY_HASHES", frozenset({_digest(synthetic)}))
    with pytest.raises(RuntimeError, match="retired"):
        KeyRegistry(demo_mode=demo_mode, extra_pubkeys={"owner-A": synthetic})
    with pytest.raises(RuntimeError, match="retired"):
        KeyRegistry(demo_mode=demo_mode, extra_pubkeys={"owner-A": synthetic.upper()})
    monkeypatch.setenv("GATEWAY_OWNER_PUBKEYS", json.dumps({"owner-B": synthetic}))
    with pytest.raises(RuntimeError, match="retired"):
        KeyRegistry(demo_mode=demo_mode)
    with pytest.raises(RuntimeError, match="retired"):
        configure_key_registry(demo_mode=demo_mode)
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS")
    assert crypto.verify(synthetic, b"m", "00" * 64) is False
    assert crypto.is_retired_public_key(synthetic)
    assert is_retired_public_key(synthetic)


def test_sec_ret_p01_current_keys_are_not_retired():
    assert all(not is_retired_public_key(key) for key in load_demo_public_keys().values())


def test_sec_ret_p01_retired_key_in_fixture_directory_rejected(tmp_path, monkeypatch):
    synthetic = "cd" * 32
    monkeypatch.setattr("gateway.retired.RETIRED_PUBLIC_KEY_HASHES", frozenset({_digest(synthetic)}))
    record = {"owner_id": "owner-A", "algorithm": "Ed25519", "public_key_hex": synthetic}
    (tmp_path / "owner-A.json").write_text(json.dumps(record), "utf-8")
    try:
        with pytest.raises(RuntimeError, match="retired"):
            load_demo_public_keys(tmp_path)
    finally:
        load_demo_public_keys(FIXTURES / "keys")


# ---- SEC-RET-P02 --------------------------------------------------------------------------
def _table(**overrides):
    table = {actor: f"tok-{actor}-{'x' * 32}" for actor in types.REQUIRED_TOKEN_ACTORS}
    table.update(overrides)
    return table


@pytest.mark.parametrize("as_path", [False, True])
def test_sec_ret_p02_retired_tokens_refuse_startup(monkeypatch, tmp_path, as_path):
    synthetic = "synthetic-retired-token-not-from-history"
    monkeypatch.setattr("gateway.retired.RETIRED_TOKEN_HASHES", frozenset({_digest(synthetic)}))
    before = dict(types.connection_tokens())
    raw = json.dumps(_table(**{"owner-B": synthetic}))
    if as_path:
        path = tmp_path / "tokens.json"
        path.write_text(raw, "utf-8")
        raw = str(path)
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", raw)
    with pytest.raises(RuntimeError):
        types.load_connection_tokens()
    assert types.connection_tokens() == before  # 실패한 적재는 기존 표를 바꾸지 않는다
    assert is_retired_token(synthetic)


def test_sec_ret_p02_fresh_table_loads(monkeypatch):
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", json.dumps(_table()))
    try:
        assert types.load_connection_tokens() == _table()
    finally:
        monkeypatch.undo()
        types.load_connection_tokens()


# ---- SEC-N5-P03 ---------------------------------------------------------------------------
def test_sec_n5_p03_use_key_registry_scopes_module_functions():
    owner, public, _, _ = ir_signature()
    configure_key_registry(demo_mode=True)
    strict, demo = KeyRegistry(demo_mode=False), KeyRegistry(demo_mode=True)
    with crypto.use_key_registry(strict):
        assert crypto.default_key_registry() is strict and crypto.demo_keys_trusted() is False
        with pytest.raises(KeyError):
            crypto.public_key_hex(owner)
        with crypto.use_key_registry(demo):
            assert crypto.public_key_hex(owner) == public
        with pytest.raises(KeyError):
            crypto.public_key_hex(owner)  # 안쪽 컨텍스트가 끝나면 복원
    assert crypto.active_key_registry() is None
    assert crypto.public_key_hex(owner) == public  # 밖에서는 기본 레지스트리
    with pytest.raises(TypeError):
        with crypto.use_key_registry({"owner-A": public}):
            pass


def test_sec_n5_p03_scope_restored_after_exception():
    strict = KeyRegistry(demo_mode=False)
    with pytest.raises(RuntimeError):
        with crypto.use_key_registry(strict):
            raise RuntimeError("boom")
    assert crypto.active_key_registry() is None


# ---- SEC-N5-P04 ---------------------------------------------------------------------------
def _gateway(demo_mode, tmp_path):
    from gateway.enforce import Gateway
    return Gateway("S3", demo_mode=demo_mode, fixtures=FIXTURES,
                   sqlite_path=tmp_path / f"gw-{int(demo_mode)}.sqlite3")


@pytest.mark.parametrize("demo_first", [True, False])
def test_sec_n5_p04_non_demo_gateway_rejects_demo_key_plan(tmp_path, demo_first):
    from gateway.types import DEMO_TOKENS, ReasonCode
    a = DEMO_TOKENS["owner-A"]
    if demo_first:
        demo, strict = _gateway(True, tmp_path), _gateway(False, tmp_path)
    else:
        strict, demo = _gateway(False, tmp_path), _gateway(True, tmp_path)
    configure_key_registry(demo_mode=True)  # 전역 기본값을 DEMO로 두어도 비DEMO Gateway에 새지 않는다
    assert strict.key_registry.demo_keys_trusted() is False and demo.key_registry.demo_keys_trusted() is True
    out = strict.load_plan(a, "ir/s3-payment.json", "sigs/s3-payment.sig.json")
    assert out.reason is ReasonCode.BAD_SIGNATURE
    assert strict.ir is strict.machine is strict.marking is None
    assert strict.connectors.payment.count == strict.connectors.message.count == 0
    record, = strict.audit.records
    assert (record["tool"], record["decision"], record["reason_code"]) == (
        "gw.plan.load", "deny", ReasonCode.BAD_SIGNATURE.value,
    )
    assert verify_chain(strict.audit.records) == strict.audit.audit_root
    assert demo.load_plan(a, "ir/s3-payment.json", "sigs/s3-payment.sig.json").reason is ReasonCode.OK
