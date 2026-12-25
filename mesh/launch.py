"""묶음 생성과 컴퓨터별 실행.

python -m mesh.launch init --out DIR [--host-hub H] [--host-gateway G] [--host-shared S]
    [--host-a A --host-b B] [--scheme http|https] [--seed 42 --run-id m1]
    [--owner-c [--host-c C] [--port-private-c 9113]]
python -m mesh.launch run --role hub|a|b --bundle DIR [--serve | --step N | --snap N | --finalize]
python -m mesh.launch preflight --dir DIR [--json]
python -m mesh.launch status --dir DIR [--json]
python -m mesh.launch collect --root DIR

토큰·키·실행 CA는 실행 때 새로 만든다. 비밀 파일 0600, 디렉터리 0700. 공개 정보는 topology.json.
게이트웨이·공용 호스트를 생략하면 --host-hub와 같다.
--owner-c 또는 --run-id m9이면 M9 묶음을 만든다. private-C(기본 9113), owner-C, assistant-C,
machine-C·owner-C 묶음이 더해진다. 그 밖의 init 출력은 플래그가 없을 때와 같다.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import stat
import sys
from contextlib import ExitStack
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from typing import Any

from .certissue import _copy_ca, _issue_server, check_host, issue_run_certs, seal_tree, server_tls_paths
from .common import new_keypair, tls_client_context, token_digest, write_private_json

DEFAULT_PORTS = {"gateway": 9100, "shared": 9101, "private-A": 9111, "private-B": 9112}
BUNDLES = ("hub", "machine-A", "machine-B", "owner-A", "owner-B", "viewer")
# M9 전용. 기본값(DEFAULT_PORTS, BUNDLES, mesh.common.OWNERS·NODE_IDS)에는 넣지 않는다.
OWNER_C_RUN_IDS = ("m9",)
OWNER_C_PORTS = {"private-C": 9113}
OWNER_C_BUNDLES = ("machine-C", "owner-C")


def wants_owner_c(run_id: str, owner_c: bool = False) -> bool:
    return bool(owner_c) or run_id in OWNER_C_RUN_IDS


def bundles_for(run_id: str, owner_c: bool = False) -> tuple[str, ...]:
    return BUNDLES + OWNER_C_BUNDLES if wants_owner_c(run_id, owner_c) else BUNDLES


def _mkdir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, 0o700)


def init(out: Path, *, host_hub: str = "127.0.0.1", host_gateway: str | None = None,
         host_shared: str | None = None, host_a: str = "127.0.0.1", host_b: str = "127.0.0.1",
         seed: int = 42, run_id: str = "m1", ports: dict[str, int] | None = None,
         scheme: str = "http", owner_c: bool = False, host_c: str = "127.0.0.1") -> dict[str, Any]:
    out = Path(out)
    with_c = wants_owner_c(run_id, owner_c)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("refused: output directory is not empty")
    if scheme not in ("http", "https"):
        raise SystemExit("refused: scheme must be http or https")
    host_gateway = host_gateway or host_hub
    host_shared = host_shared or host_hub
    host_hub = check_host(host_hub)
    host_gateway = check_host(host_gateway)
    host_shared = check_host(host_shared)
    host_a = check_host(host_a)
    host_b = check_host(host_b)
    if with_c:
        host_c = check_host(host_c)
    _mkdir(out)
    ports = {**DEFAULT_PORTS, **(OWNER_C_PORTS if with_c else {}), **(ports or {})}
    machines = ("A", "B", "C") if with_c else ("A", "B")

    tokens = {actor: secrets.token_urlsafe(32) for actor in (
        "assistant-A", "assistant-B", "gateway", "viewer", "node-private-A", "node-private-B")}
    gw_priv, gw_pub = new_keypair()
    node_keys = {n: new_keypair() for n in ("private-A", "private-B")}
    intent_keys = {o: new_keypair() for o in ("owner-A", "owner-B")}
    approval_keys = {o: new_keypair() for o in ("owner-A", "owner-B")}
    if with_c:
        tokens.update({a: secrets.token_urlsafe(32) for a in ("assistant-C", "node-private-C")})
        node_keys["private-C"] = new_keypair()
        intent_keys["owner-C"] = new_keypair()
        approval_keys["owner-C"] = new_keypair()

    actors: dict[str, dict[str, Any]] = {
        "assistant-A": {"kind": "assistant", "owner": "owner-A", "machine": "A"},
        "assistant-B": {"kind": "assistant", "owner": "owner-B", "machine": "B"},
        "gateway": {"kind": "gateway"},
        "viewer": {"kind": "viewer"},
        "node-private-A": {"kind": "node", "node": "private-A", "owner": "owner-A"},
        "node-private-B": {"kind": "node", "node": "private-B", "owner": "owner-B"},
    }
    if with_c:
        actors["assistant-C"] = {"kind": "assistant", "owner": "owner-C", "machine": "C"}
        actors["node-private-C"] = {"kind": "node", "node": "private-C", "owner": "owner-C"}
    for actor, info in actors.items():
        info["token_sha256"] = token_digest(tokens[actor])

    hosts = {"gateway": host_gateway, "shared": host_shared, "private-A": host_a, "private-B": host_b}
    if with_c:
        hosts["private-C"] = host_c
    topo = {
        "version": 1, "run_id": run_id, "seed": seed,
        "nodes": {
            "gateway": {"kind": "gateway", "bundle": "hub", "machine": "hub"},
            "shared": {"kind": "shared", "bundle": "hub", "machine": "hub"},
            "private-A": {"kind": "private", "bundle": "machine-A", "machine": "A", "owner": "owner-A"},
            "private-B": {"kind": "private", "bundle": "machine-B", "machine": "B", "owner": "owner-B"},
            **({"private-C": {"kind": "private", "bundle": "machine-C", "machine": "C", "owner": "owner-C"}}
               if with_c else {}),
        },
        "actors": actors,
        "keys": {
            "gateway": gw_pub,
            "node": {n: pub for n, (_, pub) in node_keys.items()},
            "intent": {o: pub for o, (_, pub) in intent_keys.items()},
            "approval": {o: pub for o, (_, pub) in approval_keys.items()},
        },
    }
    for node, info in topo["nodes"].items():
        info.update(host=hosts[node], port=int(ports[node]), scheme=scheme)

    bundle_secrets: dict[str, dict[str, Any]] = {
        "hub": {"gateway": {"token": tokens["gateway"], "sign_key": gw_priv}},
        "viewer": {"viewer": {"token": tokens["viewer"]}},
    }
    for m in machines:
        owner = f"owner-{m}"
        bundle_secrets[f"machine-{m}"] = {
            "assistant": {"actor": f"assistant-{m}", "owner": owner, "token": tokens[f"assistant-{m}"],
                          "intent_key": intent_keys[owner][0]},
            "node": {"actor": f"node-private-{m}", "node": f"private-{m}", "owner": owner,
                     "token": tokens[f"node-private-{m}"], "sign_key": node_keys[f"private-{m}"][0]},
        }
        bundle_secrets[owner] = {"owner": {"owner": owner, "approval_key": approval_keys[owner][0]}}

    topo_bytes = json.dumps(topo, ensure_ascii=False, sort_keys=True, indent=1)
    (out / "topology.json").write_text(topo_bytes, "utf-8")
    for name in bundles_for(run_id, owner_c):
        d = out / name
        _mkdir(d)
        (d / "topology.json").write_text(topo_bytes, "utf-8")
        write_private_json(d / "secrets.json", bundle_secrets[name])
    issue_run_certs(out, host_gateway=host_gateway, host_shared=host_shared, host_a=host_a, host_b=host_b)
    if with_c:
        _issue_owner_c_certs(out, host_c)
    return topo


def _issue_owner_c_certs(out: Path, host_c: str) -> None:
    """issue_run_certs가 만든 실행 CA로 machine-C 서버 인증서를 발급한다. CA 개인 키는 ca/에만 남는다."""
    old = os.umask(0o077)
    try:
        ca_dir = out / "ca"
        tls = out / "machine-C" / "tls"
        _mkdir(tls)
        _issue_server(ca_dir, tls, "server", host_c)
        _copy_ca(ca_dir / "ca.pem", tls)
        seal_tree(out / "machine-C")
        seal_tree(out / "owner-C")
        seal_tree(ca_dir)
    finally:
        os.umask(old)


def _preflight_owners(topo: dict[str, Any], nodes: Any) -> bool:
    keys = topo.get("keys")
    if not isinstance(keys, dict) or not isinstance(nodes, dict):
        return False
    intent, approval = keys.get("intent"), keys.get("approval")
    if not isinstance(intent, dict) or not isinstance(approval, dict):
        return False
    if intent.keys() != approval.keys() or set(intent) not in (
        {"owner-A", "owner-B"}, {"owner-A", "owner-B", "owner-C"}
    ):
        return False
    owners = {f"private-{owner[-1]}": owner for owner in intent}
    if wants_owner_c(topo.get("run_id", "")) and "private-C" not in owners:
        return False
    if nodes.keys() != owners.keys() | {"gateway", "shared"}:
        return False
    for node, info in nodes.items():
        owner = owners.get(node)
        machine = owner[-1] if owner else "hub"
        expected = {
            "owner": owner,
            "kind": "private" if owner else node,
            "machine": machine,
            "bundle": f"machine-{machine}" if owner else "hub",
        }
        if not isinstance(info, dict) or any(info.get(k) != v for k, v in expected.items()):
            return False
    return True


def _preflight_ports(nodes: dict[str, Any]) -> str:
    invalid = 0
    unavailable = []
    with ExitStack() as sockets:
        for _, info in sorted(nodes.items()):
            host = info.get("host") if isinstance(info, dict) else None
            port = info.get("port") if isinstance(info, dict) else None
            if not isinstance(host, str) or not host or type(port) is not int or not 1 <= port <= 65535:
                invalid += 1
                continue
            try:
                probe = sockets.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                probe.bind((host, port))
                probe.listen(1)
            except (OSError, UnicodeError):
                unavailable.append(port)
    reasons = []
    if invalid:
        reasons.append(f"잘못된 주소 또는 포트 {invalid}개")
    if unavailable:
        reasons.append("TCP 바인드 실패 " + ", ".join(map(str, sorted(unavailable))))
    return ". ".join(reasons)


def _preflight_tls(directory: Path, nodes: dict[str, Any]) -> set[Path]:
    missing = set()
    for node in (*DEFAULT_PORTS, *OWNER_C_PORTS):
        info = nodes.get(node)
        if not isinstance(info, dict) or info.get("scheme") != "https":
            continue
        private = node.startswith("private-")
        bundle = directory / (f"machine-{node[-1]}" if private else "hub")
        role = "private" if private else node
        cert, key, ca = server_tls_paths(bundle, role)
        if cert is None:
            missing.add(bundle / "tls" / ("server.pem" if private else f"{role}.pem"))
        if key is not None and not Path(key).is_file():
            missing.add(Path(key))
        if ca is None:
            missing.add(bundle / "tls/ca.pem")
        if not (directory / "viewer/tls/ca.pem").is_file():
            missing.add(directory / "viewer/tls/ca.pem")
    return missing


def preflight(directory: Path, *, as_json: bool = False) -> int:
    rows = []

    def add(item: str, verdict: str, reason: str) -> None:
        rows.append({"item": item, "verdict": verdict, "reason": reason})

    topology_file = directory / "topology.json"
    has_topology = topology_file.is_file()
    topo = None
    if has_topology:
        try:
            data = json.loads(topology_file.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            data = None
        if isinstance(data, dict):
            topo = data
    nodes = topo.get("nodes") if topo is not None else None
    with_c = isinstance(nodes, dict) and "private-C" in nodes
    run_id = topo.get("run_id", "") if topo is not None else ""
    bundles = bundles_for(run_id, with_c)
    token_files = [directory / bundle / "secrets.json" for bundle in bundles]
    required = [topology_file, *token_files, *(directory / bundle / "topology.json" for bundle in bundles)]
    missing = {path for path in required if not path.is_file()}
    if isinstance(nodes, dict):
        missing.update(_preflight_tls(directory, nodes))
    if not directory.is_dir():
        add("files", "FAIL", "묶음 디렉터리 없음")
    elif missing:
        names = sorted(path.relative_to(directory).as_posix() for path in missing)
        add("files", "FAIL", "필수 파일 없음 " + ", ".join(names))
    else:
        add("files", "PASS", "필수 파일 확인")

    unsafe = []
    inspected = 0
    for path in token_files:
        if path in missing:
            continue
        inspected += 1
        try:
            mode = path.lstat().st_mode
        except OSError:
            mode = 0
        if not stat.S_ISREG(mode) or stat.S_IMODE(mode) != 0o600:
            unsafe.append(path.relative_to(directory).as_posix())
    if unsafe:
        add("token-mode", "FAIL", "0600 일반 파일 확인 실패 " + ", ".join(unsafe))
    elif inspected:
        add("token-mode", "PASS", f"토큰·키 파일 {inspected}개 모드 0600")
    else:
        add("token-mode", "SKIP", "검사할 토큰·키 파일 없음")

    if isinstance(nodes, dict) and nodes:
        reason = _preflight_ports(nodes)
        add("ports", "FAIL" if reason else "PASS", reason or f"TCP 포트 {len(nodes)}개 바인드 가능")
    else:
        add("ports", "SKIP", "검사할 노드 포트 없음")

    if not has_topology:
        add("owners", "SKIP", "topology.json 없음")
    elif topo is None:
        add("owners", "FAIL", "topology.json 읽기 실패 또는 형식 오류")
    elif _preflight_owners(topo, nodes):
        add("owners", "PASS", f"주인 {len(nodes) - 2}명과 노드 {len(nodes)}개 일치")
    else:
        add("owners", "FAIL", "주인과 노드 목록 불일치")

    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print(f"{'항목':<10}  판정  이유")
        for row in rows:
            print(f"{row['item']:<10}  {row['verdict']:<4}  {row['reason']}")
    return int(any(row["verdict"] == "FAIL" for row in rows))


def _probe_health(host: str, port: int, scheme: str, ca: Path) -> tuple[bool, int | None]:
    conn = None
    responds = False
    try:
        conn = HTTPConnection(host, port, timeout=1.0)
        conn.connect()
        responds = True
        if scheme == "https":
            conn.sock = tls_client_context(str(ca)).wrap_socket(conn.sock, server_hostname=host)
        conn.request("GET", "/healthz")
        with conn.getresponse() as response:
            return True, response.status
    except (OSError, ValueError, HTTPException):
        return responds, None
    finally:
        if conn is not None:
            conn.close()


def status(directory: Path, *, as_json: bool = False) -> int:
    try:
        topo = json.loads((directory / "topology.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        topo = None
    nodes = topo.get("nodes") if isinstance(topo, dict) else None
    if not isinstance(nodes, dict) or not nodes:
        print("topology.json에서 노드 목록을 읽을 수 없다.", file=sys.stderr)
        if as_json:
            print("[]")
        return 1

    ca = directory / "tls/ca.pem"
    if not ca.is_file():
        ca = directory / "viewer/tls/ca.pem"
    rows = []
    for node, info in sorted(nodes.items()):
        info = info if isinstance(info, dict) else {}
        host, port, scheme = info.get("host"), info.get("port"), info.get("scheme", "http")
        if type(port) is not int or not 1 <= port <= 65535:
            port = None
        responds, code = False, None
        if isinstance(host, str) and host and port is not None and scheme in ("http", "https"):
            responds, code = _probe_health(host, port, scheme, ca)
        rows.append({"node": node, "port": port, "responds": responds, "code": code})

    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print(f"{'노드':<12}  포트   응답  코드")
        for row in rows:
            port = row["port"] if row["port"] is not None else "-"
            code = row["code"] if row["code"] is not None else "-"
            answer = "예" if row["responds"] else "아니오"
            print(f"{row['node']:<12}  {port!s:>5}  {answer}  {code}")
    return int(any(not row["responds"] for row in rows))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="mesh.launch",
        epilog="mesh.launch init --out DIR [--run-id m9], "
               "mesh.launch preflight --dir DIR [--json]",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--out", required=True)
    p.add_argument("--host-hub", default="127.0.0.1")
    p.add_argument("--host-gateway", default=None, help="생략하면 --host-hub")
    p.add_argument("--host-shared", default=None, help="생략하면 --host-hub")
    p.add_argument("--host-a", default="127.0.0.1")
    p.add_argument("--host-b", default="127.0.0.1")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--run-id", default="m1")
    p.add_argument("--scheme", choices=("http", "https"), default="http")
    for node, port in DEFAULT_PORTS.items():
        p.add_argument(f"--port-{node.lower()}", type=int, default=port)
    p.add_argument("--owner-c", action="store_true", help="M9 묶음: private-C·owner-C를 더한다(--run-id m9와 같다)")
    p.add_argument("--host-c", default="127.0.0.1", help="M9 묶음에서만 쓴다")
    p.add_argument("--port-private-c", type=int, default=None, help="M9 묶음에서만 쓴다(기본 9113)")
    run_p = sub.add_parser("run", help="이 컴퓨터의 노드를 띄우거나 시나리오 한 단계를 실행한다")
    run_p.add_argument("--role", required=True, choices=("hub", "a", "b"))
    run_p.add_argument("--bundle", required=True)
    run_p.add_argument("--owner", help="주인 묶음. 기본은 bundle 옆 owner-A 또는 owner-B")
    run_p.add_argument("--viewer", help="뷰어 묶음. 기본은 bundle 옆 viewer")
    run_p.add_argument("--step", type=int, help="이 역할의 시나리오 단계 하나")
    run_p.add_argument("--snap", type=int, help="허브: 단계 직후 taint를 기록한다")
    run_p.add_argument("--finalize", action="store_true", help="허브: 시나리오 뒤 상태·공용 읽기")
    run_p.add_argument("--serve", action="store_true", help="이 역할의 노드만 띄우고 기다린다")
    col = sub.add_parser("collect", help="감사 체인과 단계 결과를 모아 mesh-run.json을 검증한다")
    col.add_argument("--root", required=True, help="init 출력 디렉터리(허브에 모은 뒤)")
    pre = sub.add_parser("preflight", help="기동 전 묶음과 포트를 점검한다")
    pre.add_argument("--dir", required=True)
    pre.add_argument("--json", action="store_true")
    status_p = sub.add_parser("status", help="기동 후 노드 포트와 헬스 응답을 확인한다")
    status_p.add_argument("--dir", required=True)
    status_p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "status":
        return status(Path(args.dir), as_json=args.json)
    if args.cmd == "preflight":
        return preflight(Path(args.dir), as_json=args.json)
    if args.cmd == "init":
        ports = {n: getattr(args, f"port_{n.lower().replace('-', '_')}") for n in DEFAULT_PORTS}
        with_c = wants_owner_c(args.run_id, args.owner_c)
        if with_c and args.port_private_c is not None:
            ports["private-C"] = args.port_private_c
        init(Path(args.out), host_hub=args.host_hub, host_gateway=args.host_gateway,
             host_shared=args.host_shared, host_a=args.host_a, host_b=args.host_b,
             seed=args.seed, run_id=args.run_id, ports=ports, scheme=args.scheme,
             owner_c=with_c, host_c=args.host_c)
        print(json.dumps({"ok": True, "out": str(args.out), "bundles": list(bundles_for(args.run_id, with_c)),
                          "scheme": args.scheme}, ensure_ascii=False))
        return 0
    from .multihost import collect_cli, run_cli
    if args.cmd == "run":
        return run_cli(args)
    return collect_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
