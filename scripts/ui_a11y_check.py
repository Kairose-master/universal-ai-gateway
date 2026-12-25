#!/usr/bin/env python3
"""채팅, 하네스 광장, 메시 지도의 접근성과 화면 폭을 점검한다."""

import argparse
import json
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from ui_spec_check import ROOT, SCREENS, contrast_ratio, css_declarations, markdown_cell

THEMES = ("dark", "light")
WIDTHS = (390, 768, 1440)
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
CONTROL = {"button", "input", "textarea", "select"}
HEADINGS = {f"h{level}": level for level in range(1, 7)}
VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]+))?\)")
ROOT_SELECTOR = re.compile(
    r"""(?P<base>:root|html|\.[\w-]+)?"""
    r"""(?:\[\s*data-theme\s*=\s*(?P<quote>['"]?)(?P<theme>dark|light)(?P=quote)\s*\])?"""
)
SCHEME = re.compile(r"@media\s*\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)")


@dataclass
class Element:
    tag: str
    attrs: dict
    line: int
    parent: "Element | None" = None
    parts: list = field(default_factory=list)

    def text(self, *, referenced=False):
        if self.tag in {"script", "style", "template"}:
            return ""
        if not referenced and ("hidden" in self.attrs or self.attrs.get("aria-hidden") == "true"):
            return ""
        if self.tag == "img":
            return self.attrs.get("alt", "")
        return " ".join(
            part.text(referenced=referenced) if isinstance(part, Element) else part
            for part in self.parts
        ).strip()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.nodes = []
        self.stack = []
        self.feed(source)
        self.close()
        self.ids = {}
        for node in self.nodes:
            if node.attrs.get("id"):
                self.ids.setdefault(node.attrs["id"], node)

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        node = Element(tag, {key: value or "" for key, value in attrs}, self.getpos()[0], parent)
        if parent is not None:
            parent.parts.append(node)
        self.nodes.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].parts.append(data)

    def name(self, node):
        attrs = node.attrs
        refs = [self.ids[key] for key in attrs.get("aria-labelledby", "").split() if key in self.ids]
        if any(ref.attrs.get("aria-label", "").strip() or ref.text(referenced=True) for ref in refs):
            return True
        if attrs.get("aria-label", "").strip():
            return True
        labels = (item for item in self.nodes if item.tag == "label")
        if any(label.text() and (
            (attrs.get("id") and label.attrs.get("for") == attrs["id"])
            or ("for" not in label.attrs and any(label is p for p in node.ancestors()))
        ) for label in labels):
            return True
        if node.tag == "button" or attrs.get("role") == "button":
            return bool(node.text() or attrs.get("title", "").strip())
        if node.tag == "input":
            kind = attrs.get("type", "").lower()
            if kind in {"submit", "reset"}:
                return True
            attribute = {"button": "value", "image": "alt"}.get(kind)
            if attribute and attrs.get(attribute, "").strip():
                return True
        return bool(attrs.get("title", "").strip())


@dataclass
class Row:
    check: str
    status: str
    location: str
    detail: str


def element_checks(document, path):
    html = next((node for node in document.nodes if node.tag == "html"), None)
    lang = html.attrs.get("lang", "").strip() if html else ""
    if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang):
        yield Row("언어", "FAIL", path, "html 요소에 언어 태그가 필요하다.")
    previous = 0
    for node in document.nodes:
        if any(parent.tag == "template" for parent in node.ancestors()):
            continue
        attrs = node.attrs
        location = f"{path}:{node.line}"
        element = f"<{node.tag}>" + (f" #{attrs['id']}" if attrs.get("id") else "")
        if node.tag == "img" and "alt" not in attrs:
            yield Row("대체 텍스트", "FAIL", location, f"{element} alt 누락")
        if (node.tag in CONTROL or attrs.get("role") == "button") and not (
            node.tag == "input" and attrs.get("type", "").lower() == "hidden"
        ) and not document.name(node):
            yield Row("접근 가능한 이름", "FAIL", location, f"{element} 이름 누락")
        if node.tag in HEADINGS and not any(
            "hidden" in item.attrs or item.attrs.get("aria-hidden") == "true"
            for item in (node, *node.ancestors())
        ):
            level = HEADINGS[node.tag]
            if level > previous + 1:
                before = f"h{previous}" if previous else "첫 제목"
                yield Row("제목 순서", "FAIL", location, f"{before} → h{level}")
            previous = level


def stylesheets(document, directory, page):
    for node in document.nodes:
        if node.tag == "style":
            yield page.name, "\n" * (node.line - 1) + "".join(
                part for part in node.parts if isinstance(part, str)
            )
        if node.tag != "link" or "stylesheet" not in node.attrs.get("rel", "").lower().split():
            continue
        href = re.split(r"[?#]", node.attrs.get("href", ""), maxsplit=1)[0]
        if not href or href.startswith("//") or ":" in href:
            continue
        candidates = [directory / Path(href).name] if href.startswith("/") else [page.parent / href]
        for path in candidates:
            if path.resolve().is_relative_to(directory.resolve()) and path.is_file():
                yield path.relative_to(directory).as_posix(), path.read_text(encoding="utf-8")


def resolve_color(value, palette):
    visited = set()
    while match := VAR.fullmatch(value):
        key, fallback = match.groups()
        if key in visited:
            return ""
        visited.add(key)
        value = palette.get(key, (fallback or "").strip())
    return value


def palette_for(declarations, theme, root_classes):
    values = {}
    for _, scopes, prop, value, _ in declarations:
        if not prop.startswith("--"):
            continue
        if len(scopes) > 1 and not all(
            (match := SCHEME.fullmatch(scope)) and match[1] == theme for scope in scopes[:-1]
        ):
            continue
        scores = []
        for selector in scopes[-1].split(","):
            selector = selector.strip()
            match = ROOT_SELECTOR.fullmatch(selector)
            if match is None or match["theme"] not in {None, theme}:
                continue
            base = match["base"]
            if base is None or base in {":root", "html"} or base[1:] in root_classes:
                scores.append((int(bool(match["theme"])) + int(bool(base and base != "html")),
                               int(base == "html")))
        if scores and max(scores) >= values.get(prop, ((-1, -1), ""))[0]:
            values[prop] = (max(scores), value)
    return {prop: value for prop, (_, value) in values.items()}


def focus_indicator(prop, value):
    if prop not in {"outline", "outline-style", "box-shadow", "border", "border-style",
                    "border-color", "background", "background-color", "text-decoration"}:
        return False
    return not re.search(r"^(?:none|hidden|transparent|unset|initial|inherit|0(?:px)?)(?:\s|$)", value)


def contrast_checks(declarations, page, root_classes):
    pairs = {}
    rules = {}
    for path, scopes, prop, value, line in declarations:
        if prop in {"color", "background", "background-color"}:
            rule = rules.setdefault((path, scopes), {})
            rule["color" if prop == "color" else "background"] = (value, line)
    for (path, scopes), rule in rules.items():
        if rule.keys() == {"color", "background"}:
            foreground, line = rule["color"]
            background, _ = rule["background"]
            if VAR.fullmatch(foreground) or VAR.fullmatch(background):
                pairs.setdefault((foreground, background), f"{path}:{line} {scopes[-1]}")
    for theme in THEMES:
        palette = palette_for(declarations, theme, root_classes)
        base = {
            (foreground, background): page
            for foreground in ("--text", "--fg", "--muted")
            for background in ("--bg", "--surface", "--surface-2", "--code-bg")
            if foreground in palette and background in palette
        }
        checks = {(f"var({fg})", f"var({bg})"): path for (fg, bg), path in base.items()}
        checks.update(pairs)
        measured = 0
        for (foreground, background), location in checks.items():
            fg, bg = (resolve_color(value, palette) for value in (foreground, background))
            try:
                ratio = contrast_ratio(fg, bg)
            except ValueError:
                continue
            measured += 1
            detail = f"{theme} {foreground} / {background} ({fg} / {bg}) · {ratio:.2f}:1"
            yield Row("대비", "PASS" if ratio >= 4.5 else "FAIL", location, detail)
        if not measured:
            yield Row("대비", "SKIP", page, f"{theme} 계산 가능한 전경·배경 쌍 없음")


def inspect_screen(directory):
    pages = sorted(directory.rglob("*.html"))
    if not pages:
        yield Row("문서", "FAIL", "—", "HTML 문서를 찾지 못했다.")
    for page in pages:
        path = page.relative_to(directory).as_posix()
        document = Document(page.read_text(encoding="utf-8"))
        issues = list(element_checks(document, path))
        for check in ("언어", "대체 텍스트", "접근 가능한 이름", "제목 순서"):
            yield from ([row for row in issues if row.check == check]
                        or [Row(check, "PASS", path, "정적 위반 없음")])
        declarations = [
            (css_path, scopes, prop, value, line)
            for css_path, source in stylesheets(document, directory, page)
            for scopes, prop, value, line in css_declarations(source)
        ]
        visible = any(
            ":focus-visible" in scopes[-1] and focus_indicator(prop, value)
            for _, scopes, prop, value, _ in declarations
        )
        detail = "표시 선언 있음" if visible else "연결된 CSS에 표시 선언 없음"
        yield Row("키보드 포커스 표시", "PASS" if visible else "FAIL", path, detail)
        root_classes = next((node.attrs.get("class", "").split()
                             for node in document.nodes if node.tag == "html"), [])
        yield from contrast_checks(declarations, path, root_classes)



def focused_element(browser):
    info = browser.evaluate("""(() => {
        const el = document.activeElement;
        if (!el || el === document.body || el === document.documentElement) return null;
        const key = el.id ? '#' + el.id : el.localName +
            [...el.attributes].filter(attr => ['data-action', 'data-owner', 'data-speed'].includes(attr.name))
                .map(attr => '[' + attr.name + '=' + attr.value + ']').join('');
        const interactive = el.matches('a[href], button, input, select, textarea, summary, [role="button"], [role="tab"]');
        return {key, interactive, hidden: Boolean(el.closest('[aria-hidden="true"]'))};
    })()""")
    if info is None:
        return None
    remote = browser.call("Runtime.evaluate", expression="document.activeElement")["result"]["objectId"]
    try:
        nodes = browser.call("Accessibility.getPartialAXTree", objectId=remote, fetchRelatives=False)["nodes"]
    finally:
        browser.call("Runtime.releaseObject", objectId=remote)
    node = nodes[0] if nodes else {}
    info["name"] = " ".join(node.get("name", {}).get("value", "").split())
    info["backend"] = node.get("backendDOMNodeId")
    return info


def browser_rows(browser, screen, width, theme):
    location = f"{width}px · {theme}"
    viewport, content, scroll_range = browser.evaluate("""(() => {
        const el = document.scrollingElement;
        el.scrollLeft = el.scrollWidth;
        const range = el.scrollLeft;
        el.scrollLeft = 0;
        return [el.clientWidth, el.scrollWidth, range];
    })()""")
    detail = f"뷰포트 {viewport}px · 문서 {content}px · 가로 이동 {scroll_range}px"
    yield Row("가로 넘침", "FAIL" if content > viewport else "PASS", location, detail)

    initial = focused_element(browser)
    if initial is not None:
        detail = f"{initial['name'] or '이름 없음'} ({initial['key']})"
        yield Row("초기 포커스", "INFO", location, detail)
    stops = []
    visited = set()
    for index in range(1, 11):
        for event in ("keyDown", "keyUp"):
            browser.call("Input.dispatchKeyEvent", type=event, key="Tab", code="Tab",
                         windowsVirtualKeyCode=9, nativeVirtualKeyCode=9)
        info = focused_element(browser)
        if info is None:
            break
        if info["backend"] is not None:
            if info["backend"] in visited:
                break
            visited.add(info["backend"])
        name = info["name"] or "이름 없음"
        stops.append(f"{index}. {name} ({info['key']})")
        if info["hidden"] or (info["interactive"] and not info["name"]):
            detail = "접근성 트리에서 숨긴 요소에 포커스됨" if info["hidden"] else "조작 요소에 이름 없음"
            yield Row("Tab 순서", "FAIL", location, f"{index}. {info['key']} · {detail}")
    status = "INFO" if stops else "FAIL"
    yield Row("Tab 순서", status, location, " → ".join(stops) or f"{screen}의 첫 포커스 대상 없음")


@contextmanager
def fresh_tab(browser):
    original = browser.session
    browser.session = None
    target = browser.call("Target.createTarget", url="about:blank")["targetId"]
    try:
        browser.session = browser.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        browser.call("Page.bringToFront")
        yield
    finally:
        browser.session = None
        browser.script_id = None
        try:
            browser.call("Target.closeTarget", targetId=target)
        finally:
            browser.session = original


def inspect_browser(screens):
    from harness_browser_smoke import SKIPPED, find_chromium
    from ui_shots import Browser, Shot, ShotError, boot_servers, open_shot, shot_url

    executable = find_chromium()
    if executable is None:
        return [("Chromium", [Row("브라우저", "SKIP", "—", SKIPPED)])]
    reports = []
    try:
        with TemporaryDirectory(prefix="ui-a11y-") as directory:
            with boot_servers(screens) as urls, Browser(executable, Path(directory)) as browser:
                for screen in screens:
                    rows = []
                    reports.append((screen, rows))
                    for width in WIDTHS:
                        for theme in THEMES:
                            shot = Shot(screen, "first", width, 810, theme)
                            try:
                                with fresh_tab(browser):
                                    open_shot(browser, urls, shot)
                                    expected = json.dumps(shot_url(urls, shot))
                                    browser.wait(f"location.href === {expected} && document.readyState === 'complete'")
                                    browser.settle()
                                    rows.extend(browser_rows(browser, screen, width, theme))
                            except (ShotError, OSError) as error:
                                rows.append(Row("브라우저", "FAIL", f"{width}px · {theme}", str(error)))
    except (ShotError, OSError) as error:
        reports.append(("Chromium", [Row("브라우저", "FAIL", "—", str(error))]))
    return reports


def print_rows(screen, rows):
    print(f"## {screen}\n")
    print("| 점검 항목 | 판정 | 위치 | 상세 |")
    print("| --- | --- | --- | --- |")
    for row in rows:
        print("| " + " | ".join(map(markdown_cell, (row.check, row.status, row.location, row.detail))) + " |")
    print()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT, help="점검할 저장소 경로")
    parser.add_argument("--screen", choices=SCREENS, help="점검할 화면")
    parser.add_argument("--browser", action="store_true", help="Chromium에서 가로 넘침과 첫 10개 Tab 대상을 점검한다.")
    args = parser.parse_args(argv)
    if args.browser and args.root.resolve() != ROOT:
        parser.error("--browser는 도구가 있는 저장소에서 실행한다.")
    screens = (args.screen,) if args.screen else SCREENS
    failed = False
    for screen in screens:
        rows = list(inspect_screen(args.root / "web" / screen / "static"))
        print_rows(screen, rows)
        failed |= any(row.status == "FAIL" for row in rows)
    if args.browser:
        for screen, rows in inspect_browser(screens):
            print_rows(f"{screen} · Chromium", rows)
            failed |= any(row.status == "FAIL" for row in rows)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
