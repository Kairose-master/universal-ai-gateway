"""빌더의 인증된 MCP 도구와 세션 격리를 점검한다."""

import argparse
import json
import logging
import os
import sys
from uuid import uuid4

import httpx

from deploy.endpoint_check import allows_base_transport, media_type, parse_base

PROTOCOL = "2025-03-26"
ACCEPT = "application/json, text/event-stream"
CALENDAR = "gw.calendar.read"
INBOX = "gw.mesh.message.inbox"
ACK = "gw.mesh.message.ack"
SEND = "gw.mesh.message.send"
# 빌더 런타임을 불러오지 않고 공식 도구 목록을 확인한다.
TOOL_NAMES = {
    CALENDAR, "gw.calendar.availability", "gw.calendar.create",
    "gw.memory.read", "gw.memory.write", "gw.memory.quarantine", "gw.memory.revoke",
    "gw.payment.quote", "gw.payment.create", "gw.message.send",
    "gw.doc.merge_section", "gw.browser.act", "gw.plan.propose", INBOX, ACK, SEND,
}
REASONS = {
    "ok", "duplicate", "already_acked", "no_write_down", "no_read_up", "bad_recipient",
    "not_assistant", "not_found", "replay", "args_not_in_plan", "authentication_failed",
    "invalid_tool_input", "unknown_message", "bad_request",
}


class ProbeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "명령 인자가 올바르지 않다. --help를 확인한다.\n")


def obj(value):
    return value if isinstance(value, dict) else {}


def rpc_result(response, request_id):
    if media_type(response) == "text/event-stream":
        replies = (
            json.loads(line[5:]) for line in response.iter_lines()
            if line.startswith("data:") and line[5:].strip()
        )
    else:
        replies = (json.loads(response.read()),)
    for reply in replies:
        if obj(reply).get("jsonrpc") == "2.0" and reply.get("id") == request_id:
            return obj(reply.get("result"))
    return {}


class Probe:
    def __init__(self, client, alias):
        self.client = client
        self.alias = alias
        self.checks = []
        self.sessions = []

    def name(self, tool):
        return tool.replace(".", "_") if self.alias else tool

    def record(self, name, expected, status, reason, ok):
        self.checks.append(dict(name=name, expected=expected, status=status, reason_code=reason, ok=ok))

    def rpc(self, method, params, session=None):
        request = {"jsonrpc": "2.0", "method": method, "params": params}
        notify = method == "notifications/initialized"
        if not notify:
            request["id"] = 1
        status = None
        headers = session or {}
        try:
            with self.client.stream("POST", "/mcp", headers=headers, json=request) as response:
                status = response.status_code
                if method == "initialize" and (session_id := response.headers.get("Mcp-Session-Id")):
                    headers = {"Mcp-Session-Id": session_id}
                    self.sessions.append(headers)
                if status == 200 and not notify:
                    return status, rpc_result(response, request["id"]), headers, None
                return status, {}, headers, "authentication_failed" if status == 401 else None
        except (httpx.HTTPError, UnicodeError):
            return status, {}, headers, "transport_error"
        except (ValueError, RecursionError):
            return status, {}, headers, "invalid_response"

    def open_session(self, label):
        status, result, session, reason = self.rpc("initialize", {
            "protocolVersion": PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "builder-tool-probe", "version": "1"},
        })
        version = result.get("protocolVersion")
        ok = status == 200 and bool(session) and isinstance(version, str) and bool(version)
        self.record(f"{label}.initialize", "200, MCP 세션과 프로토콜 버전", status, reason, ok)
        if not ok:
            return None
        session["MCP-Protocol-Version"] = version
        status, _, _, reason = self.rpc("notifications/initialized", {}, session)
        self.record(f"{label}.notifications/initialized", "202", status, reason, status == 202)
        return session if status == 202 else None

    def list_tools(self, session):
        status, result, _, reason = self.rpc("tools/list", {}, session)
        tools = result.get("tools")
        expected = {self.name(tool) for tool in TOOL_NAMES}
        ok = (status == 200 and isinstance(tools, list) and len(tools) == 16
              and all(isinstance(obj(tool).get("name"), str) for tool in tools)
              and {tool["name"] for tool in tools} == expected and not result.get("nextCursor"))
        self.record("tools/list", "200, 공식 도구 13개와 메시징 도구 3개", status, reason, ok)

    def call(self, session, tool, arguments):
        status, result, _, reason = self.rpc(
            "tools/call", {"name": self.name(tool), "arguments": arguments}, session,
        )
        payload = obj(result.get("structuredContent"))
        tool_status = payload.get("http_status") if payload and tool != CALENDAR else status
        code = payload.get("reason_code", payload.get("error"))
        if isinstance(code, str) and code in REASONS:
            reason = code
        elif code is not None:
            reason = "unknown_reason"
        if type(tool_status) is not int or not 100 <= tool_status <= 599:
            tool_status = None
        return tool_status, reason, payload

    def check_call(self, session, name, tool, arguments, expected_status, *reasons):
        status, reason, _ = self.call(session, tool, arguments)
        self.record(name, f"{expected_status} {' / '.join(reasons)}",
                    status, reason, status == expected_status and reason in reasons)

    def calendar_read(self, session):
        # 인증된 오너의 달력을 찾는다. 다른 오너 달력의 정상 거부만 건너뛴다.
        for suffix in ("A", "B", "C"):
            status, reason, _ = self.call(session, CALENDAR, {
                "args": {"owner": f"owner-{suffix}", "slot": "s1"},
                "idempotency_key": f"probe-read-{suffix.lower()}",
            })
            if (status, reason) != (200, "no_read_up"):
                break
        ok = (status, reason) == (200, "ok")
        self.record(CALENDAR, "200 ok", status, reason, ok)
        return suffix if ok else None

    def inbox(self, session):
        status, reason, payload = self.call(session, INBOX, {})
        messages = payload.get("messages")
        first = obj(messages[0]) if isinstance(messages, list) and messages else {}
        msg_id = first.get("msg_id")
        valid = isinstance(messages, list) and (not messages or (
            isinstance(msg_id, str) and bool(msg_id)
            and isinstance(obj(first.get("text")).get("untrusted_content"), str)
        ))
        ok = (status, reason) == (200, "ok") and valid
        self.record(INBOX, "200 ok, 받은 메시지 목록", status, reason, ok)
        if ok and msg_id:
            args = {"msg_id": msg_id, "intent_id": f"probe-ack-{uuid4().hex}"}
            self.check_call(session, ACK, ACK, args, 200, "ok")
            self.check_call(session, f"{ACK}.repeat", ACK, args, 200, "duplicate", "already_acked")

    def run(self):
        try:
            calendar = self.open_session("calendar")
            if calendar is None:
                return
            self.list_tools(calendar)
            owner = self.calendar_read(calendar)
            if owner:
                recipient = "assistant-B" if owner == "A" else "assistant-A"
                send = {"to": recipient, "thread": "probe", "text": "빌더 재배포 점검",
                        "intent_id": f"probe-send-{uuid4().hex}"}
                self.check_call(calendar, f"{SEND}.tainted", SEND, send, 403, "no_write_down")
            inbox = self.open_session("inbox")
            if inbox is not None:
                self.inbox(inbox)
            if owner and (sender := self.open_session("send")) is not None:
                self.check_call(sender, SEND, SEND, send, 200, "ok")
        finally:
            for number, session in enumerate(self.sessions, 1):
                status, reason = None, None
                try:
                    status = self.client.delete("/mcp", headers=session).status_code
                except (httpx.HTTPError, ValueError):
                    reason = "transport_error"
                self.record(f"session.{number}.delete", "200", status, reason, status == 200)


def main():
    parser = ProbeParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--alias", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    token = os.environ.get("BUILDER_PROBE_TOKEN")
    if not token:
        print("BUILDER_PROBE_TOKEN 환경 변수가 필요하다.", file=sys.stderr)
        return 2
    try:
        base = parse_base(args.base)
        authorization = b"Bearer " + token.encode("ascii")
    except (httpx.InvalidURL, ValueError):
        print("주소 또는 인증 설정이 올바르지 않다.", file=sys.stderr)
        return 2
    if not allows_base_transport(base):
        print("루프백 이외의 주소는 HTTPS가 필요하다.", file=sys.stderr)
        return 2

    logging.disable(logging.CRITICAL)
    with httpx.Client(base_url=base, trust_env=False, follow_redirects=False, timeout=10,
                      headers={"Authorization": authorization, "Accept": ACCEPT,
                               "MCP-Protocol-Version": PROTOCOL}) as client:
        probe = Probe(client, args.alias)
        probe.run()
    passed = sum(check["ok"] for check in probe.checks)
    failed = len(probe.checks) - passed
    if args.json:
        print(json.dumps({"ok": not failed, "checks": probe.checks,
                          "summary": {"passed": passed, "failed": failed}}, ensure_ascii=False))
    else:
        for check in probe.checks:
            verdict = "PASS" if check["ok"] else "FAIL"
            print(f"{verdict} {check['name']} | 기대 {check['expected']} | "
                  f"실제 {check['status']} {check['reason_code'] or '-'}")
        print(f"통과 {passed}, 실패 {failed}")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
