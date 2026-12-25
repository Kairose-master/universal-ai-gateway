"""LIVE-P562 묶음 토폴로지 점검기의 출력과 종료 코드를 확인한다."""

import json
import shutil
import subprocess
import sys

import pytest

from mesh import launch


CASES = {
    "normal": None,
    "duplicate-name": "node-names",
    "duplicate-port": "duplicate-ports",
    "outside-range": "port-range",
    "missing-owner": "node-owners",
    "dangling-link": "node-links",
    "missing-token-file": "token-file-refs",
}


def break_bundle(directory, case):
    if case == "missing-token-file":
        (directory / "viewer" / "secrets.json").unlink()
        return

    path = directory / "topology.json"
    topology = json.loads(path.read_text(encoding="utf-8"))
    nodes = topology["nodes"]
    if case == "duplicate-name":
        gateway = json.dumps(nodes["gateway"])
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                '"nodes": {', f'"nodes": {{"gateway": {gateway},', 1
            ),
            encoding="utf-8",
        )
        return
    if case == "duplicate-port":
        nodes["private-A"]["port"] = nodes["gateway"]["port"]
    elif case == "outside-range":
        nodes["private-A"]["port"] = 20000
    elif case == "missing-owner":
        del nodes["private-A"]["owner"]
    elif case == "dangling-link":
        topology["actors"]["node-private-A"]["node"] = "absent-node"
    path.write_text(json.dumps(topology), encoding="utf-8")


@pytest.fixture(scope="module")
def initialized_bundle(tmp_path_factory):
    directory = tmp_path_factory.mktemp("topology")
    sentinel = "q721-synthetic-token"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(launch.secrets, "token_urlsafe", lambda size: sentinel)
        launch.init(directory, ports={
            "gateway": 19000, "shared": 19001, "private-A": 19998, "private-B": 19999,
        })
    return directory, sentinel


@pytest.mark.parametrize("case", CASES)
def test_live_p562_topology_check(initialized_bundle, tmp_path, case):
    source, sentinel = initialized_bundle
    directory = source
    failed_item = CASES[case]
    if failed_item:
        directory = tmp_path / case
        shutil.copytree(source, directory)
        break_bundle(directory, case)

    command = [sys.executable, "-m", "mesh.topology_check", str(directory)]
    output = {}
    for flags in ((), ("--json",)):
        runs = [subprocess.run([*command, *flags], capture_output=True) for _ in range(2)]
        for run in runs:
            assert run.returncode == int(failed_item is not None)
            assert run.stderr == b""
            assert sentinel.encode() not in run.stdout
        assert runs[0].stdout == runs[1].stdout
        output[flags] = runs[0].stdout.decode("utf-8")

    rows = json.loads(output[("--json",)])
    assert [row["item"] for row in rows] == list(CASES.values())[1:]
    for row in rows:
        failed = row["item"] == failed_item
        assert row["verdict"] == ("FAIL" if failed else "PASS")
        assert bool(row["reason"]) == failed
    assert output[()].splitlines() == [
        "  ".join(filter(None, (row["item"], row["verdict"], row["reason"]))) for row in rows
    ]
