"""클라이언트가 연결을 끊은 경우 서버가 오류 줄을 찍지 않는지 확인한다."""

import sys
from types import SimpleNamespace

from web.harness import server


def _call(exc, capsys):
    stub = SimpleNamespace()
    try:
        raise exc
    except Exception:
        server.Server.handle_error(stub, None, ("127.0.0.1", 1))
    return capsys.readouterr().err


def test_connection_abort_is_silent(capsys):
    assert _call(BrokenPipeError(), capsys) == ""
    assert _call(ConnectionResetError(), capsys) == ""


def test_other_errors_are_reported(capsys):
    assert "하네스 HTTP 요청 처리 오류" in _call(ValueError("x"), capsys)
