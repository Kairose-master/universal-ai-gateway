#!/usr/bin/env python3
"""채팅, 하네스 광장, 메모리 지도, 광장 게임 데모의 고정 스크린샷을 모은다.

재현 모드와 시드 42를 쓴다. 테마는 페이지 스크립트 전에 localStorage 키 kg-theme 에 넣는다.
광장 게임은 freeze 틱으로 고정한다. 시계와 난수를 고정하고 애니메이션을 끈다.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import selectors
import shutil
import socket
import struct
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SCREENS = ("chat", "harness", "mesh", "plaza")
SCENARIOS = ("first", "mid", "confirm", "deny", "done")
THEMES = ("dark", "light")
WIDTHS = ((1440, 810), (390, 810))
OWNERS = ("owner-A", "owner-B", "owner-C")
FIXED_CLOCK = "2026-12-04T00:00:00Z"
RANDOM_SEED = 20261204
HARNESS_SEED = 42
MESH_STATE = ROOT / "web" / "mesh" / "fixtures" / "m9-state.json"
DEFAULT_OUT = ROOT / "handoff" / "ux-refs" / "after" / "shots"
NAME_RE = re.compile(r"^[a-z]+-[a-z]+-(1440|390)-(dark|light)\.png$")
SERVER_TIMEOUT = 180
ACTION_TIMEOUT = 45
PAGE_TIMEOUT = 30

SCREEN_LABEL = {
    "chat": "채팅",
    "harness": "하네스 광장",
    "mesh": "메모리 지도",
    "plaza": "광장 게임 데모",
}
SCENARIO_LABEL = {
    "first": "첫 화면",
    "mid": "단계 중간",
    "confirm": "확인 대기",
    "deny": "거부 단계",
    "done": "완료",
}
PREPARE = {
    "chat": {
        "first": "?scenario=W1 일정 조율",
        "mid": "?scenario=S2 문서",
        "confirm": "?scenario=W2 결제 확인 대기",
        "deny": "?scenario=S3 직접 브라우저 접속 거부",
        "done": "?scenario=S1 회의 기록 끝",
    },
    "harness": {
        "first": "시드 42, 꽂기 전",
        "mid": "시드 42, 10단계 준비",
        "confirm": "시드 42, 첫 확인 대기",
        "deny": "시드 42, 15단계 거부 행",
        "done": "시드 42, 전 단계 종료",
    },
    "mesh": {
        "first": "m9 ?step=1",
        "mid": "m9 ?step=10",
        "confirm": "m9 ?step=2 확인 대기",
        "deny": "m9 ?step=15 서명 없는 거부",
        "done": "m9 ?step=18 마지막 단계",
    },
    "plaza": {
        "first": "?freeze=0 1단계",
        "mid": "?freeze=270 10단계",
        "confirm": "?freeze=76 확인 대기",
        "deny": "?freeze=425 15단계 거부",
        "done": "?freeze=600 18단계 이후",
    },
}
CHAT_SCENARIO = {"first": "W1", "mid": "S2", "confirm": "W2", "deny": "S3", "done": "S1"}
CHAT_DENY_REVEAL = (
    "(() => { const nodes = Array.from(document.querySelectorAll('article.message'));"
    " const node = nodes.find(item => item.textContent.includes('거부했습니다'));"
    " if (!node) return false;"
    " node.scrollIntoView({block:'center', inline:'nearest'}); return true; })()"
)
HARNESS_DENY_REVEAL = (
    "(() => { const node = document.querySelector('li.step-row[data-n=\"15\"]');"
    " if (!node) return false;"
    " node.scrollIntoView({block:'center', inline:'nearest'}); return true; })()"
)
MESH_STEP = {"first": 1, "mid": 10, "confirm": 2, "deny": 15, "done": 18}
PLAZA_FREEZE = {"first": 0, "mid": 270, "confirm": 76, "deny": 425, "done": 600}
READY = {
    "chat": "Boolean(document.querySelector('article.message'))",
    "mesh": "Boolean(document.querySelector('[aria-current=\"step\"]'))",
    "plaza": "Boolean(document.querySelector('.pg-event') && document.querySelector('.pg-event').textContent)",
    "harness": "document.querySelectorAll('#steps .step-row').length > 0",
}


class ShotError(Exception):
    """수집을 끝내지 못한 원인을 나타낸다."""


class ShotParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, f"옵션이 올바르지 않다. {message}\n")


@dataclass(frozen=True)
class Shot:
    screen: str
    scenario: str
    width: int
    height: int
    theme: str

    @property
    def name(self) -> str:
        return f"{self.screen}-{self.scenario}-{self.width}-{self.theme}.png"

    @property
    def note(self) -> str:
        return PREPARE[self.screen][self.scenario]


def file_name(screen: str, scenario: str, width: int, theme: str) -> str:
    return Shot(screen, scenario, width, 810, theme).name


def plan(screens: tuple[str, ...] = SCREENS) -> list[Shot]:
    rows = []
    for screen in screens:
        for scenario in SCENARIOS:
            for width, height in WIDTHS:
                for theme in THEMES:
                    rows.append(Shot(screen, scenario, width, height, theme))
    return rows


def index_markdown(shots: list[Shot]) -> str:
    lines = [
        "# 전 화면 고정 스크린샷",
        "",
        f"재현 모드, 시드 {HARNESS_SEED}, 시계 {FIXED_CLOCK}, 난수 시드 {RANDOM_SEED}, 애니메이션 끔.",
        "테마는 문서 스크립트 전에 localStorage 키 `kg-theme`에 넣는다.",
        "광장 게임은 `freeze` 쿼리로 틱을 고정한다.",
        "폭 1440과 폭 390의 높이는 모두 810이다.",
        "",
        "| 파일 | 화면 | 시나리오 | 폭 | 테마 | 준비 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for shot in shots:
        lines.append(
            f"| {shot.name} | {SCREEN_LABEL[shot.screen]} | {SCENARIO_LABEL[shot.scenario]} "
            f"| {shot.width} | {shot.theme} | {shot.note} |"
        )
    lines.append("")
    return "\n".join(lines)


def parse_screens(raw: str, parser: ShotParser) -> tuple[str, ...]:
    names = []
    for part in raw.split(","):
        name = part.strip()
        if not name:
            continue
        if name not in SCREENS:
            parser.error(f"알 수 없는 화면이다: {name}")
        if name not in names:
            names.append(name)
    if not names:
        parser.error("화면을 한 개 이상 지정한다")
    return tuple(names)


def chromium_candidates() -> list[str]:
    found = []
    root = Path.home() / ".cache" / "ms-playwright"
    shells = sorted(root.glob("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))
    for path in shells:
        if path.is_file() and os.access(path, os.X_OK):
            found.append(str(path))
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        executable = shutil.which(name)
        if executable and executable not in found:
            found.append(executable)
    return found


def find_chromium() -> str | None:
    candidates = chromium_candidates()
    return candidates[0] if candidates else None


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def child_env() -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("GATEWAY_LLM_") or key in {"OPENAI_API_KEY", "CHAT_PORT", "CHAT_HOST", "CHAT_ALLOWED_HOSTS"}:
            env.pop(key, None)
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _drain(pipe, bucket: list[str]) -> None:
    try:
        for line in iter(pipe.readline, ""):
            bucket.append(line)
    finally:
        pipe.close()


class Server:
    """임시 포트로 띄운 서버. 종료는 이 프로세스의 PID만 보낸다."""

    @property
    def pid(self) -> int:
        return self.proc.pid

    def _wait(self, pattern: re.Pattern[str]) -> str:
        deadline = time.monotonic() + SERVER_TIMEOUT
        while time.monotonic() < deadline:
            match = pattern.search("".join(self.lines))
            if match:
                return match.group(1)
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        self.stop()
        detail = "".join(self.errors)[-400:].strip()
        suffix = f" {detail}" if detail else ""
        raise ShotError(f"{self._label()} 서버를 띄우지 못했다.{suffix}")

    def _label(self) -> str:
        return {"chat": "채팅", "harness": "하네스", "mesh": "메모리 지도"}[self.name]

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)

    def ready(self) -> bool:
        status, _ = http_request(self.health)
        return status == 200


def http_request(url: str, method: str = "GET", body: bytes | None = None, timeout: float = 5) -> tuple[int, bytes]:
    parts = urlsplit(url)
    connection = HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    headers = {"Accept": "application/json", "Connection": "close", "Host": parts.netloc}
    if body is not None:
        headers["Content-Type"] = "application/json"
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, response.read()
    except (OSError, HTTPException):
        return 0, b""
    finally:
        connection.close()


def _launch(name: str, args: list[str], env: dict[str, str], pattern: re.Pattern[str], health: str, origin: str) -> Server:
    lines: list[str] = []
    errors: list[str] = []
    proc = subprocess.Popen(
        args,
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        start_new_session=True,
    )
    Thread(target=_drain, args=(proc.stdout, lines), daemon=True).start()
    Thread(target=_drain, args=(proc.stderr, errors), daemon=True).start()
    server = Server.__new__(Server)
    server.name = name
    server.lines = lines
    server.errors = errors
    server.proc = proc
    server.health = health
    server.origin = server._wait(pattern)
    if name != "harness":
        server.origin = origin
    if not _await_ready(server):
        server.stop()
        raise ShotError(f"{server._label()} 서버를 띄우지 못했다.")
    return server


def _retry(starter) -> Server:
    last = None
    for _ in range(3):
        try:
            return starter()
        except ShotError as exc:
            last = exc
    raise last or ShotError("서버를 띄우지 못했다.")


def start_chat() -> Server:
    def once() -> Server:
        port = free_port()
        env = child_env()
        env["CHAT_HOST"] = "127.0.0.1"
        env["CHAT_PORT"] = str(port)
        origin = f"http://127.0.0.1:{port}"
        return _launch(
            "chat",
            [sys.executable, str(ROOT / "web" / "chat" / "server.py")],
            env,
            re.compile(rf"(http://127\.0\.0\.1:{port})"),
            origin + "/api/health",
            origin,
        )
    return _retry(once)


def start_harness() -> Server:
    def once() -> Server:
        port = free_port()
        origin = f"http://127.0.0.1:{port}/plaza/"
        return _launch(
            "harness",
            [sys.executable, "-m", "web.harness.server", "--port", str(port)],
            child_env(),
            re.compile(rf"({re.escape(origin)})"),
            origin + "api/state",
            origin,
        )
    return _retry(once)


def start_mesh() -> Server:
    def once() -> Server:
        port = free_port()
        origin = f"http://127.0.0.1:{port}"
        return _launch(
            "mesh",
            [sys.executable, str(ROOT / "web" / "mesh" / "server.py"), "--host", "127.0.0.1",
             "--port", str(port), "--state", str(MESH_STATE)],
            child_env(),
            re.compile(rf"(Listening on \('127\.0\.0\.1', {port}\))"),
            origin + "/api/state",
            origin,
        )
    return _retry(once)


def _await_ready(server: Server) -> bool:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if server.ready():
            return True
        if server.proc.poll() is not None:
            return False
        time.sleep(0.05)
    return False


def servers_for(screens: tuple[str, ...]) -> tuple[str, ...]:
    needed = []
    if "chat" in screens:
        needed.append("chat")
    if "harness" in screens or "plaza" in screens:
        needed.append("harness")
    if "mesh" in screens:
        needed.append("mesh")
    return tuple(needed)


@contextmanager
def boot_servers(screens: tuple[str, ...] = SCREENS):
    started: list[Server] = []
    try:
        urls = {}
        for name in servers_for(screens):
            starter = {"chat": start_chat, "harness": start_harness, "mesh": start_mesh}[name]
            server = starter()
            started.append(server)
            urls[name] = server.origin if name != "harness" else server.origin
            if name == "harness" and not server.origin.endswith("/plaza/"):
                raise ShotError("하네스 서버를 띄우지 못했다.")
        if "harness" in urls and urls["harness"].endswith("/plaza/"):
            urls["plaza"] = urls["harness"]
        yield urls
    finally:
        for server in reversed(started):
            server.stop()


def _attached(record) -> bool:
    if not isinstance(record, dict):
        return False
    digest = record.get("attach_hash")
    return isinstance(digest, str) and len(digest) >= 8 and all(char in "0123456789abcdef" for char in digest[:8])


def harness_action(state: dict) -> tuple[str, str | None]:
    if not isinstance(state, dict) or not isinstance(state.get("steps"), list) or not state["steps"]:
        return "stuck", None
    if state.get("done") is True:
        return "done", None
    attached = state.get("attached") if isinstance(state.get("attached"), dict) else {}
    missing = [owner for owner in OWNERS if not _attached(attached.get(owner))]
    if missing:
        return "attach", missing[0]
    steps = [step for step in state["steps"] if isinstance(step, dict)]
    waiting = next((step for step in steps if step.get("status") == "waiting_confirm"), None)
    if waiting is not None:
        owner = waiting.get("confirm_by")
        if owner not in OWNERS or not isinstance(waiting.get("n"), int):
            return "stuck", None
        return "confirm", owner
    ready = next((step for step in steps if step.get("status") == "ready" and isinstance(step.get("n"), int)), None)
    if ready is not None:
        return "advance", None
    return "stuck", None


def _store_call(handle, store, method: str, path: str, body: dict | None = None) -> dict:
    raw = b"" if body is None else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
    status, _, data = handle(method, path, raw, store)
    if status != 200:
        raise ShotError("하네스 재현 요청이 실패했다.")
    payload = json.loads(data)
    if isinstance(payload, dict) and payload.get("ok") is False:
        raise ShotError("하네스 재현 요청이 실패했다.")
    return payload


def audit_roots(directory: Path) -> dict:
    """시드 42 재현을 끝까지 진행하고 노드별 감사 루트를 돌려준다."""
    root = str(ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    from web.harness.api import RunStore, handle

    directory.mkdir(parents=True, exist_ok=True)
    store = RunStore(directory)
    try:
        for _ in range(40):
            state = _store_call(handle, store, "GET", "/plaza/api/state")
            kind, owner = harness_action(state)
            if kind == "done":
                break
            if kind == "attach":
                _store_call(handle, store, "POST", "/plaza/api/attach", {"owner": owner, "adapter": "anthropic"})
            elif kind == "confirm":
                _store_call(handle, store, "POST", "/plaza/api/confirm", {"owner": owner})
            elif kind == "advance":
                _store_call(handle, store, "POST", "/plaza/api/advance")
            else:
                raise ShotError("하네스 재현이 멈췄다.")
        else:
            raise ShotError("하네스 재현 단계 한도를 넘었다.")
        if store.state().get("seed") != HARNESS_SEED:
            raise ShotError("하네스 재현 시드가 42가 아니다.")
        audit = _store_call(handle, store, "GET", "/plaza/api/audit")
        nodes = audit["summary"]["nodes"]
        return {name: nodes[name] for name in sorted(nodes)}
    finally:
        store._run.close()


def theme_source(theme: str) -> str:
    return f"""(() => {{
  const theme = {json.dumps(theme)};
  try {{ localStorage.setItem("kg-theme", theme); }} catch (error) {{}}
  const root = document.documentElement;
  root.dataset.theme = theme;
  const style = document.createElement("style");
  style.setAttribute("data-ui-shots", "freeze");
  style.textContent = "*,*::before,*::after{{animation:none !important;transition:none !important;scroll-behavior:auto !important;caret-color:transparent !important}}";
  root.appendChild(style);
  const fixed = Date.parse({json.dumps(FIXED_CLOCK)});
  const RealDate = Date;
  class FrozenDate extends RealDate {{
    constructor(...args) {{
      if (args.length === 0) super(fixed);
      else super(...args);
    }}
  }}
  FrozenDate.now = () => fixed;
  FrozenDate.parse = RealDate.parse;
  FrozenDate.UTC = RealDate.UTC;
  window.Date = FrozenDate;
  let seed = {RANDOM_SEED};
  Math.random = () => {{
    seed = (seed + 0x6d2b79f5) >>> 0;
    let bits = Math.imul(seed ^ seed >>> 15, seed | 1);
    bits ^= bits + Math.imul(bits ^ bits >>> 7, bits | 61);
    return ((bits ^ bits >>> 14) >>> 0) / 4294967296;
  }};
}})();"""


class Browser:
    """Chrome DevTools 파이프로 뷰포트를 고정해 찍는다."""

    def __init__(self, executable: str, profile: Path):
        self.executable = executable
        self.profile = profile
        self.session = None
        self.sequence = 0
        self.buffer = b""
        self.command_write = None
        self.reply_read = None
        self.script_id = None
        self.width = 1440
        self.height = 810
        self.process = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *_args):
        self.close()

    def open(self) -> None:
        self.profile.mkdir(parents=True, exist_ok=True)
        command_read, self.command_write = os.pipe()
        reply_read, reply_write = os.pipe()
        self.reply_read = reply_read
        command_fd = fcntl_dup(command_read)
        reply_fd = fcntl_dup(reply_write)
        os.close(command_read)
        os.close(reply_write)
        launch = f'exec 3<&{command_fd} {command_fd}<&- 4>&{reply_fd} {reply_fd}>&-; exec "$@"'
        stderr_path = self.profile / "chrome.err"
        stderr_file = stderr_path.open("wb")
        try:
            self.process = subprocess.Popen(
                ["/bin/bash", "-c", launch, "chromium", self.executable,
                 "--headless", "--remote-debugging-pipe", "--disable-background-networking",
                 "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                 "--no-first-run", "--no-default-browser-check", "--hide-scrollbars",
                 "--force-device-scale-factor=1", "--force-color-profile=srgb",
                 "--font-render-hinting=none", "--disable-font-subpixel-positioning",
                 "--disable-lcd-text", "--disable-smooth-scrolling",
                 "--window-size=1440,810", f"--user-data-dir={self.profile / 'data'}", "about:blank"],
                pass_fds=(command_fd, reply_fd),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=stderr_file,
            )
        finally:
            os.close(command_fd)
            os.close(reply_fd)
            stderr_file.close()
        try:
            target = self.call("Target.createTarget", url="about:blank")["targetId"]
            self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        except (ShotError, OSError) as exc:
            self.close()
            raise ShotError("Chromium을 띄우지 못했다.") from exc

    def close(self) -> None:
        process = self.process
        self.session = None
        if process is not None and process.poll() is None:
            try:
                self.call("Browser.close", timeout=3)
                process.wait(timeout=5)
            except (ShotError, OSError, subprocess.TimeoutExpired):
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        if self.command_write is not None:
            os.close(self.command_write)
            self.command_write = None
        if self.reply_read is not None:
            os.close(self.reply_read)
            self.reply_read = None
        self.process = None

    def call(self, method, *, timeout=PAGE_TIMEOUT, **params):
        self.sequence += 1
        message = {"id": self.sequence, "method": method, "params": params}
        if self.session:
            message["sessionId"] = self.session
        os.write(self.command_write, json.dumps(message).encode() + b"\0")
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as selector:
            selector.register(self.reply_read, selectors.EVENT_READ)
            while True:
                while b"\0" in self.buffer:
                    raw, self.buffer = self.buffer.split(b"\0", 1)
                    if not raw:
                        continue
                    reply = json.loads(raw)
                    if reply.get("id") != self.sequence:
                        continue
                    if "error" in reply:
                        raise ShotError(f"{method} 요청 실패")
                    return reply.get("result", {})
                if not selector.select(max(0, deadline - time.monotonic())):
                    raise ShotError(f"{method} 응답 대기 초과")
                data = os.read(self.reply_read, 65536)
                if not data:
                    raise ShotError("Chromium 연결 종료")
                self.buffer += data

    def evaluate(self, expression: str, *, await_promise: bool = False):
        reply = self.call(
            "Runtime.evaluate",
            expression=expression,
            returnByValue=True,
            awaitPromise=await_promise,
        )
        if "exceptionDetails" in reply:
            raise ShotError("화면 읽기 실패")
        return reply.get("result", {}).get("value")

    def wait(self, expression: str, timeout: float = PAGE_TIMEOUT) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.evaluate(expression):
                return
            time.sleep(0.05)
        raise ShotError("화면 상태 대기 초과")

    def prepare(self, width: int, height: int, theme: str) -> None:
        self.width = width
        self.height = height
        self.call(
            "Emulation.setDeviceMetricsOverride",
            width=width,
            height=height,
            deviceScaleFactor=1,
            mobile=False,
        )
        self.call(
            "Emulation.setEmulatedMedia",
            features=[
                {"name": "prefers-color-scheme", "value": theme},
                {"name": "prefers-reduced-motion", "value": "reduce"},
            ],
        )
        if self.script_id:
            try:
                self.call("Page.removeScriptToEvaluateOnNewDocument", identifier=self.script_id)
            except ShotError:
                pass
            self.script_id = None
        self.script_id = self.call(
            "Page.addScriptToEvaluateOnNewDocument",
            source=theme_source(theme),
        )["identifier"]

    def navigate(self, url: str) -> None:
        if self.call("Page.navigate", url=url).get("errorText"):
            raise ShotError("화면을 열지 못했다.")

    def settle(self) -> None:
        self.evaluate(
            "document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true",
            await_promise=True,
        )
        self.evaluate(
            "new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))",
            await_promise=True,
        )

    def shoot(self) -> bytes:
        self.settle()
        image = self.call(
            "Page.captureScreenshot",
            format="png",
            captureBeyondViewport=False,
            clip={"x": 0, "y": 0, "width": self.width, "height": self.height, "scale": 1},
        )
        data = base64.b64decode(image["data"])
        png_size(data, self.width, self.height)
        return data

    def reveal(self, expression: str) -> bool:
        return self.evaluate(expression) is True

    def click(self, selector: str) -> None:
        self.wait(
            "(() => { const node = document.querySelector("
            + json.dumps(selector)
            + "); return Boolean(node && !node.disabled); })()"
        )
        point = self.evaluate(
            "(() => { const button = document.querySelector("
            + json.dumps(selector)
            + "); button.scrollIntoView({block:'center', inline:'center'});"
            + " const rect = button.getBoundingClientRect();"
            + " return [rect.x + rect.width / 2, rect.y + rect.height / 2]; })()"
        )
        x, y = point
        for event in ("mousePressed", "mouseReleased"):
            self.call(
                "Input.dispatchMouseEvent",
                type=event,
                x=x,
                y=y,
                button="left",
                clickCount=1,
            )

    def page_state(self) -> dict:
        state = self.evaluate(
            "fetch('/plaza/api/state', {headers:{Accept:'application/json'}}).then(response => response.json())",
            await_promise=True,
        )
        if not isinstance(state, dict):
            raise ShotError("하네스 상태를 읽지 못했다.")
        return state


def fcntl_dup(source: int) -> int:
    import fcntl
    return fcntl.fcntl(source, fcntl.F_DUPFD_CLOEXEC, 5)


def png_size(data: bytes, width: int, height: int) -> None:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ShotError("스크린샷 PNG가 비어 있다.")
    got_width, got_height = struct.unpack(">II", data[16:24])
    if (got_width, got_height) != (width, height):
        raise ShotError(f"스크린샷 크기는 {got_width}x{got_height}이다. 기대 크기는 {width}x{height}이다.")


def shot_url(urls: dict[str, str], shot: Shot) -> str:
    if shot.screen == "chat":
        return f"{urls['chat']}/?scenario={CHAT_SCENARIO[shot.scenario]}"
    if shot.screen == "mesh":
        return f"{urls['mesh']}/?step={MESH_STEP[shot.scenario]}"
    if shot.screen == "plaza":
        return f"{urls['plaza']}static/plaza_game_demo.html?freeze={PLAZA_FREEZE[shot.scenario]}"
    return f"{urls['harness']}"


def open_shot(browser: Browser, urls: dict[str, str], shot: Shot) -> None:
    browser.prepare(shot.width, shot.height, shot.theme)
    browser.navigate(shot_url(urls, shot))
    browser.wait(READY[shot.screen])


def reset_harness(url: str) -> None:
    status, _ = http_request(url + "api/reset", "POST", b"")
    if status != 200:
        raise ShotError("하네스 재현을 처음으로 되돌리지 못했다.")


def capture_static(browser: Browser, urls: dict[str, str], shot: Shot) -> bytes:
    open_shot(browser, urls, shot)
    if shot.screen == "chat" and shot.scenario == "deny" and not browser.reveal(CHAT_DENY_REVEAL):
        raise ShotError("거부 단계를 화면에 두지 못했다.")
    return browser.shoot()


def capture_harness(browser: Browser, url: str, width: int, height: int, theme: str) -> dict[str, bytes]:
    reset_harness(url)
    sample = Shot("harness", "first", width, height, theme)
    open_shot(browser, urls={"harness": url}, shot=sample)
    images = {"first": browser.shoot()}
    seen = {"first"}
    previous = browser.page_state()
    for _ in range(40):
        kind, owner = harness_action(previous)
        if kind == "done":
            images["done"] = browser.shoot()
            seen.add("done")
            break
        steps = [step for step in previous.get("steps", []) if isinstance(step, dict)]
        waiting = next((step for step in steps if step.get("status") == "waiting_confirm"), None)
        ready = next((step for step in steps if step.get("status") == "ready" and isinstance(step.get("n"), int)), None)
        done = [step.get("n") for step in steps if step.get("status") == "done"]
        if waiting is not None and "confirm" not in seen:
            images["confirm"] = browser.shoot()
            seen.add("confirm")
        if ready is not None and ready["n"] >= 10 and "mid" not in seen:
            images["mid"] = browser.shoot()
            seen.add("mid")
        if 15 in done and "deny" not in seen:
            if not browser.reveal(HARNESS_DENY_REVEAL):
                raise ShotError("거부 단계를 화면에 두지 못했다.")
            images["deny"] = browser.shoot()
            seen.add("deny")
        if kind == "attach":
            browser.click(f'button[data-action="attach"][data-owner="{owner}"]')
        elif kind == "confirm":
            browser.click(f'button[data-action="confirm"][data-owner="{owner}"]:not([disabled])')
        elif kind == "advance":
            browser.click("#advance")
        else:
            raise ShotError("하네스 재현이 멈췄다.")
        previous = wait_harness(browser, previous)
    else:
        raise ShotError("하네스 재현 단계 한도를 넘었다.")
    missing = [name for name in SCENARIOS if name not in seen]
    if missing:
        raise ShotError("하네스 시나리오를 만나지 못했다.")
    return images


def wait_harness(browser: Browser, previous: dict) -> dict:
    marker = json.dumps(previous, sort_keys=True, ensure_ascii=False)
    deadline = time.monotonic() + ACTION_TIMEOUT
    while time.monotonic() < deadline:
        ready = browser.evaluate("Boolean(document.querySelector('#reset') && !document.querySelector('#reset').disabled)")
        state = browser.page_state()
        if ready and json.dumps(state, sort_keys=True, ensure_ascii=False) != marker:
            return state
        time.sleep(0.05)
    raise ShotError("하네스 진행 대기 초과")


def write_shots(executable: str, urls: dict[str, str], shots: list[Shot], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    profile = out / ".chromium-profile"
    harness_cache: dict[tuple[int, int, str], dict[str, bytes]] = {}
    with Browser(executable, profile) as browser:
        for shot in shots:
            if shot.screen == "harness":
                key = (shot.width, shot.height, shot.theme)
                if key not in harness_cache:
                    harness_cache[key] = capture_harness(browser, urls["harness"], *key)
                data = harness_cache[key][shot.scenario]
            else:
                data = capture_static(browser, urls, shot)
            (out / shot.name).write_bytes(data)
            print(shot.name, file=sys.stderr)
    (out / "README.md").write_text(index_markdown(shots), encoding="utf-8")
    shutil.rmtree(profile, ignore_errors=True)


def shoot_sample(directory: Path, executable: str) -> Path:
    """광장 게임 첫 화면 390 다크 한 장을 찍는다."""
    shot = Shot("plaza", "first", 390, 810, "dark")
    directory.mkdir(parents=True, exist_ok=True)
    with boot_servers(("plaza",)) as urls:
        profile = directory / ".chromium-profile"
        with Browser(executable, profile) as browser:
            (directory / shot.name).write_bytes(capture_static(browser, urls, shot))
        shutil.rmtree(profile, ignore_errors=True)
    (directory / "README.md").write_text(index_markdown([shot]), encoding="utf-8")
    return directory / shot.name


def check_runtime(executable: str) -> None:
    with boot_servers(SCREENS) as urls:
        for name in ("chat", "harness", "mesh"):
            health = {
                "chat": urls["chat"] + "/api/health",
                "harness": urls["harness"] + "api/state",
                "mesh": urls["mesh"] + "/api/state",
            }[name]
            status, _ = http_request(health)
            if status != 200:
                label = {"chat": "채팅", "harness": "하네스", "mesh": "메모리 지도"}[name]
                raise ShotError(f"{label} 서버를 띄우지 못했다.")
        with TemporaryDirectory(prefix="ui-shots-check-") as profile:
            with Browser(executable, Path(profile)) as browser:
                browser.prepare(1440, 810, "dark")
                browser.navigate("about:blank")
                if browser.evaluate("1+1") != 2:
                    raise ShotError("Chromium을 띄우지 못했다.")


def main(argv: list[str] | None = None) -> int:
    parser = ShotParser(description="채팅, 하네스 광장, 메모리 지도, 광장 게임 데모의 고정 스크린샷을 모은다.")
    parser.add_argument("--list", action="store_true", help="찍을 파일 이름을 출력한다.")
    parser.add_argument("--screens", default=",".join(SCREENS), help="쉼표로 구분한 화면. chat,harness,mesh,plaza")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="출력 폴더")
    parser.add_argument("--check", action="store_true", help="Chromium과 서버 기동만 확인한다.")
    args = parser.parse_args(argv)
    screens = parse_screens(args.screens, parser)
    shots = plan(screens)
    if args.list:
        for shot in shots:
            print(shot.name)
        return 0
    executable = find_chromium()
    if executable is None:
        print("Chromium 실행 파일을 찾지 못했다.", file=sys.stderr)
        return 3
    try:
        if args.check:
            check_runtime(executable)
            print("Chromium과 채팅, 하네스, 메모리 지도 서버를 확인했다.")
            return 0
        with boot_servers(screens) as urls:
            write_shots(executable, urls, shots, args.out)
    except ShotError as exc:
        print(str(exc), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
