import json
import subprocess
import sys
from pathlib import Path

import pytest

from mesh.common import AuditChain, chain_hash, load_records, write_private_json


@pytest.mark.parametrize(
    ("count", "options", "code", "expected_seqs"),
    [
        (0, (), 1, ()),
        (3, (), 0, range(3)),
        (3, ("--json",), 0, range(3)),
        (50, (), 0, range(30, 50)),
        (50, ("--limit", "0", "--json"), 0, range(50)),
        (3, ("--kind", "private.read", "--limit", "1"), 0, (1,)),
        (3, ("--kind", "private.write", "--limit", "0", "--json"), 0, (0, 2)),
        (3, ("--kind", "audit.read", "--json"), 0, ()),
        (3, ("--kind", "fixture-token"), 2, ()),
        (None, (), 1, ()),
    ],
    ids=["empty", "three", "three-json", "last-twenty", "all", "filter-before-limit",
         "filter-all", "no-match", "unknown-kind", "missing"],
)
def test_live_p557_owner_history(tmp_path, count, options, code, expected_seqs):
    token = "fixture-token"
    timestamp = "2026-12-04T08:09:10.012+09:00"
    owner = tmp_path / "owner-A"
    owner.mkdir()
    write_private_json(owner / "topology.json", {"run_id": "test", "nodes": {
        "private-B": {"bundle": "machine-B", "kind": "private", "owner": "owner-B"},
        "private-A": {"bundle": "machine-A", "kind": "private", "owner": "owner-A"},
    }})
    write_private_json(owner / "secrets.json", {"owner": {"owner": "owner-A", "approval_key": token}})

    node = tmp_path / "machine-A" / "private-A"
    node.mkdir(parents=True)
    log = node / "audit.jsonl"
    if count is not None:
        log.touch()
        chain = AuditChain("private-A", "test", log)
        for seq in range(count):
            chain.append(op="private.read" if seq % 2 else "private.write", actor="assistant-A",
                         decision="deny" if seq % 2 else "allow", reason_code=token, key=token)
        if count:
            last = load_records(log)[-1]
            last["timestamp"] = timestamp
            last["token"] = token
            lines = log.read_bytes().splitlines(keepends=True)
            lines[-1] = (json.dumps({"fields": last, "record_hash": chain_hash(last)}) + "\n").encode()
            log.write_bytes(b"".join(lines))
    original = log.read_bytes() if log.exists() else None

    command = [sys.executable, "-m", "mesh.owner_cli", "history", "--bundle", str(owner), *options]
    repo = Path(__file__).resolve().parents[2]
    first, second = [subprocess.run(command, cwd=repo, capture_output=True, timeout=15) for _ in range(2)]
    assert first.returncode == second.returncode == code
    assert (first.stdout, first.stderr) == (second.stdout, second.stderr)
    assert token.encode() not in first.stdout + first.stderr
    assert (log.read_bytes() if log.exists() else None) == original

    if code:
        assert not first.stdout
        error = first.stderr.decode().strip()
        if code == 2:
            assert error == (
                "알 수 없는 기록 종류다. 알려진 종류 중 하나를 지정한다 "
                "(audit.read, declassify.commit, declassify.request, private.read, private.write, unknown)."
            )
        elif count is None:
            assert error == "개인 노드의 감사 기록 파일이 없다. 노드가 활동을 기록한 뒤 다시 조회한다."
        else:
            assert error == "개인 노드의 감사 기록이 비어 있다. 노드에 활동이 기록된 뒤 다시 조회한다."
        return

    assert not first.stderr
    expected = []
    for seq in expected_seqs:
        kind, summary = ("private.read", "거부") if seq % 2 else ("private.write", "허용")
        if seq == count - 1:
            summary = f"{timestamp} {summary}"
        expected.append({"seq": seq, "kind": kind, "summary": summary})
    if "--json" in options:
        assert json.loads(first.stdout) == expected
    else:
        header, *rows = first.stdout.decode().splitlines()
        assert header == "번호\t종류\t요약"
        assert rows == [f"{row['seq']}\t{row['kind']}\t{row['summary']}" for row in expected]
