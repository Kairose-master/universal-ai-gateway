"""LIVE-P638 비교 이미지와 명령행 계약을 검증한다."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

Image = pytest.importorskip("PIL.Image")
ImageChops = pytest.importorskip("PIL.ImageChops")


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ui_compare.py"


def run_compare(*args, python_flags=()):
    return subprocess.run(
        [sys.executable, *python_flags, str(SCRIPT), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


def write_pairs(path, rows):
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return path


def test_live_p638_composition_and_repeatability(tmp_path):
    left = tmp_path / "reference.png"
    right = tmp_path / "screen.png"
    Image.new("RGB", (500, 120), "red").save(left)
    Image.new("RGB", (1000, 240), "blue").save(right)
    pairs = write_pairs(tmp_path / "pairs.json", [{
        "제목": "비교 화면", "레퍼런스": str(left), "우리 화면": str(right),
        "출처": "시험 레퍼런스", "메모": "두 화면을 비교한다.",
    }])
    first, second = tmp_path / "first", tmp_path / "second"
    for out in (first, second):
        result = run_compare("--pairs", pairs, "--out", out)
        assert result.returncode == 0, result.stderr

    name = "01-비교-화면.png"
    with Image.open(first / name) as combined:
        assert combined.size == (1072, 256)
        assert combined.getpixel((24, 112)) == combined.getpixel((523, 231)) == (255, 0, 0)
        assert combined.getpixel((548, 112)) == combined.getpixel((1047, 231)) == (0, 0, 255)
        assert combined.getpixel((24, 232)) == combined.getpixel((548, 232)) == (255, 255, 255)
        for bounds in ((24, 24, 524, 72), (24, 73, 524, 112), (548, 73, 1048, 112)):
            label = combined.crop(bounds)
            white = Image.new("RGB", label.size, "white")
            assert ImageChops.difference(label, white).getbbox()
        assert combined.info["Title"] == "비교 화면"
        assert combined.info["Description"] == "레퍼런스 · reference.png / 우리 화면 · screen.png"

    assert (first / name).read_bytes() == (second / name).read_bytes()
    assert (first / "README.md").read_bytes() == (second / "README.md").read_bytes()
    assert f"시험 레퍼런스 | [{name}]({name})" in (first / "README.md").read_text(encoding="utf-8")


def test_live_p638_check_and_list(tmp_path):
    existing = tmp_path / "existing.png"
    Image.new("RGB", (1, 1)).save(existing)
    row = {"제목": "누락 시험", "레퍼런스": str(existing),
           "우리 화면": str(tmp_path / "missing.png"), "메모": ""}
    planned = dict(row, 제목="예정 시험", 예정=True)
    pairs = write_pairs(tmp_path / "pairs.json", [row, planned])
    out = tmp_path / "out"
    result = run_compare("--pairs", pairs, "--out", out, "--check")
    assert result.returncode == 1
    assert "01 누락 시험 · 우리 화면" in result.stderr
    assert "예정 시험" not in result.stderr

    row["우리 화면"] = str(existing)
    write_pairs(pairs, [row, planned])
    result = run_compare("--pairs", pairs, "--out", out, "--check")
    assert result.returncode == 0, result.stderr
    assert "경로 확인 1쌍, 예정 1쌍" in result.stdout
    result = run_compare("--pairs", pairs, "--out", out, "--list")
    assert result.returncode == 0, result.stderr
    assert "01 누락 시험" in result.stdout
    assert "02 예정 시험 (예정)" in result.stdout
    assert not out.exists()


def test_live_p638_usage_and_missing_pillow():
    assert run_compare("--unknown").returncode == 2
    result = run_compare(python_flags=("-I", "-S"))
    assert result.returncode == 3
    assert "Pillow가 필요하다" in result.stderr
