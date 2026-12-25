"""LIVE-P677 화면 스냅샷의 해시, 판정 경계, 종료 코드와 재현성을 확인한다."""

import builtins
import importlib.util
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mesh.scenarios.m9_plaza import verify_nodes


def _load_guard():
    """gateway/scripts와 이름이 겹치지 않게 저장소 루트의 scripts/ui_snapshot_guard.py를 경로로 불러온다."""
    name = "ui_snapshot_guard_q830"
    if name in sys.modules:
        return sys.modules[name]
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/ui_snapshot_guard.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


guard = _load_guard()


def synthetic_png(image_module, pixels, scale=1):
    image = image_module.frombytes("L", (8, 8), bytes(pixels))
    output = io.BytesIO()
    image.resize((8 * scale, 8 * scale), image_module.Resampling.NEAREST).save(output, "PNG")
    return output.getvalue()


def test_live_p677_average_hash():
    image = pytest.importorskip("PIL.Image")
    pixels = ([255] * 4 + [0] * 4) * 8
    png = synthetic_png(image, pixels, scale=2)
    expected = {"hash": "f0f0f0f0f0f0f0f0", "width": 16, "height": 16}
    assert guard.fingerprint(png, image) == expected
    assert guard.fingerprint(synthetic_png(image, [120] * 64), image)["hash"] == "0" * 16

    output = io.BytesIO()
    image.frombytes("L", (16, 8), bytes([99] + [100] * 127)).save(output, "PNG")
    assert guard.fingerprint(output.getvalue(), image)["hash"] == "7fffffffffffffff"


def test_live_p677_threshold_and_size():
    image = pytest.importorskip("PIL.Image")
    black = [0] * 64
    baseline = {name: guard.fingerprint(synthetic_png(image, black), image) for name in guard.NAMES}
    current = dict(baseline)
    for name, count in (("chat-dark", 10), ("chat-light", 11)):
        png = synthetic_png(image, [255] * count + black[count:])
        current[name] = guard.fingerprint(png, image)
    current["audit-dark"] = guard.fingerprint(synthetic_png(image, black, scale=2), image)

    assert guard.differences(baseline, current, 10) == [
        ("chat-light", 11, (8, 8), (8, 8)),
        ("audit-dark", 0, (8, 8), (16, 16)),
    ]
    assert guard.differences(baseline, baseline, 0) == []


@pytest.mark.parametrize("args", [
    [],
    ["--record", "one.json", "--check", "two.json"],
    ["--record", "one.json", "--threshold", "-1"],
    ["--record", "one.json", "--threshold", "65"],
    ["--record", "one.json", "--thresh", "3"],
    ["--check", "absent-baseline.json"],
])
def test_live_p677_invalid_options(args, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as error:
        guard.main(args)
    assert error.value.code == 2
    assert "옵션이 올바르지 않다" in capsys.readouterr().err


def test_live_p677_missing_pillow(monkeypatch, tmp_path, capsys):
    pytest.importorskip("PIL.Image")
    original_import = builtins.__import__

    def import_without_pillow(name, *args, **kwargs):
        if name == "PIL":
            raise ModuleNotFoundError(name)
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_pillow)
    target = tmp_path / "baseline.json"
    assert guard.main(["--record", str(target)]) == 3
    assert "Pillow가 필요하다" in capsys.readouterr().err
    assert not target.exists()


def test_live_p677_missing_chromium(monkeypatch, tmp_path, capsys):
    pytest.importorskip("PIL.Image")
    monkeypatch.setattr(guard.shots, "find_chromium", lambda: None)
    assert guard.main(["--record", str(tmp_path / "baseline.json")]) == 3
    assert "Chromium" in capsys.readouterr().err


def test_live_p677_same_seed_audit_root(tmp_path):
    roots = []
    for name in ("first", "second"):
        directory = tmp_path / name
        guard.shots.audit_roots(directory)
        audit = verify_nodes(directory / "run-0")
        assert audit["ok"] and audit["nodes"]
        roots.append({node: info["audit_root"] for node, info in audit["nodes"].items()})
    assert roots[0] == roots[1]
