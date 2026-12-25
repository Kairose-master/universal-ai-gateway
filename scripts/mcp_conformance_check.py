#!/usr/bin/env python3
"""빌더 MCP 표면의 로컬 클라이언트 호환성을 점검한다."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
LOOPBACK = "127.0.0.1"
VERSION = "2025-06-18"
OFFICIAL_TOOL_COUNT = 13
TOOL_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
SESSION = "mcp-session-id"
AUTH_ERROR = {
    "jsonrpc": "2.0", "id": None,
    "error": {"code": -32001, "message": "authentication_failed"},
}
MAX_RESPONSE = 1_048_576

# 빌더 진입점과 같은 앱과 호스트 검증을 사용하고, 부모가 선점한 소켓을 받는다.
SERVER = """
import socket
import sys
import uvicorn
from deploy.builder_app import build_app
from gateway.host_check import HostCheck, allowed_hosts

with socket.socket(fileno=int(sys.argv[1])) as listener:
    app = HostCheck(build_app(), allowed_hosts(None))
    config = uvicorn.Config(app, lifespan="on", access_log=False)
    uvicorn.Server(config).run(sockets=[listener])
"""


class Arguments(argparse.ArgumentParser):
    def format_usage(self):
        return super().format_usage().replace("usage:", "Usage:", 1)

    def format_help(self):
        return super().format_help().replace("usage:", "Usage:", 1)

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "지원하지 않는 인자다. --help를 확인한다.\n")


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    form: str

    def json_object(self):
        try:
            value = json.loads(self.body)
        except (ValueError, RecursionError):
            return {}
        return value if isinstance(value, dict) else {}

    def result(self, request_id):
        message = self.json_object()
        result = message.get("result")
        if (self.status == 200 and self.form in {"JSON", "SSE"}
                and message.get("jsonrpc") == "2.0" and message.get("id") == request_id
                and "error" not in message and isinstance(result, dict)):
            return result
        return {}


def _sse_data(response):
    lines = []
    remaining = MAX_RESPONSE
    while remaining:
        line = response.readline(remaining)
        remaining -= len(line)
        if not line:
            break
        line = line.rstrip(b"\r\n")
        if not line and lines:
            return b"\n".join(lines)
        if line.startswith(b"data:"):
            lines.append(line[5:].removeprefix(b" "))
    return b""


def request(port, method, path, *, token=None, message=None, headers=None, timeout=5):
    request_headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        **(headers or {}),
    }
    if token is not None:
        request_headers["Authorization"] = f"Bearer {token}"
    connection = HTTPConnection(LOOPBACK, port, timeout=timeout)
    try:
        body = json.dumps(message).encode() if message is not None else None
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        media = response_headers.get("content-type", "").partition(";")[0].strip().lower()
        form = {"application/json": "JSON", "text/event-stream": "SSE"}.get(media, "OTHER")
        data = _sse_data(response) if form == "SSE" and method == "POST" else response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise ValueError("응답 크기 제한을 초과했다.")
        return Response(response.status, response_headers, data, form)
    finally:
        connection.close()


@contextmanager
def server(alias):
    with TemporaryDirectory(prefix="mcp-conformance-") as directory, socket.socket() as listener:
        table = Path(directory) / "tokens.json"
        subprocess.run(
            [sys.executable, "-B", str(ROOT / "deploy/local_support.py"), str(table)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=5,
        )
        token = json.loads(table.read_text(encoding="utf-8"))["owner-A"]
        listener.bind((LOOPBACK, 0))
        port = listener.getsockname()[1]
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": directory,
            "GATEWAY_SQLITE_PATH": str(Path(directory) / "state.sqlite3"),
            "DEMO_MODE": "1",
            "BUILDER_SURFACE": "mcp",
            "BUILDER_TOOL_NAME_ALIAS": "1" if alias else "0",
            "BUILDER_MESH_MESSAGING": "0",
            "GATEWAY_CONNECTION_TOKEN": str(table),
        }
        child = subprocess.Popen(
            [sys.executable, "-s", "-c", SERVER, str(listener.fileno())],
            cwd=directory, env=env, pass_fds=(listener.fileno(),),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        listener.close()
        try:
            deadline = time.monotonic() + 15
            while child.poll() is None and time.monotonic() < deadline:
                try:
                    if request(port, "GET", "/healthz", timeout=0.2).status == 200:
                        break
                except (OSError, HTTPException):
                    pass
                time.sleep(0.05)
            else:
                raise RuntimeError("서버가 준비되지 않았다.")
            yield port, token
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def _initialize(port, path, token):
    return request(port, "POST", path, token=token, message={
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": VERSION, "capabilities": {},
            "clientInfo": {"name": "conformance-check", "version": "1"},
        },
    })


def _call(port, path, token):
    return request(port, "POST", path, token=token, message={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "gw.calendar.read", "arguments": {}},
    })


def _list_tools(port, token, version, session):
    headers = {"MCP-Protocol-Version": version}
    if session:
        headers[SESSION] = session
    initialized = request(port, "POST", "/mcp", token=token, headers=headers, message={
        "jsonrpc": "2.0", "method": "notifications/initialized",
    })
    listing = request(port, "POST", "/mcp", token=token, headers=headers, message={
        "jsonrpc": "2.0", "id": 2, "method": "tools/list",
    })
    return initialized.status, listing


def check(port, token, wrong_token):
    rows = []

    def record(check_id, ok, *, severity="FAIL", **facts):
        rows.append({"id": check_id, "status": "PASS" if ok else severity, **facts})

    initial = _initialize(port, "/mcp", token)
    result = initial.result(1)
    version = result.get("protocolVersion")
    info, capabilities = result.get("serverInfo"), result.get("capabilities")
    init_ok = (version == VERSION and isinstance(info, dict)
               and isinstance(info.get("name"), str) and bool(info["name"].strip())
               and isinstance(info.get("version"), str)
               and isinstance(capabilities, dict) and isinstance(capabilities.get("tools"), dict))
    has_version = init_ok and bool(info["version"].strip())
    record("initialize", has_version, severity="WARN" if init_ok else "FAIL",
           http=initial.status, protocol_matches=version == VERSION, server_version_present=has_version)
    session = initial.headers.get(SESSION, "").strip()
    record("session_header", bool(session), severity="WARN", present=bool(session))

    notification, listing = _list_tools(port, token, VERSION, session)
    tools = listing.result(2).get("tools")
    valid_list = (notification == 202 and isinstance(tools, list) and len(tools) == OFFICIAL_TOOL_COUNT
                  and all(isinstance(tool, dict) for tool in tools))
    record("tools_list", valid_list, http=listing.status, initialized_http=notification,
           count=len(tools) if isinstance(tools, list) else 0)
    entries = tools if valid_list else []
    names = [tool.get("name") for tool in entries]
    invalid = sum(not isinstance(name, str) or TOOL_NAME.fullmatch(name) is None for name in names)
    dots = sum(isinstance(name, str) and "." in name for name in names)
    empty = sum(not isinstance(desc, str) or not desc.strip()
                for desc in (tool.get("description") for tool in entries))
    record("tool_names", valid_list and invalid == 0, invalid=invalid, dots=dots)
    record("tool_descriptions", valid_list and empty == 0, empty=empty)

    slash = _initialize(port, "/mcp/", token)
    record("trailing_slash", bool(slash.result(1)), severity="WARN",
           canonical_http=initial.status, slash_http=slash.status)

    options = request(port, "OPTIONS", "/mcp", headers={
        "Origin": "http://localhost", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization, content-type",
    })
    cors_headers = {
        item.strip().lower()
        for item in options.headers.get("access-control-allow-headers", "").split(",")
    }
    cors_methods = {
        item.strip().upper()
        for item in options.headers.get("access-control-allow-methods", "").split(",")
    }
    cors = (options.headers.get("access-control-allow-origin") in {"http://localhost", "*"}
            and "POST" in cors_methods and {"authorization", "content-type"} <= cors_headers)
    record("options", 200 <= options.status < 300 and cors, severity="WARN",
           http=options.status, cors=cors)

    head = request(port, "HEAD", "/healthz")
    record("head_healthz", head.status == 200 and not head.body,
           http=head.status, empty_body=not head.body)

    # initialize와 tools/list는 무인증으로 응답하므로 인증 경계는 tools/call로 확인한다.
    missing = _call(port, "/mcp", None)
    wrong = _call(port, "/mcp", wrong_token)
    identical = missing.body == wrong.body
    generic = missing.json_object() == AUTH_ERROR and missing.form == wrong.form == "JSON"
    record("auth_401", missing.status == wrong.status == 401 and identical and generic,
           missing_http=missing.status, wrong_http=wrong.status, identical=identical, generic=generic)

    record("transport", bool(result and listing.result(2)),
           initialize=initial.form, tools_list=listing.form)
    host = request(port, "GET", "/healthz", headers={"Host": "conformance.invalid"})
    record("host_check", host.status == 400 and host.json_object() == {"error": "invalid_host"},
           http=host.status)
    return rows


def main(argv=None):
    parser = Arguments(prog="mcp_conformance_check.py", allow_abbrev=False, description=__doc__)
    parser.add_argument("--json", action="store_true", help="키를 정렬한 JSON으로 출력한다.")
    parser.add_argument("--alias", action="store_true", help="도구 이름 별칭을 켠다.")
    args = parser.parse_args(argv)

    wrong_token = secrets.token_urlsafe(32)
    try:
        with server(args.alias) as (port, token):
            rows = check(port, token, wrong_token)
    except (OSError, HTTPException, RuntimeError, ValueError, subprocess.SubprocessError):
        rows = [{"id": "local_run", "status": "FAIL", "error": "로컬 점검을 완료하지 못했다."}]
    if args.json:
        print(json.dumps({"alias": args.alias, "checks": rows}, ensure_ascii=False, sort_keys=True))
    else:
        print("별칭 " + ("켜짐" if args.alias else "꺼짐"))
        for row in rows:
            facts = json.dumps({key: value for key, value in row.items() if key not in {"id", "status"}},
                               ensure_ascii=False, sort_keys=True)
            print(f"{row['status']} {row['id']} {facts}")
    return int(any(row["status"] == "FAIL" for row in rows))


if __name__ == "__main__":
    sys.exit(main())
