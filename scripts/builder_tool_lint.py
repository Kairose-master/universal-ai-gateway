"""빌더 MCP의 도구 이름, 설명과 입력 스키마를 로컬에서 점검한다."""

import argparse
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from ipaddress import ip_address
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
from urllib.parse import urlsplit

if __package__:
    from .mcp_conformance_check import MAX_RESPONSE, ROOT, SERVER, VERSION, Response, _sse_data
else:
    from mcp_conformance_check import MAX_RESPONSE, ROOT, SERVER, VERSION, Response, _sse_data


RULES = {
    "a": "도구 이름",
    "b": "한국어 설명",
    "c": "입력 스키마",
    "d": "키·토큰 형태",
    "e": "사람 확인 안내",
}
NAME = re.compile(r"[a-z0-9_.]{1,64}")
HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣᄀ-ᇿ]")
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?<![\w-])(?:sk|pk|rk|ak|ghp|github_pat|xox[baprs])[-_][A-Za-z0-9_-]{16,}"
    r"|[A-Za-z0-9_+/=-]{24,}"
    r"|[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"
)
CONSECUTIVE_BREAKS = re.compile(r"(?:\r\n|\r(?!\n)|\n){3}")
APPROVAL = re.compile(
    r"(?:사람|사용자|주인|소유자|오너)(?:의|이|가)?\s*"
    r"(?:직접\s*)?(?:확인|승인)(?:이|을|을\s*한)?\s*"
    r"(?:필요|필수|요구|후|받|해야|한\s*뒤|전까지)"
)
WRITE_TOOLS = {
    "gw.payment.create", "gw.message.send", "gw.memory.write", "gw.doc.merge_section",
    "plaza_pay", "plaza_message", "plaza_share_doc", "plaza_reset",
}
WRITE_ALIASES = {name.replace(".", "_") for name in WRITE_TOOLS}
TOKEN_ENV = "BUILDER_TOOL_LINT_TOKEN"


def validate_local_url(url):
    if any(char.isspace() or ord(char) < 32 for char in url):
        raise ValueError("주소에 공백이나 제어 문자가 있다.")
    address = urlsplit(url)
    host = address.hostname
    if address.scheme not in {"http", "https"} or not host or address.username is not None:
        raise ValueError("HTTP 또는 HTTPS 루프백 주소를 입력해야 한다.")
    # localhost는 이름 조회 없이 IPv4 루프백에 연결한다.
    ip = ip_address("127.0.0.1" if host == "localhost" else host)
    if not ip.is_loopback or "%" in host or address.fragment or address.port == 0:
        raise ValueError("루프백 주소와 유효한 포트를 입력해야 한다.")
    return address


def _request(address, method, path, *, token=None, message=None, headers=None, timeout=5):
    connection_type = HTTPSConnection if address.scheme == "https" else HTTPConnection
    host = "127.0.0.1" if address.hostname == "localhost" else address.hostname
    request_headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        **(headers or {}),
    }
    if address.hostname == "localhost":
        request_headers["Host"] = address.netloc
    if token is not None:
        request_headers["Authorization"] = f"Bearer {token}"
    connection = connection_type(host, address.port, timeout=timeout)
    try:
        body = json.dumps(message).encode() if message is not None else None
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        media = response_headers.get("content-type", "").partition(";")[0].strip().lower()
        form = {"application/json": "JSON", "text/event-stream": "SSE"}.get(media, "OTHER")
        if response.status != 200 or method == "GET":
            return Response(response.status, response_headers, b"", form)
        data = _sse_data(response) if form == "SSE" else response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise ValueError("MCP 응답 크기 제한을 초과했다.")
        return Response(response.status, response_headers, data, form)
    finally:
        connection.close()


@contextmanager
def _local_server(surface):
    owners = ("owner-A", "owner-B", "owner-C")
    tokens = {owner: secrets.token_urlsafe(32) for owner in owners}
    with TemporaryDirectory(prefix="builder-tool-lint-") as directory, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        url = f"http://127.0.0.1:{port}/mcp"
        address = validate_local_url(url)
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "gateway", ROOT))),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": directory,
            "DEMO_MODE": "1",
            "BUILDER_SURFACE": surface,
            "BUILDER_MCP_STATELESS": "1",
            "BUILDER_PLAZA_TOKENS": json.dumps(tokens),
            "GATEWAY_CONNECTION_TOKEN": json.dumps({
                **tokens, "orchestrator": secrets.token_urlsafe(32),
            }),
            "GATEWAY_SQLITE_PATH": str(Path(directory) / "state.sqlite3"),
        }
        fd = listener.fileno()
        with subprocess.Popen(
            [sys.executable, "-s", "-c", SERVER, str(fd)],
            cwd=directory, env=env, pass_fds=(fd,),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ) as child:
            listener.close()
            try:
                deadline = time.monotonic() + 15
                while child.poll() is None and time.monotonic() < deadline:
                    try:
                        if _request(address, "GET", "/healthz", timeout=0.25).status == 200:
                            break
                    except (OSError, HTTPException):
                        pass
                    time.sleep(0.05)
                else:
                    raise RuntimeError("로컬 빌더가 시작되지 않았다.")
                yield url, tokens["owner-A"]
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()


def _fetch(url, token):
    address = validate_local_url(url)
    path = address.path or "/mcp"
    if address.query:
        path += "?" + address.query

    def post(method, request_id=None, params=None, headers=None):
        message = {"jsonrpc": "2.0", "method": method}
        if request_id is not None:
            message["id"] = request_id
        if params is not None:
            message["params"] = params
        return _request(address, "POST", path, token=token, message=message, headers=headers)

    initial = post("initialize", 1, {
        "protocolVersion": VERSION, "capabilities": {},
        "clientInfo": {"name": "builder-tool-lint", "version": "1"},
    })
    version = initial.result(1).get("protocolVersion")
    if not isinstance(version, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", version):
        raise RuntimeError("MCP 초기화에 실패했다.")
    headers = {"MCP-Protocol-Version": version}
    if "mcp-session-id" in initial.headers:
        headers["Mcp-Session-Id"] = initial.headers["mcp-session-id"]
    if post("notifications/initialized", headers=headers).status != 202:
        raise RuntimeError("MCP 초기화 알림에 실패했다.")

    tools = []
    cursors = set()
    cursor = None
    for request_id in range(2, 102):
        params = {"cursor": cursor} if cursor is not None else None
        page = post("tools/list", request_id, params, headers).result(request_id)
        if not isinstance(page.get("tools"), list):
            raise RuntimeError("MCP 도구 목록을 읽지 못했다.")
        tools.extend(page["tools"])
        cursor = page.get("nextCursor")
        if cursor is None:
            return tools
        if not isinstance(cursor, str) or not cursor or cursor in cursors:
            raise RuntimeError("MCP 도구 목록의 페이지 커서가 잘못됐다.")
        cursors.add(cursor)
    raise RuntimeError("MCP 도구 목록의 페이지 제한을 초과했다.")


def fetch_tools(url=None, *, token=None, surface="mcp"):
    """로컬 빌더의 tools/list 응답에서 JSON 도구 목록을 읽는다."""
    if url is not None:
        return _fetch(url, token)
    with _local_server(surface) as (local_url, local_token):
        return _fetch(local_url, local_token)


def _contains_secret(*values):
    pending = list(values)
    while pending:
        value = pending.pop()
        if isinstance(value, str) and SECRET.search(value):
            return True
        if isinstance(value, dict):
            pending.extend(value.keys())
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    return False


def _schema_issues(schema):
    if not isinstance(schema, dict) or schema.get("type") != "object":
        return ["입력 스키마의 type이 object여야 한다."]
    properties = schema.get("properties", {})
    if not isinstance(properties, dict):
        return ["속성 목록이 객체여야 한다."]
    issues = []
    required = schema.get("required", [])
    if not isinstance(required, list) or any(
        not isinstance(key, str) or key not in properties for key in required
    ):
        issues.append("required는 정의된 속성 이름의 배열이어야 한다.")
    for index, (key, prop) in enumerate(sorted(properties.items()), 1):
        # 비밀 형태나 임의 제어 문자가 있는 이름은 진단에 싣지 않는다.
        label = key if NAME.fullmatch(key) and not _contains_secret(key) else f"속성 #{index}"
        prop = prop if isinstance(prop, dict) else {}
        kind = prop.get("type")
        types = kind if isinstance(kind, list) else [kind]
        if not types or any(not isinstance(item, str) or not item.strip() for item in types):
            issues.append(f"{label}에 type이 없다.")
        description = prop.get("description")
        if not isinstance(description, str) or not HANGUL.search(description):
            issues.append(f"{label}에 한국어 description이 없다.")
    return issues


def lint_tools(tools):
    """규칙 순서와 도구 목록 순서에 따라 점검 결과를 돌려준다."""
    issues = {rule: [] for rule in RULES}
    seen = set()
    for index, tool in enumerate(tools, 1):
        tool = tool if isinstance(tool, dict) else {}
        name = tool.get("name")
        valid_name = isinstance(name, str) and NAME.fullmatch(name)
        label = name if valid_name and not _contains_secret(name) else f"도구 #{index}"
        if not valid_name:
            issues["a"].append(f"{label} 이름이 허용 문자 또는 길이 조건을 위반했다.")
        if isinstance(name, str):
            if name in seen:
                issues["a"].append(f"{label} 이름이 중복됐다.")
            seen.add(name)

        description = tool.get("description")
        schema = tool.get("inputSchema")
        if not isinstance(description, str) or not HANGUL.search(description):
            issues["b"].append(f"{label} 설명에 한국어가 없다.")
        if not isinstance(description, str) or not 20 <= len(description.strip()) <= 300:
            issues["b"].append(f"{label} 설명 길이가 20~300자 범위를 벗어났다.")
        if isinstance(description, str) and CONSECUTIVE_BREAKS.search(description):
            issues["b"].append(f"{label} 설명에 줄바꿈이 세 번 이상 이어진다.")
        issues["c"].extend(f"{label} {issue}" for issue in _schema_issues(schema))
        if _contains_secret(description, schema):
            issues["d"].append(f"{label} 설명 또는 스키마에서 키·토큰 형태를 찾았다.")
        if isinstance(name, str) and (name in WRITE_TOOLS or name in WRITE_ALIASES) and (
            not isinstance(description, str) or not APPROVAL.search(description)
        ):
            issues["e"].append(f"{label} 설명에 사람 확인이 필요하다는 안내가 없다.")
    return [
        {"rule": rule, "label": label,
         "status": ("WARN" if rule == "e" else "FAIL") if issues[rule] else "PASS",
         "issues": issues[rule]}
        for rule, label in RULES.items()
    ]


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "명령행 옵션 또는 루프백 주소를 확인해야 한다.\n")


def main(argv=None):
    parser = Arguments(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--url", help=f"기동 중인 루프백 MCP 주소다. Bearer 토큰은 {TOKEN_ENV}에서 읽는다.")
    source.add_argument("--surface", choices=("mcp", "plaza"), help="임시 서버 표면을 고른다. 기본값은 mcp다.")
    parser.add_argument("--json", action="store_true", help="점검 결과를 JSON으로 출력한다.")
    args = parser.parse_args(argv)
    if args.url is not None:
        try:
            validate_local_url(args.url)
        except ValueError:
            parser.error("루프백 주소가 필요하다.")
    try:
        tools = fetch_tools(args.url, token=os.environ.get(TOKEN_ENV) if args.url else None,
                            surface=args.surface or "mcp")
    except (OSError, ValueError, HTTPException, RuntimeError):
        error = "로컬 MCP 도구 목록 수집에 실패했다."
        if args.json:
            print(json.dumps({"error": error}, ensure_ascii=False))
        else:
            print(error, file=sys.stderr)
        return 1

    rows = lint_tools(tools)
    if args.json:
        print(json.dumps({"tool_count": len(tools), "checks": rows}, ensure_ascii=False))
    else:
        print(f"도구 {len(tools)}개")
        print("| 규칙 | 검사 항목 | 결과 | 건수 |")
        print("| --- | --- | --- | ---: |")
        for row in rows:
            print(f"| {row['rule']} | {row['label']} | {row['status']} | {len(row['issues'])} |")
        for row in rows:
            for issue in row["issues"]:
                print(f"- {row['rule']} {row['status']} · {issue}")
    return int(any(row["status"] == "FAIL" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
