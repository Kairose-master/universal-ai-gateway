"""(속성 ID 없음) LIVE-P631의 재현 스크립트 기동 조건을 확인한다."""

import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "harness_plaza_repro.sh"


@pytest.fixture
def run_repro(tmp_path):
    (tmp_path / "sitecustomize.py").write_text(
        dedent(
            """
            import os
            import socket
            import sys
            import time
            from contextlib import ExitStack
            from functools import partial
            from pathlib import Path

            args = sys.orig_argv
            never_opens = os.environ["Q784_NEVER_OPENS"] == "1"
            if "-m" in args:
                module = args[args.index("-m") + 1]
                if module == "mesh.node" and args[-2:] == ["--role", "gateway"]:
                    time.sleep(120 if never_opens else 2)
                if module == "mesh.harness_plaza":
                    from mesh import launch, m9_nodes, run_demo

                    init = launch.init
                    health = run_demo.call

                    def init_with_test_ports(directory, *, ports, **kwargs):
                        with ExitStack() as reservations:
                            test_ports = {}
                            for node in ports:
                                probe = reservations.enter_context(socket.socket())
                                probe.bind(("127.0.0.1", 0))
                                test_ports[node] = probe.getsockname()[1]
                        return init(directory, ports=test_ports, **kwargs)

                    launch.init = init_with_test_ports

                    def check_bound(topo, node, method, path, *args, **kwargs):
                        if node == "gateway" and path == "/healthz":
                            log = Path("logs/gateway.log").read_bytes()
                            if b"gateway listening " not in log:
                                raise AssertionError("자식 바인드 전에 상태를 조회했다.")
                        return health(topo, node, method, path, *args, **kwargs)

                    run_demo.call = check_bound
                    if never_opens:
                        m9_nodes.start_topology_nodes = partial(
                            m9_nodes.start_topology_nodes, timeout=0.5
                        )
            """
        ),
        encoding="utf-8",
    )
    work = tmp_path / "tmp"
    work.mkdir()

    def run(*, never_opens):
        return subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=tmp_path,
            env={
                "PATH": os.environ["PATH"],
                "LANG": "C.UTF-8",
                "PYTHON": sys.executable,
                "PYTHONPATH": str(tmp_path),
                "PYTHONDONTWRITEBYTECODE": "1",
                "Q784_NEVER_OPENS": str(int(never_opens)),
                "TMPDIR": str(work),
            },
            capture_output=True,
            text=True,
            timeout=150,
        )

    return run


def test_live_p631_waits_for_delayed_node(run_repro):
    result = run_repro(never_opens=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "harness-plaza repro OK\n"
    assert result.stderr == ""


def test_live_p631_reports_startup_timeout(run_repro):
    result = run_repro(never_opens=True)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        "광장 노드가 준비되지 않았다. 루프백 포트와 노드 기동 상태를 확인한다.\n"
    )
