"""루프백에서 진행기 hub·node a·node b를 끝까지 돌리면 run_demo와 바이트가 같다."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from mesh.conductor import ROLE_STEPS, accept_step
from mesh.launch import init
from mesh.run_demo import REPO, child_env, free_port, run, stop_all

_FAKE_AUTH = "test-q457-not-a-tailscale-key"
_ROOTS = {
    "gateway": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849",
    "shared": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3",
    "private-A": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088",
    "private-B": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa",
}


def _tail(path: Path) -> str:
    if not path.is_file():
        return ""
    text = path.read_text("utf-8", errors="replace")[-700:]
    secret = os.environ.get("TS_AUTHKEY") or ""
    if secret:
        text = text.replace(secret, "[redacted]")
    return text


def test_conductor_loopback_matches_run_demo(tmp_path, monkeypatch):
    """재현 1건. TS_AUTHKEY는 시험용 가짜 값이다."""
    monkeypatch.setenv("TS_AUTHKEY", _FAKE_AUTH)
    assert set(ROLE_STEPS["a"]) == {1, 2, 3, 4, 5, 17, 18}
    assert list(ROLE_STEPS["b"]) == list(range(6, 17))
    with pytest.raises(SystemExit, match="outside role list"):
        accept_step("a", 6, 0)
    with pytest.raises(SystemExit, match="out of order"):
        accept_step("a", 17, 0)
    with pytest.raises(SystemExit, match="outside role list"):
        accept_step("b", 1, 0)

    demo = tmp_path / "demo"
    run(demo)
    root = tmp_path / "hub"
    ports = {name: free_port() for name in ("gateway", "shared", "private-A", "private-B")}
    init(root, ports=ports, seed=42, run_id="m1")
    hub_port = free_port()
    env = child_env()
    env["TS_AUTHKEY"] = _FAKE_AUTH
    logs = {
        "hub": tmp_path / "hub-conductor.log",
        "a": tmp_path / "node-a.log",
        "b": tmp_path / "node-b.log",
    }
    handles = [path.open("ab") for path in logs.values()]
    procs: list[subprocess.Popen] = []
    try:
        procs.append(subprocess.Popen(
            [sys.executable, "-m", "mesh.conductor", "hub", "--out", str(root), "--port", str(hub_port)],
            stdout=handles[0], stderr=subprocess.STDOUT, env=env, cwd=str(REPO)))
        for role, handle in (("a", handles[1]), ("b", handles[2])):
            home = tmp_path / f"home-{role}"
            home.mkdir(mode=0o700)
            procs.append(subprocess.Popen(
                [sys.executable, "-m", "mesh.conductor", "node", "--role", role,
                 "--hub", f"http://127.0.0.1:{hub_port}", "--home", str(home)],
                stdout=handle, stderr=subprocess.STDOUT, env=env, cwd=str(REPO)))
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline and any(proc.poll() is None for proc in procs):
            time.sleep(0.2)
        if any(proc.poll() is None for proc in procs):
            detail = "\n".join(f"{name}: {_tail(path)}" for name, path in logs.items())
            raise AssertionError("conductor did not finish\n" + detail)
        codes = [proc.returncode for proc in procs]
        if codes != [0, 0, 0]:
            detail = "\n".join(f"{name}: {_tail(path)}" for name, path in logs.items())
            raise AssertionError(f"exit {codes}\n" + detail)
    finally:
        stop_all(procs)
        for handle in handles:
            handle.close()

    result_path = root / "conductor-result.json"
    assert stat.S_IMODE(result_path.stat().st_mode) == 0o600
    result = json.loads(result_path.read_text("utf-8"))
    assert result["ok"] is True
    assert result["audit_roots"] == _ROOTS
    assert (demo / "mesh-run.json").read_bytes() == (root / "mesh-run.json").read_bytes()
    assert not (root / "machine-A.tar.enc").exists()
    assert not (root / "machine-B.tar.enc").exists()
    for role, machine, owner in (("a", "machine-A", "owner-A"), ("b", "machine-B", "owner-B")):
        home = tmp_path / f"home-{role}"
        assert not (home / machine).exists()
        assert not (home / owner).exists()
        assert list(home.rglob("ca.key")) == []
