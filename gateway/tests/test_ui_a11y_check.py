"""LIVE-P655의 정적 위반 검출과 표 재현성을 확인한다."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ui_a11y_check.py"
CSS = """<style>
:root { --text: #111; --bg: #fff; }
:root[data-theme="dark"] { --text: #eee; --bg: #111; }
button:focus-visible { outline: 2px solid; }
</style>"""


def check(*options):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *options],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("markup", "css", "message"), [
    ('<img src="sample.png">', "", "<img> alt 누락"),
    ('<button><span aria-hidden="true">+</span></button>', "", "<button> 이름 누락"),
    ('<input id="sample" placeholder="예시">', "", "<input> #sample 이름 누락"),
    ("<h3>세부 항목</h3>", "", "h1 → h3"),
    ("", ':root[data-theme="dark"] { --text: #222; }', "dark var(--text) / var(--bg)"),
    ("", ':root[data-theme="light"] { --text: #eee; }', "light var(--text) / var(--bg)"),
])
def test_live_p655_detects_static_violations(tmp_path, markup, css, message):
    directory = tmp_path / "web" / "chat" / "static"
    directory.mkdir(parents=True)
    (directory / "index.html").write_text(
        f'<!doctype html><html lang="ko"><head>{CSS}<style>{css}</style>'
        f"</head><body><h1>점검</h1>{markup}</body></html>",
        encoding="utf-8",
    )
    result = check("--root", str(tmp_path), "--screen", "chat")
    assert result.returncode == 1, result.stderr
    failures = [line for line in result.stdout.splitlines() if "| FAIL |" in line]
    assert len(failures) == 1
    assert message in failures[0]


def test_live_p655_pass_and_invalid_option(tmp_path):
    directory = tmp_path / "web" / "chat" / "static"
    directory.mkdir(parents=True)
    (directory / "index.html").write_text(
        f'<!doctype html><html lang="ko"><head>{CSS}</head><body><h1>점검</h1>'
        '<img src="decoration.png" alt=""><button aria-labelledby="name"></button>'
        '<span id="name">열기</span><label for="draft">내용</label><textarea id="draft"></textarea>'
        "</body></html>",
        encoding="utf-8",
    )
    result = check("--root", str(tmp_path), "--screen", "chat")
    assert result.returncode == 0, result.stdout + result.stderr
    assert check("--unknown").returncode == 2


def test_live_p655_repository_report_is_deterministic():
    first = check()
    second = check()
    assert first.returncode in {0, 1}, first.stderr
    assert "| 점검 항목 | 판정 | 위치 | 상세 |" in first.stdout
    assert first.returncode == second.returncode
    assert first.stdout == second.stdout
