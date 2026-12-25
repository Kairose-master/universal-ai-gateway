"""N-2 MCP stdio 진입점의 연결 토큰. review-2 N-2.

`GATEWAY_CONNECTION_TOKEN`은 행위자→토큰 표(JSON 또는 경로)다. 예전 stdio 진입점은 이 값(표 경로)을
연결 토큰으로 고정해서 모든 도구 호출이 `authentication_failed`였다. 고친 진입점은 `GATEWAY_STDIO_TOKEN`을
받아 그 값이 표에 있을 때만 기동한다.

SEC-N2-P01  실제 stdio 서브프로세스 핸드셰이크 뒤 도구 호출이 `GATEWAY_STDIO_TOKEN`의 행위자로 인증된다.
            (예전 코드라면 표 경로가 토큰으로 고정되어 이 테스트가 `authentication_failed`로 실패한다.)
SEC-N2-P02  `GATEWAY_STDIO_TOKEN`이 없거나, 표 경로·JSON 자체이거나, 표에 없는 값이면 stdio 기동을 거부한다.
SEC-N2-P03  표 경로를 연결 토큰으로 고정한 연결은 인증에 실패한다(예전 버그의 결과를 고정).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import anyio
import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from adapters import mcp_server
from adapters.mcp_server import STDIO_TOKEN_ENV, TOKEN_ENV, call_tool, prepare_gateway, stdio_connection_token
from gateway.types import DEMO_TOKENS

ROOT = Path(__file__).resolve().parent.parent
STDIO_TIMEOUT = 60


@pytest.fixture
def token_table(tmp_path):
    table = {actor: f"tok-stdio-{actor}-{'z' * 32}" for actor in ("owner-A", "owner-B", "owner-C", "orchestrator")}
    path = tmp_path / "tokens.json"
    path.write_text(json.dumps(table), "utf-8")
    os.chmod(path, 0o600)
    return path, table


def server_env(table_path, stdio_token=None, scenario="S3"):
    env = {"DEMO_MODE": "1", TOKEN_ENV: str(table_path), "GATEWAY_SCENARIO": scenario,
           "GATEWAY_SQLITE_PATH": str(Path(table_path).with_name("gateway.sqlite")),
           "PYTHONPATH": str(ROOT)}
    if stdio_token is not None:
        env[STDIO_TOKEN_ENV] = stdio_token
    return env


def stdio_session(env):
    params = StdioServerParameters(command=sys.executable, args=["-m", "adapters.mcp_server"],
                                   env=env, cwd=str(ROOT))

    async def run():
        with anyio.fail_after(STDIO_TIMEOUT):
            async with Client(params) as client:
                tools = await client.list_tools()
                quote = await client.call_tool("gw.payment.quote", {"transition_id": "QUOTE"})
                forged = await client.call_tool("gw.payment.quote",
                                                {"transition_id": "QUOTE", "owner": "owner-B", "actor": "owner-B"})
                return tools, quote, forged

    return anyio.run(run)


def refuse(env):
    full = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp"), **env}
    return subprocess.run([sys.executable, "-m", "adapters.mcp_server"], env=full, cwd=ROOT,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=STDIO_TIMEOUT)


# ---- SEC-N2-P01 -----------------------------------------------------------------------------
@pytest.mark.parametrize("actor", ["owner-A", "owner-B"])
def test_sec_n2_p01_stdio_handshake_authenticates_stdio_token(token_table, actor):
    path, table = token_table
    tools, quote, forged = stdio_session(server_env(path, table[actor]))
    assert "gw.payment.quote" in {t.name for t in tools.tools}
    for result in (quote, forged):
        payload = result.structured_content
        assert payload.get("error") != "authentication_failed", payload
        assert payload["audit"]["actor_id"] == actor  # 본문의 owner/actor 주장은 신원에 닿지 않는다
    if actor == "owner-A":
        assert (quote.structured_content["decision"], quote.structured_content["reason_code"]) == ("allow", "ok")
    else:
        assert quote.structured_content["reason_code"] == "lane_mismatch"


# ---- SEC-N2-P02 -----------------------------------------------------------------------------
@pytest.mark.parametrize("case", ["missing", "empty", "table_path", "table_json", "unknown"])
def test_sec_n2_p02_stdio_refuses_bad_stdio_token(token_table, case):
    path, table = token_table
    value = {"missing": None, "empty": "  ", "table_path": str(path),
             "table_json": json.dumps(table), "unknown": "tok-not-in-table"}[case]
    proc = refuse(server_env(path, value))
    assert proc.returncode != 0
    assert STDIO_TOKEN_ENV in proc.stderr
    for token in table.values():
        assert token not in proc.stderr and token not in proc.stdout


def test_sec_n2_p02_stdio_connection_token_accepts_table_member(monkeypatch):
    """SEC-N2-P02: 표에 있는 토큰은 앞뒤 공백을 걷어 낸 뒤 받아들인다."""
    monkeypatch.setenv(STDIO_TOKEN_ENV, f"  {DEMO_TOKENS['owner-C']} ")
    assert stdio_connection_token() == DEMO_TOKENS["owner-C"]


def test_sec_n2_p02_main_checks_token_before_serving(monkeypatch):
    served = []
    monkeypatch.setattr(mcp_server, "serve_stdio", lambda *a: served.append(a))
    monkeypatch.setenv(STDIO_TOKEN_ENV, os.environ[TOKEN_ENV])  # 예전 진입점이 고정하던 값
    with pytest.raises(RuntimeError, match=STDIO_TOKEN_ENV):
        mcp_server.main([])
    assert served == []


# ---- SEC-N2-P03 -----------------------------------------------------------------------------
def test_sec_n2_p03_table_path_as_connection_token_fails_auth(monkeypatch, tmp_path):
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "gateway.sqlite"))
    gw = prepare_gateway("S3")
    before = (gw.state()["marking"], len(gw.audit.records))
    result = call_tool(gw, os.environ[TOKEN_ENV], "gw.payment.quote", {"transition_id": "QUOTE"})
    assert result.is_error and result.structured_content == {"error": "authentication_failed"}
    assert (gw.state()["marking"], len(gw.audit.records)) == before
