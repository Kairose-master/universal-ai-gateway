"""LIVE-P552 리허설의 재현성, 실패 판정과 자식 회수를 검증한다."""

import json
import socket

import pytest

from mesh import rehearsal
from mesh.scenarios import m9_plaza


@pytest.fixture
def started(monkeypatch):
    processes = []
    start = m9_plaza.start_node

    def record(*args):
        process = start(*args)
        processes.append(process)
        return process

    monkeypatch.setattr(m9_plaza, "start_node", record)
    return processes


def test_live_p552_rehearsal_repeat(tmp_path, capsys, started):
    payloads = []
    for run, owners, steps, nodes in (
        ("three-first", 3, list(range(1, 19)), 5),
        ("three-second", 3, list(range(1, 19)), 5),
        ("two", 2, [*range(1, 7), 10, 11, *range(13, 19)], 4),
    ):
        directory = tmp_path / run
        output = tmp_path / f"{run}.json"
        args = ["--dir", str(directory), "--out", str(output)]
        if owners == 2:
            args += ["--owners", "2"]
        else:
            args += ["--json"]

        before = len(started)
        assert rehearsal.main(args) == 0
        assert len(started) - before == nodes
        assert all(process.returncode is not None for process in started)
        payload = output.read_bytes()
        doc = json.loads(payload)
        assert [step["step"] for step in doc["steps"]] == steps
        stdout = capsys.readouterr().out
        if owners == 3:
            assert stdout.encode("utf-8") == payload
            payloads.append(payload)
        else:
            assert len(stdout.splitlines()) == len(steps) + 3
            assert stdout.endswith("통과\n")

    assert payloads[0] == payloads[1]


def test_live_p552_failed_step_reaps_nodes(tmp_path, capsys, monkeypatch, started):
    def reject_request(module, *args):
        assert module == "mesh.assistant"
        assert "private-write" in args
        return {"reason_code": "tool_failed"}

    monkeypatch.setattr(m9_plaza, "run_tool", reject_request)
    output = tmp_path / "failed.json"
    assert rehearsal.main(["--dir", str(tmp_path / "run"), "--out", str(output),
                           "--owners", "2", "--json"]) == 1
    assert len(started) == 4
    assert all(process.returncode is not None for process in started)
    assert json.loads(output.read_bytes())["ok"] is False
    assert capsys.readouterr().out.encode("utf-8") == output.read_bytes()


def test_live_p552_port_collision(tmp_path, started):
    output = tmp_path / "collision.json"
    with socket.socket() as occupied:
        occupied.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        occupied.bind(("127.0.0.1", rehearsal.PORTS["gateway"]))
        occupied.listen(1)
        assert rehearsal.main(["--dir", str(tmp_path / "run"), "--out", str(output)]) == 1
        with socket.create_connection(occupied.getsockname(), timeout=1):
            pass

    assert started == []
    assert json.loads(output.read_bytes())["error"] == "TCP 바인드 실패 19000"
