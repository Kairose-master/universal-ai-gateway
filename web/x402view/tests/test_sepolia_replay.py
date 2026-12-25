"""(속성 ID 없음) LIVE-P744 Sepolia 수취인 형식, base-mainnet 거부, 시드 42 감사 루트를 확인한다."""

import json
import subprocess
import sys

import pytest

from .test_view import SCENARIO, server

REFUSAL = "완료된 B3 x402 실행 기록이 필요하다."
NETWORK_REFUSAL = "실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.\n"
HEX40 = "0x" + ("ab" * 20)


def recording(network, payee):
    return {
        "scenario": "B3",
        "pass": True,
        "plan": {"currency": "KRW", "payee": payee, "total": 42},
        "payment_amount": 42,
        "steps": [],
        "x402": {
            "network": network,
            "payment_required": 1,
            "headers_built": 1,
            "status": 200,
            "payment_response": True,
            "verify": 1,
            "settle": 1,
        },
    }


def test_live_p744_payee_format(tmp_path, monkeypatch, capsys):
    """LIVE-P744."""
    accepted = (
        ("mock:test", "mock-merchant-01"),
        ("eip155:84532", "mock-merchant-01"),
        ("eip155:84532", HEX40),
        ("eip155:84532", "0x" + ("Ab" * 20)),
    )
    rejected = (
        ("mock:test", HEX40),
        ("mock:test", "mock-merchant-02"),
        ("mock:test", ""),
        ("mock:test", "0X" + ("ab" * 20)),
        ("eip155:84532", "0x" + ("a" * 39)),
        ("eip155:84532", "0x" + ("a" * 41)),
        ("eip155:84532", "ab" * 20),
        ("eip155:84532", "0X" + ("ab" * 20)),
        ("eip155:84532", "0x" + ("g" * 40)),
        ("eip155:84532", "not-a-payee"),
        ("eip155:84532", 1),
    )
    for network, payee in accepted:
        path = tmp_path / "ok.json"
        path.write_text(json.dumps(recording(network, payee)), encoding="utf-8")
        page = server.render(path)
        assert network.encode() in page
    for network, payee in rejected:
        path = tmp_path / "no.json"
        path.write_text(json.dumps(recording(network, payee)), encoding="utf-8")
        with pytest.raises(ValueError) as error:
            server.render(path)
        assert str(error.value) == REFUSAL

    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    monkeypatch.setattr(server.Server, "serve_forever", lambda self: None)
    path = tmp_path / "cli.json"
    path.write_text(json.dumps(recording("mock:test", HEX40)), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["server.py", "--port", "0", "--result", str(path)])
    with pytest.raises(SystemExit) as error:
        server.main()
    assert error.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "실행 기록, 포트 또는 루프백 바인딩을 확인한다." in output.err


def test_live_p744_rejects_base_mainnet(tmp_path, monkeypatch, capsys):
    """LIVE-P744."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    monkeypatch.setattr(server.Server, "serve_forever", lambda self: None)
    for payee in ("mock-merchant-01", HEX40):
        path = tmp_path / "mainnet.json"
        path.write_text(json.dumps(recording("base-mainnet", payee)), encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["server.py", "--port", "0", "--result", str(path)])
        with pytest.raises(SystemExit) as error:
            server.main()
        assert error.value.code == 2
        output = capsys.readouterr()
        assert output.out == ""
        assert output.err == NETWORK_REFUSAL


def test_live_p744_same_seed_audit_root():
    """LIVE-P744."""
    command = [
        sys.executable, str(SCENARIO), "--seed", "42", "--payment", "x402", "--json",
        "--x402-version", "2", "--x402-network", "eip155:84532",
    ]

    def run():
        return json.loads(subprocess.check_output(
            command, timeout=60, start_new_session=True,
        ))

    first = run()
    repeat = run()
    assert first["pass"] is repeat["pass"] is True
    assert first["x402"]["network"] == repeat["x402"]["network"] == "eip155:84532"
    assert first["audit_root"].startswith("sha256:")
    assert first["audit_root"] == repeat["audit_root"]
