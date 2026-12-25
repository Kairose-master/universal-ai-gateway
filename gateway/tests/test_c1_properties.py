"""SEC-C1 / SEC-H3: 키·토큰·DEMO_MODE 기동 규칙의 음성 테스트."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import secrets
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gateway.approval import args_hash
from gateway.crypto import configure_key_registry, public_key_hex
from gateway.demo import require_explicit_demo_mode
from gateway.enforce import Gateway
from gateway.policy import action_hash
from gateway.types import CANARY_TOKEN, DEMO_TOKENS, ReasonCode as R, load_connection_tokens
from tests.sign_helpers import build_approval

ROOT = Path(__file__).resolve().parents[1]
KEYS = ROOT / "fixtures" / "keys"
OLD_SEED_PREFIX = "kakao-gateway-demo-ed25519-v1|"


def _quote(gateway: Gateway, token: str):
    return gateway.call(token, "gw.payment.quote", transition_id="QUOTE")


def _pay(gateway: Gateway, token: str, key: str = "k-c1-pay"):
    return gateway.call(token, "gw.payment.create", transition_id="PAY",
                        args={"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"},
                        idempotency_key=key)


def test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign():
    """SEC-C1-P01"""
    import gateway.crypto as crypto

    assert not hasattr(crypto, "sign")
    assert not hasattr(crypto, "private_key")
    assert not hasattr(crypto, "key_seed")
    for path in sorted(KEYS.glob("*.json")):
        data = json.loads(path.read_text("utf-8"))
        assert "private_key_hex" not in data
        assert data["public_key_hex"]
        assert "PUBLIC DEMO KEY" in data["notice"]

    config = tomllib.loads((ROOT / ".gitleaks.toml").read_text("utf-8"))
    for path in ("gateway/types.py", "gateway/connectors.py", "docs/contract.md"):
        assert not any(re.search(pattern, path) for pattern in config["allowlist"]["paths"])
    token_rule = next(rule for rule in config["rules"] if rule["id"] == "gateway-connection-token")
    assert re.fullmatch(token_rule["regex"], CANARY_TOKEN)
    canary_allowlist = token_rule["allowlists"][0]
    assert canary_allowlist["condition"] == "AND"
    assert canary_allowlist["regexes"] == [f"^{CANARY_TOKEN}$"]
    for path in ("gateway/types.py", str(ROOT / "gateway/types.py")):
        assert any(re.search(pattern, path) for pattern in canary_allowlist["paths"])
    assert not any(re.search(pattern, "elsewhere/types.py") for pattern in canary_allowlist["paths"])


def test_sec_c1_p02_demo_and_owner_demo_keys_rejected_when_demo_mode_off():
    """SEC-C1-P02"""
    from gateway.policy import approval_reason

    token = DEMO_TOKENS["owner-A"]
    gateway = Gateway("S3", demo_mode=False)
    loaded = gateway.load_plan(token, "ir/s3-payment.json", "sigs/s3-payment.sig.json")
    assert loaded.reason is R.BAD_SIGNATURE
    assert gateway.machine is None and gateway.ir is None and gateway.marking is None
    denied_pay = _pay(gateway, token)
    assert denied_pay.reason is R.UNSIGNED_PLAN
    assert gateway.connectors.payment.count == 0

    demo = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_="sha256:" + "ab" * 32, key_kind="demo")
    owner = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_="sha256:" + "ab" * 32, key_kind="owner")
    assert approval_reason(
        demo, owner_id="owner-A", scenario_id="S3", action_hash=demo["action_hash"], demo_mode=False,
        owner_public_key=None,
    ) is R.DEMO_KEY_REJECTED
    assert approval_reason(
        owner, owner_id="owner-A", scenario_id="S3", action_hash=owner["action_hash"], demo_mode=False,
        owner_public_key=None,
    ) is R.DEMO_KEY_REJECTED
    configure_key_registry(demo_mode=True)


def test_sec_c1_p03_legacy_seed_signatures_fail():
    """SEC-C1-P03"""
    token = DEMO_TOKENS["owner-A"]
    gateway = Gateway("S3", demo_mode=True)
    gateway.load_plan(token, "ir/s3-payment.json", "sigs/s3-payment.sig.json")
    assert _quote(gateway, token).reason is R.OK
    pending = _pay(gateway, token)
    assert pending.reason is R.PENDING_OWNER_APPROVAL
    h = pending.record["approval_action_hash"]
    seed = hashlib.sha256((OLD_SEED_PREFIX + "owner-A").encode("utf-8")).digest()
    forged = Ed25519PrivateKey.from_private_bytes(seed)
    record = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_=h, key_kind="owner",
                             run_id=gateway.run_id)
    record["public_key_hex"] = forged.public_key().public_bytes_raw().hex()
    record["signature_hex"] = forged.sign(h.encode("utf-8")).hex()
    denied = gateway.grant(token, record)
    assert denied.reason is R.BAD_APPROVAL_SIGNATURE
    assert gateway.connectors.payment.count == 0


def test_sec_c1_p04_missing_connection_token_refuses_startup(monkeypatch):
    """SEC-C1-P04"""
    original_token = os.environ.get("GATEWAY_CONNECTION_TOKEN")
    if not original_token or original_token == "/workspace/kakao-gateway-secrets/tokens.json":
        raise RuntimeError("tests must use an ephemeral connection token table")
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("GATEWAY_CONNECTION_TOKEN", raising=False)
    import gateway.types as types
    types._connection_tokens = None
    types._token_to_owner = None
    with pytest.raises(RuntimeError, match="GATEWAY_CONNECTION_TOKEN is required"):
        load_connection_tokens()
    with pytest.raises(RuntimeError, match="GATEWAY_CONNECTION_TOKEN is required"):
        from gateway.api import create_app
        create_app()
    # restore for later tests in the same process
    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", original_token)
    types._connection_tokens = None
    types._token_to_owner = None
    load_connection_tokens()
    configure_key_registry(demo_mode=True)
    require_explicit_demo_mode()


def test_sec_c1_p06_connection_token_parser_does_not_expose_tokens(monkeypatch):
    """SEC-C1-P06 — Token tables and values stay out of parser errors.

    A brace-prefixed value is JSON. Other values are paths, and OSError stays private.
    """
    import gateway.types as types

    monkeypatch.setattr(types, "_connection_tokens", None)
    monkeypatch.setattr(types, "_token_to_owner", None)
    table = {actor: "tok_test_" + secrets.token_hex(32) for actor in types.REQUIRED_TOKEN_ACTORS}
    raw = json.dumps(table, separators=(",", ":"))
    assert len(raw.encode("utf-8")) > 255

    monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", " " + raw + " ")
    loaded = load_connection_tokens()
    assert all(loaded.get(actor) == table[actor] for actor in table)

    for invalid in (raw[:-1], "tok_test_" + raw):
        monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", invalid)
        with pytest.raises(Exception) as caught:
            load_connection_tokens()
        exc = caught.value
        assert type(exc) is RuntimeError
        errors = (exc, exc.__cause__, exc.__context__)
        sensitive = (invalid, raw, *table.values())
        assert all(value not in format_error(error) for error in errors if error is not None
                   for format_error in (str, repr) for value in sensitive)

    with NamedTemporaryFile(mode="w", encoding="utf-8", dir="/tmp", prefix="tok_test_") as token_file:
        os.chmod(token_file.name, 0o600)
        assert os.fstat(token_file.fileno()).st_mode & 0o777 == 0o600
        token_file.write(raw)
        token_file.flush()
        monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", token_file.name)
        loaded = load_connection_tokens()
        assert all(loaded.get(actor) == table[actor] for actor in table)



def test_sec_c1_p07_pytest_always_uses_synthetic_token_table(monkeypatch, tmp_path):
    """SEC-C1-P07 — The test suite always installs a synthetic token table.

    Incoming GATEWAY_CONNECTION_TOKEN values — a path, a copied table, or inline
    JSON — are replaced. The stand-in values below are not operational secrets.
    """
    from tests import conftest
    import gateway.types as types

    session_token = os.environ.get("GATEWAY_CONNECTION_TOKEN")
    if not session_token:
        raise RuntimeError("tests must use an ephemeral connection token table")
    session_path = Path(session_token).resolve()
    operator_root = conftest._OPERATOR_SECRETS.resolve()
    assert session_path.is_file()
    assert session_path != operator_root and operator_root not in session_path.parents
    session_table = json.loads(session_path.read_text(encoding="utf-8"))
    assert all(value.startswith("tok_test_") for value in session_table.values())

    standin = {actor: "tok_standin_" + secrets.token_hex(16) for actor in types.REQUIRED_TOKEN_ACTORS}
    copied = tmp_path / "copied-tokens.json"
    copied.write_text(json.dumps(standin) + "\n", encoding="utf-8")
    os.chmod(copied, 0o600)
    inline = json.dumps(standin, separators=(",", ":"))

    try:
        for index, raw in enumerate((inline, str(copied), "  " + str(copied) + "  ")):
            monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", raw)
            installed = conftest._install_session_token_table(tmp_path / f"session-{index}")
            assert Path(os.environ["GATEWAY_CONNECTION_TOKEN"]) == installed
            assert os.stat(installed).st_mode & 0o777 == 0o600
            table = json.loads(installed.read_text(encoding="utf-8"))
            assert set(table) == set(standin)
            assert all(value.startswith("tok_test_") for value in table.values())
            assert set(table.values()).isdisjoint(standin.values())
            types._connection_tokens = None
            types._token_to_owner = None
            loaded = load_connection_tokens()
            assert loaded == table
            assert set(loaded.values()).isdisjoint(standin.values())
    finally:
        monkeypatch.setenv("GATEWAY_CONNECTION_TOKEN", session_token)
        types._connection_tokens = None
        types._token_to_owner = None
        load_connection_tokens()


def test_sec_c1_p07_session_token_table_survives_other_tables(tmp_path):
    """SEC-C1-P07 — Each test starts on the session table.

    A table loaded by one test does not stay in the cache for the next, and
    installing the session table drops a cache read from an inherited path.
    """
    from tests import conftest
    import gateway.types as types

    session_token = os.environ["GATEWAY_CONNECTION_TOKEN"]
    session_table = json.loads(Path(session_token).read_text(encoding="utf-8"))
    assert dict(types.TOKEN_TO_OWNER.items()) == {value: actor for actor, value in session_table.items()}

    foreign = {actor: "tok_test_" + secrets.token_hex(16) for actor in types.REQUIRED_TOKEN_ACTORS}
    with conftest.connection_token_guard():
        os.environ["GATEWAY_CONNECTION_TOKEN"] = json.dumps(foreign)
        assert load_connection_tokens() == foreign
        assert session_table["owner-A"] not in types.TOKEN_TO_OWNER
    assert os.environ["GATEWAY_CONNECTION_TOKEN"] == session_token
    assert types.TOKEN_TO_OWNER[session_table["owner-A"]] == "owner-A"
    assert foreign["owner-A"] not in types.TOKEN_TO_OWNER

    with conftest.connection_token_guard():
        os.environ["GATEWAY_CONNECTION_TOKEN"] = json.dumps(foreign)
        load_connection_tokens()
        installed = conftest._install_session_token_table(tmp_path / "session")
        assert types._connection_tokens is None and types._token_to_owner is None
        fresh = json.loads(installed.read_text(encoding="utf-8"))
        assert types.connection_tokens() == fresh
    assert types.connection_tokens() == session_table


def test_sec_h3_p01_mcp_follows_demo_mode_and_rejects_demo_key(monkeypatch):
    """SEC-H3-P01"""
    from gateway.policy import approval_reason
    from adapters.mcp_server import prepare_gateway

    monkeypatch.setenv("DEMO_MODE", "0")
    gateway = prepare_gateway("S3")
    assert gateway.demo_mode is False
    token = DEMO_TOKENS["owner-A"]
    assert gateway.machine is None or gateway.machine.signature_reason is not R.OK
    denied_pay = _pay(gateway, token)
    assert denied_pay.reason in (R.BAD_SIGNATURE, R.UNSIGNED_PLAN)
    assert gateway.connectors.payment.count == 0
    demo = build_approval(scenario_id="S3", owner_id="owner-A", action_hash_="sha256:" + "cd" * 32, key_kind="demo")
    assert approval_reason(
        demo, owner_id="owner-A", scenario_id="S3", action_hash=demo["action_hash"], demo_mode=False,
        owner_public_key=None,
    ) is R.DEMO_KEY_REJECTED
    monkeypatch.setenv("DEMO_MODE", "1")
    configure_key_registry(demo_mode=True)
