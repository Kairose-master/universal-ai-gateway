"""(속성 ID 없음) LIVE-P686 상황판의 글자 대비, 본문 크기, 섹션 간격이다."""

import re
from pathlib import Path

from scripts.ui_spec_check import COLORS, HEX, THEME, contrast_ratio, css_declarations

HTML = Path(__file__).resolve().parents[1] / "index.html"
PAIRS = (
    ("body", "--text", "body", "--bg"),
    (".status", "--ok", ".status", "--surface"),
    (".issue .status", "--wait", ".issue .status", "--surface"),
    ("dt", "--muted", "section", "--surface"),
    (".screen-nav a", "--text", ".screen-nav a", "--surface"),
    ("#theme-toggle", "--text", "#theme-toggle", "--surface"),
)


def style_text():
    html = HTML.read_text(encoding="utf-8")
    return html, html.split("<style>", 1)[1].split("</style>", 1)[0]


def rule_map(css):
    rules = {}
    for scopes, name, value, _line in css_declarations(css):
        if any(scope.lstrip().startswith("@") for scope in scopes):
            continue
        for part in scopes[-1].split(","):
            rules.setdefault(" ".join(part.split()), {})[name.strip()] = value.strip()
    return rules


def palette(rules, theme):
    return rules.get(":root", {}) | rules.get(f':root[data-theme="{theme}"]', {})


def token(value):
    match = re.fullmatch(r"var\((--[\w-]+)\)", value.strip())
    assert match, value
    return match[1]


def test_live_p686_status_pairs():
    """LIVE-P686 상황판 글자는 규격 토큰 위에서 4.5:1 이상이고 섹션 간격은 24px이다."""
    _html, css = style_text()
    rules = rule_map(css)
    for theme, expected in COLORS.items():
        colors = palette(rules, theme)
        assert {key: colors.get(key) for key in expected} == expected
        for selector, foreground, fill_selector, background in PAIRS:
            assert token(rules[selector]["color"]) == foreground
            assert token(rules[fill_selector]["background"]) == background
            ratio = contrast_ratio(colors[foreground], colors[background])
            assert ratio >= 4.5, (theme, selector, ratio)
    assert rules["body"]["font-size"] == "16px"
    assert rules["section"]["gap"] == "24px"
    assert rules["section"]["padding"] == "24px"
    assert rules["section"]["background"] == "var(--surface)"
    stray = [
        f"{line} {name} {value}"
        for _scopes, name, value, line in css_declarations(css)
        if not name.startswith("--") and HEX.search(value)
    ]
    assert stray == []
    assert "prefers-reduced-motion" in css
    matched = False
    for media in re.finditer(r"@media screen and \(max-width: (\d+)px\)\s*\{", css):
        if not 390 <= int(media[1]) <= 799:
            continue
        end = css.find("\n  }", media.end())
        block = css[media.end():end]
        rule = re.search(r"header a\s*\{([^}]+)\}", block)
        height = rule and re.search(r"min-height:\s*(\d+)px", rule[1])
        matched = bool(height and int(height[1]) >= 44)
    assert matched
    for theme in COLORS:
        assert THEME.fullmatch(f':root[data-theme="{theme}"]')
