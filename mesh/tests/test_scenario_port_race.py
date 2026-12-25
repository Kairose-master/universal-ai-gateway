"""(속성 ID 없음) 동시 시나리오 기동과 시드 42 감사 루트 재현성을 확인한다."""

import fcntl
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

from mesh.m9_nodes import STARTUP_LOCK
from mesh.run_demo import child_env

ROOT = Path(__file__).resolve().parents[2]


def test_live_p646_parallel_scenario_ports_and_roots(tmp_path):
    expected = json.loads((ROOT / "scripts/scenario_roots.json").read_bytes())["M8"]
    deadline = time.monotonic() + 75
    processes = []
    assignments = []
    try:
        for label in ("a", "b"):
            directory = tmp_path / label
            scratch = tmp_path / f"tmp-{label}"
            scratch.mkdir()
            env = dict(child_env(), TMPDIR=str(scratch))
            process = subprocess.Popen(
                [sys.executable, "-m", "mesh.scenarios.b5_notice",
                 "--dir", str(directory), "--seed", "42", "--run-id", "m8"],
                cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            processes.append((process, directory))

        for process, directory in processes:
            _, stderr = process.communicate(timeout=max(0, deadline - time.monotonic()))
            assert process.returncode == 0, stderr.decode(errors="replace")
            topology = json.loads((directory / "topology.json").read_bytes())
            ports = [info["port"] for info in topology["nodes"].values()]
            assert len(ports) == len(set(ports))
            assignments.append(set(ports))

            result = json.loads((directory / "mesh-run-m8.json").read_bytes())
            roots = {node["id"]: node["audit_root"] for node in result["nodes"]}
            roots["gateway-send"] = result["checks"]["gateway_audit_root"]
            assert roots == expected

        assert assignments[0].isdisjoint(assignments[1])

        with STARTUP_LOCK.open("rb") as lock:
            while True:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    # 다른 pytest 작업자가 기동 잠금을 사용 중일 수 있다.
                    assert time.monotonic() < deadline, "시나리오 기동 잠금이 해제되지 않았다."
                    time.sleep(0.05)
                else:
                    break
    finally:
        running = [process for process, _ in processes if process.poll() is None]
        for process in running:
            process.send_signal(signal.SIGINT)
        for process in running:
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
        for process, _ in processes:
            process.stderr.close()
