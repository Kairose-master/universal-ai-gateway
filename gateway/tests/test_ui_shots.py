"""LIVE-P643 전 화면 고정 스크린샷 수집기의 목록, 종료 코드, 파일 이름을 확인한다."""

import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "ui_shots.py"
SPEC = importlib.util.spec_from_file_location("ui_shots", SCRIPT)
shots = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = shots
SPEC.loader.exec_module(shots)

SCREENS = ("chat", "harness", "mesh", "plaza")
SCENARIOS = ("first", "mid", "confirm", "deny", "done")
WIDTHS = ("1440", "390")
THEMES = ("dark", "light")


def names(screens=SCREENS):
    return [
        f"{screen}-{scenario}-{width}-{theme}.png"
        for screen in screens
        for scenario in SCENARIOS
        for width in WIDTHS
        for theme in THEMES
    ]


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


def test_live_p643_list_and_filenames():
    result = run("--list")
    assert result.returncode == 0, result.stderr
    listed = result.stdout.splitlines()
    assert listed == names()
    assert all(shots.NAME_RE.fullmatch(name) for name in listed)
    assert len(listed) == 80

    filtered = run("--list", "--screens", "chat,plaza")
    assert filtered.returncode == 0, filtered.stderr
    assert filtered.stdout.splitlines() == names(("chat", "plaza"))
    assert "harness-first-1440-dark.png" not in filtered.stdout
    assert "mesh-done-390-light.png" not in filtered.stdout

    plan = shots.plan(("chat",))
    assert [shot.name for shot in plan] == names(("chat",))
    assert shots.index_markdown(plan) == shots.index_markdown(shots.plan(("chat",)))
    index = shots.index_markdown(plan)
    assert index.startswith("# 전 화면 고정 스크린샷\n")
    assert "| chat-first-1440-dark.png | 채팅 | 첫 화면 | 1440 | dark |" in index
    assert "kg-theme" in index
    assert "freeze" in index
    assert shots.file_name("mesh", "deny", 390, "light") == "mesh-deny-390-light.png"


def test_live_p643_bad_option():
    for args in (("--bogus",), ("--screens", "nope"), ("--screens", ""), ("--screens", "chat,nope")):
        result = run(*args)
        assert result.returncode == 2, args
        assert result.stdout == ""
        assert "옵션이 올바르지 않다" in result.stderr


def test_live_p643_missing_chromium(monkeypatch, capsys):
    monkeypatch.setattr(shots, "find_chromium", lambda: None)
    assert shots.main(["--check"]) == 3
    assert shots.main(["--screens", "plaza"]) == 3
    error = capsys.readouterr().err
    assert error.count("Chromium 실행 파일을 찾지 못했다.") == 2


def test_live_p643_server_unavailable(monkeypatch, capsys):
    monkeypatch.setattr(shots, "find_chromium", lambda: "/bin/true")

    def boom(_executable):
        raise shots.ShotError("채팅 서버를 띄우지 못했다.")

    monkeypatch.setattr(shots, "check_runtime", boom)
    assert shots.main(["--check"]) == 3
    assert "채팅 서버를 띄우지 못했다." in capsys.readouterr().err


def test_live_p643_same_seed_audit_root(tmp_path):
    first = shots.audit_roots(tmp_path / "one")
    second = shots.audit_roots(tmp_path / "two")
    assert first == second
    assert first
    assert all(isinstance(value, str) and value for value in first.values())


def test_live_p643_sample_png(tmp_path):
    executable = shots.find_chromium()
    if executable is None:
        pytest.skip("Chromium 실행 파일이 없다.")
    path = shots.shoot_sample(tmp_path, executable)
    files = sorted(item.name for item in tmp_path.iterdir() if item.is_file())
    assert files == ["README.md", "plaza-first-390-dark.png"]
    data = path.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert shots.index_markdown([shots.Shot("plaza", "first", 390, 810, "dark")]) == (
        tmp_path / "README.md"
    ).read_text(encoding="utf-8")
