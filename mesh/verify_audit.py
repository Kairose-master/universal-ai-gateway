"""노드 넷 감사 검증: python -m mesh.verify_audit DIR [--expect mesh-run.json]

각 노드 체인(seq·prev_hash·record_hash)을 재계산하고, peer_record_hash 교차 연결이
다른 노드 체인의 레코드를 가리키는지 확인한다. 같은 체인 안 연결은 message.ack가 앞선 허용
message.send(같은 key, content_hash)를 가리킬 때만 받는다(LIVE-P754). 노드별 루트를 JSON으로 출력한다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .common import NODE_IDS, chain_hash, load_records, read_json, verify_chain

NODE_DIRS = {"gateway": "hub/gateway", "shared": "hub/shared",
             "private-A": "machine-A/private-A", "private-B": "machine-B/private-B"}


def _ack_links_send(rec: dict[str, Any], target: dict[str, Any]) -> bool:
    """같은 체인 안 연결: ack 레코드가 앞선 허용 send 레코드를 가리킨다."""
    return (rec["op"] == "message.ack" and target["op"] == "message.send"
            and target["decision"] == "allow" and target["seq"] < rec["seq"]
            and target["key"] == rec["key"] and target["content_hash"] == rec["content_hash"])


def verify_dir(root: Path) -> dict[str, Any]:
    root = Path(root)
    chains: dict[str, list[dict[str, Any]]] = {}
    result: dict[str, Any] = {"ok": True, "nodes": {}, "links": 0, "errors": []}
    for node in NODE_IDS:
        path = root / NODE_DIRS[node] / "audit.jsonl"
        try:
            records = load_records(path) if path.exists() else []
            audit_root = verify_chain(records, node=node)
        except (ValueError, KeyError, TypeError) as exc:
            result["ok"] = False
            result["errors"].append(f"{node}: {exc}")
            continue
        chains[node] = records
        result["nodes"][node] = {"audit_root": audit_root, "records": len(records)}
    index: dict[str, tuple[str, int]] = {}
    by_hash: dict[str, dict[str, Any]] = {}
    for node, records in chains.items():
        for rec in records:
            digest = chain_hash(rec)
            index[digest] = (node, rec["seq"])
            by_hash[digest] = rec
    run_ids = {rec["run_id"] for records in chains.values() for rec in records}
    if len(run_ids) > 1:
        result["ok"] = False
        result["errors"].append("run_id differs between nodes")
    for node, records in chains.items():
        for rec in records:
            peer = rec["peer_record_hash"]
            if peer is None:
                if rec["op"] == "message.ack" and rec["decision"] == "allow":
                    result["ok"] = False
                    result["errors"].append(f"{node}#{rec['seq']}: allowed ack without peer_record_hash")
                continue
            target = index.get(peer)
            if target is not None and target[0] == node and _ack_links_send(rec, by_hash[peer]):
                result["links"] += 1
                continue
            if target is None or target[0] == node:
                result["ok"] = False
                result["errors"].append(f"{node}#{rec['seq']}: peer_record_hash does not resolve")
                continue
            result["links"] += 1
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.verify_audit")
    ap.add_argument("dir")
    ap.add_argument("--expect", help="mesh-run.json: 노드별 audit_root와 비교")
    args = ap.parse_args(argv)
    result = verify_dir(Path(args.dir))
    if args.expect:
        expected = {n["id"]: n["audit_root"] for n in read_json(Path(args.expect))["nodes"]}
        for node, info in result["nodes"].items():
            if expected.get(node) != info["audit_root"]:
                result["ok"] = False
                result["errors"].append(f"{node}: audit_root differs from {args.expect}")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
