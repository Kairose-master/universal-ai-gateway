"""(속성 ID 없음) LIVE-P575에 연결된 감사 행과 요약을 확인한다."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from mesh.common import NODE_IDS, GENESIS_PREV, AuditChain, chain_hash, load_records
from mesh.harness_audit import main, rows, summary
from mesh.verify_audit import NODE_DIRS, verify_dir

PLAIN = "fixture-plaintext-q734"
SIGNATURE = "fixture-signature-q734"
TOKEN = "fixture-token-q734"
ROW_FIELDS = ("n", "node", "seq", "actor", "op", "decision", "reason", "hash8", "peer8")


def _chain(directory: Path, node: str) -> AuditChain:
    path = directory / NODE_DIRS[node] / "audit.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return AuditChain(node, TOKEN, path)


def _bundle(directory: Path) -> str:
    private = _chain(directory, "private-A")
    peer = private.append(
        op="private.write", actor="assistant-A", decision="allow", reason_code="ok",
        key=PLAIN, content_hash=SIGNATURE,
    )
    gateway = _chain(directory, "gateway")
    gateway.append(
        op="memory.read", actor="assistant-A", decision="allow", reason_code="ok",
        peer_record_hash=peer,
    )
    gateway.append(
        op="memory.write", actor="assistant-A", decision="deny", reason_code="no_write_down",
        key=TOKEN,
    )
    private_b = _chain(directory, "private-B")
    private_b.append(
        op="private.write", actor="assistant-B", decision="pending",
        reason_code="pending_owner_approval",
    )
    return peer


def _blob(directory: Path) -> str:
    return json.dumps({"rows": rows(directory), "summary": summary(directory)}, ensure_ascii=False)


def test_live_p575_rows_fields_order_and_secrets(tmp_path: Path) -> None:
    directory = tmp_path / "bundle"
    peer = _bundle(directory)
    table = rows(directory)
    view = summary(directory)
    checked = verify_dir(directory)

    assert [list(row) for row in table] == [list(ROW_FIELDS)] * len(table)
    assert [(row["n"], row["node"], row["seq"]) for row in table] == [
        (1, "gateway", 0),
        (1, "gateway", 1),
        (3, "private-A", 0),
        (4, "private-B", 0),
    ]
    assert table == sorted(table, key=lambda row: (row["n"], row["node"], row["seq"]))
    gateway_record = load_records(directory / NODE_DIRS["gateway"] / "audit.jsonl")[0]
    assert table[0]["peer8"] == peer.removeprefix("sha256:")[:8]
    assert table[0]["hash8"] == chain_hash(gateway_record).removeprefix("sha256:")[:8]
    assert table[1]["decision"] == "deny" and table[1]["reason"] == "no_write_down"
    assert table[2]["peer8"] is None
    blob = json.dumps(table, ensure_ascii=False)
    for secret in (PLAIN, SIGNATURE, TOKEN, peer, peer.removeprefix("sha256:")):
        assert secret not in blob
    assert view["ok"] is True and view["ok"] == checked["ok"]
    assert view["links"] == checked["links"] == 1
    assert view["rows"] == len(table) == sum(info["records"] for info in checked["nodes"].values())
    assert list(view["nodes"]) == list(NODE_IDS)
    assert view["nodes"]["shared"] == GENESIS_PREV[:16]
    for node, prefix in view["nodes"].items():
        assert prefix == checked["nodes"][node]["audit_root"][:16]
        assert len(prefix) == 16


def test_live_p575_repeat_bytes(tmp_path: Path, capsys) -> None:
    directory = tmp_path / "bundle"
    _bundle(directory)
    assert _blob(directory) == _blob(directory)
    assert rows(directory) == rows(directory)
    assert summary(directory) == summary(directory)
    assert main([str(directory), "--json"]) == 0
    first = capsys.readouterr().out
    assert main([str(directory), "--json"]) == 0
    second = capsys.readouterr().out
    assert first == second
    body = json.loads(first)
    assert body["rows"] == rows(directory)
    assert body["summary"] == summary(directory)


def test_live_p575_tamper_exit(tmp_path: Path, capsys) -> None:
    directory = tmp_path / "bundle"
    peer = _bundle(directory)
    copy = tmp_path / "copy"
    shutil.copytree(directory, copy)
    path = copy / NODE_DIRS["gateway"] / "audit.jsonl"
    raw = bytearray(path.read_bytes())
    marker = b"sha256:"
    start = raw.find(marker)
    assert start >= 0
    index = start + len(marker)
    raw[index] = ord("0") if raw[index] != ord("0") else ord("1")
    path.write_bytes(bytes(raw))

    view = summary(copy)
    checked = verify_dir(copy)
    assert view["ok"] is False and view["ok"] == checked["ok"]
    assert view["links"] == checked["links"]
    assert view["rows"] == len(rows(copy)) == sum(
        info["records"] for info in checked["nodes"].values()
    )
    assert main([str(copy), "--json"]) == 1
    captured = capsys.readouterr().out
    assert json.loads(captured)["summary"]["ok"] is False
    for secret in (PLAIN, SIGNATURE, TOKEN, peer):
        assert secret not in captured
