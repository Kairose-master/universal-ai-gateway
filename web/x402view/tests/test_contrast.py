"""(속성 ID 없음) LIVE-P686 결제 화면의 글자 대비, 코드 크기, 터치 높이이다."""

import re
from pathlib import Path

from scripts.ui_spec_check import COLORS, HEX, contrast_ratio, css_declarations

HTML = Path(__file__).resolve().parents[1] / "index.html"
PAIRS = (
    ("body", "--text", "--bg"),
    ("code", "--text", "--code-bg"),
    (".challenge", "--wait", "li", "--surface"),
    (".success", "--ok", "li", "--surface"),
    (".note", "--muted", "body", "--bg"),
    (".export-link", "--accent", ".export-link", "--surface"),
    (".transaction-choice:checked + label", "--ok", ".transaction", "--surface"),
    (".transaction-timeline span", "--muted", ".transaction", "--surface"),
    (".summary dt", "--muted", ".summary a", "--surface"),
    ("select", "--text", "--surface-2"),
)
OWN_BACKGROUND = {"code", ".export-link", "select", "body"}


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


def test_live_p686_x402_pairs():
    """LIVE-P686 결제 글자는 규격 토큰 위에서 4.5:1 이상이고 코드는 15px이다."""
    _html, css = style_text()
    rules = rule_map(css)
    weak = {"--ok", "--wait", "--info"}
    weak_fill = {"var(--surface-2)", "var(--code-bg)"}
    for selector, props in rules.items():
        color = props.get("color", "")
        fill = props.get("background", props.get("background-color", ""))
        assert not (color in {f"var({name})" for name in weak} and fill in weak_fill), selector
    for theme, expected in COLORS.items():
        colors = palette(rules, theme)
        assert {key: colors.get(key) for key in expected} == expected
        for item in PAIRS:
            if len(item) == 3:
                selector, foreground, background = item
                fill_selector = selector
            else:
                selector, foreground, fill_selector, background = item
            assert token(rules[selector]["color"]) == foreground
            fill_prop = rules[fill_selector]
            fill_name = "background" if "background" in fill_prop else "background-color"
            assert token(fill_prop[fill_name]) == background
            ratio = contrast_ratio(colors[foreground], colors[background])
            assert ratio >= 4.5, (theme, selector, ratio)
    assert rules["body"]["font-size"] == "16px"
    assert rules["code"]["font-size"] == "15px"
    assert rules["ol"]["gap"] == "var(--gap-4)"
    assert rules[".rec ol"]["gap"] == "var(--gap-4)"
    assert rules[".transaction-choice"]["width"] == "44px"
    assert rules[".transaction-choice"]["height"] == "44px"
    assert rules["main"]["margin"] == "24px auto"
    stray = [
        f"{line} {name} {value}"
        for _scopes, name, value, line in css_declarations(css)
        if not name.startswith("--") and HEX.search(value)
    ]
    assert stray == []
    assert "prefers-reduced-motion" in css
    assert set(OWN_BACKGROUND).issubset(rules)
    matched = False
    for media in re.finditer(r"@media screen and \(max-width: (\d+)px\)\s*\{", css):
        if not 390 <= int(media[1]) <= 799:
            continue
        end = css.find("\n  }", media.end())
        block = css[media.end():end]
        rule = re.search(r"\.transaction-controls select\s*\{([^}]+)\}", block)
        height = rule and re.search(r"min-height:\s*(\d+)px", rule[1])
        choice = re.search(r"\.transaction-choice\s*\{([^}]+)\}", block)
        matched = bool(
            height and int(height[1]) >= 44 and choice and "width: 44px" in choice[1]
        )
    assert matched
