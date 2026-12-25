"""노드 감사 체인을 한 화면용 행과 요약으로 읽는다.

python -m mesh.harness_audit DIR --json

행은 기본 노드와 private-C, 제안 거부 감사 체인을 모은다. 정렬 키는 체인 순서 번호, 노드 이름, seq다.
n은 NODE_IDS에서 1부터 센 번호다. reason은 기록의 reason_code다.
hash8과 peer8은 sha256: 다음 16진수 8자다. peer_record_hash가 없으면 peer8은 null이다.
행에는 n, node, seq, actor, op, decision, reason, hash8, peer8만 넣는다.
summary의 ok, nodes, links는 mesh.verify_audit.verify_dir 결과이고, private-C 체인이 있으면 m9_plaza.verify_nodes 결과다.
nodes의 값은 감사 루트 앞 16자다. rows는 행 개수다.
체인 검증에 실패한 노드의 레코드는 행에서 빠지고 ok는 false다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .common import AuditChain, NODE_IDS, chain_hash, load_records, verify_chain
from .verify_audit import NODE_DIRS as _BASE_DIRS, verify_dir

# 주인 C가 있는 3주인 실행은 private-C 체인도 갖는다. 4노드 검증기는 이 체인을 읽지 못한다.
PRIVATE_C = "private-C"
PRIVATE_C_DIR = "machine-C/private-C"
NODE_DIRS = {**_BASE_DIRS, PRIVATE_C: PRIVATE_C_DIR}
PROPOSAL_NODE = "harness"
PROPOSAL_AUDIT = Path("work/proposal-audit.jsonl")
NODES = (*NODE_IDS, PRIVATE_C, PROPOSAL_NODE)


def record_proposal_denial(directory: Path, run_id: str, *, actor: str, op: str, reason: str) -> None:
    chain = AuditChain(PROPOSAL_NODE, run_id, directory / PROPOSAL_AUDIT)
    chain.append(actor=actor, op=op, decision="deny", reason_code=reason)


def _has_private_c(directory: Path) -> bool:
    return (Path(directory) / PRIVATE_C_DIR).is_dir()


def _hex8(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.removeprefix("sha256:")[:8]


def _load_node(directory: Path, node: str) -> list[dict[str, Any]] | None:
    if node == PROPOSAL_NODE:
        path = directory / PROPOSAL_AUDIT
        if not path.exists():
            return None
    else:
        path = directory / NODE_DIRS[node] / "audit.jsonl"
    try:
        records = load_records(path) if path.exists() else []
        verify_chain(records, node=node)
    except (ValueError, KeyError, TypeError):
        return None
    return records


def _record_row(node_number: int, record: dict[str, Any]) -> dict[str, Any]:
    return {
        "n": node_number,
        "node": record["node"],
        "seq": record["seq"],
        "actor": record["actor"],
        "op": record["op"],
        "decision": record["decision"],
        "reason": record["reason_code"],
        "hash8": _hex8(chain_hash(record)),
        "peer8": _hex8(record["peer_record_hash"]),
    }


def rows(directory: Path) -> list[dict[str, Any]]:
    directory = Path(directory)
    grouped: list[tuple[int, str, Any, dict[str, Any]]] = []
    for index, node in enumerate(NODES):
        records = _load_node(directory, node)
        if records is None:
            continue
        number = index + 1
        try:
            built = [
                (number, node, record["seq"], _record_row(number, record)) for record in records
            ]
        except (ValueError, KeyError, TypeError):
            continue
        grouped.extend(built)
    grouped.sort(key=lambda item: (item[0], item[1], item[2]))
    return [item[3] for item in grouped]


def verify(directory: Path, *, owners: int | None = None) -> dict[str, Any]:
    from .scenarios.m9_plaza import NODE_ORDER, RUN_ID, TWO_OWNER_RUN_ID, verify_nodes

    directory = Path(directory)
    has_private_c = _has_private_c(directory) if owners is None else owners == 3
    checked = verify_nodes(directory, NODE_ORDER) if has_private_c else verify_dir(directory)
    path = directory / PROPOSAL_AUDIT
    if path.exists():
        try:
            chain = AuditChain(PROPOSAL_NODE, RUN_ID if has_private_c else TWO_OWNER_RUN_ID, path)
        except (ValueError, KeyError, TypeError) as exc:
            checked["ok"] = False
            checked["errors"].append(f"{PROPOSAL_NODE}: {exc}")
        else:
            checked["nodes"][PROPOSAL_NODE] = {"audit_root": chain.root, "records": len(chain.records())}
    return checked


def summary(directory: Path) -> dict[str, Any]:
    checked = verify(directory)
    nodes: dict[str, str] = {}
    for node in NODES:
        info = checked["nodes"].get(node)
        if isinstance(info, dict) and isinstance(info.get("audit_root"), str):
            nodes[node] = info["audit_root"][:16]
    return {
        "ok": checked["ok"] is True,
        "nodes": nodes,
        "links": checked["links"],
        "rows": len(rows(directory)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mesh.harness_audit")
    parser.add_argument("directory", metavar="DIR")
    parser.add_argument("--json", action="store_true", help="행과 요약을 JSON으로 출력한다")
    args = parser.parse_args(argv)
    body = {"rows": rows(args.directory), "summary": summary(args.directory)}
    print(json.dumps(body, ensure_ascii=False))
    return 0 if body["summary"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
