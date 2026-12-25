"""(속성 ID 없음) 광장 아바타가 카드·배지 토큰을 쓰는지와 시드 42 감사 루트를 검증한다."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATIC = ROOT / "web/harness/static"
SCRIPTS = ROOT / "scripts"

_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def _rules(css_text):
    import importlib.util
    import sys

    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("ui_theme_check", SCRIPTS / "ui_theme_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rules = {}
    for scopes, name, value, _line in module.css_declarations(css_text):
        if len(scopes) != 1:
            continue
        for selector in module.selectors(scopes[0]):
            rules.setdefault(selector, {})[name] = value
    return rules


def test_live_p702_avatar_tokens():
    """아바타 스타일은 표면·배지 색·반지름·글자 토큰만 덮어쓰고 계약 문자열은 유지한다."""
    plaza = (STATIC / "plaza_game.css").read_text(encoding="utf-8")
    lines = plaza.splitlines()
    assert lines[0] == '@import url("avatars.css");'
    assert lines[1] == ".pg-card {"
    avatar = (STATIC / "avatars.css").read_text(encoding="utf-8")
    assert _HEX.search(avatar) is None
    assert "var(--pg-ink)" not in avatar
    assert "http://" not in avatar and "https://" not in avatar
    rules = _rules(avatar)
    assert rules[".pg-map .pg-avatar.pg-avatar-0"]["color"] == "var(--info)"
    assert rules[".pg-map .pg-avatar.pg-avatar-1"]["color"] == "var(--ok)"
    assert rules[".pg-map .pg-avatar.pg-avatar-2"]["color"] == "var(--wait)"
    pet = rules[".pg-map .pg-avatar .pg-pet"]
    assert pet["fill"] == "var(--surface)"
    assert pet["stroke"] == "currentColor"
    assert pet["stroke-width"] == "1px"
    plate = rules[".pg-map .pg-avatar .pg-nameplate"]
    assert plate["fill"] == "var(--surface)"
    assert plate["stroke"] == "currentColor"
    assert plate["stroke-width"] == "1px"
    assert plate["rx"] == "var(--radius)"
    name = rules[".pg-map .pg-avatar .pg-name"]
    assert name["fill"] == "var(--text)"
    assert name["font-family"] == "var(--font-ui)"
    assert name["font-size"] == "16px"
    mark = rules[".pg-map .pg-avatar .pg-mark"]
    assert mark["fill"] == "currentColor"
    assert mark["font-family"] == "var(--font-ui)"
    assert mark["font-size"] == "16px"
    assert "prefers-reduced-motion" in avatar

    harness = _rules((STATIC / "harness.css").read_text(encoding="utf-8"))
    import sys
    sys.path.insert(0, str(SCRIPTS))
    from ui_spec_check import contrast_ratio

    palettes = {
        "light": harness[":root"],
        "dark": harness[':root[data-theme="dark"]'],
    }
    for theme, palette in palettes.items():
        surface = palette["--surface"]
        for token in ("--text", "--info", "--ok", "--wait"):
            ratio = contrast_ratio(palette[token], surface)
            assert ratio >= 4.5, (theme, token, ratio)

    js = (STATIC / "plaza_game.js").read_text(encoding="utf-8")
    assert "window.PlazaGame = { mount, update };" in js
    assert '주인 ${"ABC"[index]}' in js
    assert "pg-avatar pg-avatar-" in js
    for badge in ("✓ 허용", "⏳ 확인 대기", "✕ 거부"):
        assert badge in js
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="plaza-game"' in html
    demo = (STATIC / "plaza_game_demo.html").read_text(encoding="utf-8")
    assert 'id="plaza-game"' in demo


def test_live_p702_same_seed_audit_root(tmp_path, monkeypatch):
    """시드 42 광장 자동 실행 두 번의 노드별 감사 루트가 같다."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
    assert set(first) == {"gateway", "private-A", "private-B", "private-C", "shared"}
