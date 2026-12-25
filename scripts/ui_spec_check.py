#!/usr/bin/env python3
"""KAK-42 화면 규격을 정적으로 점검한다."""

import argparse
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re


ROOT = Path(__file__).resolve().parents[1]
SCREENS = ("chat", "harness", "mesh")
COLOR_NAMES = "--bg --surface --surface-2 --border --text --muted --accent --ok --wait --deny --info --code-bg".split()
COLORS = {
    "dark": dict(zip(COLOR_NAMES, "#0d0f12 #14171c #1b1f26 #2a3039 #e7e9ee #8e97a6 #7aa2f7 #3fb950 #d6a21a #f2564b #58a6ff #0a0c0f".split(), strict=True)),
    "light": dict(zip(COLOR_NAMES, "#ffffff #f7f7f8 #ececf0 #e3e3e8 #0d0d0f #5f6673 #3b5bdb #1a7f37 #9a6700 #cf222e #0969da #f3f4f6".split(), strict=True)),
}
COMMON = {
    "--radius": ("12px",),
    "--gap": ("8px", "8px 12px 16px 24px"),
    "--font-ui": ('"Pretendard","Noto Sans KR",system-ui,sans-serif',),
    "--font-mono": ('ui-monospace,"JetBrains Mono","D2Coding",Menlo,monospace',),
}
CHECKS = {
    "tokens": "규격 토큰",
    "contrast": "글자 대비",
    "hex": "하드코딩 색",
    "url": "외부 URL",
    "script": "외부 스크립트",
    "form": "폼 제출",
    "theme": "테마 선로딩",
    "touch": "터치 최소 높이",
    "motion": "움직임 줄이기",
    "owner": "주인 표기",
}
HEX = re.compile(r"(?<![\w-])#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{4}|[0-9a-f]{3})(?![\w-])", re.I)
OWNER = re.compile(r"(?<![\w-])owner-[A-Z](?![\w-])")
THEME = re.compile(r""":root\s*\[\s*data-theme\s*=\s*(['"]?)(dark|light)\1\s*\]""")
CSS_PART = re.compile(r"""(/\*.*?\*/)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|url\([^)]*\))|([{};])""", re.S | re.I)
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|[/\\]{2})", re.I)


@dataclass
class Result:
    check: str
    status: str
    detail: str
    ratio: float | None = None


def finding(check, issue, success, failure="FAIL"):
    return Result(check, failure if issue else "PASS", issue or success)


def contrast_ratio(foreground: str, background: str) -> float:
    """불투명 sRGB 색의 WCAG 상대 휘도로 대비비를 계산한다."""
    def luminance(color):
        if re.fullmatch(r"#[0-9a-f]{3}(?:[0-9a-f]{3})?", color, re.I) is None:
            raise ValueError("불투명 sRGB 16진 색이 필요하다")
        digits = color[1:]
        if len(digits) == 3:
            digits = "".join(channel * 2 for channel in digits)
        channels = [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return sum(v * weight for v, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

    low, high = sorted((luminance(foreground), luminance(background)))
    return (high + 0.05) / (low + 0.05)


def css_declarations(source):
    """선택자, 속성, 값과 원문 위치를 순서대로 읽는다."""
    def blank(match):
        return "".join("\n" if char == "\n" else " " for char in match[0])

    source = CSS_PART.sub(lambda match: blank(match) if match[1] else match[0], source)
    scopes = []
    start = 0
    for match in CSS_PART.finditer(source):
        if not match[3]:
            continue
        chunk = source[start:match.start()]
        delimiter = match[3]
        if delimiter == "{":
            scopes.append(chunk.strip())
        elif scopes:
            declaration = re.fullmatch(r"\s*([\w-]+)\s*:\s*(.*?)\s*", chunk, re.S)
            if declaration and not scopes[-1].startswith("@"):
                line = source.count("\n", 0, start + declaration.start(1)) + 1
                yield tuple(scopes), *declaration.groups(), line
            if delimiter == "}":
                scopes.pop()
        start = match.end()


def external(value):
    value = re.sub(r"[\r\n\t]", "", value or "").strip()
    return bool(EXTERNAL.match(value))


def asset_name(value):
    if not value or external(value):
        return ""
    return PurePosixPath(re.split(r"[?#]", value.strip(), maxsplit=1)[0]).name


class Page(HTMLParser):
    """진입 문서의 링크, head 로딩 순서와 사용자 문구를 수집한다."""

    def __init__(self, source):
        super().__init__()
        self.in_head = False
        self.head_tags = []
        self.urls = []
        self.scripts = []
        self.forms = []
        self.stylesheets = []
        self.inline_css = []
        self.style_attributes = []
        self.in_style = False
        self.owner_lines = set()
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        line = self.getpos()[0]
        if tag == "head":
            self.in_head = True
        elif self.in_head and not (tag == "meta" and "charset" in attrs):
            self.head_tags.append((tag, attrs))
        if tag == "style":
            self.in_style = True
        if attrs.get("style"):
            self.style_attributes.append("\n" * (line - 1) + "element {" + attrs["style"] + "}")
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            self.stylesheets.append(asset_name(attrs.get("href")))
        if tag == "script" and external(attrs.get("src")):
            self.scripts.append(line)
        if tag == "form" or "formaction" in attrs or "onsubmit" in attrs:
            self.forms.append(line)
        for name, value in attributes:
            if name in {"href", "src", "action", "formaction", "poster", "data", "cite", "xlink:href", "ping", "srcset"}:
                values = re.split(r"[\s,]+", value or "") if name in {"ping", "srcset"} else [value]
                if any(external(item) for item in values):
                    self.urls.append(line)
            if name == "content" and (attrs.get("http-equiv") or "").lower() == "refresh":
                redirect = re.search(r"""\burl\s*=\s*['"]?(.*)""", value or "", re.I)
                if redirect and external(redirect[1]):
                    self.urls.append(line)
            if name in {"alt", "title", "aria-label", "placeholder", "aria-description"} and OWNER.search(value or ""):
                self.owner_lines.add(line)

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        line = self.getpos()[0]
        if self.in_style:
            self.inline_css.append(("\n" * (line - 1)) + data)
        self.owner_lines.update(line + data.count("\n", 0, hit.start()) for hit in OWNER.finditer(data))

    def early_theme(self):
        if not self.head_tags:
            return False
        tag, attrs = self.head_tags[0]
        return (
            tag == "script"
            and asset_name(attrs.get("src")) == "theme.js"
            and not {"async", "defer", "nomodule"}.intersection(attrs)
            and (attrs.get("type") or "").strip().lower() in {"", "text/javascript", "application/javascript"}
        )


def css_checks(loaded, all_css):
    defaults = {}
    palettes = {theme: {} for theme in COLORS}
    touch = motion = False
    for source in loaded:
        for scopes, name, value, _ in css_declarations(source):
            if len(scopes) == 1:
                for selector in scopes[0].split(","):
                    theme = THEME.fullmatch(selector.strip())
                    if theme:
                        palettes[theme[2]][name] = value
                    elif selector.strip() == ":root":
                        defaults[name] = value
            height = re.fullmatch(r"(\d+(?:\.\d+)?)px(?:\s*!important)?", value, re.I)
            touch |= name in {"min-height", "min-block-size"} and bool(height and float(height[1]) >= 44)
            motion |= any(re.search(
                r"^@media\b.*\(\s*prefers-reduced-motion\s*:\s*(?:reduce|no-preference)\s*\)",
                scope, re.I | re.S,
            ) for scope in scopes[:-1])

    for theme, expected in COLORS.items():
        palette = palettes[theme]
        wrong = [f"{key}={palette.get(key, '누락')} (기준 {value})"
                 for key, value in expected.items() if palette.get(key) != value]
        yield finding("tokens", f"{theme}: " + ", ".join(wrong) if wrong else "", f"{theme} 색 토큰 일치")
        common = defaults | palette
        wrong = [f"{key}={common.get(key, '누락')}" for key, allowed in COMMON.items()
                 if re.sub(r"\s*,\s*", ",", " ".join(common.get(key, "").split())) not in allowed]
        yield finding("tokens", f"{theme} 공통: " + ", ".join(wrong) if wrong else "", f"{theme} 공통 토큰 일치")
        for foreground in ("--text", "--muted"):
            for background in ("--bg", "--surface", "--surface-2", "--code-bg"):
                pair = f"{theme} {foreground} / {background}"
                try:
                    ratio = contrast_ratio(palette[foreground], palette[background])
                except (KeyError, ValueError):
                    yield Result("contrast", "FAIL", f"{pair} · 색 토큰 누락 또는 형식 불일치")
                else:
                    yield Result("contrast", "PASS" if ratio >= 4.5 else "FAIL", pair, ratio)

    hits = []
    for path, source in all_css:
        for _, name, value, line in css_declarations(source):
            if name.startswith("--"):
                continue
            color_value = CSS_PART.sub(lambda match: "" if match[2] else match[0], value)
            hits.extend(f"{path}:{line} {match[0]}" for match in HEX.finditer(color_value))
    yield finding("hex", ", ".join(hits), "토큰 밖 16진 색 없음", "WARN")
    yield finding("touch", "" if touch else "최소 44px 높이 선언 없음", "최소 44px 높이 선언 있음")
    yield finding("motion", "" if motion else "움직임 설정 미디어 규칙 없음", "움직임 설정 미디어 규칙 있음")


def js_owner_lines(source):
    # 문구와 직접 출력하는 리터럴을 검사하고 내부 주인 키는 건너뛴다.
    literals = re.compile(r"""//[^\n]*|/\*.*?\*/|(["'`])((?:\\.|(?!\1).)*)\1""", re.S)
    for match in literals.finditer(source):
        if not match[1]:
            continue
        value = match[2]
        direct_output = re.search(r"\.(?:textContent|innerText|innerHTML)\s*=\s*$", source[:match.start()])
        if OWNER.search(value) and (direct_output or re.search(r"[가-힣]|\s|>", value)):
            yield source.count("\n", 0, match.start()) + 1


def inspect_screen(directory):
    files = {
        path.relative_to(directory).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(directory.rglob("*"))
        if path.is_file() and path.suffix in {".css", ".html", ".js"}
    }
    page = Page(files.get("index.html", ""))
    html_files = {name: Page(source) for name, source in files.items() if name.endswith(".html")}
    css = [(name, source) for name, source in files.items() if name.endswith(".css")]
    inline = [
        (name, source)
        for name, parsed in html_files.items()
        for source in parsed.inline_css + parsed.style_attributes
    ]
    loaded = [files[name] for name in page.stylesheets if name in files] + page.inline_css
    yield from css_checks(loaded, css + inline)
    for key, lines, success in (
        ("url", page.urls, "외부 URL 없음"),
        ("script", page.scripts, "외부 스크립트 없음"),
        ("form", page.forms, "폼 제출 없음"),
    ):
        detail = ", ".join(f"index.html:{line}" for line in sorted(set(lines)))
        yield finding(key, detail or ("index.html 누락" if "index.html" not in files else ""), success)
    theme_ok = page.early_theme() and "theme.js" in files
    yield finding("theme", "" if theme_ok else "head 첫 로딩 요소에 로컬 동기 theme.js 필요", "로컬 동기 theme.js 선로딩")
    owners = []
    for name, source in files.items():
        if name in html_files:
            lines = html_files[name].owner_lines
        elif name.endswith(".js"):
            lines = js_owner_lines(source)
        else:
            lines = (line for _, prop, value, line in css_declarations(source)
                     if prop == "content" and OWNER.search(value))
        owners.extend(f"{name}:{line}" for line in sorted(set(lines)))
    yield finding("owner", ", ".join(owners), "주인 식별자가 남은 정적 문구 없음")


def markdown_cell(value):
    return value.replace("|", r"\|").replace("\n", " ")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--screen", choices=SCREENS, help="점검할 화면")
    parser.add_argument("--json", action="store_true", help="JSON으로 출력")
    parser.add_argument("--list", action="store_true", help="화면과 점검 항목 표시")
    args = parser.parse_args(argv)
    screens = (args.screen,) if args.screen else SCREENS
    if args.list:
        if args.json:
            print(json.dumps({"screens": screens, "checks": CHECKS}, ensure_ascii=False, indent=2))
        else:
            print("화면: " + ", ".join(screens))
            for key, label in CHECKS.items():
                print(f"{key}\t{label}")
        return 0

    report = {screen: list(inspect_screen(ROOT / "web" / screen / "static")) for screen in screens}
    if args.json:
        print(json.dumps({screen: [asdict(row) for row in rows] for screen, rows in report.items()},
                         ensure_ascii=False, indent=2))
    else:
        for screen, rows in report.items():
            print(f"## {screen}\n")
            print("| 점검 항목 | 판정 | 상세 | 대비비 |")
            print("| --- | --- | --- | --- |")
            for row in rows:
                ratio = f"{row.ratio:.2f}:1" if row.ratio is not None else "—"
                print(f"| {CHECKS[row.check]} | {row.status} | {markdown_cell(row.detail)} | {ratio} |")
            print()
    return int(any(row.status == "FAIL" for rows in report.values() for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
