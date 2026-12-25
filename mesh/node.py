"""노드 공용 진입점: python -m mesh.node --bundle DIR/<묶음> --role gateway|shared|private."""

from __future__ import annotations

import argparse
import signal
import sys
from pathlib import Path

from .certissue import server_tls_paths
from .common import check_bind, load_bundle


def build(bundle: Path, role: str):
    topo, secrets = load_bundle(bundle)
    if role == "gateway":
        from .gateway_node import GatewayNode
        return GatewayNode(topo, bundle / "gateway", secrets)
    if role == "shared":
        from .shared_node import SharedNode
        return SharedNode(topo, bundle / "shared")
    if role == "private":
        from .private_node import PrivateNode
        return PrivateNode(topo, bundle / secrets["node"]["node"], secrets)
    raise SystemExit(f"unknown role: {role}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mesh.node")
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--role", required=True, choices=("gateway", "shared", "private"))
    ap.add_argument("--host", help="바인드 주소(기본: topology.json의 호스트)")
    ap.add_argument("--port", type=int, help="바인드 포트(기본: topology.json)")
    ap.add_argument("--tls-cert")
    ap.add_argument("--tls-key")
    ap.add_argument("--tls-ca", help="다른 노드 TLS 인증서를 검증할 CA 파일")
    args = ap.parse_args(argv)
    bundle = Path(args.bundle)
    topo, secrets = load_bundle(bundle)
    node_id = {"gateway": "gateway", "shared": "shared"}.get(args.role) or secrets.get("node", {}).get("node")
    if node_id not in topo["nodes"]:
        raise SystemExit("bundle does not hold this role")
    info = topo["nodes"][node_id]
    host = args.host or info["host"]
    port = args.port if args.port is not None else int(info["port"])
    cert, key, ca = args.tls_cert, args.tls_key, args.tls_ca
    if info.get("scheme") == "https" and not (cert and key):
        found_cert, found_key, found_ca = server_tls_paths(bundle, args.role)
        cert = cert or found_cert
        key = key or found_key
        ca = ca or found_ca
    if info.get("scheme") == "https" and not (cert and key):
        raise SystemExit("refused: https topology requires a server certificate and key")
    check_bind(host, cert, key)
    node = build(bundle, args.role)
    node.cafile = ca
    server = node.make_server(host, port, cert, key)

    def stop(*_: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    sys.stderr.write(f"{node_id} listening {'https' if cert else 'http'} {host}:{port}\n")
    sys.stderr.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
