"""LIVE-R841: 로컬 퀵스타트의 up·down 반복 뒤에 mesh.node 고아 프로세스가 0이다."""

import os
import socket
import subprocess
import sys
from contextlib import closing
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/local_mcp_quickstart.sh"


def free_ports(count):
    socks = [socket.socket() for _ in range(count)]
    try:
        for s in socks:
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in socks]
    finally:
        for s in socks:
            s.close()


def node_pids(state):
    out = subprocess.run(["ps", "-ww", "-eo", "pid,args"], capture_output=True, text=True, check=True).stdout
    return [line.split()[0] for line in out.splitlines() if "mesh.node" in line and str(state / "bundle") in line]


def test_live_r841_quickstart_up_down_leaves_no_orphans(tmp_path):
    state = tmp_path / "state"
    gateway, shared, private = free_ports(3)
    env = {**os.environ, "KG_LOCAL_DIR": str(state), "KG_PYTHON": sys.executable,
           "KG_PORT_GATEWAY": str(gateway), "KG_PORT_SHARED": str(shared), "KG_PORT_PRIVATE": str(private)}

    def run(*args):
        return subprocess.run([str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60,
                              start_new_session=True)

    try:
        for _ in range(2):
            up = run("up")
            assert up.returncode == 0, up.stderr
            assert len(node_pids(state)) == 3
            for port in (gateway, shared, private):
                with closing(socket.create_connection(("127.0.0.1", port), timeout=2)):
                    pass
            assert run("creds").returncode == 0
            assert oct((state / "assistant.json").stat().st_mode & 0o777) == "0o600"
            down = run("down")
            assert down.returncode == 0, down.stderr
            assert node_pids(state) == []
            assert not (state / "pids").exists()
    finally:
        run("down")
