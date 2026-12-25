"""(속성 ID 없음) 시연 증거 묶음의 재현성과 무결성을 확인한다."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def bundle(option, directory):
    return subprocess.run(
        ["env", "-u", "PYTHONPATH", sys.executable, "scripts/demo_bundle.py", option, str(directory)],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )


def contents(directory):
    return {path.name: path.read_bytes() for path in directory.iterdir()}


def test_demo_bundle_reproducible(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    second.mkdir()
    for directory in (first, second):
        result = bundle("--out", directory)
        assert result.returncode == 0, result.stderr

    files = contents(first)
    assert files == contents(second)
    manifest = json.loads(files.pop("manifest.json"))
    assert set(manifest) == {"files"}
    assert manifest["files"] == [
        {"name": name, "size": len(files[name]), "sha256": hashlib.sha256(files[name]).hexdigest()}
        for name in sorted(files)
    ]


def test_demo_bundle_rejects_nonempty_directory(tmp_path):
    existing = tmp_path / ".keep"
    existing.write_bytes(b"keep")
    result = bundle("--out", tmp_path)
    assert result.returncode == 2
    assert contents(tmp_path) == {existing.name: b"keep"}


def test_demo_bundle_verify(tmp_path):
    original = tmp_path / "original"
    generated = bundle("--out", original)
    assert generated.returncode == 0, generated.stderr
    verified = bundle("--verify", original)
    assert verified.returncode == 0, verified.stderr

    altered = shutil.copytree(original, tmp_path / "altered")
    item = altered / "tree-pin.json"
    data = item.read_bytes()
    item.write_bytes(b" " + data[1:])
    verified = bundle("--verify", altered)
    assert verified.returncode == 1
    assert item.name in verified.stderr


def test_m1_recording_roots_repeat(tmp_path):
    summaries = []
    for name in ("first", "second"):
        directory = tmp_path / name
        subprocess.run(
            ["env", "-u", "PYTHONPATH", sys.executable, "-m", "mesh.run_demo",
             "--dir", str(directory), "--seed", "42", "--run-id", "m1", "--json"],
            cwd=ROOT, check=True, capture_output=True, timeout=90,
        )
        summaries.append(json.loads((directory / "mesh-run.json").read_bytes()))

    generated = bundle("--out", tmp_path / "bundle")
    assert generated.returncode == 0, generated.stderr
    recording = json.loads((tmp_path / "bundle" / "m1-recording.json").read_bytes())
    expected = {node["id"]: node["audit_root"] for node in recording["nodes"]}
    assert len(recording["steps"]) == 18
    for summary in summaries:
        assert len(summary["steps"]) == 18
        assert {node["id"]: node["audit_root"] for node in summary["nodes"]} == expected
