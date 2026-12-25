from unittest.mock import Mock

from adapters import mcp_server
from gateway import crypto
from gateway.demo import S3_IR, S3_SIG
from gateway.enforce import Gateway
from gateway.types import DEMO_TOKENS, ReasonCode


def test_sec_n5_p05_mcp_prepare_preserves_default_key_registry(monkeypatch, tmp_path):
    """SEC-N5-P05: MCP demo preparation leaves the process default registry alone."""
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "demo.sqlite3"))
    monkeypatch.delenv("GATEWAY_OWNER_PUBKEYS", raising=False)
    monkeypatch.delenv("GATEWAY_BROWSER", raising=False)
    default_registry = crypto.KeyRegistry(demo_mode=False)
    monkeypatch.setattr(crypto, "_default_registry", default_registry)
    configure = Mock(wraps=crypto.configure_key_registry)
    monkeypatch.setattr(crypto, "configure_key_registry", configure)
    monkeypatch.setattr(mcp_server, "configure_key_registry", configure, raising=False)

    demo = mcp_server.prepare_gateway("S3")
    assert demo.machine is not None
    assert demo.machine.signature_reason is ReasonCode.OK

    strict = Gateway("S3", demo_mode=False, sqlite_path=tmp_path / "strict.sqlite3")
    outcome = strict.load_plan(DEMO_TOKENS["owner-A"], S3_IR, S3_SIG)
    assert outcome.reason is ReasonCode.BAD_SIGNATURE
    configure.assert_not_called()
    assert crypto.default_key_registry() is default_registry
