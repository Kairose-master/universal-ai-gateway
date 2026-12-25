#!/usr/bin/env python3
"""광장 말풍선과 판정 연출을 단계 프레임으로 녹화한다.

재현 모드는 기본값이다. 실제 AI는 assistant_mode=live 일 때만 쓰고,
OMNIROUTE_API_KEY 가 없으면 종료 코드 3으로 끝난다.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
KEY_ENV = "OMNIROUTE_API_KEY"
BASE_ENV = "GATEWAY_LLM_BASE_URL"
MODEL_ENV = "GATEWAY_LLM_MODEL"
NOTICE = "실제 AI: 재현 보장 없음"
UNAVAILABLE = "실제 AI 환경 설정을 사용할 수 없다."
MISSING_TOOLS = "Chromium 또는 ffmpeg를 찾지 못했다."
ADAPTERS = (("owner-A", "openai"), ("owner-B", "anthropic"), ("owner-C", "mcp"))
WIDTH = 1440
HEIGHT = 960
GAME = "#plaza-game"
MAP = f"{GAME} .pg-map"
AVATAR = f"{MAP} .pg-avatar"
BUBBLE = f"{MAP} .pg-bubble"
PROGRESS = f"{GAME} .pg-progress"
MODEL_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")
KEY_RE = re.compile(r"(?i)\bbearer[ \t]+[^\s|,;]+|\b(?:sk|or)[-_][A-Za-z0-9_-]{8,}")
STEP_RE = re.compile(r"([1-9]|1[0-9])-([1-9]|1[0-9])$")

LAYOUT_CSS = """
#sidebar, #nav-toggle, #sidebar-backdrop, #statusbar, #guide-root, #guide,
#owners, #confirms, #audit, #audit-view, #shared-memory, .setup { display: none !important; }
.app { grid-template-columns: minmax(0, 1fr) !important; }
.workspace { grid-column: 1 !important; overflow: visible !important; }
.stage { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) !important; }
#steps { grid-column: 2; grid-row: 1; }
#plaza-game { grid-column: 1; grid-row: 1; }
#harness { padding: 12px 16px; gap: 8px; }
.page-header { align-items: stretch; }
#live-banner { order: -1; }
#plaza-game .pg-map { max-width: 480px !important; }
.pg-detail { min-height: 64px; }
.step-scroll { min-height: 140px !important; max-height: 540px !important; }
.step-row.is-record { outline: 2px solid var(--focus); outline-offset: -2px; }
"""


class RecordError(Exception):
    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code


class RecordParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(2, "옵션이 올바르지 않다.\n")


class Stop:
    """자기가 띄운 서버, 브라우저, 노드만 닫는다."""

    def __init__(self) -> None:
        self._actions: list = []
        self._done = False

    def add(self, action) -> None:
        self._actions.append(action)

    def run(self) -> None:
        if self._done:
            return
        self._done = True
        while self._actions:
            action = self._actions.pop()
            try:
                action()
            except Exception:
                pass


def scrub(text: str) -> str:
    key = os.environ.get(KEY_ENV, "")
    base = os.environ.get(BASE_ENV, "")
    if key:
        text = text.replace(key, "[마스킹]")
    if base:
        text = text.replace(base, "[주소]")
    return KEY_RE.sub("[마스킹]", text)


def key_present() -> bool:
    return bool(os.environ.get(KEY_ENV, "").strip())


def visible_model(model: object) -> str:
    if not isinstance(model, str) or MODEL_RE.fullmatch(model) is None:
        return ""
    lowered = model.lower()
    if "bearer" in lowered or "sk-" in lowered or "://" in model or "api_key" in lowered:
        return ""
    key = os.environ.get(KEY_ENV, "")
    base = os.environ.get(BASE_ENV, "")
    if key and key in model:
        return ""
    if base and (base in model or model in base):
        return ""
    return model


def parse_steps(value: str) -> tuple[int, int]:
    match = STEP_RE.fullmatch(value)
    if match is None:
        raise argparse.ArgumentTypeError("steps")
    start, end = int(match.group(1)), int(match.group(2))
    if start > end or end > 19:
        raise argparse.ArgumentTypeError("steps")
    return start, end


def load_shots():
    name = "plaza_record_ui_shots"
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "ui_shots.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def call(server, handle, method: str, path: str, payload: dict | None = None):
    body = b"" if payload is None else json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    # 서버 소켓 제한은 5초다. 노드 기동은 handle 로 같은 저장소에 요청한다.
    with server.store_lock:
        status, _headers, raw = handle(method, path, body, server.store)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        parsed = None
    return status, parsed


def as_state(payload) -> dict:
    if isinstance(payload, dict) and isinstance(payload.get("steps"), list) and "run_id" in payload:
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("state"), dict):
        return payload["state"]
    raise RecordError("실행 상태를 읽지 못했다.", 1)


def require_progress(status: int, payload) -> dict:
    if status == 409:
        raise RecordError(UNAVAILABLE, 3)
    if status != 200 or not isinstance(payload, dict):
        raise RecordError("하네스 응답을 읽지 못했다.", 1)
    if payload.get("ok") is False:
        raise RecordError("광장 단계가 진행되지 않는다.", 1)
    return payload


def prepare_run(server, handle, mode: str) -> None:
    if mode == "live":
        status, payload = call(server, handle, "POST", "/plaza/api/run", {
            "assistant_mode": "live", "owners": 3,
        })
        if status == 409:
            raise RecordError(UNAVAILABLE, 3)
        require_progress(status, payload)
        state = as_state(payload)
        if state.get("assistant_mode") != "live":
            raise RecordError(UNAVAILABLE, 3)
    for owner, adapter in ADAPTERS:
        status, payload = call(server, handle, "POST", "/plaza/api/attach", {
            "owner": owner, "adapter": adapter,
        })
        if status != 200 or not isinstance(payload, dict) or payload.get("owner") != owner:
            raise RecordError("어댑터를 꽂지 못했다.", 1)


def current_step(state: dict) -> dict | None:
    nxt = state.get("next")
    for step in state.get("steps") or []:
        if isinstance(step, dict) and step.get("n") == nxt:
            return step
    return None


def advance_once(server, handle, state: dict) -> None:
    step = current_step(state)
    if step is None:
        raise RecordError("다음 단계를 찾지 못했다.", 1)
    if step.get("status") == "waiting_confirm":
        owner = step.get("confirm_by")
        if not isinstance(owner, str):
            raise RecordError("확인 차례를 읽지 못했다.", 1)
        status, payload = call(server, handle, "POST", "/plaza/api/confirm", {"owner": owner})
    elif step.get("status") == "ready":
        status, payload = call(server, handle, "POST", "/plaza/api/advance", None)
    else:
        raise RecordError("광장 단계가 진행되지 않는다.", 1)
    require_progress(status, payload)


def reached(state: dict, start: int, end: int, seen: set[int]) -> list[int]:
    numbers = []
    for step in state.get("steps") or []:
        if not isinstance(step, dict):
            continue
        number = step.get("n")
        if not isinstance(number, int) or number < start or number > end or number in seen:
            continue
        if step.get("status") in {"done", "waiting_confirm"}:
            numbers.append(number)
    return numbers


def read_state(server, handle) -> dict:
    status, payload = call(server, handle, "GET", "/plaza/api/state", None)
    if status != 200:
        raise RecordError("실행 상태를 읽지 못했다.", 1)
    return as_state(payload)


def install_layout(browser) -> None:
    # 페이지 CSP가 인라인 style을 막으므로 검사기 스타일시트를 쓴다.
    browser.call("DOM.enable")
    browser.call("CSS.enable")
    frame_id = browser.call("Page.getFrameTree")["frameTree"]["frame"]["id"]
    created = browser.call("CSS.createStyleSheet", frameId=frame_id)
    browser.call("CSS.setStyleSheetText", styleSheetId=created["styleSheetId"], text=LAYOUT_CSS)


def show(browser, url: str, mode: str) -> str:
    browser.navigate(url)
    browser.wait(
        "Boolean(window.PlazaGame && window.PlazaGameLogic && "
        f"document.querySelector({json.dumps(MAP)}) && "
        "document.querySelector('.step-row') && "
        f"document.querySelector('#assistant-mode')?.value === {json.dumps(mode)})"
    )
    install_layout(browser)
    shown = ""
    if mode == "live":
        raw_model = browser.evaluate(
            "fetch('/plaza/api/state', {headers: {Accept: 'application/json'}})"
            ".then(response => response.json())"
            ".then(state => (state.live_ai && typeof state.live_ai.model === 'string') ? state.live_ai.model : '')",
            await_promise=True,
        )
        shown = visible_model(raw_model)
        if shown:
            label = json.dumps("모델 " + shown)
            browser.evaluate(
                "(() => { const banner = document.getElementById('live-banner');"
                "if (!banner) return false;"
                "let line = document.getElementById('record-model');"
                "if (!line) { line = document.createElement('span'); line.id = 'record-model';"
                "banner.appendChild(document.createTextNode(' ')); banner.appendChild(line); }"
                "line.textContent = " + label + "; return true; })()"
            )
    return shown


def bubble_tick(browser, number: int) -> int:
    source = (
        "(async () => {"
        f"const step = {int(number)};"
        "const logic = window.PlazaGameLogic;"
        "if (!logic) return null;"
        "const read = async (path) => {"
        "const response = await fetch(path, {headers: {Accept: 'application/json'}});"
        "if (!response.ok) return null;"
        "return response.json();"
        "};"
        "const state = await read('/plaza/api/state');"
        "const presentation = await read('/plaza/api/presentation');"
        "const audit = await read('/plaza/api/audit');"
        "if (!state || !presentation || !audit) return null;"
        "const steps = logic.publicResults(state, presentation, audit);"
        "const input = {state, steps, audit: {rows: steps.length ? audit.rows : []}};"
        "const script = logic.scriptFor(logic.eventsFromState(input));"
        "let tick = 0;"
        "for (const event of script) {"
        "const commands = event.commands || [];"
        "const walk = commands.find(item => item.type === 'walk');"
        "const bubble = commands.find(item => item.type === 'bubble');"
        "const approach = walk && Number.isInteger(walk.ticks) ? walk.ticks : 0;"
        "const span = bubble && Number.isInteger(bubble.ticks) ? bubble.ticks : 0;"
        "if (event.step === step && bubble) return tick + approach + Math.floor(span / 2);"
        "tick += approach + span + Math.max(1, approach);"
        "}"
        "return null;"
        "})()"
    )
    value = browser.evaluate(source, await_promise=True)
    if type(value) is not int or not 0 <= value <= 999_999:
        raise RecordError(f"{number}단계의 말풍선 시점을 찾지 못했다.", 1)
    return value


def wait_step_bubble(browser, number: int) -> None:
    browser.wait(
        f"document.querySelector({json.dumps(PROGRESS)})?.textContent === {json.dumps(f'{number}단계')} && "
        f"document.querySelectorAll({json.dumps(AVATAR + '[transform]')}).length === {len(ADAPTERS)} && "
        f"document.querySelector({json.dumps(BUBBLE)})?.getAttribute('visibility') === 'visible'",
        timeout=8,
    )


def focus_step(browser, number: int) -> None:
    ok = browser.evaluate(
        "(() => { const row = document.querySelector("
        + json.dumps(f'.step-row[data-n="{number}"]')
        + "); if (!row) return false;"
        "document.querySelectorAll('.step-row').forEach(item => item.classList.remove('is-record'));"
        "row.classList.add('is-record');"
        "const scroller = row.closest('.step-scroll');"
        "if (scroller) {"
        "const delta = row.getBoundingClientRect().top - scroller.getBoundingClientRect().top;"
        "scroller.scrollTop += delta - 8;"
        "}"
        "return true; })()"
    )
    if ok is not True:
        raise RecordError("단계 패널을 찾지 못했다.", 1)


def contains(outer: list[float], inner: list[float], margin: float = 0) -> bool:
    left, top, right, bottom = inner
    return (
        outer[0] + margin <= left < right <= outer[2] - margin
        and outer[1] + margin <= top < bottom <= outer[3] - margin
    )


def frame_geometry(browser) -> dict:
    selectors = json.dumps({
        "game": GAME, "map": MAP, "avatar": AVATAR, "bubble": BUBBLE,
        "panel": ".step-scroll", "row": ".step-row.is-record", "banner": "#live-banner",
    })
    return browser.evaluate(
        f"""(() => {{
            const selectors = {selectors};
            const get = key => document.querySelector(selectors[key]);
            const box = node => {{
                const {{left, top, right, bottom}} = node.getBoundingClientRect();
                return [left, top, right, bottom];
            }};
            const bubble = get('bubble');
            const background = bubble.querySelector('rect');
            const lines = [...bubble.querySelectorAll('tspan')].filter(line => line.textContent);
            const width = Number(background.getAttribute('width')) - 16;
            for (const line of lines) {{
                if (line.getComputedTextLength() > width) {{
                    line.setAttribute('lengthAdjust', 'spacingAndGlyphs');
                    line.setAttribute('textLength', width);
                }}
            }}
            const banner = get('banner');
            return {{
                viewport: [0, 0, innerWidth, innerHeight],
                game: box(get('game')), map: box(get('map')),
                panel: box(get('panel')), row: box(get('row')),
                actors: [...document.querySelectorAll(selectors.avatar), bubble].map(box),
                background: box(background), lines: lines.map(box),
                banner: banner ? box(banner) : null,
                notice: Boolean(banner?.textContent.includes({json.dumps(NOTICE)})),
            }};
        }})()"""
    )


def assert_frame(browser, mode: str) -> None:
    browser.settle()
    frame = frame_geometry(browser)
    viewport = [0, 0, WIDTH, HEIGHT]
    if (
        frame["viewport"] != viewport
        or not all(contains(viewport, frame[key]) for key in ("game", "map", "panel"))
        or not contains(frame["panel"], frame["row"], margin=1)
        or not all(contains(frame["map"], item, margin=2) for item in frame["actors"])
        or not frame["lines"]
        or not all(contains(frame["background"], line) for line in frame["lines"])
    ):
        raise RecordError("광장, 아바타, 말풍선 또는 단계 패널이 녹화 영역에서 잘린다.", 1)
    if mode == "live" and (
        not frame["notice"] or frame["banner"][1] >= 180 or not contains(viewport, frame["banner"])
    ):
        raise RecordError("실제 AI 안내가 화면 상단에 없다.", 1)
    text = browser.evaluate("document.body ? document.body.innerText : ''") or ""
    if not isinstance(text, str):
        raise RecordError("화면 글자를 읽지 못했다.", 1)
    key = os.environ.get(KEY_ENV, "")
    base = os.environ.get(BASE_ENV, "")
    if (key and key in text) or (base and base in text) or KEY_RE.search(text):
        raise RecordError("화면에 환경값이 보인다.", 1)


def capture_range(browser, url: str, server, handle, mode: str, start: int, end: int) -> tuple[list[bytes], str]:
    frames: list[bytes] = []
    seen: set[int] = set()
    shown = ""
    opened = False
    for _ in range(80):
        state = read_state(server, handle)
        fresh = reached(state, start, end, seen)
        if fresh:
            if not opened:
                shown = show(browser, url, mode)
                opened = True
            for number in fresh:
                tick = bubble_tick(browser, number)
                shown = show(browser, f"{url}?freeze={tick}", mode) or shown
                focus_step(browser, number)
                wait_step_bubble(browser, number)
                assert_frame(browser, mode)
                frames.append(browser.shoot())
                seen.add(number)
        if all(number in seen for number in range(start, end + 1)):
            return frames, shown
        if state.get("done") is True:
            break
        advance_once(server, handle, state)
        opened = False
    raise RecordError("요청한 단계까지 진행하지 못했다.", 1)


def encode(frames: list[bytes], out: Path, fps: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="plaza-record-frames-") as folder:
        directory = Path(folder)
        for index, data in enumerate(frames, 1):
            (directory / f"frame_{index:04d}.png").write_bytes(data)
        target = directory / "plaza.mp4"
        result = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps), "-start_number", "1",
                "-i", str(directory / "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(target),
            ],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if result.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
            detail = scrub(result.stderr.decode("utf-8", errors="replace"))[-400:]
            message = "영상을 만들지 못했다."
            if detail.strip():
                message = message + " " + detail.strip()
            raise RecordError(message, 1)
        try:
            os.replace(target, out)
        except OSError:
            shutil.move(target, out)


def record(mode: str, steps: tuple[int, int], out: Path, fps: int, theme: str, executable: str) -> str:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from web.harness.api import RunStore, handle
    from web.harness.server import HOST, Server

    shots = load_shots()
    stop = Stop()

    def on_signal(signum, frame):
        stop.run()
        raise SystemExit(1)

    previous_int = signal.signal(signal.SIGINT, on_signal)
    previous_term = signal.signal(signal.SIGTERM, on_signal)
    directory = TemporaryDirectory(prefix="plaza-record-")
    profile = TemporaryDirectory(prefix="plaza-record-chrome-")
    stop.add(profile.cleanup)
    stop.add(directory.cleanup)
    try:
        store = RunStore(Path(directory.name))
        server = Server(0, store)
        worker = Thread(target=server.serve_forever, name="plaza-record-http")
        worker.start()

        def stop_server() -> None:
            server.shutdown()
            worker.join(timeout=5)
            store.close()

        stop.add(stop_server)
        prepare_run(server, handle, mode)
        url = f"http://{HOST}:{server.server_port}/plaza/"
        browser = shots.Browser(executable, Path(profile.name))
        stop.add(browser.close)
        with browser:
            browser.prepare(WIDTH, HEIGHT, theme)
            frames, shown = capture_range(browser, url, server, handle, mode, steps[0], steps[1])
            expected = steps[1] - steps[0] + 1
            if len(frames) != expected:
                raise RecordError("프레임 수가 단계 수와 다르다.", 1)
        encode(frames, out, fps)
        return shown
    finally:
        signal.signal(signal.SIGINT, previous_int)
        signal.signal(signal.SIGTERM, previous_term)
        stop.run()


def main(argv: list[str] | None = None) -> int:
    parser = RecordParser(description="광장 말풍선과 판정 연출을 mp4로 녹화한다.")
    parser.add_argument("--mode", choices=("replay", "live"), default="replay")
    parser.add_argument("--steps", type=parse_steps, default=(1, 19))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fps", type=int, default=2)
    parser.add_argument("--theme", choices=("dark", "light"), default="dark")
    args = parser.parse_args(argv)
    if args.fps < 1 or args.fps > 30:
        parser.error("fps")
    if args.mode == "live" and not key_present():
        print(UNAVAILABLE, file=sys.stderr)
        return 3
    shots = load_shots()
    executable = shots.find_chromium()
    if executable is None or shutil.which("ffmpeg") is None:
        print(MISSING_TOOLS, file=sys.stderr)
        return 3
    try:
        shown = record(args.mode, args.steps, args.out, args.fps, args.theme, executable)
    except RecordError as exc:
        print(scrub(str(exc)), file=sys.stderr)
        return exc.code
    except shots.ShotError as exc:
        print(scrub(str(exc)), file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError) as exc:
        print(scrub(f"{type(exc).__name__}: {exc}"), file=sys.stderr)
        return 1
    count = args.steps[1] - args.steps[0] + 1
    if args.mode == "live":
        print(NOTICE)
        if shown:
            print("모델 " + shown)
    else:
        print("재현")
    print(f"프레임 {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
