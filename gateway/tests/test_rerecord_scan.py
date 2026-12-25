"""(속성 ID 없음) 재녹화 점검의 출력과 종료 코드를 확인한다."""

import json
import subprocess
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]


def test_rerecord_scan_current_and_stale_roots(tmp_path):
    pins = json.loads((REPO / "scripts/scenario_roots.json").read_text(encoding="utf-8"))
    m1 = json.loads((REPO / "mesh/fixtures/m1-state.sample.json").read_text(encoding="utf-8"))
    pinned = pins["M3"]["gateway"]
    fixture = m1["nodes"][0]["audit_root"]
    stale = "sha256:" + "f" * 64
    draft = tmp_path / "script.md"
    command = [sys.executable, str(REPO / "scripts/rerecord_scan.py"), "--scan-dir", str(tmp_path)]

    draft.write_text(f"{pinned}\n{stale}\n{stale[:15]}…{stale[-6:]}\n", encoding="utf-8")
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"script.md:2: {stale}",
        f"script.md:3: {stale[:15]}…{stale[-6:]}",
    ]

    draft.write_text(f"{pinned}\n{fixture[:15]}\n{fixture[:15]}…{fixture[-6:]}\n", encoding="utf-8")
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_rerecord_scan_roots_only_reports_stale_roots(tmp_path):
    stale = "sha256:" + "f" * 64
    abbreviated = stale[:15] + "…" + stale[-6:]
    draft = tmp_path / "script.md"
    draft.write_text(
        f"Root {stale}\n\n감사 루트\n{abbreviated}\n\n{stale}\naudit_root\n",
        encoding="utf-8",
    )
    command = [
        sys.executable, str(REPO / "scripts/rerecord_scan.py"),
        "--roots-only", "--scan-dir", str(tmp_path),
    ]

    result = subprocess.run(command, capture_output=True, text=True, timeout=10)

    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == [
        f"script.md:1: {stale}",
        f"script.md:4: {abbreviated}",
        f"script.md:6: {stale}",
    ]


def test_rerecord_scan_roots_only_skips_record_hashes(tmp_path):
    record = "sha256:" + "f" * 64
    draft = tmp_path / "script.md"
    draft.write_text(
        f"감사 루트\n\nrecord_hash: {record}\naudit_root_digest: {record}\n",
        encoding="utf-8",
    )
    command = [
        sys.executable, str(REPO / "scripts/rerecord_scan.py"),
        "--roots-only", "--scan-dir", str(tmp_path),
    ]

    result = subprocess.run(command, capture_output=True, text=True, timeout=10)

    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
