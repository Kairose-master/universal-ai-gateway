"""(속성 ID 없음) 테마 점검의 검출, 종료 코드와 재현성을 검증한다."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"


def run(root, *options):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "ui_theme_check.py"), "--root", str(root), *options],
        capture_output=True, text=True, encoding="utf-8", timeout=15, check=False,
    )


def test_live_p666_detects_color_and_missing_variables(tmp_path):
    static = tmp_path / "web/chat/static"
    static.mkdir(parents=True)
    css = static / "theme.css"
    css.write_text(
        """
:root { --shared: #123; }
:root[data-theme="dark"] { --dark-only: #234; --shared: #345; --paired: #456; }
:root[data-theme="light"] { --light-only: #567; }
@media (prefers-color-scheme: light) { :root { --paired: #678; } }
#abc { color: rgb(var(--shared-12)); }
.card { color: #abc; background: linear-gradient(rgb(1 2 3), var(--shared)); }
.card::before { content: "#f00 rgb(1 2 3)"; background: url("#123"); }
/* .ignored { color: #fff; } */
""".lstrip(),
        encoding="utf-8",
    )
    result = run(tmp_path)
    assert result.returncode == 1, result.stderr
    assert result.stderr == ""
    assert result.stdout.count("| 하드코딩 색 |") == 2
    assert result.stdout.count("| 변수 누락 |") == 2
    assert "web/chat/static/theme.css:6" in result.stdout
    assert "color: #abc" in result.stdout and "rgb(1 2 3)" in result.stdout
    assert "--dark-only (light 누락)" in result.stdout
    assert "--light-only (dark 누락)" in result.stdout
    assert result.stdout == run(tmp_path).stdout


def test_live_p666_exit_codes(tmp_path):
    static = tmp_path / "web/chat/static"
    static.mkdir(parents=True)
    (static / "theme.css").write_text(
        ':root[data-theme="light"] { --bg: #fff; }\n'
        ':root[data-theme="dark"] { --bg: #000; }\n'
        'body { background: var(--bg); }\n',
        encoding="utf-8",
    )
    assert run(tmp_path).returncode == 0
    assert run(tmp_path, "--unknown").returncode == 2


def test_live_p666_same_seed_audit_root(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    from ui_shots import audit_roots

    first = audit_roots(tmp_path / "first")
    second = audit_roots(tmp_path / "second")
    assert first and first == second
