#!/usr/bin/env python3
"""주요 화면의 평균 해시를 기록하고 기준과 비교한다."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import struct
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

if __package__:
    from . import ui_shots as shots
else:
    import ui_shots as shots

WIDTH, HEIGHT = 1440, 810
SCREENS = ("chat", "harness", "mesh", "audit", "status", "x402", "plaza")
NAMES = tuple(f"{screen}-{theme}" for screen in SCREENS for theme in shots.THEMES)
ALGORITHM = "ahash-8x8"
HASH_PATTERN = re.compile(r"[0-9a-f]{16}")


def fingerprint(png: bytes, image_module) -> dict:
    with image_module.open(io.BytesIO(png), formats=("PNG",)) as image:
        width, height = image.size
        # 축소 과정에서 셀의 평균 밝기를 정수로 반올림하지 않는다.
        reduced = image.convert("L").convert("F").resize((8, 8), image_module.Resampling.BOX)
        pixels = struct.unpack("=64f", reduced.tobytes())
    total = sum(pixels)
    bits = 0
    for pixel in pixels:
        bits = (bits << 1) | (pixel * 64 > total)
    return {"hash": f"{bits:016x}", "width": width, "height": height}


def differences(baseline: dict, current: dict, threshold: int) -> list[tuple]:
    rows = []
    for name in NAMES:
        before, after = baseline[name], current[name]
        distance = (int(before["hash"], 16) ^ int(after["hash"], 16)).bit_count()
        old_size = (before["width"], before["height"])
        new_size = (after["width"], after["height"])
        if distance > threshold or old_size != new_size:
            rows.append((name, distance, old_size, new_size))
    return rows


def read_baseline(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("algorithm") != ALGORITHM:
        raise ValueError("기준 해시 알고리즘을 확인한다.")
    rows = data.get("screens")
    if not isinstance(rows, dict) or rows.keys() != set(NAMES):
        raise ValueError("기준 파일에 화면과 테마 14종이 있어야 한다.")
    for name, row in rows.items():
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("hash"), str)
            or not HASH_PATTERN.fullmatch(row["hash"])
            or any(type(row.get(key)) is not int or row[key] <= 0 for key in ("width", "height"))
        ):
            raise ValueError(f"기준 파일의 {name} 해시 또는 크기가 올바르지 않다.")
    return rows


def start_server(cleanup, label, module, args, env, *, health="/", builder=False):
    port = shots.free_port()
    origin = f"http://127.0.0.1:{port}"
    if builder:
        env = dict(env, BUILDER_PORT=str(port))
        pattern = rf"builder-ready mode=demo port=({port}) "
    else:
        args = ["--port", str(port), *args]
        pattern = rf"({re.escape(origin)})/"
    try:
        server = shots._launch(
            "harness", [sys.executable, "-m", module, *args], env,
            re.compile(pattern), origin + health, origin,
        )
    except shots.ShotError as error:
        raise shots.ShotError(f"{label} 기동 실패. {error}") from error
    cleanup.callback(server.stop)
    return origin


def finish_harness(url: str) -> None:
    """실제 API가 가리키는 주인과 단계만 진행한다."""
    for _ in range(40):
        state = harness_request(url, "state")
        action, owner = shots.harness_action(state)
        if action == "done":
            return
        if action == "attach":
            harness_request(url, action, {"owner": owner, "adapter": "anthropic"})
        elif action == "confirm":
            harness_request(url, action, {"owner": owner})
        elif action == "advance":
            harness_request(url, action, {})
        else:
            break
    raise shots.ShotError("하네스 실행을 완료하지 못했다.")


def harness_request(url: str, action: str, payload: dict | None = None) -> dict:
    method = "GET" if payload is None else "POST"
    body = None if payload is None else json.dumps(payload).encode()
    status, data = shots.http_request(url + "api/" + action, method, body, timeout=30)
    if status != 200:
        raise shots.ShotError(f"하네스 {action} 응답이 {status}이다.")
    result = json.loads(data)
    if result.get("ok") is False:
        raise shots.ShotError(f"하네스 {action} 실패. {result.get('reason', '')}")
    return result


def local_tokens() -> str:
    # 빌더의 표준 인증 설정에 이 실행에서만 쓰는 토큰을 준다.
    actors = (*shots.OWNERS, "orchestrator")
    return json.dumps({actor: token_urlsafe(32) for actor in actors})


def capture(executable: str, image_module) -> dict:
    root = shots.ROOT
    env = {
        **{key: os.environ[key] for key in ("PATH", "HOME") if key in os.environ},
        "LANG": "C.UTF-8",
        "PYTHONPATH": os.pathsep.join(map(str, (root / "gateway", root))),
        "PYTHONHASHSEED": "0",
        "PYTHONUNBUFFERED": "1",
    }
    with TemporaryDirectory(prefix="ui-snapshot-guard-") as temporary, ExitStack() as cleanup:
        directory = Path(temporary)
        result = directory / "b3.json"
        with result.open("wb") as output:
            subprocess.run(
                [sys.executable, str(root / "gateway/scripts/scenario_b3_copurchase.py"),
                 "--seed", "42", "--payment", "x402", "--json"],
                cwd=root, env=env, stdout=output, check=True, timeout=120,
            )
        urls = cleanup.enter_context(shots.boot_servers(("chat", "mesh")))
        builder_env = dict(
            env, DEMO_MODE="1", BUILDER_SURFACE="demo",
            GATEWAY_MCP_HTTP_HOST="127.0.0.1",
            GATEWAY_CONNECTION_TOKEN=local_tokens(),
            TMPDIR=temporary,
        )
        builder = start_server(
            cleanup, "빌더", "deploy.builder_app", [], builder_env,
            health="/plaza/api/state", builder=True,
        )
        urls["harness"] = urls["plaza"] = builder + "/plaza/"
        urls["status"] = start_server(
            cleanup, "상태", "web.status.server",
            ["--mesh", str(shots.MESH_STATE), "--x402", str(result),
             "--chat", str(root / "demo/traces/w2.json")], env, health="/api/board",
        )
        urls["x402"] = start_server(
            cleanup, "x402", "web.x402view.server", ["--result", str(result)], env,
        )
        return capture_pages(executable, directory / "profile", urls, image_module)


def capture_pages(executable, profile, urls, image_module) -> dict:
    rows = {}
    harness_url = urls["harness"]
    with shots.Browser(executable, profile) as browser:
        for screen in SCREENS:
            if screen == "audit":
                finish_harness(harness_url)
            for theme in shots.THEMES:
                name = f"{screen}-{theme}"
                try:
                    png = capture_page(browser, urls, screen, theme)
                    rows[name] = fingerprint(png, image_module)
                except shots.ShotError as error:
                    raise shots.ShotError(f"{name} 캡처 실패. {error}") from error
    return rows


def capture_page(browser, urls, screen, theme) -> bytes:
    if screen in ("chat", "harness", "mesh", "plaza"):
        shot = shots.Shot(screen, "first", WIDTH, HEIGHT, theme)
        return shots.capture_static(browser, urls, shot)

    browser.prepare(WIDTH, HEIGHT, theme)
    if screen == "audit":
        browser.navigate(urls["harness"] + f"?snapshot={theme}")
        browser.wait("Boolean(document.querySelector('#audit-view tbody tr[data-av-key]'))")
        browser.settle()
        browser.evaluate("document.querySelector('#audit').scrollIntoView({block:'start'})")
        browser.settle()
        image = browser.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        png = base64.b64decode(image["data"])
        shots.png_size(png, WIDTH, HEIGHT)
        return png

    browser.navigate(urls[screen] + "/")
    selector = "main section" if screen == "status" else "#transactions-title"
    browser.wait(f"Boolean(document.querySelector({json.dumps(selector)}))")
    return browser.shoot()



def main(argv: list[str] | None = None) -> int:
    parser = shots.ShotParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", type=Path, metavar="파일.json")
    mode.add_argument("--check", type=Path, metavar="파일.json")
    parser.add_argument("--threshold", type=int, default=10, metavar="거리")
    args = parser.parse_args(argv)
    if not 0 <= args.threshold <= 64:
        parser.error("--threshold는 0부터 64까지의 정수다.")
    if args.check is not None:
        try:
            baseline = read_baseline(args.check)
        except (OSError, ValueError) as error:
            parser.error(f"기준 파일을 읽을 수 없다. {error}")

    try:
        from PIL import Image
    except ImportError:
        print("Pillow가 필요하다. Pillow가 설치된 파이썬 환경에서 다시 실행한다.", file=sys.stderr)
        return 3
    executable = shots.find_chromium()
    if executable is None:
        print("Chromium 실행 파일이 필요하다. Chromium을 설치한 뒤 다시 실행한다.", file=sys.stderr)
        return 3

    try:
        current = capture(executable, Image)
        if args.record is not None:
            data = {"algorithm": ALGORITHM, "screens": current}
            args.record.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"화면 {len(current)}종을 기록했다.")
            return 0
    except (shots.ShotError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"스냅샷 처리 실패. {error}", file=sys.stderr)
        return 1

    changed = differences(baseline, current, args.threshold)
    if not changed:
        print(f"화면 {len(current)}종이 허용 범위에 있다. 임계값 {args.threshold}")
        return 0
    print(f"변화 감지. 임계값 {args.threshold}")
    print("| 화면 | 해밍 거리 | 기준 크기 | 현재 크기 |")
    print("| --- | ---: | --- | --- |")
    for name, distance, (old_w, old_h), (new_w, new_h) in changed:
        print(f"| {name} | {distance} | {old_w}x{old_h} | {new_w}x{new_h} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
