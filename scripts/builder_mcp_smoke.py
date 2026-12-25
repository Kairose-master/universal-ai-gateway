"""빌더의 인증된 MCP 연결을 루프백에서 점검한다."""

import argparse
import asyncio
import http.client
import json
import logging
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READ_TOOL = "gw.calendar.read"
READ_ARGS = {
    "args": {"owner": "owner-A", "slot": "s1"},
    "idempotency_key": "q773-calendar-read",
}
STAGES = ("initialize", "tools/list", "tools/call")


def expected_tools():
    """(공식 도구 13개, 메시징 도구 3개). 빌더 기본 목록은 이 둘을 이은 16개다."""
    for path in (ROOT / "gateway", ROOT):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from adapters.mcp_tools import LIVE_ONLY_TOOLS, TOOL_SPECS
    from deploy.mesh_tools import MESH_TOOL_NAMES

    return tuple(name for name in TOOL_SPECS if name not in LIVE_ONLY_TOOLS), MESH_TOOL_NAMES


@contextmanager
def local_mcp(*, alias=False):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    with tempfile.TemporaryDirectory(prefix="builder-mcp-") as directory, socket.socket() as listener:
        workspace = Path(directory)
        table = workspace / "tokens.json"
        subprocess.run(
            [sys.executable, "-B", str(ROOT / "deploy/local_support.py"), str(table)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=5,
        )
        token = json.loads(table.read_text(encoding="utf-8"))["owner-A"]
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        fd = listener.fileno()
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
            "DEMO_MODE": "1",
            "BUILDER_SURFACE": "mcp",
            "BUILDER_TOOL_NAME_ALIAS": "1" if alias else "0",
            "GATEWAY_SCENARIO": "S1",
            "GATEWAY_CONNECTION_TOKEN": str(table),
            "GATEWAY_SQLITE_PATH": str(workspace / "gateway.sqlite3"),
        }
        with subprocess.Popen(
            [sys.executable, "-B", "-m", "uvicorn", "deploy.builder_app:build_app",
             "--factory", "--fd", str(fd), "--lifespan", "on", "--no-access-log"],
            cwd=ROOT, env=env, pass_fds=(fd,),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ) as process:
            listener.close()
            try:
                wait_for_mcp(port, process)
                yield f"http://127.0.0.1:{port}/mcp", token
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()


def wait_for_mcp(port, process):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and process.poll() is None:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=0.25)
        try:
            connection.request("GET", "/healthz")
            if connection.getresponse().status == 200:
                return
        except OSError:
            time.sleep(0.05)
        finally:
            connection.close()
    raise RuntimeError("MCP 서버를 시작하지 못했다.")


async def call_mcp(url, token, tool, arguments, checks, expect=None):
    from mcp import ClientSession
    from mcp.client import streamable_http as transport

    statuses = {}

    async def record_status(response):
        if response.request.method == "POST":
            method = json.loads(response.request.content)["method"]
            statuses[method] = response.status_code

    try:
        async with asyncio.timeout(8), transport.httpx2.AsyncClient(
            headers={"Authorization": f"Bearer {token}"},
            event_hooks={"response": [record_status]},
            trust_env=False,
        ) as http_client:
            async with transport.streamable_http_client(url, http_client=http_client) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    info = await session.initialize()
                    checks.append({"stage": STAGES[0], "status": statuses[STAGES[0]],
                                   "protocol": info.protocol_version})
                    listed = await session.list_tools()
                    names = {item.name for item in listed.tools}
                    row = {"stage": STAGES[1], "status": statuses[STAGES[1]],
                           "tools": len(listed.tools), "dotted": sum("." in name for name in names)}
                    if expect is not None:
                        # tools는 공식 도구 수, mesh_tools는 메시징 도구 수, listed는 목록 전체 수다.
                        official, mesh = expect
                        found = {name: name if name in names else name.replace(".", "_")
                                 for name in (*official, *mesh)}
                        if (set(found.values()) != names or len(names) != len(found)
                                or len(names) != len(listed.tools)):
                            checks.append(row)
                            raise RuntimeError("도구 목록이 공식 도구와 메시징 도구의 합과 다르다.")
                        row.update(tools=len(official), mesh_tools=len(mesh), listed=len(names),
                                   dotted=sum("." in found[name] for name in official))
                    checks.append(row)
                    name = tool if tool in names else tool.replace(".", "_")
                    if name not in names:
                        raise RuntimeError("도구 목록에 요청한 도구가 없다.")
                    result = await session.call_tool(name, arguments)
                    payload = result.structured_content
                    checks.append({"stage": STAGES[2], "status": statuses[STAGES[2]], "tool": name})
                    if result.is_error or not isinstance(payload, dict) or "error" in payload:
                        raise RuntimeError("MCP 도구 호출에 실패했다.")
                    if len(result.content) != 1 or result.content[0].type != "text":
                        raise RuntimeError("MCP 도구 결과에 텍스트 요약 한 개가 필요하다.")
                    if "structuredContent" not in result.content[0].text:
                        raise RuntimeError("MCP 도구 요약에 구조화 결과 안내가 필요하다.")
                    return payload
    except Exception:
        if len(checks) < len(STAGES):
            stage = STAGES[len(checks)]
            checks.append({"stage": stage, "status": statuses.get(stage)})
        raise RuntimeError("MCP 도구 호출에 실패했다.") from None


class LocalParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "명령행 옵션을 확인해야 한다.\n")


def main(argv=None):
    parser = LocalParser(prog="builder_mcp_smoke.py", usage="%(prog)s [--alias] [--json]",
                         description=__doc__)
    parser.add_argument("--alias", action="store_true", help="밑줄 도구 별칭을 켠다.")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력한다.")
    args = parser.parse_args(argv)
    checks = []
    try:
        with local_mcp(alias=args.alias) as (url, token):
            result = asyncio.run(call_mcp(url, token, READ_TOOL, READ_ARGS, checks, expected_tools()))
        ok = result["decision"] == "allow" and result["reason_code"] == "ok"
        checks[-1]["decision"] = "allow" if ok else "실패"
        if ok:
            checks[-1]["reason_code"] = "ok"
    except (ImportError, KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        ok = False
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False))
    else:
        print("| 단계 | HTTP | 확인 값 |")
        print("| --- | --- | --- |")
        for check in checks:
            detail = ", ".join(f"{key}={value}" for key, value in check.items() if key not in {"stage", "status"})
            print(f"| {check['stage']} | {check['status'] or '-'} | {detail} |")
        print("통과" if ok else "실패")
    return int(not ok)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    raise SystemExit(main())
