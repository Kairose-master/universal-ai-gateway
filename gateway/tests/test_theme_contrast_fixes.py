"""(속성 ID 없음) 두 테마의 판정 배지 대비와 색 선언을 확인한다."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"


@pytest.fixture
def theme_check(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import ui_theme_check

    return ui_theme_check


def test_live_p671_no_theme_findings(theme_check):
    prefixes = ("web/chat/static/", "web/harness/static/", "web/mesh/static/")
    findings = [
        finding for finding in theme_check.static_findings(ROOT)
        if finding[1].startswith(prefixes)
        and not finding[1].startswith("web/harness/static/plaza_game.css:")
        and ".css:" in finding[1]
    ]
    assert findings == []


def css_rules(theme_check, screen, filename):
    css = (ROOT / "web" / screen / "static" / filename).read_text(encoding="utf-8")
    rules = {}
    for scopes, name, value, _ in theme_check.css_declarations(css):
        if len(scopes) == 1:
            for selector in theme_check.selectors(scopes[0]):
                rules.setdefault(selector, {})[name] = value
    return rules


def resolve_color(value, palette, local):
    if value.startswith("var(") and value.endswith(")"):
        token = value[4:-1]
        if token in local:
            return resolve_color(local[token], palette, {})
        return palette[token]
    return value


def test_live_p671_badge_contrast(theme_check):
    from ui_spec_check import contrast_ratio

    palettes = {"chat": "app.css", "mesh": "memory_map.css", "harness": "harness.css"}
    badges = (
        ("chat", "harness-stream.css", ".stream-decision.tone-pending", ".stream-decision.tone-pending", "--wait"),
        ("chat", "harness-panel.css", ".harness-panel-pending", ".harness-panel-pending", "--wait"),
        ("mesh", "memory_map.css", ".ok", ".badge", "--ok"),
        ("harness", "audit_view.css", '.av-decision[data-decision="allow"]', ".av-decision", "--ok"),
        ("harness", "audit_view.css", '.av-decision[data-decision="pending"]', ".av-decision", "--wait"),
        ("harness", "audit_view.css", '.av-decision[data-decision="deny"]', ".av-decision", "--deny"),
    )
    for screen, filename, foreground_rule, background_rule, token in badges:
        rules = css_rules(theme_check, screen, filename)
        palette_rules = css_rules(theme_check, screen, palettes[screen])
        for theme in theme_check.THEMES:
            palette = palette_rules[":root"] | palette_rules[f':root[data-theme="{theme}"]']
            local = rules[background_rule] | rules[foreground_rule]
            foreground = resolve_color(local["color"], palette, local)
            background = resolve_color(local["background"], palette, local)
            assert foreground == palette[token], (screen, theme, foreground_rule)
            assert contrast_ratio(foreground, background) >= 4.5, (
                screen, theme, foreground_rule, foreground, background,
            )
