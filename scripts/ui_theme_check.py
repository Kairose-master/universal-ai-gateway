#!/usr/bin/env python3
"""화면 CSS와 Chromium의 테마 일관성을 점검한다."""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import re
import sys
from collections import defaultdict
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import ui_shots as shots
from ui_spec_check import HEX, ROOT, css_declarations, markdown_cell

THEMES = ("dark", "light")
THEME_ATTR = re.compile(r"""\[\s*data-theme\s*=\s*(['"]?)(dark|light)\1\s*\]""", re.I)
SCHEME = re.compile(r"\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)", re.I)
STYLE = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)
RGB = re.compile(r"(?<![\w-])rgba?\(", re.I)
NUMBER = re.compile(r"(?<![\w.-])[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?%?", re.I)
CSS_FUNCTION_PART = re.compile(r"[()]|--[\w-]+")
NON_COLOR = re.compile(r"""url\((?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^'")])*\)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.I)
SELECTOR_PART = re.compile(r"""\([^()]*\)|\[[^\[\]]*\]|,""")
PALETTE = re.compile(r":root|html|\.pg-demo-theme")


def stylesheets(root):
    paths = set(root.glob("web/*/static/**/*.css"))
    paths.update(root.glob("web/*/static/**/*.html"))
    paths.update(root.glob("web/*/index.html"))
    for path in sorted(paths):
        source = path.read_text(encoding="utf-8")
        relative = path.relative_to(root)
        group = relative.parts[1]
        if path.suffix == ".css":
            yield group, relative.as_posix(), source
        else:
            for block in STYLE.finditer(source):
                offset = source.count("\n", 0, block.start(1))
                yield group, relative.as_posix(), "\n" * offset + block[1]


def selectors(source):
    start = 0
    for part in SELECTOR_PART.finditer(source):
        if part[0] == ",":
            yield source[start:part.start()].strip()
            start = part.end()
    yield source[start:].strip()


def theme_scopes(scopes):
    for selector in selectors(scopes[-1]):
        theme = THEME_ATTR.search(selector)
        base = " ".join(THEME_ATTR.sub("", selector).split()) or ":root"
        parents = []
        modes = {theme[2].lower()} if theme else set(THEMES)
        for scope in scopes[:-1]:
            scheme = SCHEME.search(scope) if scope.startswith("@media") else None
            if scheme:
                modes &= {scheme[1].lower()}
                scope = SCHEME.sub("", scope)
                scope = re.sub(r"^@media\s*(?:and\s+)?|\s+and\s*$", "", scope).strip()
            if scope:
                parents.append(scope)
        if modes:
            base = base.replace(":not([data-theme])", "") or ":root"
            yield (*parents, base), modes


def has_color_literal(value):
    value = NON_COLOR.sub("", value)
    if HEX.search(value):
        return True
    for function in RGB.finditer(value):
        depth = 1
        start = function.end()
        for token in CSS_FUNCTION_PART.finditer(value, start):
            if token[0] == "(":
                depth += 1
            elif token[0] == ")":
                depth -= 1
                if depth == 0:
                    channels = CSS_FUNCTION_PART.sub("", value[start:token.start()])
                    if NUMBER.search(channels):
                        return True
                    break
    return False


def static_findings(root):
    definitions = defaultdict(dict)
    findings = set()
    for group, path, source in stylesheets(root):
        for scopes, name, value, line in css_declarations(source):
            place = f"{path}:{line}"
            scope_modes = list(theme_scopes(scopes))
            custom = name.startswith("--")
            if custom:
                for scope, modes in scope_modes:
                    for mode in modes:
                        definitions[group, scope, name].setdefault(mode, place)
            palette = custom and all(PALETTE.fullmatch(scope[-1]) for scope, _ in scope_modes)
            if not palette and has_color_literal(value):
                findings.add(("하드코딩 색", place, " / ".join(scopes), f"{name}: {value}"))

    for (_, scope, name), locations in definitions.items():
        if len(locations) == 1:
            present, place = next(iter(locations.items()))
            absent = next(mode for mode in THEMES if mode != present)
            findings.add(("변수 누락", place, " / ".join(scope), f"{name} ({absent} 누락)"))
    return sorted(findings, key=lambda row: (row[1].rsplit(":", 1)[0], int(row[1].rsplit(":", 1)[1]), row))


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        print("| " + " | ".join(markdown_cell(str(cell)) for cell in row) + " |")


SCREENS = ("chat", "harness", "mesh", "audit", "plaza", "x402", "status")
SCENARIOS = {"chat": "confirm", "harness": "first", "mesh": "mid", "plaza": "mid"}
DEFAULT_OUT = ROOT / "handoff/ux-refs/after"

# 픽셀 평균은 화면 전체를 읽고 대비는 뷰포트에 보이는 텍스트의 계산 색으로 구한다.
# 배경 이미지, 요소 불투명도와 SVG 내부 페인트가 걸린 글자는 표본에서 제외한다.
SAMPLE = r"""
(() => {
  const context = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
  const parse = value => {
    context.clearRect(0, 0, 1, 1);
    context.fillStyle = value;
    context.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = context.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = (top, bottom) => bottom.map((v, i) => top[i] * top[3] + v * (1 - top[3]));
  const base = getComputedStyle(document.documentElement).colorScheme.startsWith("dark") ? 18 : 255;
  const canvas = [base, base, base];
  const background = element => {
    const layers = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.opacity !== "1" || style.backgroundImage !== "none") return null;
      const layer = parse(style.backgroundColor);
      layers.push(layer);
      if (layer[3] === 1) break;
    }
    return layers.reverse().reduce((under, layer) => over(layer, under), canvas);
  };
  const name = element => element.tagName.toLowerCase() +
    (element.id ? "#" + element.id : [...element.classList].slice(0, 2).map(s => "." + s).join(""));
  const samples = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const element = node.parentElement;
    if (!node.textContent.trim() || !(element instanceof HTMLElement) ||
        ["SCRIPT", "STYLE"].includes(element.tagName)) continue;
    const style = getComputedStyle(element);
    if (style.visibility !== "visible" || element.closest(":disabled")) continue;
    const range = new Range();
    range.selectNodeContents(node);
    const visible = [...range.getClientRects()].some(rect => {
      const x = (Math.max(rect.left, 0) + Math.min(rect.right, innerWidth)) / 2;
      const y = (Math.max(rect.top, 0) + Math.min(rect.bottom, innerHeight)) / 2;
      const hit = document.elementFromPoint(x, y);
      return rect.width > 0 && rect.height > 0 && rect.right > 0 && rect.bottom > 0 &&
        rect.left < innerWidth && rect.top < innerHeight && hit &&
        (hit.contains(element) || element.contains(hit));
    });
    if (!visible) continue;
    const bg = background(element);
    if (bg) samples.push([name(element), bg, over(parse(style.color), bg)]);
  }
  return {bg: background(document.body), applied: document.documentElement.dataset.theme || "—", samples};
})()
"""


@contextmanager
def serve(server):
    with server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def extra_servers(stack, temporary, screens):
    if not {"x402", "status"}.intersection(screens):
        return {}
    # 저장소의 모의 결제 시나리오에서 두 서버가 읽을 기록을 만든다.
    sys.path.insert(0, str(ROOT))
    from web.status.server import Server as StatusServer
    from web.x402view.server import Server as ReceiptServer

    b3 = temporary / "b3.json"
    with b3.open("wb") as output:
        subprocess.run(
            [sys.executable, "gateway/scripts/scenario_b3_copurchase.py",
             "--seed", "42", "--payment", "x402", "--json"],
            cwd=ROOT, env=shots.child_env(), stdout=output, check=True, timeout=180,
        )
    urls = {}
    if "x402" in screens:
        urls["x402"] = stack.enter_context(serve(ReceiptServer(0, b3)))
    if "status" in screens:
        urls["status"] = stack.enter_context(serve(StatusServer(0, {
            "mesh": ROOT / "web/mesh/fixtures/m2-state.json",
            "x402": b3,
            "chat": ROOT / "demo/traces/w2.json",
        })))
    return urls


def completed_audit(url):
    def request(route, method="GET", data=None):
        status, body = shots.http_request(
            url + "api/" + route, method,
            None if data is None else json.dumps(data).encode(),
        )
        if status != 200:
            raise shots.ShotError(f"감사 준비 중 {route} HTTP {status}")
        return json.loads(body)

    for _ in range(40):
        kind, owner = shots.harness_action(request("state"))
        if kind == "done":
            return request("audit")["summary"]
        if kind == "attach":
            request(kind, "POST", {"owner": owner, "adapter": "anthropic"})
        elif kind == "confirm":
            request(kind, "POST", {"owner": owner})
        elif kind == "advance":
            request(kind, "POST", {})
        else:
            break
    raise shots.ShotError("감사 화면을 위한 재현 실행이 멈췄다.")


def open_page(browser, urls, screen, width, theme, audit):
    browser.prepare(width, 810, theme)
    # 제품의 theme.js 적용 여부를 관찰한다. 수집기가 data-theme을 대신 붙이지 않는다.
    browser.call("Page.removeScriptToEvaluateOnNewDocument", identifier=browser.script_id)
    browser.script_id = browser.call(
        "Page.addScriptToEvaluateOnNewDocument",
        source=shots.theme_source(theme).replace("root.dataset.theme = theme;", ""),
    )["identifier"]
    if screen in SCENARIOS:
        url = shots.shot_url(urls, shots.Shot(screen, SCENARIOS[screen], width, 810, theme))
        ready = shots.READY[screen]
    elif screen == "audit":
        url = urls["harness"]
        ready = f"document.querySelectorAll('.av-table tbody tr').length === {int(audit['rows'])}"
    else:
        url = urls[screen]
        ready = "Boolean(document.querySelector('main'))"
    browser.navigate("about:blank")
    browser.wait("location.href === 'about:blank'")
    browser.navigate(url)
    browser.wait(f"location.href === {json.dumps(url)} && document.readyState === 'complete' && ({ready})")
    if screen == "audit":
        browser.settle()
        # 동적 표가 만들어진 뒤 앵커에 맞춘다. 이동 애니메이션은 캡처에 넣지 않는다.
        browser.evaluate("""
            history.replaceState(null, "", "#audit");
            document.querySelector("#audit-view").scrollIntoView({behavior: "instant", block: "start"});
            const menu = document.querySelector("#nav-toggle").getBoundingClientRect();
            if (menu.height) {
                document.querySelector(".workspace").scrollBy({top: -menu.bottom - 8, behavior: "instant"});
            }
        """)


def brightness(channels):
    return sum(value * weight for value, weight in zip(channels, (0.2126, 0.7152, 0.0722)))


def luminance(channels):
    return brightness(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                      for value in (channel / 255 for channel in channels))


def contrast(bg, fg):
    low, high = sorted((luminance(bg), luminance(fg)))
    return (high + 0.05) / (low + 0.05)


def measure(browser, path, image_module):
    png = browser.shoot()
    sample = browser.evaluate(SAMPLE)
    with image_module.open(io.BytesIO(png)) as image:
        histogram = image.convert("RGB").histogram()
        means = [
            sum(value * count for value, count in enumerate(histogram[i:i + 256])) / (image.width * image.height)
            for i in (0, 256, 512)
        ]
    path.write_bytes(png)
    return brightness(means), sample


def rgb(channels):
    return "#" + "".join(f"{round(channel):02x}" for channel in channels)


def browser_rows(screen, width, theme, pixel_mean, sample):
    bg = sample["bg"]
    wrong_bg = bg is not None and ((brightness(bg) >= 128) != (theme == "light"))
    # 화면 바탕과 캡처 전체가 같은 방향이면 뒤집힌 바탕으로 판정한다.
    wrong = wrong_bg and ((pixel_mean >= 128) != (theme == "light"))
    measured = [(contrast(back, front), name, back, front) for name, back, front in sample["samples"]]
    minimum = min(measured, default=None)
    low = sum(ratio < 4.5 for ratio, *_ in measured)
    detail = f"{minimum[0]:.2f}:1 {minimum[1]} {rgb(minimum[3])}/{rgb(minimum[2])}" if minimum else "표본 없음"
    flags = [label for check, label in ((wrong, "반대 테마 배경"), (low, "대비 미달")) if check]
    return (screen, width, theme, sample["applied"], f"{pixel_mean:.2f}", rgb(bg) if bg else "—",
            detail, f"{low}/{len(measured)}", ", ".join(flags) or "통과"), bool(flags)


def inspect_browser(executable, screens, directory, image_module):
    rows = []
    failed = False
    with TemporaryDirectory(prefix="ui-theme-") as temp, ExitStack() as stack:
        temporary = Path(temp)
        core = tuple("harness" if screen == "audit" else screen
                     for screen in screens if screen in (*SCENARIOS, "audit"))
        urls = stack.enter_context(shots.boot_servers(core))
        urls.update(extra_servers(stack, temporary, screens))
        browser = stack.enter_context(shots.Browser(executable, temporary / "chromium"))
        # 페이지가 참조하는 로컬 자산만 렌더링한다.
        browser.call("Network.enable")
        browser.call("Network.setBlockedURLs", urlPatterns=[{"urlPattern": "http://127.0.0.1:*", "block": False},
                                  {"urlPattern": "http://*", "block": True},
                                  {"urlPattern": "https://*", "block": True}])
        directory.mkdir(parents=True, exist_ok=True)
        for screen in screens:
            audit = completed_audit(urls["harness"]) if screen == "audit" else None
            for width, _ in shots.WIDTHS:
                for theme in THEMES:
                    open_page(browser, urls, screen, width, theme, audit)
                    path = directory / f"q819-{screen}-{width}-{theme}.png"
                    row, violation = browser_rows(screen, width, theme, *measure(browser, path, image_module))
                    rows.append(row)
                    failed |= violation
    table(("화면", "폭", "요청", "data-theme", "평균 밝기", "배경",
           "최소 대비 · 선택자 · 전경/배경", "대비 미달/표본", "판정"), rows)
    return failed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT, help="정적 점검의 저장소 경로")
    parser.add_argument("--browser", action="store_true", help="루프백 화면의 두 테마를 Chromium으로 점검한다.")
    parser.add_argument("--screens", nargs="+", choices=SCREENS, default=SCREENS,
                        help="브라우저 점검 대상 화면")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="스크린샷을 저장할 경로")
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        parser.error("저장소 경로가 디렉터리여야 한다.")
    try:
        findings = static_findings(args.root)
    except (OSError, UnicodeError) as error:
        print(f"CSS를 읽지 못했다. {error}", file=sys.stderr)
        return 1
    table(("판정", "위치", "규칙", "상세"), findings)
    failed = bool(findings)
    if args.browser:
        print()
        executable = shots.find_chromium()
        if executable is None:
            print("Chromium이 없어 브라우저 점검을 건너뛴다.", file=sys.stderr)
            return int(failed)
        try:
            from PIL import Image
            screens = tuple(screen for screen in SCREENS if screen in args.screens)
            failed |= inspect_browser(executable, screens, args.out, Image)
        except (ImportError, OSError, ValueError, subprocess.SubprocessError, shots.ShotError) as error:
            print(f"브라우저 점검 실패. {error}", file=sys.stderr)
            return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
