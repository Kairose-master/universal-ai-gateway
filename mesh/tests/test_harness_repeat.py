"""(속성 ID 없음) LIVE-P605에 연결된 광장 CLI 결과와 핀을 대조한다."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_live_p605_harness_repeat(tmp_path):
    deadline = time.monotonic() + 90
    pins = json.loads(
        (ROOT / "scripts/harness_plaza_pin.json").read_text(encoding="utf-8")
    )

    for owners in (3, 2):
        hashes = []
        for repeat in (1, 2):
            # 종료 신호를 받은 CLI와 노드가 정리될 시간을 포함한다.
            remaining = deadline - time.monotonic() - 2
            assert remaining > 0, f"주인 {owners}명 {repeat}회차 시작 전 시간 초과"
            command = [
                "timeout", "--signal=INT", "--kill-after=2s", f"{remaining:.3f}s",
                sys.executable, "-m", "mesh.harness_plaza",
                "--dir", str(tmp_path / f"owners{owners}-{repeat}"),
                "--seed", "42", "--owners", str(owners), "--auto", "--json",
            ]
            result = subprocess.run(command, cwd=ROOT, capture_output=True)
            assert result.returncode == 0, (
                f"주인 {owners}명 {repeat}회차 CLI 종료 {result.returncode}\n"
                f"{result.stderr.decode(errors='replace')}"
            )
            document = json.loads(result.stdout)
            canonical = json.dumps(document, ensure_ascii=False, sort_keys=True).encode("utf-8")
            hashes.append("sha256:" + hashlib.sha256(canonical).hexdigest())

        assert hashes[0] == hashes[1], f"주인 {owners}명 반복 해시 불일치"
        assert hashes[0] == pins[f"owners{owners}"], f"주인 {owners}명 핀 불일치"

    assert time.monotonic() < deadline, "광장 CLI 반복 시험 90초 초과"
