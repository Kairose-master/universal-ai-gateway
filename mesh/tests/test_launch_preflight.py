"""LIVE-P523 묶음 기동 전 점검의 판정과 JSON 재현성을 확인한다."""

import json
import socket
import subprocess
import sys

import pytest


def launch(*args):
    return subprocess.run(
        [sys.executable, "-m", "mesh.launch", *args],
        capture_output=True,
        timeout=30,
    )


@pytest.mark.parametrize("owners", [2, 3])
def test_live_p523_preflight(tmp_path, owners):
    bundle = tmp_path / "bundle"
    base = 19600 + 10 * owners
    args = [
        "--port-gateway", str(base),
        "--port-shared", str(base + 1),
        "--port-private-a", str(base + 2),
        "--port-private-b", str(base + 3),
    ]
    if owners == 3:
        args.extend(["--run-id", "m9", "--port-private-c", str(base + 4)])
    init = launch("init", "--out", str(bundle), *args)
    assert init.returncode == 0, init.stderr.decode()

    def check(failure=None, *, display=False):
        result = launch("preflight", "--dir", str(bundle), "--json")
        assert result.stderr == b""
        assert result.returncode == int(failure is not None)
        rows = json.loads(result.stdout)
        assert [row["item"] for row in rows] == ["files", "token-mode", "ports", "owners"]
        assert [row["item"] for row in rows if row["verdict"] == "FAIL"] == (
            [failure] if failure else []
        )
        assert all(row["verdict"] in {"PASS", "FAIL"} and row["reason"] for row in rows)
        if display:
            table = launch("preflight", "--dir", str(bundle))
            assert table.returncode == result.returncode
            assert table.stderr == b""
            lines = table.stdout.decode().splitlines()
            assert lines[0].split() == ["항목", "판정", "이유"]
            assert [line.split(maxsplit=2) for line in lines[1:]] == [
                [row["item"], row["verdict"], row["reason"]] for row in rows
            ]
        return result.stdout

    assert check(display=True) == check()

    viewer_topology = bundle / "viewer" / "topology.json"
    backup = tmp_path / "viewer-topology.json"
    viewer_topology.rename(backup)
    check("files", display=True)
    backup.rename(viewer_topology)

    token_file = bundle / "hub" / "secrets.json"
    token_file.chmod(0o640)
    check("token-mode")
    token_file.chmod(0o600)

    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", base + owners + 1))
        occupied.listen(1)
        check("ports")
    check()

    topology_file = bundle / "topology.json"
    topology = json.loads(topology_file.read_text(encoding="utf-8"))
    del topology["nodes"][f"private-{'C' if owners == 3 else 'B'}"]
    topology_file.write_text(json.dumps(topology), encoding="utf-8")
    check("owners")
