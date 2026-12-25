"""Static contracts for the chat layout at mobile widths."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def test_mobile_width_stylesheet_is_scoped_and_loaded_after_app() -> None:
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    stylesheets = re.findall(r'<link rel="stylesheet" href="([^"]+)">', page)
    assert stylesheets.index("/static/app.css") < stylesheets.index("/static/mobile.css")

    css = (STATIC / "mobile.css").read_text(encoding="utf-8").strip()
    media = re.fullmatch(r"@media \(max-width: 640px\)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", css)
    assert media is not None


def test_mobile_width_releases_fixed_tracks_and_collapses_drawers() -> None:
    css = (STATIC / "mobile.css").read_text(encoding="utf-8")
    media_body = css.split("{", 1)[1].rsplit("}", 1)[0]
    rules = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]+)\}", media_body):
        declarations = {
            name.strip(): value.strip()
            for name, value in (item.split(":", 1) for item in body.split(";") if item.strip())
        }
        for selector in selectors.split(","):
            rules.setdefault(selector.strip(), {}).update(declarations)

    for selector in (".app", ".app.panel-collapsed", ".root-row"):
        assert rules[selector]["grid-template-columns"] == "minmax(0, 1fr)"
    for selector in (".sidebar", ".panel"):
        assert rules[selector]["width"] == "auto"
        assert rules[selector]["visibility"] == "hidden"
        assert rules[f"{selector}.open"]["visibility"] == "visible"
