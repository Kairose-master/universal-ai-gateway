"""(속성 ID 없음) LIVE-P641 화면 규격 점검기와 LIVE-P647 세 화면 적합을 확인한다."""

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ui_spec_check.py"
SPEC = importlib.util.spec_from_file_location("ui_spec_check", SCRIPT)
check = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check
SPEC.loader.exec_module(check)


def test_live_p641_contrast_and_hex_warning():
    css = """
    /* color: #abc; */
    :root[data-theme="dark"] {
      --text: #fff;
      --bg: #000;
      --muted: #111;
    }
    #abc { color: #123456; fill: url(#def); }
    """
    rows = list(check.css_checks([css], [("sample.css", css)]))
    white = next(row for row in rows if row.detail == "dark --text / --bg")
    muted = next(row for row in rows if row.detail == "dark --muted / --bg")
    warning = next(row for row in rows if row.check == "hex")
    assert white.status == "PASS"
    assert white.ratio == 21
    assert check.contrast_ratio("#777777", "#ffffff") < 4.5
    assert muted.status == "FAIL"
    assert warning.status == "WARN"
    assert warning.detail == "sample.css:8 #123456"


def test_live_p641_index_constraints(tmp_path):
    (tmp_path / "theme.js").write_text("", encoding="utf-8")
    index = tmp_path / "index.html"
    index.write_text(
        """<html><head>
        <meta charset="utf-8">
        <script src="/static/theme.js"></script>
        <script src="&#47;/example.invalid/code.js"></script>
        </head><body>
        <!-- <form action="https://example.invalid"> -->
        <a href=" HTTPS://example.invalid ">링크</a>
        <form><button>제출</button></form>
        <p data-owner="owner-A" aria-label="주인 A">주인 A</p>
        <p>owner-B 차례</p>
        </body></html>
        """, encoding="utf-8",
    )
    rows = {row.check: row for row in check.inspect_screen(tmp_path)}
    assert rows["url"].detail == "index.html:4, index.html:7"
    assert rows["script"].detail == "index.html:4"
    assert rows["form"].detail == "index.html:8"
    assert rows["owner"].detail == "index.html:10"
    assert rows["theme"].status == "PASS"
    index.write_text(index.read_text(encoding="utf-8").replace(
        '<script src="/static/theme.js">', '<script defer src="/static/theme.js">',
    ), encoding="utf-8")
    assert next(row for row in check.inspect_screen(tmp_path) if row.check == "theme").status == "FAIL"


def test_live_p641_bad_option():
    script = Path(check.__file__)
    for option in ("--bogus", "--screen=unknown"):
        result = subprocess.run(
            [sys.executable, str(script), option], capture_output=True, check=False,
        )
        assert result.returncode == 2
        assert result.stdout == b""


def test_live_p641_screen_json_and_exit(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    static = tmp_path / "web" / "chat" / "static"
    static.mkdir(parents=True)
    (static / "theme.js").touch()
    index = static / "index.html"
    index.write_text(
        '<head><script src="theme.js"></script><link rel="stylesheet" href="app.css"></head>',
        encoding="utf-8",
    )
    css = [":root {"]
    css.extend(f"{name}: {values[0]};" for name, values in check.COMMON.items())
    css.append("}")
    for theme, palette in check.COLORS.items():
        css.append(f':root[data-theme="{theme}"] {{')
        css.extend(f"{name}: {value};" for name, value in palette.items())
        css.append("}")
    css.extend((
        "button { min-height: 44px; background: #123; }",
        "@media (prefers-reduced-motion: reduce) { button { transition: none; } }",
    ))
    (static / "app.css").write_text("\n".join(css), encoding="utf-8")
    assert check.main(["--screen", "chat", "--json"]) == 0
    first = capsys.readouterr().out
    report = json.loads(first)
    assert list(report) == ["chat"]
    assert {row["status"] for row in report["chat"]} == {"PASS", "WARN"}
    assert check.main(["--screen", "chat", "--json"]) == 0
    assert capsys.readouterr().out == first
    index.write_text(index.read_text(encoding="utf-8") + "<form></form>", encoding="utf-8")
    assert check.main(["--screen", "chat"]) == 1
    assert "| 폼 제출 | FAIL |" in capsys.readouterr().out
    assert check.main(["--list", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["screens"] == ["chat", "harness", "mesh"]


def _gap_by_theme(directory: Path) -> dict[str, str | None]:
    files = {
        path.name: path.read_text(encoding="utf-8")
        for path in directory.iterdir()
        if path.is_file() and path.suffix in {".css", ".html", ".js"}
    }
    page = check.Page(files.get("index.html", ""))
    loaded = [files[name] for name in page.stylesheets if name in files] + page.inline_css
    defaults: dict[str, str] = {}
    palettes = {theme: {} for theme in check.COLORS}
    for source in loaded:
        for scopes, name, value, _line in check.css_declarations(source):
            if name != "--gap" or len(scopes) != 1:
                continue
            for selector in scopes[0].split(","):
                theme = check.THEME.fullmatch(selector.strip())
                if theme:
                    palettes[theme[2]][name] = value
                elif selector.strip() == ":root":
                    defaults[name] = value
    return {theme: (defaults | palette).get("--gap") for theme, palette in palettes.items()}


def test_live_p647_screens_pass():
    """(속성 ID 없음) 세 화면의 규격 FAIL은 0건이고 데모 JSON의 주인 키는 owner-A, owner-B, owner-C다."""
    root = Path(check.__file__).resolve().parents[1]
    for screen in check.SCREENS:
        directory = root / "web" / screen / "static"
        rows = list(check.inspect_screen(directory))
        failed = [f"{row.check}: {row.detail}" for row in rows if row.status == "FAIL"]
        assert failed == [], screen
        assert check.Page((directory / "index.html").read_text(encoding="utf-8")).early_theme()
        assert _gap_by_theme(directory) == {"dark": "8px", "light": "8px"}
    demo_path = root / "web/harness/static/plaza_game_demo.html"
    demo = demo_path.read_text(encoding="utf-8")
    assert check.OWNER.search(demo) is None
    state = json.loads(re.search(r'id="plaza-demo-state">\s*(.*?)\s*</script>', demo, re.S)[1])
    assert state["owners"] == ["owner-A", "owner-B", "owner-C"]
    assert len(state["steps"]) == 18
