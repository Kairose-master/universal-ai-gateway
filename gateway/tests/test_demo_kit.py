"""LIVE-P685 녹화 인계 자료 점검과 감사 루트 재현성을 확인한다."""

import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mesh import harness_audit, harness_plaza


def _load_demo_kit():
    """gateway/scripts와 이름이 겹치지 않게 저장소 루트의 scripts/demo_kit.py를 경로로 불러온다."""
    name = "demo_kit_q838"
    if name in sys.modules:
        return sys.modules[name]
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/demo_kit.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


demo_kit = _load_demo_kit()


@pytest.fixture
def kit(tmp_path):
    def write(relative, text):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    for image in ("ref.png", "screen.png"):
        write(image, "PNG")
    write(demo_kit.COMPARE / "pairs.json", json.dumps([{
        "제목": "비교", "레퍼런스": "ref.png", "우리 화면": "screen.png", "메모": "화면",
    }]))
    write(demo_kit.COMPARE / "README.md",
          "| 01 | 비교 | ref.png | [01-비교.png](01-비교.png) | 화면 |\n")
    png = write(demo_kit.COMPARE / "01-비교.png", "PNG")
    os.utime(png, (0, 0))
    write(demo_kit.VIDEOS / "plaza-record-replay-19.mp4", "MP4")
    write(demo_kit.VIDEOS / "README.md",
          "| plaza-record-replay-19.mp4 | 19초 | --steps 1-19 |\n")
    rows = "".join(f"| {index:02d} | 화면 |\n" for index in range(1, 18))
    headings = "".join(f"### {index:02d} 화면\n" for index in range(1, 18))
    write(demo_kit.SCRIPT, f"단계 목록은 19줄이다.\n## 장면표\n\n{rows}\n"
          f"## 내레이션\n{headings}\n0부터 19까지의 단계 이름을 확인한다.\n")
    write(demo_kit.HANDOFF, "실제 AI 모드는 OmniRoute가 HTTP 200일 때만 촬영한다.\n"
          "장면 09~11은 x402 결정과 M9 2-owner 결정 뒤 촬영한다.\n"
          f"`--steps 1-19`\n{rows}")
    return tmp_path


def test_live_p685_list(kit, capsys):
    args = ["--root", str(kit), "list"]
    assert demo_kit.main(args) == 0
    first = capsys.readouterr().out
    assert demo_kit.main(args) == 0
    assert capsys.readouterr().out == first
    digest = hashlib.sha256(b"PNG").hexdigest()
    assert f"| media/ui-compare/01-비교.png | 3 | 1970-01-01T00:00:00.000000+00:00 | {digest} |" in first
    assert "plaza-game-demo/plaza-record-replay-19.mp4 | 3 |" in first


def test_live_p685_check(kit, capsys):
    assert demo_kit.main(["check", "--root", str(kit)]) == 0
    assert capsys.readouterr().out == "녹화 자료 점검 통과.\n"


@pytest.mark.parametrize("missing", [
    "ref.png",
    demo_kit.COMPARE / "01-비교.png",
    demo_kit.COMPARE / "pairs.json",
    demo_kit.VIDEOS / "plaza-record-replay-19.mp4",
    demo_kit.SCRIPT,
    demo_kit.HANDOFF,
])
def test_live_p685_missing(kit, missing, capsys):
    (kit / missing).unlink()
    assert demo_kit.main(["check", "--root", str(kit)]) == 1
    assert str(missing) in capsys.readouterr().err


def test_live_p685_list_missing(tmp_path, capsys):
    assert demo_kit.main(["list", "--root", str(tmp_path)]) == 1
    assert "MP4가 없다" in capsys.readouterr().err


@pytest.mark.parametrize(("relative", "old", "new", "diagnostic"), [
    (demo_kit.COMPARE / "README.md", "](01-비교.png)", "](다른.png)", "목록이 다르다"),
    (demo_kit.SCRIPT, "### 14", "### 13", "장면 번호가 다르다"),
    (demo_kit.SCRIPT, "| 17 | 화면 |\n", "", "장면 번호가 다르다"),
    (demo_kit.HANDOFF, "--steps 1-19", "--steps 1-18", "단계 수가 다르다"),
    (demo_kit.HANDOFF, "HTTP 200", "HTTP 503", "미결 조건이 없다"),
    (demo_kit.HANDOFF, "M9 2-owner 결정", "M9 2-owner", "미결 조건이 없다"),
])
def test_live_p685_mismatch(kit, relative, old, new, diagnostic, capsys):
    path = kit / relative
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    assert demo_kit.main(["check", "--root", str(kit)]) == 1
    assert diagnostic in capsys.readouterr().err


def test_live_p685_same_seed_audit_root(tmp_path, capsys):
    roots = []
    for name in ("first", "second"):
        directory = tmp_path / name
        assert harness_plaza.main(["--dir", str(directory), "--seed", "42", "--auto", "--json"]) == 0
        result = json.loads(capsys.readouterr().out)
        assert result["state"]["done"] and len(result["steps"]) == demo_kit.STEPS
        audit = harness_audit.summary(directory)
        assert (audit["ok"], audit["links"], audit["rows"]) == (True, 17, 55)
        roots.append({node: info["audit_root"] for node, info in result["audit"]["nodes"].items()})
    assert len(roots[0]) == 5
    assert roots[0] == roots[1]
