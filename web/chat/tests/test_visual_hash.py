"""B30 contracts for hashing chat UI assets without rendering."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

CHAT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = Path("scripts/visual_hash.py")


def _run_visual_hash(chat_root: Path) -> bytes:
    return subprocess.check_output([sys.executable, str(chat_root / SCRIPT_PATH)])


def test_b30_visual_hash_output_is_deterministic() -> None:
    """B30: Repeated runs produce identical JSON with sorted relative asset paths."""
    first = _run_visual_hash(CHAT_ROOT)
    assert first == _run_visual_hash(CHAT_ROOT)

    hashes = json.loads(first)
    assert list(hashes) == sorted(hashes)
    for relative_path in ("app.css", "app.js", "index.html", "fonts/Pretendard-Regular.woff2"):
        asset = CHAT_ROOT / "static" / relative_path
        assert hashes[relative_path] == hashlib.sha256(asset.read_bytes()).hexdigest()
    assert "fonts/OFL.txt" not in hashes


def test_b30_visual_hash_changes_only_for_edited_asset(tmp_path: Path) -> None:
    """B30: Editing a file in a copied tree changes only its own SHA-256 hash."""
    shutil.copytree(CHAT_ROOT / "static", tmp_path / "static")
    script = tmp_path / SCRIPT_PATH
    script.parent.mkdir()
    shutil.copy2(CHAT_ROOT / SCRIPT_PATH, script)
    before = json.loads(_run_visual_hash(tmp_path))

    relative_path = "app.css"
    asset = tmp_path / "static" / relative_path
    updated = asset.read_bytes() + b"\n/* B30 regression test */\n"
    asset.write_bytes(updated)
    after = json.loads(_run_visual_hash(tmp_path))

    assert before.keys() == after.keys()
    assert {path for path in before if before[path] != after[path]} == {relative_path}
    assert after[relative_path] == hashlib.sha256(updated).hexdigest()
