import json
import sys
from threading import Thread

import pytest

from .test_view import request, server


@pytest.fixture
def recording():
    return {
        "scenario": "B3",
        "pass": True,
        "plan": {"currency": "KRW", "payee": "mock-merchant-01", "total": 42},
        "payment_amount": 42,
        "steps": [],
        "x402": {
            "network": "mock:test",
            "payment_required": 1,
            "headers_built": 1,
            "status": 200,
            "payment_response": True,
            "verify": 1,
            "settle": 1,
        },
    }


def test_allowed_and_rejected_hosts(tmp_path, monkeypatch, recording):
    """LIVE-P450, LIVE-P451."""
    monkeypatch.setenv("X402VIEW_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1]")
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(recording), encoding="utf-8")

    with server.Server(0, result_file) as httpd:
        worker = Thread(target=httpd.serve_forever)
        worker.start()
        try:
            for host in ("127.0.0.1", "localhost", "[::1]"):
                status, page = request(httpd.server_port, host)
                assert status == 200, host
                assert b"<code>mock:test</code>" in page
            for host in ("outside.example", "localhost.example", "localhost:bad"):
                assert request(httpd.server_port, host) == (
                    400, b'{"error":"invalid_host"}'
                ), host
        finally:
            httpd.shutdown()
            worker.join()


def test_mainnet_recording_displays_rejection(tmp_path, monkeypatch, capsys, recording):
    """LIVE-P452."""
    monkeypatch.delenv("X402VIEW_ALLOWED_HOSTS", raising=False)
    recording["x402"]["network"] = "base-mainnet"
    result_file = tmp_path / "result.json"
    result_file.write_text(json.dumps(recording), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["server.py", "--port", "0", "--result", str(result_file)])

    # 시작 경로를 실행하고 요청 대기만 생략한다.
    monkeypatch.setattr(server.Server, "serve_forever", lambda self: None)
    try:
        server.main()
    except SystemExit as error:
        assert error.code == 2
    output = capsys.readouterr()
    assert not output.out and "실행 기록" in output.err, output
