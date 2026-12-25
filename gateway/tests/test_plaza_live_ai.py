"""LIVE-P627 공개 실행 경로에서 설정이 빠졌을 때의 동작을 확인한다."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
KEY_ENV = "OMNIROUTE_API_KEY"


@pytest.fixture(autouse=True)
def repo_path(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))


def test_live_p627_unavailable(tmp_path, monkeypatch):
    from web.harness.api import RunStore, handle

    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.setenv("GATEWAY_LLM_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setenv("GATEWAY_LLM_MODEL", "test-model")
    store = RunStore(tmp_path)
    legacy = handle("GET", "/plaza/api/state", b"", store)
    before = handle("GET", "/plaza/api/state?mode=details", b"", store)
    assert json.loads(before[2])["assistant_mode"] == "replay"
    assert json.loads(before[2])["live_ai"] == {"enabled": False, "model": None}
    assert handle("POST", "/plaza/api/run", b'{"assistant_mode":"live"}', store)[::2] == (
        409, b'{"error":"live ai unavailable"}',
    )
    assert handle("GET", "/plaza/api/state?mode=details", b"", store) == before
    assert handle("POST", "/plaza/api/run", b"{}", store) == before
    assert handle("GET", "/plaza/api/state", b"", store) == legacy
    result = subprocess.run([sys.executable, "-m", "mesh.harness_plaza_live", "--auto", "--json"],
                            capture_output=True, text=True, check=False, cwd=ROOT)
    assert result.returncode == 3
    assert not result.stdout
    assert result.stderr.splitlines() == ["실제 AI 환경 설정을 사용할 수 없다."]


def test_live_p627_restricts_address(monkeypatch):
    from sdk.assistant_adapters.live_transport import LiveTransport, LiveTransportError

    monkeypatch.setenv("GATEWAY_LLM_BASE_URL", "https://allowed.example/v1")
    LiveTransport("https://allowed.example/v1", "test-model", KEY_ENV)
    for url in ("https://elsewhere.example/v1", "http://allowed.example/v1",
                "https://user@allowed.example/v1", "http://127.0.0.1:1/v1?query"):
        with pytest.raises(LiveTransportError, match="^live ai unavailable$"):
            LiveTransport(url, "test-model", KEY_ENV)
