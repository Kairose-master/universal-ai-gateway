#!/usr/bin/env python3
"""하네스 광장의 브라우저 흐름과 감사 화면을 점검한다."""

import argparse
import base64
import fcntl
import json
import os
import selectors
import shutil
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
ADAPTERS = {"owner-A": "gemini", "owner-B": "mcp", "owner-C": "openai"}
TIMEOUT = 45
SKIPPED = "Chromium 건너뜀: 실행 파일을 찾지 못했다."


class SmokeError(Exception):
    """점검을 끝내지 못한 원인을 나타낸다."""


def find_chromium():
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        if executable := shutil.which(name):
            return executable
    return None


@contextmanager
def serve(directory):
    sys.path.insert(0, str(ROOT))
    try:
        from web.harness.server import HOST, RunStore, Server
        from sdk.assistant_adapters import plaza_attach  # 실제 꽂기 모듈의 설치를 확인한다.

        if not set(ADAPTERS.values()).issubset(plaza_attach.ATTACHABLE):
            raise SmokeError("필요한 어댑터가 등록되어 있지 않다.")
        store = RunStore(directory / "store")
        try:
            with Server(0, store) as server:
                server.daemon_threads = False
                worker = Thread(target=server.serve_forever)
                worker.start()
                try:
                    yield f"http://{HOST}:{server.server_port}/plaza/"
                finally:
                    server.shutdown()
                    worker.join()
        finally:
            store._run.close()
    finally:
        sys.path.remove(str(ROOT))


class Chromium:
    """Chrome DevTools 파이프를 통해 화면과 실제 입력을 다룬다."""

    def __init__(self, executable, directory):
        self.executable = executable
        self.directory = directory
        self.session = None
        self.sequence = 0
        self.buffer = b""

    @contextmanager
    def open(self):
        with ExitStack() as cleanup:
            command_read, self.command_write = os.pipe()
            cleanup.callback(os.close, self.command_write)
            with ExitStack() as launch_fds:
                launch_fds.callback(os.close, command_read)
                self.reply_read, reply_write = os.pipe()
                cleanup.callback(os.close, self.reply_read)
                launch_fds.callback(os.close, reply_write)
                # 파이프 원본을 3번과 4번 밖으로 복제한 뒤 자식에서 재지정한다.
                command_fd = fcntl.fcntl(command_read, fcntl.F_DUPFD_CLOEXEC, 5)
                launch_fds.callback(os.close, command_fd)
                reply_fd = fcntl.fcntl(reply_write, fcntl.F_DUPFD_CLOEXEC, 5)
                launch_fds.callback(os.close, reply_fd)
                launch = f'exec 3<&{command_fd} {command_fd}<&- 4>&{reply_fd} {reply_fd}>&-; exec "$@"'
                process = subprocess.Popen(
                    ["/bin/bash", "-c", launch, "chromium", self.executable,
                     "--headless", "--remote-debugging-pipe", "--disable-background-networking",
                     "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                     "--no-first-run", "--no-default-browser-check",
                     f"--user-data-dir={self.directory / 'profile'}", "about:blank"],
                    pass_fds=(command_fd, reply_fd),
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            with process:
                try:
                    target = self.call("Target.createTarget", url="about:blank")["targetId"]
                    self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
                    yield self
                finally:
                    self.session = None
                    if process.poll() is None:
                        try:
                            self.call("Browser.close", timeout=3)
                            process.wait(timeout=5)
                        except (SmokeError, OSError, subprocess.TimeoutExpired):
                            process.terminate()
                            try:
                                process.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                process.kill()

    def call(self, method, *, timeout=TIMEOUT, **params):
        self.sequence += 1
        message = {"id": self.sequence, "method": method, "params": params}
        if self.session:
            message["sessionId"] = self.session
        os.write(self.command_write, json.dumps(message).encode("ascii") + b"\0")
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as selector:
            selector.register(self.reply_read, selectors.EVENT_READ)
            while True:
                while b"\0" in self.buffer:
                    raw, self.buffer = self.buffer.split(b"\0", 1)
                    reply = json.loads(raw)
                    if reply.get("id") == self.sequence:
                        if "error" in reply:
                            raise SmokeError(f"{method} 요청 실패")
                        return reply["result"]
                if not selector.select(max(0, deadline - time.monotonic())):
                    raise SmokeError(f"{method} 응답 대기 초과")
                data = os.read(self.reply_read, 65536)
                if not data:
                    raise SmokeError("Chromium 연결 종료")
                self.buffer += data

    def evaluate(self, expression, *, await_promise=False):
        reply = self.call(
            "Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=await_promise,
        )
        if "exceptionDetails" in reply:
            raise SmokeError("화면 읽기 실패")
        return reply["result"].get("value")

    def wait(self, expression, *, check_alert=True):
        deadline = time.monotonic() + TIMEOUT
        while time.monotonic() < deadline:
            if check_alert and self.evaluate("Boolean(document.querySelector('[role=alert]'))"):
                raise SmokeError("화면에 오류 배너가 표시되었다")
            if value := self.evaluate(expression):
                return value
            time.sleep(0.05)
        raise SmokeError("화면 상태 대기 초과")

    def navigate(self, url):
        if self.call("Page.navigate", url=url).get("errorText"):
            raise SmokeError("하네스 문서를 열 수 없다")
        self.wait("document.querySelector('.run-meta')?.textContent.includes('실행')")

    def key(self, name, code):
        params = {
            "key": name, "code": name, "windowsVirtualKeyCode": code, "nativeVirtualKeyCode": code,
        }
        if name == "Enter":
            params["text"] = "\r"
        self.call("Input.dispatchKeyEvent", type="keyDown", **params)
        params.pop("text", None)
        self.call("Input.dispatchKeyEvent", type="keyUp", **params)

    def tab_to(self, selector):
        matches = f"document.activeElement?.matches({json.dumps(selector)})"
        for _ in range(16):
            if self.evaluate(matches):
                return
            self.key("Tab", 9)
        raise SmokeError("탭 탐색에서 조작 대상을 찾지 못했다")

    def choose(self, owner, adapter, keyboard):
        selector = f"#adapter-{owner}"
        node = f"document.querySelector({json.dumps(selector)})"
        if keyboard:
            self.tab_to(selector)
            for _ in range(4):
                if self.evaluate(f"{node}.value") == adapter:
                    break
                self.key("ArrowDown", 40)
        else:
            # 네이티브 선택 목록의 값을 바꾸고 화면의 change 핸들러를 호출한다.
            self.evaluate(
                f"{node}.value = {json.dumps(adapter)}; "
                f"{node}.dispatchEvent(new Event('change', {{bubbles: true}}))"
            )
        if self.evaluate(f"{node}.value") != adapter:
            raise SmokeError("어댑터 선택이 반영되지 않았다")

    def press(self, selector, keyboard):
        node = f"document.querySelector({json.dumps(selector)})"
        self.wait(f"Boolean({node} && !{node}.disabled)")
        if keyboard:
            self.tab_to(selector)
            self.key("Enter", 13)
        else:
            x, y = self.evaluate(f"""(() => {{
                const button = {node};
                button.scrollIntoView({{block: 'center'}});
                const rect = button.getBoundingClientRect();
                return [rect.x + rect.width / 2, rect.y + rect.height / 2];
            }})()""")
            for event in ("mousePressed", "mouseReleased"):
                self.call("Input.dispatchMouseEvent", type=event, x=x, y=y, button="left", clickCount=1)

    def screenshot(self, path):
        size = self.call("Page.getLayoutMetrics")["cssContentSize"]
        image = self.call("Page.captureScreenshot", captureBeyondViewport=True, clip={**size, "scale": 1})
        path.write_bytes(base64.b64decode(image["data"]))


def run_flow(browser, url, *, keyboard=False, shots=None):
    stage = "화면 열기"
    try:
        browser.navigate(url)
        stage = "설정 펼치기"
        if browser.evaluate("""(() => { const t = document.querySelector('#setup-toggle'); return Boolean(t) && t.getAttribute('aria-expanded') === 'false'; })()"""):
            browser.press("#setup-toggle", keyboard)
            browser.wait("document.querySelector('#setup-controls') && !document.querySelector('#setup-controls').hidden")
        for owner, adapter in ADAPTERS.items():
            stage = f"{owner} 꽂기"
            browser.choose(owner, adapter, keyboard)
            browser.press(f'button[data-action=attach][data-owner="{owner}"]', keyboard)
            badge = f'.owner-column[data-owner="{owner}"] [data-state=attached]'
            browser.wait(f"Boolean(document.querySelector({json.dumps(badge)}))")

        action = "advance"
        for _ in range(32):
            if action == "advance":
                stage = "실행"
                browser.press("#advance", keyboard)
            else:
                stage = f"{action} 확인"
                browser.press(f'button[data-action=confirm][data-owner="{action}"]', keyboard)
            action = browser.wait("""(() => {
                if (document.querySelector('#reset:disabled')) return null;
                const steps = [...document.querySelectorAll('.step-list .badge')];
                if (steps.length && steps.every(badge => badge.dataset.status === 'done')) return 'done';
                const confirm = document.querySelector('button[data-action=confirm]:enabled');
                if (confirm) return confirm.dataset.owner;
                if (document.querySelector('#advance:enabled')) return 'advance';
                return null;
            })()""")
            if action == "done":
                break
        else:
            raise SmokeError("실행 단계 한도를 넘었다")

        stage = "감사 표"
        result = browser.evaluate("""(() => ({
            audit_rows: document.querySelectorAll('#audit tbody tr td:first-child:not([colspan])').length,
            chain_verdict: document.querySelector('#audit [data-verdict]').dataset.verdict,
            displayed_roots: Object.fromEntries([...document.querySelectorAll('#audit .node-roots li')]
                .map(row => [row.querySelector('.node-name').textContent, row.querySelector('code').textContent])),
            audit_links: Number(document.querySelectorAll('#audit .audit-summary dd')[1].textContent),
        }))()""")
        result["audit_roots"] = browser.evaluate(
            "fetch('/plaza/api/audit').then(response => {"
            "if (!response.ok) throw Error(); return response.json();"
            "}).then(audit => audit.summary.nodes)", await_promise=True,
        )
        if shots is not None:
            stage = "스크린샷"
            shots.mkdir(parents=True, exist_ok=True)
            browser.screenshot(shots / "audit.png")
        return result
    except (SmokeError, OSError) as error:
        raise SmokeError(f"{stage}: {error}") from error


class SmokeParser(argparse.ArgumentParser):
    def format_help(self):
        return super().format_help().replace("usage:", "Usage:", 1)


def main(argv=None, *, browser_factory=Chromium, server_factory=serve):
    parser = SmokeParser(description=__doc__)
    parser.add_argument("--keyboard", action="store_true", help="탭, 방향키와 엔터로 조작한다.")
    parser.add_argument("--shots", type=Path, metavar="DIR", help="완료 화면을 DIR/audit.png에 저장한다.")
    args = parser.parse_args(argv)
    executable = find_chromium()
    if executable is None:
        print(SKIPPED, file=sys.stderr)
        return 1

    stage = "하네스 서버"
    try:
        with TemporaryDirectory(prefix="harness-browser-") as directory:
            directory = Path(directory)
            with server_factory(directory) as url:
                stage = "Chromium 실행"
                with browser_factory(executable, directory).open() as browser:
                    stage = ""
                    result = run_flow(browser, url, keyboard=args.keyboard, shots=args.shots)
    except (SmokeError, OSError, ImportError, ValueError) as error:
        prefix = f"{stage}: " if stage else ""
        print(f"{prefix}{error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    if (
        not result["audit_rows"]
        or result["chain_verdict"] != "ok"
        or not result["displayed_roots"]
        or result["displayed_roots"].keys() != result["audit_roots"].keys()
    ):
        print("감사 표: 감사 행, 체인 검증 또는 노드 루트 표시를 확인한다.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
