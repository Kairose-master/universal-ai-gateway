"""(속성 ID 없음) LIVE-P623의 광장 부하 재현성을 확인한다."""

import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CPU_WORK = """\
from hashlib import pbkdf2_hmac

while True:
    pbkdf2_hmac("sha256", b"harness", b"plaza", 100000)
"""


def _stop_worker(worker):
    worker.terminate()
    try:
        worker.wait(timeout=1)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()


def test_live_p623_harness_load_repeat(tmp_path):
    deadline = time.monotonic() + 120
    pins = json.loads((ROOT / "scripts/harness_plaza_pin.json").read_text(encoding="utf-8"))

    def run_hash(name):
        directory = tmp_path / name
        directory.mkdir()
        # 별도 임시 경로를 쓰는 CLI들도 루프백 포트를 공유한다.
        remaining = deadline - time.monotonic() - 6
        assert remaining > 0, f"{name} 실행 시작 전 시간 초과"
        result = subprocess.run(
            [
                "timeout", "--signal=INT", "--kill-after=2s", f"{remaining:.3f}s",
                sys.executable, "-m", "mesh.harness_plaza",
                "--dir", str(directory / "nodes"), "--seed", "42", "--owners", "3",
                "--auto", "--json",
            ],
            cwd=ROOT,
            env=dict(os.environ, TMPDIR=str(directory)),
            capture_output=True,
        )
        assert result.returncode == 0, f"{name}: {result.stderr.decode(errors='replace')}"
        document = json.loads(result.stdout)
        canonical = json.dumps(document, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return "sha256:" + hashlib.sha256(canonical).hexdigest()

    with ExitStack() as workers, ThreadPoolExecutor(max_workers=2) as executor:
        for _ in range(4):
            worker = subprocess.Popen([sys.executable, "-c", CPU_WORK])
            workers.callback(_stop_worker, worker)

        first, second = executor.map(run_hash, ("first", "second"))
        assert first == second == pins["owners3"]

    assert time.monotonic() < deadline
