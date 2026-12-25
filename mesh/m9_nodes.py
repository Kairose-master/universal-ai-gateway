"""M9 노드 기동: python -m mesh.m9_nodes --dir D [--seed 42] [--check]

`mesh.launch.init(..., run_id="m9")`로 묶음을 만들고 위상 JSON의 노드를 모두 띄운다.
private-C(기본 9113)도 위상에 있으면 같이 띄운다. M1의 `mesh.run_demo.run`과 시나리오 본문은 쓰지 않는다.
자기가 띄운 자식 프로세스만 종료한다.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import socket
import subprocess
from collections.abc import Callable
from contextlib import ExitStack
from pathlib import Path
from typing import Any, Mapping

from .launch import DEFAULT_PORTS, init
from .run_demo import start_node, stop_all, wait_healthy

M9_RUN_ID = "m9"
STARTUP_LOCK = Path("/tmp") / f"mesh-harness-plaza-{os.getuid()}.lock"


def topology_roles(topo: Mapping[str, Any]) -> dict[str, tuple[str, str]]:
    """노드 ID → (묶음, mesh.node 역할). 위상의 bundle·kind를 그대로 쓴다."""
    roles: dict[str, tuple[str, str]] = {}
    for node, info in sorted(topo["nodes"].items()):
        kind = info["kind"]
        if kind not in ("gateway", "shared", "private"):
            raise SystemExit(f"refused: unknown node kind for {node}")
        roles[node] = (info["bundle"], kind)
    return roles


def start_topology_nodes(d: Path, topo: Mapping[str, Any], logs: Path,
                         timeout: float = 20.0, *,
                         start: Callable[..., subprocess.Popen] = start_node,
                         node_ids: tuple[str, ...] | None = None) -> dict[str, subprocess.Popen]:
    """자식 노드의 바인드 완료와 /healthz 200을 기다린다."""
    procs: dict[str, subprocess.Popen] = {}
    try:
        with ExitStack() as readers:
            startup_logs = {}
            roles = topology_roles(topo)
            active_nodes = roles if node_ids is None else node_ids
            for node in active_nodes:
                bundle, role = roles[node]
                log = logs / f"{node}.log"
                reader = readers.enter_context(log.open("a+b"))
                reader.seek(0, 2)
                startup_logs[node] = reader
                procs[node] = start(Path(d), bundle, role, log)

            listening = set()

            def bound(node: str) -> bool:
                if node not in listening:
                    prefix = f"{node} listening ".encode()
                    if any(line.startswith(prefix) for line in startup_logs[node]):
                        listening.add(node)
                return node in listening

            wait_healthy(dict(topo), procs, timeout=timeout, bound=bound)
    except BaseException:
        stop_all(list(procs.values()))
        raise
    return procs


def start_scenario_nodes(
    d: Path, *, seed: int, run_id: str, node_ids: tuple[str, ...] = tuple(DEFAULT_PORTS),
    ports: dict[str, int] | None = None, owner_c: bool = False,
    initialize: Callable[..., dict[str, Any]] = init,
    start: Callable[..., subprocess.Popen] = start_node,
) -> tuple[dict[str, Any], dict[str, subprocess.Popen]]:
    """광장 하네스와 같은 잠금 아래 시나리오 묶음을 만들고 노드를 기동한다."""
    lock_fd = os.open(STARTUP_LOCK, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        selected_ports = {} if ports is None else ports
        with ExitStack() as probes:
            if ports is None:
                for node in node_ids:
                    probe = probes.enter_context(socket.socket())
                    probe.bind(("127.0.0.1", 0))
                    selected_ports[node] = probe.getsockname()[1]
            topo = initialize(d, seed=seed, run_id=run_id, ports=selected_ports, owner_c=owner_c)
            (d / "work").mkdir(mode=0o700)
            logs = d / "logs"
            logs.mkdir(mode=0o700)
        return topo, start_topology_nodes(d, topo, logs, start=start, node_ids=node_ids)
    finally:
        os.close(lock_fd)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.m9_nodes")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--check", action="store_true", help="건강 검사 뒤 바로 멈춘다")
    args = ap.parse_args(argv)
    d = Path(args.dir)
    topo = init(d, seed=args.seed, run_id=M9_RUN_ID)
    logs = d / "logs"
    logs.mkdir(mode=0o700)
    procs = start_topology_nodes(d, topo, logs)
    try:
        print(json.dumps({"ok": True, "run_id": M9_RUN_ID,
                          "nodes": {n: topo["nodes"][n]["port"] for n in sorted(procs)}}, ensure_ascii=False))
        if not args.check:
            for p in procs.values():
                p.wait()
    except KeyboardInterrupt:
        pass
    finally:
        stop_all(list(procs.values()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
