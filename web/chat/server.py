"""채팅 화면용 로컬 HTTP 서버.

표준 라이브러리만 쓴다. 127.0.0.1에만 연다.
공식 시나리오 조회는 `view.screen_json`이고, 새 대화는 이 프로세스 메모리에만 둔다.
"""

from __future__ import annotations

import errno
import json
import os
import subprocess
import sys
import threading
from html import escape
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import assistants
import display
import live
import view
from assistants import WORKFLOWS
# `live` puts the gateway package on sys.path.
from gateway.host_check import (
    CHAT_ALLOWED_HOSTS_ENV,
    INVALID_HOST_BODY,
    allowed_hosts,
    host_allowed,
    listen_port,
)

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
REPO = ROOT.parents[1]
MESH = ROOT.parent / "mesh"
MESH_STATIC = MESH / "static"
MESH_STATE_PATHS = {"/api/mesh/state", "/api/state"}
MESH_LIVE_PATHS = {"/api/live-state", "/api/mesh/live-state"}
MESH_ASSET_ALIASES = {"/memory_map.css", "/memory_map.js"}
MESH_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)
CHAT_CSP = (
    "default-src 'self'; style-src 'self'; font-src 'self'; script-src 'self'; "
    "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'"
)
TRACES = REPO / "demo" / "traces"
RUNNER = REPO / "demo" / "run_scenarios.py"
MAX_BODY = 8192
HOST = "127.0.0.1"

_MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}

# Extend the sidebar and message hooks while serving the existing read-only asset.
_ASSISTANT_SWITCH_JS = b"""
(() => {
  let selectedAssistant;
  renderAssistants = (rows) => {
    selectedAssistant ??= rows[0]?.id;
    state.assistantId = selectedAssistant;
    els.assistantList.replaceChildren();
    for (const row of rows) {
      const li = document.createElement("li");
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "radio";
      input.name = "connected-assistant";
      input.value = row.id;
      input.checked = row.id === selectedAssistant;
      input.addEventListener("change", () => {
        if (!input.checked) return;
        selectedAssistant = input.value;
        state.assistantId = selectedAssistant;
        refreshExampleMeta();
      });
      label.append(input, " " + row.id);
      const role = document.createElement("span");
      role.className = "role";
      role.textContent = row.role;
      li.append(label, role);
      els.assistantList.append(li);
    }
  };
  const send = sendJSON;
  sendJSON = (url, payload) => send(url, url === "/api/messages"
    ? { ...payload, assistant_id: selectedAssistant }
    : payload);
})();
"""

_examples_lock = threading.Lock()
_examples: dict[str, dict] = {}
_example_seq = 0


_workflow_lock = threading.Lock()
_workflow_roots: dict[str, dict] | None = None



def _record_for_message(message: dict) -> dict | None:
    audit = (message.get("cursor") or {}).get("audit") or []
    return audit[-1] if audit else None


def _node_hint(record: dict | None) -> dict | None:
    """표시용 힌트. API를 바꾸지 않고, 기록에 이미 있는 이름만 쓴다."""
    if not record:
        return None
    for key in ("name", "label", "node_name"):
        if display.visible_part(record.get(key)):
            return {key: record[key]}
    return None


def _polish_messages(screen: dict) -> None:
    """화면에 나가는 호출 줄만 고친다. 커밋된 트레이스 파일은 그대로 둔다."""
    for message in screen.get("messages") or []:
        text = message.get("text")
        if not isinstance(text, str):
            continue
        message["text"] = display.sanitize_call_text(text, _node_hint(_record_for_message(message)))



def _runner_env() -> dict[str, str]:
    """실행기 임시 디렉터리를 홈 캐시에 둔다. `/tmp`는 다른 사용자 쓰기가 열려 `_check_trusted_file`이 거절한다."""
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    cache = Path.home() / ".cache" / "kakao-chat-runner"
    try:
        cache.mkdir(parents=True, mode=0o700, exist_ok=True)
        cache.chmod(0o700)
        env["TMPDIR"] = str(cache)
    except OSError:
        pass
    return env


def runner_results() -> dict[str, dict]:
    """`demo/run_scenarios.py --json`을 한 번 실행해 W1~W3 결과 해시와 루트를 읽는다."""
    global _workflow_roots
    with _workflow_lock:
        if _workflow_roots is None:
            out = subprocess.run(
                [sys.executable, str(RUNNER), "--json"],
                cwd=REPO, check=True, capture_output=True, timeout=120,
                env=_runner_env(),
            ).stdout
            data = json.loads(out)
            if not data.get("pass"):
                raise RuntimeError("workflow runner did not pass")
            _workflow_roots = {row["scenario"]: row for row in data["scenarios"]}
        return _workflow_roots


def roots_for(scenario: str, run_root: str) -> list[dict]:
    """화면에 보이는 루트 목록. 첫 줄은 항상 실행기 `audit_root`다.

    W2만 결제 흐름 루트(`flow_audit_root`)가 `audit_root`와 달라 둘째 줄로 붙는다.
    """
    if scenario not in WORKFLOWS:
        return [{"key": "audit_root", "label": "audit_root", "value": run_root}]
    result = runner_results()[scenario]
    rows = [{"key": "audit_root", "label": "audit_root", "value": result["audit_root"]}]
    flow = result.get("flow_audit_root")
    if flow and flow != result["audit_root"]:
        rows.append({"key": "flow_audit_root", "label": "결제 흐름 루트", "value": flow})
    return rows


def workflow_screen(scenario: str) -> dict:
    """커밋된 재생 트레이스를 읽고 실행기 결과와 맞는지 확인한 뒤 루트를 붙인다."""
    screen = json.loads((TRACES / f"{scenario.lower()}.json").read_text(encoding="utf-8"))
    result = runner_results()[scenario]
    if screen["trace"]["result_hash"] != result["result_hash"]:
        raise RuntimeError(f"{scenario} trace result_hash differs from runner")
    if screen["run"]["audit_root"] not in (result["audit_root"], result.get("flow_audit_root")):
        raise RuntimeError(f"{scenario} trace audit_root differs from runner")
    screen["roots"] = roots_for(scenario, screen["run"]["audit_root"])
    _polish_messages(screen)
    return screen


def workflow_catalog() -> list[dict]:
    items = []
    for scenario in WORKFLOWS:
        screen = json.loads((TRACES / f"{scenario.lower()}.json").read_text(encoding="utf-8"))
        items.append({
            "id": scenario,
            "scenario": scenario,
            "title": screen["title"],
            "example": False,
            "source": "replay",
            "group": "workflow",
        })
    return items


def session_body(scenario: str) -> bytes:
    if scenario in WORKFLOWS:
        screen = workflow_screen(scenario)
    else:
        screen = json.loads(view.screen_json(scenario))
        screen["roots"] = roots_for(scenario, screen["run"]["audit_root"])
        _polish_messages(screen)
    return json.dumps(screen, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def reset_examples() -> None:
    global _example_seq
    with _examples_lock:
        _examples.clear()
        _example_seq = 0
    live.REGISTRY.reset()
    live.replace_transcript([])


def bootstrap() -> dict:
    with _examples_lock:
        extra = [dict(item) for item in _examples.values()]
    return {
        "seed": view.SEED_ONLY,
        "assistants": assistants.catalog(),
        "workflows": list(WORKFLOWS),
        "conversations": workflow_catalog() + view.catalog() + extra,
        "live": live_status(),
    }


def live_status() -> dict:
    """화면에 알리는 라이브 상태. 키와 URL은 넣지 않는다."""
    cfg = live.config()
    enabled = cfg.enabled and assistants.is_live(assistants.LIVE_ASSISTANT)
    return {"enabled": enabled, "model": cfg.model if enabled else None}


def create_example() -> dict:
    global _example_seq
    with _examples_lock:
        _example_seq += 1
        item = {
            "id": f"ex-{_example_seq}",
            "scenario": None,
            "title": "새 대화",
            "example": True,
            "source": "example",
        }
        _examples[item["id"]] = item
        return dict(item)


class UnknownConversation(KeyError):
    """요청한 대화가 등록되어 있지 않다."""


def post_message(
    conversation_id: str, text: str, assistant_id: object = assistants.DEFAULT_ASSISTANT
) -> dict:
    official = conversation_id in view.SCENARIOS or conversation_id in WORKFLOWS
    with _examples_lock:
        known = conversation_id in _examples
    if not official and not known:
        raise UnknownConversation(conversation_id)
    adapter = assistants.adapter_for(assistant_id)
    live_on = live_status()["enabled"]
    fallback = None
    result = None
    if known and adapter.call_live is not None:
        result = adapter.call_live(conversation_id, text)
        if not isinstance(result, dict):
            result = {}
        if result.get("live") is True:
            return _live_reply(conversation_id, assistant_id, text, result)
        fallback = result.get("fallback")
        if fallback not in live.FALLBACK_CODES:
            fallback = live.LLM_UNAVAILABLE
    turn = adapter.call_tool(text)
    reply_text = turn["text"]
    if official and live_on:
        reply_text += "\n" + OFFICIAL_LIVE_NOTE
    reply = {
        "example": True,
        "conversation_id": conversation_id,
        "assistant_id": assistant_id,
        "user": {"role": "user", "example": True, "text": text},
        "assistant": {
            "role": "assistant",
            "example": True,
            "text": reply_text,
            "open_scenario": turn["open_scenario"],
        },
    }
    if fallback is not None:
        reply["fallback"] = fallback
        if "live_ai_attempts" in result:
            reply["assistant"]["live_ai_attempts"] = result["live_ai_attempts"]
        # 게이트웨이 도중 실패면 이미 지나간 판정을 함께 돌려준다(감사에 남아 있다).
        if result.get("gateway"):
            reply["gateway"] = result["gateway"]
        if result.get("panel"):
            reply["panel"] = result["panel"]
            reply["lattice"] = view.lattice()
    return reply


OFFICIAL_LIVE_NOTE = "실제 비서는 '새 대화'에서 사용합니다."


def _live_reply(conversation_id: str, assistant_id: str, text: str, result: dict) -> dict:
    return {
        "example": False,
        "live": True,
        "conversation_id": conversation_id,
        "assistant_id": assistant_id,
        "user": {"role": "user", "example": False, "text": text},
        "assistant": {
            "role": "assistant",
            "example": False,
            "live": True,
            "text": result["text"],
            "open_scenario": None,
            "live_ai_attempts": result["live_ai_attempts"],
        },
        "gateway": result["gateway"],
        "panel": result["panel"],
        "lattice": view.lattice(),
    }


def _mesh_route(path: str) -> bool:
    return (
        path.startswith("/mesh/")
        or path in MESH_STATE_PATHS
        or path in MESH_LIVE_PATHS
        or path in MESH_ASSET_ALIASES
    )


class ChatServer(ThreadingHTTPServer):
    _relay = None
    check_mode = False

    def __init__(self, address, handler):
        self._relay_lock = threading.Lock()
        super().__init__(address, handler)

    def relay(self):
        raw = os.environ.get("MESH_BUNDLE", "").strip()
        if not raw:
            return None
        with self._relay_lock:
            try:
                bundle = Path(raw).resolve()
                if self._relay is not None and self._relay.bundle == bundle:
                    return self._relay
                poller = live.RelayPoller(bundle)
                poller.poll_once()
            except (OSError, ValueError, KeyError, TypeError):
                return None
            if self._relay is not None:
                self._relay.stop()
            poller.start()
            self._relay = poller
            return poller

    def relay_status(self):
        poller = self.relay()
        return poller.relay_status() if poller is not None else {"relay_errors": [], "recovered": []}

    def server_close(self):
        super().server_close()
        with self._relay_lock:
            if self._relay is not None:
                self._relay.stop()
                self._relay = None


def _mesh_state_file() -> Path:
    configured = os.environ.get("GATEWAY_MESH_STATE")
    if configured is not None:
        return Path(configured)
    fixtures = MESH / "fixtures"
    m2 = fixtures / "m2-state.json"
    return m2 if m2.is_file() else fixtures / "m1-state.json"


def m1_page() -> bytes:
    configured = os.environ.get("GATEWAY_MESH_STATE")
    source = Path(configured) if configured is not None else REPO / "mesh/fixtures/m1-state.sample.json"
    run = json.loads(source.read_bytes())
    if run["run_id"] != "m1" or not run["steps"]:
        raise ValueError("M1 run required")

    links = []
    cards = []
    seen = set()
    for row in run["steps"]:
        number = row["step"]
        if type(number) is not int or number < 1 or number in seen:
            raise ValueError("Invalid M1 step number")
        seen.add(number)
        target = f"step-{number}"
        title = escape(row["summary_ko"])
        decision = escape(row["decision"])
        reason = escape(row["reason_code"])
        current = ' aria-current="step"' if not links else ""
        links.append(
            f'<a href="#{target}"{current}><strong>{number}</strong><span>{title}</span></a>'
        )
        cards.append(
            f'<article id="{target}" tabindex="-1">'
            f'<h2>{number}. {title}</h2><p>{decision} · {reason}</p></article>'
        )
    template = (STATIC / "m1.html").read_text(encoding="utf-8")
    return template.replace("<!-- steps -->", "\n".join(links)).replace(
        "<!-- cards -->", "\n".join(cards)
    ).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        if not host_allowed(self.headers.get_all("Host") or [], self.server.allowed_hosts):
            self.close_connection = True
            self._bytes(INVALID_HOST_BODY, "application/json; charset=utf-8", 400)
            return False
        if self.command != "GET" and _mesh_route(urlparse(self.path).path):
            # Stop before dispatch and close if the client sent an unread request body.
            self.close_connection = True
            self._json({"error": "method not allowed"}, 405, mesh=True)
            return False
        return True

    def do_GET(self) -> None:  # noqa: N802
        request = urlparse(self.path)
        path = request.path
        if _mesh_route(path):
            self._serve_mesh(path)
            return
        if path == "/favicon.ico":
            self._bytes(b"", "image/x-icon", 204)
            return
        if path in ("/", "/index.html"):
            scenario = parse_qs(request.query, keep_blank_values=True).get("scenario", [""])[0]
            if scenario == "M1":
                try:
                    body = m1_page()
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    self._json({"error": "M1 run unavailable"}, 503)
                    return
                self._bytes(body, "text/html; charset=utf-8")
            else:
                page = (STATIC / "index.html").read_text(encoding="utf-8")
                banner = live.relay_banner(**self.server.relay_status())
                body = page.replace("<!-- relay-errors -->", banner).encode("utf-8")
                self._bytes(body, "text/html; charset=utf-8")
            return
        if path.startswith("/static/"):
            self._static(path[len("/static/"):])
            return
        if path == "/api/health":
            self._json({"ok": True})
            return
        if path == "/api/bootstrap":
            self._json({**bootstrap(), **self.server.relay_status()})
            return
        if path.startswith("/api/sessions/"):
            scenario = path.removeprefix("/api/sessions/")
            if scenario in view.SCENARIOS or scenario in WORKFLOWS:
                try:
                    body = session_body(scenario)
                except Exception as exc:
                    print(f"scenario {scenario} failed: {type(exc).__name__}", flush=True)
                    self._json({"error": "scenario run failed"}, 500)
                    return
                try:
                    screen = json.loads(body)
                    messages = screen.get("messages") if isinstance(screen, dict) else None
                    live.replace_transcript(messages if isinstance(messages, list) else [])
                except (json.JSONDecodeError, TypeError, ValueError):
                    pass
                self._bytes(body, "application/json; charset=utf-8")
                return
        if path == "/transcript.md":
            self._bytes(
                live.render_transcript(live.current_transcript()),
                "text/markdown; charset=utf-8",
            )
            return
        self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        length = int(self.headers.get("content-length") or "0")
        if length < 0 or length > MAX_BODY:
            self._json({"error": "body too large"}, 413)
            return
        raw = self.rfile.read(length) if length else b""
        if path == "/api/conversations":
            created = create_example()
            live.replace_transcript([])
            self._json(created, 201)
            return
        if path == "/api/messages":
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json({"error": "body must be JSON"}, 400)
                return
            if not isinstance(body, dict):
                self._json({"error": "body must be an object"}, 400)
                return
            conversation_id = body.get("conversation_id")
            text = body.get("text")
            if not isinstance(conversation_id, str) or not isinstance(text, str) or not text.strip():
                self._json({"error": "conversation_id and text are required"}, 400)
                return
            if len(text) > 4000:
                self._json({"error": "text is too long"}, 400)
                return
            try:
                assistant_id = body.get("assistant_id", assistants.DEFAULT_ASSISTANT)
                reply = post_message(conversation_id, text, assistant_id)
                rows = [
                    row for row in (reply.get("user"), reply.get("assistant"))
                    if isinstance(row, dict)
                ]
                if rows:
                    live.append_transcript(rows)
                self._json(reply)
            except assistants.UnknownAssistant:
                self._json({"error": "unknown assistant"}, 400)
            except UnknownConversation:
                self._json({"error": "unknown conversation"}, 404)
            return
        self._json({"error": "not found"}, 404)

    def log_message(self, fmt: str, *args) -> None:
        if not self.server.check_mode:
            print(f"{self.address_string()} {fmt % args}", flush=True)

    def _serve_mesh(self, path: str) -> None:
        if path in MESH_LIVE_PATHS:
            poller = self.server.relay()
            if poller is None:
                self._json({"error": "not found"}, 404, mesh=True)
                return
            status, body = poller.http_pair()
            self._bytes(body, "application/json; charset=utf-8", status, mesh=True)
            return
        try:
            if path in MESH_STATE_PATHS:
                candidate = _mesh_state_file()
                content_type = "application/json; charset=utf-8"
            else:
                rel = unquote(path.removeprefix("/mesh/") if path.startswith("/mesh/") else path[1:])
                candidate = (MESH_STATIC / (rel or "index.html")).resolve()
                if not candidate.is_relative_to(MESH_STATIC):
                    raise ValueError("Static path outside root")
                content_type = _MIME.get(candidate.suffix, "application/octet-stream")
            body = candidate.read_bytes()
        except (OSError, ValueError, RuntimeError):
            self._json({"error": "not found"}, 404, mesh=True)
            return
        self._bytes(body, content_type, mesh=True)

    def _static(self, rel: str) -> None:
        candidate = (STATIC / rel).resolve()
        root = STATIC.resolve()
        if not candidate.is_relative_to(root) or not candidate.is_file():
            self._json({"error": "not found"}, 404)
            return
        self._file(candidate, _MIME.get(candidate.suffix, "application/octet-stream"))

    def _file(self, path: Path, content_type: str) -> None:
        body = path.read_bytes()
        if path == STATIC / "app.js":
            body += _ASSISTANT_SWITCH_JS
        self._bytes(body, content_type)

    def _json(self, payload: dict, status: int = 200, *, mesh: bool = False) -> None:
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        content_type = "application/json; charset=utf-8"
        if mesh:
            self._bytes(body, content_type, status, mesh=True)
        else:
            self._bytes(body, content_type, status)

    def _bytes(self, body: bytes, content_type: str, status: int = 200, *, mesh: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", MESH_CSP if mesh else CHAT_CSP)
        if mesh and status == 405:
            self.send_header("Allow", "GET")
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


def make_server(port: int = 8766, host: str = HOST,
                allowed: frozenset[str] | None = None) -> ThreadingHTTPServer:
    if allowed is None:
        allowed = allowed_hosts(os.environ.get("CHAT_ALLOWED_HOSTS"), CHAT_ALLOWED_HOSTS_ENV)
    server = ChatServer((host, port), Handler)
    server.allowed_hosts = allowed
    return server


def check_server() -> int:
    try:
        configured_port = os.environ.get("CHAT_PORT")
        port = listen_port(configured_port, "CHAT_PORT", 0)
        server = make_server(port, HOST)
    except SystemExit as exc:
        print(f"--check: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        reason = "포트 사용 중" if exc.errno == errno.EADDRINUSE else "서버 기동 실패"
        print(f"--check: {reason}", file=sys.stderr)
        return 1

    failed = False
    with server:
        server.check_mode = True
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
        try:
            for path in ("/", "/api/health"):
                connection = HTTPConnection(HOST, server.server_port, timeout=5)
                try:
                    connection.request("GET", path, headers={"Connection": "close"})
                    response = connection.getresponse()
                    size = len(response.read())
                except (OSError, HTTPException):
                    print(f"GET {path} 오류 0 bytes")
                    failed = True
                else:
                    print(f"GET {path} {response.status} {size} bytes")
                    failed |= response.status != 200
                finally:
                    connection.close()
        finally:
            server.shutdown()
            worker.join()
    return int(failed)


def main() -> None:
    for scenario in view.SCENARIOS:
        view.screen_for(scenario)
    for scenario in WORKFLOWS:
        workflow_screen(scenario)
    host = os.environ.get("CHAT_HOST") or HOST
    port = listen_port(os.environ.get("CHAT_PORT"), "CHAT_PORT", 8766)
    server = make_server(port, host)
    print(live.mode_line(live.config()), flush=True)
    print(f"http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        raise SystemExit(check_server())
    main()
