"""init 출력 디렉터리의 공개 토폴로지를 기동 전에 점검한다."""

from __future__ import annotations

import argparse
import ipaddress
import json
import stat
from pathlib import Path

from .launch import bundles_for


class _Object(dict):
    def __init__(self, pairs: list[tuple[str, object]]) -> None:
        super().__init__(pairs)
        self.duplicate_keys = len(self) != len(pairs)


def _loopback_port(node: dict) -> bool:
    port = node.get("port")
    if type(port) is not int or not 19000 <= port <= 19999:
        return False
    host = node.get("host")
    if not isinstance(host, str):
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _has_owner(name: str, node: dict, intent: dict, approval: dict) -> bool:
    if name in ("gateway", "shared") and node.get("kind") == name:
        return True
    owner = node.get("owner")
    return isinstance(owner, str) and bool(owner.strip()) and owner in intent and owner in approval


def _valid_connections(actors: object, node_keys: object, nodes: dict) -> bool:
    if not isinstance(actors, dict) or not isinstance(node_keys, dict):
        return False
    for actor in actors.values():
        if not isinstance(actor, dict):
            return False
        if actor.get("kind") == "node" or "node" in actor:
            target = actor.get("node")
            if not isinstance(target, str) or target not in nodes:
                return False
    return node_keys.keys() <= nodes.keys()


def _regular_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.lstat().st_mode)
    except OSError:
        return False


def _read_topology(directory: Path) -> _Object:
    path = directory / "topology.json"
    if _regular_file(path):
        try:
            topology = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_Object)
        except (OSError, ValueError, RecursionError):
            pass
        else:
            if isinstance(topology, _Object):
                return topology
    return _Object([])


def check(directory: Path) -> list[dict[str, str]]:
    topology = _read_topology(directory)
    raw_nodes = topology.get("nodes")
    nodes = raw_nodes if isinstance(raw_nodes, _Object) else _Object([])
    entries = [node if isinstance(node, dict) else {} for node in nodes.values()]
    ports = [node.get("port") for node in entries if type(node.get("port")) is int]
    keys = topology.get("keys")
    keys = keys if isinstance(keys, dict) else {}
    intent, approval = keys.get("intent"), keys.get("approval")
    bundles = bundles_for(topology.get("run_id", ""), "private-C" in nodes)

    checks = (
        ("node-names", bool(nodes) and not nodes.duplicate_keys and not topology.duplicate_keys,
         "topology.json의 nodes를 확인하고 노드 이름을 한 번씩만 정의한다."),
        ("duplicate-ports", bool(nodes) and len(ports) == len(set(ports)),
         "노드마다 서로 다른 포트를 지정한다."),
        ("port-range", bool(nodes) and all(map(_loopback_port, entries)),
         "모든 노드에 루프백 IP와 19000~19999 사이의 정수 포트를 지정한다."),
        ("node-owners", bool(nodes) and isinstance(intent, dict) and isinstance(approval, dict)
         and all(_has_owner(name, node, intent, approval) for name, node in zip(nodes, entries)),
         "각 사설 노드에 두 공개 키 목록에 등록된 주인을 지정한다."),
        ("node-links", bool(nodes) and _valid_connections(topology.get("actors"), keys.get("node"), nodes),
         "actor의 node와 keys.node의 키를 nodes에 정의된 이름으로 수정한다."),
        ("token-file-refs", bool(nodes) and all(node.get("bundle") in bundles for node in entries)
         and all(_regular_file(directory / bundle / "secrets.json") for bundle in bundles),
         "노드의 역할 디렉터리 참조를 확인하고 역할별 secrets.json 파일을 복구한다."),
    )
    return [
        {"item": item, "verdict": "PASS" if passed else "FAIL", "reason": "" if passed else reason}
        for item, passed, reason in checks
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", metavar="DIR", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    rows = check(args.directory)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for row in rows:
            print("  ".join(value for value in row.values() if value))
    return int(any(row["verdict"] == "FAIL" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
