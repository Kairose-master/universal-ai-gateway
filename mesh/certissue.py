"""실행별 CA와 호스트 인증서. openssl만 호출한다. 외부 패키지는 쓰지 않는다.

CA 개인 키는 출력 루트의 ca/에만 둔다. 컴퓨터 묶음에는 그 컴퓨터의 서버 인증서·키와
CA 인증서만 복사한다. 파일은 0600, 디렉터리는 0700.
"""

from __future__ import annotations

import ipaddress
import os
import re
import subprocess
from pathlib import Path

_HOST_RE = re.compile(r"^[A-Za-z0-9._:-]{1,253}$")


def check_host(host: str) -> str:
    if not isinstance(host, str) or not _HOST_RE.match(host):
        raise SystemExit("refused: bad host name")
    return host


def san_name(host: str) -> str:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return f"DNS:{host}"
    return f"IP:{host}"


def _openssl(args: list[str], cwd: Path) -> None:
    try:
        proc = subprocess.run(["openssl", *args], cwd=str(cwd), capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit("openssl failed: openssl is required") from None
    if proc.returncode != 0:
        line = (proc.stderr or "openssl failed").strip().splitlines()
        safe = line[-1][:180] if line else "openssl failed"
        if "PRIVATE" in safe:
            safe = "openssl failed"
        raise SystemExit(f"openssl failed: {safe}")


def _lock(path: Path) -> None:
    os.chmod(path, 0o600)


def seal_tree(root: Path) -> None:
    """디렉터리 0700, 파일 0600."""
    for dirpath, _dirnames, filenames in os.walk(root):
        os.chmod(dirpath, 0o700)
        for name in filenames:
            os.chmod(Path(dirpath) / name, 0o600)


def _gen_key(path: Path) -> None:
    _openssl(["ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(path)], path.parent)
    _lock(path)


def _issue_server(ca_dir: Path, dest: Path, name: str, host: str) -> None:
    key, pem, csr = dest / f"{name}.key", dest / f"{name}.pem", dest / f"{name}.csr"
    ext = dest / f"{name}.ext"
    san = f"subjectAltName={san_name(host)}"
    try:
        _gen_key(key)
        _openssl(["req", "-new", "-key", str(key), "-out", str(csr), "-subj", f"/CN={host}",
                  "-addext", san], dest)
        # -extfile은 OpenSSL과 macOS 기본 LibreSSL에서 모두 동작한다(-copy_extensions는 LibreSSL에 없다).
        ext.write_text(san + "\n", encoding="ascii")
        _openssl(["x509", "-req", "-in", str(csr), "-CA", "ca.pem", "-CAkey", "ca.key",
                  "-CAcreateserial", "-out", str(pem), "-days", "2", "-extfile", str(ext)], ca_dir)
    finally:
        for tmp in (csr, ext):
            if tmp.exists():
                tmp.unlink()
    _lock(pem)
    _lock(key)
    serial = ca_dir / "ca.srl"
    if serial.exists():
        _lock(serial)


def _copy_ca(ca_pem: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    target = dest / "ca.pem"
    target.write_bytes(ca_pem.read_bytes())
    _lock(target)


def issue_run_certs(out: Path, *, host_gateway: str, host_shared: str, host_a: str, host_b: str) -> None:
    """실행 CA 하나와 컴퓨터별 서버 인증서. 같은 호스트를 쓰는 허브 노드는 인증서 하나를 같이 쓴다."""
    out = Path(out)
    old = os.umask(0o077)
    try:
        ca_dir = out / "ca"
        ca_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(ca_dir, 0o700)
        ca_key, ca_pem = ca_dir / "ca.key", ca_dir / "ca.pem"
        _gen_key(ca_key)
        _openssl(["req", "-x509", "-new", "-key", "ca.key", "-out", "ca.pem", "-days", "2",
                  "-subj", "/CN=mesh-ephemeral-ca",
                  "-addext", "basicConstraints=critical,CA:TRUE",
                  "-addext", "keyUsage=critical,keyCertSign,cRLSign"], ca_dir)
        _lock(ca_pem)

        machines: list[tuple[str, list[tuple[str, str]]]] = [
            ("hub", [("gateway", host_gateway), ("shared", host_shared)]),
            ("machine-A", [("server", host_a)]),
            ("machine-B", [("server", host_b)]),
        ]
        for bundle_name, nodes in machines:
            tls = out / bundle_name / "tls"
            tls.mkdir(parents=True, exist_ok=True)
            os.chmod(tls, 0o700)
            by_host: dict[str, list[str]] = {}
            for name, host in nodes:
                by_host.setdefault(host, []).append(name)
            if len(by_host) == 1:
                _issue_server(ca_dir, tls, "server", next(iter(by_host)))
            else:
                for name, host in nodes:
                    _issue_server(ca_dir, tls, name, host)
            _copy_ca(ca_pem, tls)
            seal_tree(out / bundle_name)
        viewer_tls = out / "viewer" / "tls"
        _copy_ca(ca_pem, viewer_tls)
        for name in ("owner-A", "owner-B", "viewer"):
            seal_tree(out / name)
        seal_tree(ca_dir)
    finally:
        os.umask(old)


def server_tls_paths(bundle: Path, role: str) -> tuple[str | None, str | None, str | None]:
    """(cert, key, ca). 묶음에 없으면 None. CA 개인 키는 여기서 고르지 않는다."""
    tls = Path(bundle) / "tls"
    ca = tls / "ca.pem"
    ca_s = str(ca) if ca.is_file() else None
    named = tls / f"{role}.pem"
    if role in ("gateway", "shared") and named.is_file():
        return str(named), str(tls / f"{role}.key"), ca_s
    server = tls / "server.pem"
    if server.is_file():
        return str(server), str(tls / "server.key"), ca_s
    return None, None, ca_s


def bundle_cafile(bundle: Path, topo: dict) -> str | None:
    """https면 묶음의 CA 인증서. http면 None(시스템을 믿지 않는 대신 TLS를 쓰지 않는다)."""
    nodes = topo.get("nodes") or {}
    if not any(isinstance(info, dict) and info.get("scheme") == "https" for info in nodes.values()):
        return None
    path = Path(bundle) / "tls" / "ca.pem"
    if not path.is_file():
        raise SystemExit("refused: https client requires tls/ca.pem in the bundle")
    return str(path)
