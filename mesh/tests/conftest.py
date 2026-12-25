"""mesh 시험 도구: 실제 노드 프로세스를 127.0.0.1 빈 포트로 띄우고 실제 HTTP로 부른다."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from mesh.common import call, load_bundle, read_json
from mesh.launch import init
from mesh.run_demo import child_env, free_port, run, start_node, stop_all, wait_healthy

REPO = Path(__file__).resolve().parents[2]
ROLES = {"gateway": ("hub", "gateway"), "shared": ("hub", "shared"),
         "private-A": ("machine-A", "private"), "private-B": ("machine-B", "private")}


class Net:
    def __init__(self, d: Path):
        self.dir = d
        ports = {n: free_port() for n in ROLES}
        self.topo = init(d, ports=ports)
        (d / "logs").mkdir()
        self.procs: dict[str, subprocess.Popen] = {}
        self.secrets = {b: load_bundle(d / b)[1] for b in
                        ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer")}
        s = self.secrets
        self.tokens = {
            "assistant-A": s["machine-A"]["assistant"]["token"],
            "assistant-B": s["machine-B"]["assistant"]["token"],
            "node-private-A": s["machine-A"]["node"]["token"],
            "node-private-B": s["machine-B"]["node"]["token"],
            "gateway": s["hub"]["gateway"]["token"],
            "viewer": s["viewer"]["viewer"]["token"],
        }

    def start(self, *nodes: str) -> None:
        for node in nodes or tuple(ROLES):
            bundle, role = ROLES[node]
            self.procs[node] = start_node(self.dir, bundle, role, self.dir / "logs" / f"{node}.log")
        wait_healthy(self.topo, {n: self.procs[n] for n in (nodes or tuple(ROLES))})

    def stop(self, node: str) -> None:
        stop_all([self.procs.pop(node)])

    def close(self) -> None:
        stop_all(list(self.procs.values()))
        self.procs.clear()

    def req(self, node: str, path: str, body: Any = None, actor: str | None = None, *,
            method: str = "POST", token: str | None = None, raw: bytes | None = None) -> tuple[int, dict[str, Any]]:
        tok = token if token is not None else (self.tokens[actor] if actor else None)
        return call(self.topo, node, method, path, body, tok, raw=raw)

    def audit(self, node: str) -> list[dict[str, Any]]:
        from mesh.common import load_records
        from mesh.verify_audit import NODE_DIRS
        path = self.dir / NODE_DIRS[node] / "audit.jsonl"
        return load_records(path) if path.exists() else []

    def shared_store(self) -> dict[str, Any]:
        path = self.dir / "hub" / "shared" / "store.json"
        return read_json(path) if path.exists() else {"entries": {}}

    def tool(self, module: str, *args: str) -> dict[str, Any]:
        proc = subprocess.run([sys.executable, "-m", module, *args], capture_output=True, text=True,
                              env=child_env(), cwd=str(REPO), timeout=60)
        return json.loads(proc.stdout.strip().splitlines()[-1])


@pytest.fixture
def net(tmp_path):
    n = Net(tmp_path / "net")
    n.start()
    try:
        yield n
    finally:
        n.close()


@pytest.fixture(scope="session")
def demo_runs(tmp_path_factory):
    """run_demo 2회(별도 디렉터리)."""
    base = tmp_path_factory.mktemp("demo")
    return [(base / f"run{i}", run(base / f"run{i}")) for i in (1, 2)]
