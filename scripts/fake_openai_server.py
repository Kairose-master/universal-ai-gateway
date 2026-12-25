#!/usr/bin/env python3
"""루프백 OpenAI 호환 채팅 서버.

예행 연습이 광장 실제 AI 전송 대역으로 쓴다. 인증 키는 환경 변수에서 읽고
응답, 로그, 표준 출력에 넣지 않는다.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import signal
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

FAULTS = ("none", "wrong-tool", "delay", "http-500", "truncated")
HOST = "127.0.0.1"
KEY_ENV = "OMNIROUTE_API_KEY"
PATHS = {"/v1/chat/completions", "/chat/completions"}
TRUNCATED = b'{"choices":[{"message":{"tool_calls":['
SERVER_ERROR = b'{"error":"server_error"}'
UNAUTHORIZED = b'{"error":"unauthorized"}'
MAX_BODY = 1024 * 1024
NOTICE = "실제 AI: 재현 보장 없음"
TIMEOUT_KO = "요청 시간이 초과됐다. 서버 상태와 전송 계층의 시간 제한 설정을 확인한다."
HTTP500_KO = "2회 시도 후 서버 오류가 발생했다(HTTP 500). 서버 상태를 확인한다."
JSON_KO = "서버 응답을 JSON으로 읽을 수 없다. 서버 응답 본문의 JSON 형식과 인코딩을 확인한다."
WRONG_TOOL_KO = "실제 AI 제안이 이 단계의 도구 또는 인수와 맞지 않는다"
STEP_UNAVAILABLE_KO = "실제 AI 응답을 받을 수 없다"
LIVE_SETTING_KO = "실제 AI 설정을 사용할 수 없다."
ROUTE_MISSING_KO = "요청한 경로가 없다."
PROBE_REQUEST = {
    "messages": [{"role": "system", "content": "plaza rehearsal"}],
    "tools": [{
        "type": "function",
        "function": {
            "name": "memory_write",
            "parameters": {
                "type": "object",
                "properties": {"key": {"type": "string", "enum": ["profile-0"]}},
                "required": ["key"],
                "additionalProperties": False,
            },
        },
    }],
    "tool_choice": {"type": "function", "function": {"name": "memory_write"}},
}
OWNERS = (("owner-A", "openai"), ("owner-B", "anthropic"), ("owner-C", "mcp"))


def completion_bytes(name: str, arguments: dict, seed: int) -> bytes:
    payload = {
        "id": f"rehearsal-{seed}",
        "object": "chat.completion",
        "choices": [{
            "finish_reason": "tool_calls",
            "index": 0,
            "message": {
                "content": "",
                "role": "assistant",
                "tool_calls": [{
                    "id": "rehearsal-call",
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps(
                            arguments, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                        ),
                    },
                }],
            },
        }],
    }
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def planned_call(request: object) -> tuple[str, dict]:
    name = "tool"
    arguments: dict = {}
    if not isinstance(request, dict):
        return name, arguments
    tools = request.get("tools")
    if not isinstance(tools, list) or not tools or not isinstance(tools[0], dict):
        return name, arguments
    function = tools[0].get("function")
    if not isinstance(function, dict):
        return name, arguments
    raw_name = function.get("name")
    if isinstance(raw_name, str) and raw_name:
        name = raw_name
    parameters = function.get("parameters")
    properties = parameters.get("properties") if isinstance(parameters, dict) else None
    if isinstance(properties, dict):
        for field, schema in properties.items():
            if not isinstance(schema, dict):
                continue
            enum = schema.get("enum")
            if isinstance(enum, list) and enum:
                arguments[field] = enum[0]
    return name, arguments


def _scrub(name: str, arguments: dict, key: str) -> tuple[str, dict]:
    if not key:
        return name, arguments
    if key in name:
        name = "not_stage_tool"
    kept = {}
    for field, value in arguments.items():
        if key in field:
            continue
        if isinstance(value, str) and key in value:
            continue
        kept[field] = value
    return name, kept


def response_for(fault: str, request: object, seed: int, key: str = "") -> tuple[int, bytes]:
    if fault == "http-500":
        return 500, SERVER_ERROR
    if fault == "truncated":
        return 200, TRUNCATED
    if fault not in {"none", "wrong-tool", "delay"}:
        raise ValueError(fault)
    name, arguments = planned_call(request)
    if fault == "wrong-tool":
        name, arguments = "not_stage_tool", {}
    name, arguments = _scrub(name, arguments, key)
    body = completion_bytes(name, arguments, seed)
    if key and key.encode("utf-8") in body:
        body = completion_bytes("not_stage_tool", {}, seed)
    return 200, body


def _contains(blob: bytes, key: str) -> int:
    if not key:
        return 0
    return blob.count(key.encode("utf-8"))


def _loopback(url: str) -> bool:
    parts = urlsplit(url)
    host = parts.hostname
    return (
        parts.scheme == "http"
        and host in {"127.0.0.1", "localhost", "::1"}
        and parts.username is None
        and parts.password is None
    )


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        self.request.settimeout(30)

    def log_message(self, format, *args):
        return

    def _send(self, status: int, body: bytes) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return

    def _authorized(self) -> bool:
        expected = self.server.key
        header = self.headers.get("Authorization") or ""
        prefix = "Bearer "
        if not expected or not header.startswith(prefix):
            return False
        token = header[len(prefix):]
        if len(token) != len(expected):
            return False
        return hmac.compare_digest(token, expected)

    def do_POST(self):
        if self.path not in PATHS:
            self._send(404, b'{"error":"not_found"}')
            return
        if not self._authorized():
            self._send(401, UNAUTHORIZED)
            return
        length = self.headers.get("Content-Length")
        if length is None or not length.isdecimal() or int(length) > MAX_BODY:
            self._send(400, b'{"error":"invalid_body_length"}')
            return
        raw = self.rfile.read(int(length))
        if self.server.fault == "delay" and self.server.delay > 0:
            threading.Event().wait(self.server.delay)
        try:
            request = json.loads(raw) if raw else {}
        except (ValueError, UnicodeError):
            request = {}
        status, body = response_for(self.server.fault, request, self.server.seed, self.server.key)
        self._send(status, body)

    def do_GET(self):
        self._send(405, b'{"error":"method_not_allowed"}')


class Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, port: int, fault: str, delay: float, seed: int, key: str):
        self.fault = fault
        self.delay = delay
        self.seed = seed
        self.key = key
        super().__init__((HOST, port), Handler)


def serve(fault: str, port: int, delay: float, seed: int) -> int:
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        print("실제 AI 환경 설정을 사용할 수 없다.", file=sys.stderr)
        return 3
    server = Server(port, fault, delay, seed, key)
    print(f"ready {HOST} {server.server_address[1]}", flush=True)

    def stop(signum, frame):
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


def _post(url: str, key: str, timeout: float) -> tuple[int, bytes, bool]:
    data = json.dumps(PROBE_REQUEST, ensure_ascii=False).encode("utf-8")
    request = Request(
        url, data=data, method="POST",
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, response.read(), False
    except HTTPError as error:
        body = error.read()
        error.close()
        return error.code, body, False
    except TimeoutError:
        return 0, b"", True
    except URLError as error:
        timed_out = isinstance(error.reason, TimeoutError)
        return 0, b"", timed_out


def probe(url: str, fault: str, timeout: float, attempts: int, recover_timeout: float) -> dict:
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        print("실제 AI 환경 설정을 사용할 수 없다.", file=sys.stderr)
        return {"matched": False, "error_ko": "실제 AI 환경 설정을 사용할 수 없다."}
    if key in url or not _loopback(url):
        print("probe 주소는 루프백이어야 한다.", file=sys.stderr)
        return {"matched": False, "error_ko": "probe 주소는 루프백이어야 한다."}
    target = url.rstrip("/") + "/chat/completions"
    statuses: list[int] = []
    body = b""
    timed_out = False
    for _ in range(attempts):
        status, body, timed_out = _post(target, key, timeout)
        statuses.append(status)
        if timed_out or status < 500 or status > 599:
            break
    tool_name = ""
    json_ok = False
    parsed = None
    if body:
        try:
            parsed = json.loads(body)
            json_ok = True
        except (ValueError, UnicodeError):
            parsed = None
    if isinstance(parsed, dict):
        choices = parsed.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            message = choices[0].get("message")
            calls = message.get("tool_calls") if isinstance(message, dict) else None
            if isinstance(calls, list) and calls and isinstance(calls[0], dict):
                function = calls[0].get("function")
                if isinstance(function, dict) and isinstance(function.get("name"), str):
                    tool_name = function["name"]
    recovered = None
    if fault == "delay" and timed_out and recover_timeout > timeout:
        recovered_status, recovered_body, recovered_timeout = _post(target, key, recover_timeout)
        recovered = recovered_status if not recovered_timeout else 0
        body_hits = _contains(body, key) + _contains(recovered_body, key)
    else:
        body_hits = _contains(body, key)
    if fault == "wrong-tool":
        error_ko = WRONG_TOOL_KO
        step_ko = WRONG_TOOL_KO
        matched = statuses == [200] and tool_name == "not_stage_tool" and json_ok
    elif fault == "delay":
        error_ko = TIMEOUT_KO
        step_ko = STEP_UNAVAILABLE_KO
        matched = timed_out and recovered == 200
    elif fault == "http-500":
        error_ko = HTTP500_KO
        step_ko = STEP_UNAVAILABLE_KO
        matched = statuses == [500, 500] and body == SERVER_ERROR
    elif fault == "truncated":
        error_ko = JSON_KO
        step_ko = STEP_UNAVAILABLE_KO
        matched = statuses == [200] and body == TRUNCATED and not json_ok
    else:
        error_ko = ""
        step_ko = ""
        matched = statuses == [200] and tool_name == "memory_write" and json_ok
    public_tool = "" if key and key in tool_name else tool_name
    return {
        "fault": fault,
        "http": [status for status in statuses if status],
        "timed_out": timed_out,
        "recovered_http": recovered,
        "json_ok": json_ok,
        "tool_name": public_tool,
        "error_ko": error_ko,
        "step_ko": step_ko,
        "contract_continues": True,
        "matched": matched and body_hits == 0,
        "key_hits": body_hits,
    }


def _request(base: str, method: str, path: str, payload, timeout: float):
    url = base.rstrip("/") + path
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, method=method, headers=headers)
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except HTTPError as error:
        body = error.read()
        error.close()
        return error.code, body
    except (TimeoutError, URLError, OSError):
        return 0, b""


def _walk(base: str, call, result: dict) -> None:
    for owner, adapter in OWNERS:
        status, parsed = call("POST", "/plaza/api/attach", {"owner": owner, "adapter": adapter})
        if status != 200 or not isinstance(parsed, dict) or parsed.get("owner") != owner:
            result["error_ko"] = "어댑터를 꽂지 못했다."
            result["walk_failed"] = True
            return
    for _ in range(48):
        status, parsed = call("GET", "/plaza/api/state?mode=details", None)
        if status != 200 or not isinstance(parsed, dict):
            result["error_ko"] = "실행 상태를 읽지 못했다."
            result["walk_failed"] = True
            return
        steps = parsed.get("steps")
        if isinstance(steps, list):
            result["step_total"] = len(steps)
        if parsed.get("done") is True:
            result["continued"] = result["steps_done"] == result["step_total"]
            if not result["continued"]:
                result["error_ko"] = "완료 상태의 단계 수가 단계 목록과 다르다."
                result["walk_failed"] = True
            return
        current = next(
            (item for item in steps or [] if isinstance(item, dict) and item.get("n") == parsed.get("next")),
            None,
        )
        if not isinstance(current, dict):
            result["error_ko"] = "다음 단계를 찾지 못했다."
            result["walk_failed"] = True
            return
        owner = current.get("confirm_by")
        if owner:
            result["waiting_confirm"] += 1
            status, parsed = call("POST", "/plaza/api/confirm", {"owner": owner})
        else:
            status, parsed = call("POST", "/plaza/api/advance", {})
        if status != 200 or not isinstance(parsed, dict):
            result["error_ko"] = "단계 진행 응답을 읽지 못했다."
            result["walk_failed"] = True
            return
        if parsed.get("ok") is False:
            reason = parsed.get("reason")
            result["error_ko"] = {
                "not_your_confirmation": "이 확인은 대기 중인 주인의 차례가 아니다.",
                "blocked": "세 주인이 꽂히기 전에는 실행이 막혀 있다.",
            }.get(reason, "단계 진행이 거부됐다.")
            result["walk_failed"] = True
            return
        for item in parsed.get("steps") or []:
            if not isinstance(item, dict):
                continue
            decision = item.get("decision")
            if decision == "allow":
                result["allow"] += 1
            elif decision == "deny":
                result["deny"] += 1
            result["steps_done"] += 1
    result["error_ko"] = "단계 한도에 도달했다."
    result["walk_failed"] = True


def harness_session(base: str, timeout: float) -> dict:
    key = os.environ.get(KEY_ENV, "").strip()
    if (key and key in base) or not _loopback(base):
        print("하네스 주소는 루프백이어야 한다.", file=sys.stderr)
        return {"contacted": False, "walk_failed": True, "error_ko": "하네스 주소는 루프백이어야 한다."}
    saved: list[tuple[bytes, bool]] = []

    def call(method: str, path: str, payload):
        status, raw = _request(base, method, path, payload, timeout)
        audit = path.startswith("/plaza/api/audit") or path.startswith("/plaza/api/export")
        saved.append((raw, audit))
        try:
            parsed = json.loads(raw)
        except (ValueError, UnicodeError):
            parsed = None
        return status, parsed

    result = {
        "contacted": False,
        "http": 0,
        "continued": False,
        "walk_failed": False,
        "allow": 0,
        "deny": 0,
        "waiting_confirm": 0,
        "steps_done": 0,
        "step_total": None,
        "error_ko": "",
        "notice": NOTICE,
        "assistant_mode": None,
        "live_enabled": None,
        "model_set": False,
        "audit_source": "없음",
        "response_hits": 0,
        "audit_hits": 0,
    }
    status, parsed = call("POST", "/plaza/api/run", {"assistant_mode": "live"})
    result["http"] = status
    result["contacted"] = status != 0
    if status == 404:
        result["error_ko"] = ROUTE_MISSING_KO
        result["audit_source"] = "기동 시 초기 상태"
    elif status == 409:
        result["error_ko"] = LIVE_SETTING_KO
        result["walk_failed"] = True
        result["audit_source"] = "기동 시 초기 상태"
    elif status != 200 or not isinstance(parsed, dict):
        result["error_ko"] = "하네스 실행 시작 응답을 읽지 못했다."
        result["walk_failed"] = True
    else:
        result["assistant_mode"] = parsed.get("assistant_mode")
        live = parsed.get("live_ai") if isinstance(parsed.get("live_ai"), dict) else {}
        result["live_enabled"] = live.get("enabled")
        model = live.get("model")
        result["model_set"] = bool(model) and not (key and isinstance(model, str) and key in model)
        if parsed.get("assistant_mode") != "live":
            result["error_ko"] = "실행 모드가 live로 남아 있지 않다."
            result["walk_failed"] = True
        else:
            result["audit_source"] = "live 실행"
            _walk(base, call, result)
    if result["audit_source"] != "live 실행":
        state_status, state = call("GET", "/plaza/api/state", None)
        if state_status == 200 and isinstance(state, dict) and isinstance(state.get("steps"), list):
            result["step_total"] = len(state["steps"])
    for path in ("/plaza/api/audit", "/plaza/api/export"):
        call("GET", path, None)
    for raw, audit in saved:
        hits = _contains(raw, key)
        if audit:
            result["audit_hits"] += hits
        else:
            result["response_hits"] += hits
    return result


def _cell(value) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "/").replace("\n", " ")


def render_report(probe: dict, harness: dict, pin_status: str, pin_text: str) -> tuple[str, int]:
    key = os.environ.get(KEY_ENV, "").strip()
    response_hits = int(probe.get("key_hits") or 0) + int(harness.get("response_hits") or 0)
    audit_hits = int(harness.get("audit_hits") or 0)
    if pin_status == "ok":
        pin_value = pin_text.strip() or "일치"
    elif pin_status == "fail":
        pin_value = pin_text.strip() or "불일치"
    else:
        pin_value = "생략"
    if key and key in pin_value:
        pin_value = "핀 출력에 키 문자열이 있어 본문을 생략한다."
        response_hits += 1
    continued = "예" if harness.get("continued") else "아니오"
    contract = "예" if probe.get("contract_continues") else "아니오"
    rows = [
        ("구간", "실제 AI"),
        ("안내", harness.get("notice") or NOTICE),
        ("오류 모드", probe.get("fault") or ""),
        ("관측 HTTP", ",".join(str(item) for item in probe.get("http") or []) or ("시간 초과" if probe.get("timed_out") else "")),
        ("복구 HTTP", "" if probe.get("recovered_http") is None else str(probe.get("recovered_http"))),
        ("한국어 오류", probe.get("error_ko") or "없음"),
        ("단계 사유 문구", probe.get("step_ko") or "없음"),
        ("계약상 단계 계속", contract),
        ("하네스 HTTP", str(harness.get("http") or 0)),
        ("하네스 한국어 오류", harness.get("error_ko") or "없음"),
        ("이번 실행의 단계 진행", continued),
        ("현재 단계 수", "" if harness.get("step_total") is None else str(harness.get("step_total"))),
        ("허용", str(harness.get("allow") or 0)),
        ("확인 대기", str(harness.get("waiting_confirm") or 0)),
        ("거부", str(harness.get("deny") or 0)),
        ("응답 키 문자열", str(response_hits)),
        ("감사 키 문자열", str(audit_hits)),
        ("감사 출처", harness.get("audit_source") or "없음"),
        ("assistant_mode", "" if harness.get("assistant_mode") is None else str(harness.get("assistant_mode"))),
        ("live_ai.enabled", "" if harness.get("live_enabled") is None else str(harness.get("live_enabled"))),
        ("live_ai.model", "설정됨" if harness.get("model_set") else "없음"),
    ]
    lines = ["| 항목 | 값 |", "| --- | --- |"]
    lines.extend(f"| {_cell(name)} | {_cell(value)} |" for name, value in rows)
    live = "\n".join(lines)
    pin_section = "\n".join(["", "## 재현 모드 핀", pin_value, ""])
    text = live + "\n" + pin_section
    if key and key in text:
        text = "출력에서 키 문자열을 제외하지 못했다.\n응답 키 문자열: 1\n"
        response_hits += 1
    ok = (
        response_hits == 0
        and audit_hits == 0
        and probe.get("matched") is True
        and harness.get("contacted") is True
        and not harness.get("walk_failed")
        and pin_status != "fail"
    )
    return text, 0 if ok else 1


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("JSON 객체여야 한다.")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="루프백 OpenAI 호환 채팅 서버")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--fault", default="none", choices=FAULTS)
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--probe-url")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--attempts", type=int, default=0)
    parser.add_argument("--recover-timeout", type=float, default=0.0)
    parser.add_argument("--harness-url")
    parser.add_argument("--harness-timeout", type=float, default=120.0)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--probe-json")
    parser.add_argument("--harness-json")
    parser.add_argument("--pin-status", default="skip", choices=("skip", "ok", "fail"))
    parser.add_argument("--pin-file")
    args = parser.parse_args(argv)
    if args.list:
        print("faults:")
        print("\n".join(FAULTS))
        return 0
    modes = sum(bool(item) for item in (args.probe_url, args.harness_url, args.report))
    if modes > 1:
        parser.error("probe, harness, report 중 하나만 지정한다.")
    if args.probe_url:
        attempts = args.attempts or (2 if args.fault == "http-500" else 1)
        document = probe(args.probe_url, args.fault, args.timeout, attempts, args.recover_timeout)
        print(json.dumps(document, ensure_ascii=False, sort_keys=True))
        return 0 if document.get("matched") else 1
    if args.harness_url:
        document = harness_session(args.harness_url, args.harness_timeout)
        print(json.dumps(document, ensure_ascii=False, sort_keys=True))
        return 0 if document.get("contacted") and not document.get("walk_failed") else 1
    if args.report:
        if not args.probe_json or not args.harness_json:
            parser.error("report에는 probe-json과 harness-json이 필요하다.")
        pin_text = ""
        if args.pin_file:
            pin_text = open(args.pin_file, encoding="utf-8").read()
        text, code = render_report(
            _load_json(args.probe_json), _load_json(args.harness_json), args.pin_status, pin_text,
        )
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
        return code
    if args.delay < 0 or args.seed < 0 or args.port < 0:
        parser.error("delay, seed, port는 0 이상이어야 한다.")
    return serve(args.fault, args.port, args.delay, args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
