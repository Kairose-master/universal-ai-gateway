"""LIVE-P129, LIVE-P130, 그리고 루프백 역할 분할이 M2 mesh-run.json과 같은지."""

from __future__ import annotations

import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from mesh.common import call, load_bundle, read_json, tls_client_context
from mesh.launch import init
from mesh.run_demo import REPO, STEPS, child_env, free_port, run, stop_all


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def _files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file()]


def _assert_absent(needle: bytes, bundle: Path) -> None:
    for path in _files(bundle):
        if needle in path.read_bytes():
            raise AssertionError(f"foreign material in {bundle.name}/{path.name}")


def _san(path: Path) -> str:
    proc = subprocess.run(["openssl", "x509", "-in", str(path), "-noout", "-ext", "subjectAltName"],
                          capture_output=True, text=True, check=True)
    return proc.stdout


def test_live_p129_client_rejects_certificate_from_other_ca(tmp_path, monkeypatch):
    """LIVE-P129: 다른 CA 인증서를 낸 서버에는 연결하지 않는다. 클라이언트는 실행 CA만 믿으며 시스템 CA는 쓰지 않는다."""
    import ssl

    monkeypatch.delenv("MESH_TLS_CA", raising=False)
    ports_b = {n: free_port() for n in ("gateway", "shared", "private-A", "private-B")}
    init(tmp_path / "a", scheme="https")
    init(tmp_path / "b", scheme="https", ports=ports_b)
    ca_a = tmp_path / "a" / "hub" / "tls" / "ca.pem"
    ca_b = tmp_path / "b" / "hub" / "tls" / "ca.pem"
    ctx = tls_client_context(str(ca_b))
    assert ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED
    assert len(ctx.get_ca_certs()) == 1
    assert len(ctx.get_ca_certs()) < len(ssl.create_default_context().get_ca_certs())
    subject = ctx.get_ca_certs()[0]["subject"]
    names = [pair[1] for rdn in subject for pair in rdn]
    assert names == ["mesh-ephemeral-ca"]

    log = tmp_path / "gateway.log"
    proc = subprocess.Popen(
        [sys.executable, "-m", "mesh.node", "--bundle", str(tmp_path / "b" / "hub"), "--role", "gateway"],
        stdout=log.open("ab"), stderr=subprocess.STDOUT, env=child_env(), cwd=str(REPO))
    topo_b, _secrets = load_bundle(tmp_path / "b" / "hub")
    try:
        deadline = time.monotonic() + 20
        up = False
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise AssertionError(log.read_text("utf-8", errors="replace")[-500:])
            try:
                status, _body = call(topo_b, "gateway", "GET", "/healthz", cafile=str(ca_b), timeout=1)
            except OSError:
                time.sleep(0.05)
                continue
            if status == 200:
                up = True
                break
        assert up
        with pytest.raises(ssl.SSLCertVerificationError) as other:
            call(topo_b, "gateway", "GET", "/healthz", cafile=str(ca_a), timeout=5)
        assert getattr(other.value, "verify_code", None) != 62
        monkeypatch.setenv("MESH_TLS_CA", str(ca_a))
        with pytest.raises(ssl.SSLCertVerificationError):
            call(topo_b, "gateway", "GET", "/healthz", timeout=5)
        with pytest.raises(OSError, match="system trust store is disabled"):
            monkeypatch.delenv("MESH_TLS_CA", raising=False)
            call(topo_b, "gateway", "GET", "/healthz", timeout=5)
    finally:
        stop_all([proc])


def test_live_p130_bundle_permissions_and_foreign_keys(tmp_path):
    """LIVE-P130: 묶음 파일은 0600이고, 다른 컴퓨터의 키·서버 인증서와 CA 개인 키는 들어 있지 않다."""
    root = tmp_path / "split"
    init(root, host_hub="hub.tailnet.ts.net", host_gateway="gw.tailnet.ts.net",
         host_shared="sh.tailnet.ts.net", host_a="a.tailnet.ts.net", host_b="b.tailnet.ts.net",
         scheme="https")
    bundles = {name: root / name for name in ("hub", "machine-A", "machine-B")}
    for bundle in bundles.values():
        assert _files(bundle)
        for path in bundle.rglob("*"):
            if path.is_dir():
                assert _mode(path) == 0o700, path
            elif path.is_file():
                assert _mode(path) == 0o600, path
    assert _mode(root / "ca" / "ca.key") == 0o600
    ca_key = (root / "ca" / "ca.key").read_bytes()
    assert b"PRIVATE KEY" in ca_key
    for bundle in list(bundles.values()) + [root / "owner-A", root / "owner-B", root / "viewer"]:
        _assert_absent(ca_key, bundle)
        assert b"PRIVATE KEY" not in (bundle / "tls" / "ca.pem").read_bytes() if (bundle / "tls" / "ca.pem").exists() else True

    def material(bundle: Path, suffix: str) -> dict[str, bytes]:
        tls = bundle / "tls"
        return {path.name: path.read_bytes() for path in tls.iterdir()
                if path.suffix == suffix and path.name != "ca.pem"}

    keys = {name: material(path, ".key") for name, path in bundles.items()}
    certs = {name: material(path, ".pem") for name, path in bundles.items()}
    assert set(keys["hub"]) == {"gateway.key", "shared.key"}
    assert set(keys["machine-A"]) == {"server.key"}
    assert set(keys["machine-B"]) == {"server.key"}
    for src, owned in {**keys, **certs}.items():
        for other, bundle in bundles.items():
            if other == src:
                continue
            for blob in owned.values():
                _assert_absent(blob, bundle)
    assert "DNS:gw.tailnet.ts.net" in _san(root / "hub" / "tls" / "gateway.pem")
    assert "DNS:sh.tailnet.ts.net" in _san(root / "hub" / "tls" / "shared.pem")
    assert "DNS:a.tailnet.ts.net" in _san(root / "machine-A" / "tls" / "server.pem")
    assert "DNS:b.tailnet.ts.net" in _san(root / "machine-B" / "tls" / "server.pem")
    for bundle_name in ("hub", "machine-A", "machine-B"):
        secrets = read_json(root / bundle_name / "secrets.json")

        def walk(obj: object) -> list[bytes]:
            found: list[bytes] = []
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key in ("token", "sign_key", "intent_key", "approval_key") and isinstance(value, str):
                        found.append(value.encode("utf-8"))
                    else:
                        found.extend(walk(value))
            return found

        for secret in walk(secrets):
            for other, bundle in bundles.items():
                if other == bundle_name:
                    continue
                _assert_absent(secret, bundle)

    same = tmp_path / "same"
    topo = init(same, host_hub="hub.tailnet.ts.net", host_a="a.tailnet.ts.net", host_b="b.tailnet.ts.net")
    assert topo["nodes"]["gateway"]["host"] == "hub.tailnet.ts.net"
    assert topo["nodes"]["shared"]["host"] == "hub.tailnet.ts.net"
    assert topo["nodes"]["gateway"]["scheme"] == "http"
    assert (same / "hub" / "tls" / "server.key").is_file()
    assert _mode(same / "hub" / "tls" / "server.key") == 0o600
    assert "DNS:hub.tailnet.ts.net" in _san(same / "hub" / "tls" / "server.pem")
    over = init(tmp_path / "over", host_hub="hub.tailnet.ts.net", host_gateway="gw.tailnet.ts.net",
                host_shared="sh.tailnet.ts.net", host_a="a.tailnet.ts.net", host_b="b.tailnet.ts.net",
                scheme="https")
    assert over["nodes"]["gateway"]["host"] == "gw.tailnet.ts.net"
    assert over["nodes"]["shared"]["host"] == "sh.tailnet.ts.net"
    assert over["nodes"]["private-A"]["host"] == "a.tailnet.ts.net"
    assert over["nodes"]["private-B"]["host"] == "b.tailnet.ts.net"
    assert over["nodes"]["gateway"]["scheme"] == "https"


def _role(step: int) -> str:
    machine = next(spec[1] for spec in STEPS if spec[0] == step)
    return "a" if machine == "A" else "b"


def _launch(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "mesh.launch", *args], capture_output=True, text=True,
                          env=child_env(), cwd=str(REPO), timeout=60)


def test_loopback_split_roles_match_run_demo_bytes(tmp_path):
    """루프백에서 역할별 단계·스냅·collect의 mesh-run.json은 run_demo와 바이트가 같다."""
    demo = tmp_path / "demo"
    run(demo)
    split = tmp_path / "split"
    ports = {name: free_port() for name in ("gateway", "shared", "private-A", "private-B")}
    topo = init(split, ports=ports, seed=42, run_id="m1")
    serve_logs = [tmp_path / f"serve-{role}.log" for role, _bundle in (("hub", "hub"), ("a", "machine-A"), ("b", "machine-B"))]
    serve_fhs = [path.open("ab") for path in serve_logs]
    env = child_env()
    env["PYTHONUNBUFFERED"] = "1"
    serves = [
        subprocess.Popen([sys.executable, "-m", "mesh.launch", "run", "--role", role, "--bundle", str(split / bundle)],
                         stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=str(REPO))
        for (role, bundle), fh in zip((("hub", "hub"), ("a", "machine-A"), ("b", "machine-B")), serve_fhs)
    ]
    try:
        deadline = time.monotonic() + 30
        pending = set(ports)
        while pending and time.monotonic() < deadline:
            for node in list(pending):
                if any(proc.poll() is not None for proc in serves):
                    detail = "\n".join(path.read_text("utf-8", errors="replace")[-400:] for path in serve_logs)
                    raise AssertionError(detail)
                try:
                    status, _body = call(topo, node, "GET", "/healthz", timeout=1)
                except OSError:
                    continue
                if status == 200:
                    pending.discard(node)
            time.sleep(0.05)
        assert not pending
        for step in range(1, 19):
            role = _role(step)
            bundle = "machine-A" if role == "a" else "machine-B"
            proc = _launch(split, "run", "--role", role, "--bundle", str(split / bundle), "--step", str(step))
            assert proc.returncode == 0, proc.stderr[-400:]
            snap = _launch(split, "run", "--role", "hub", "--bundle", str(split / "hub"), "--snap", str(step))
            assert snap.returncode == 0, snap.stderr[-400:]
        final = _launch(split, "run", "--role", "hub", "--bundle", str(split / "hub"), "--finalize")
        assert final.returncode == 0, final.stderr[-400:]
        collected = _launch(split, "collect", "--root", str(split))
        assert collected.returncode == 0, collected.stderr[-400:]
    finally:
        stop_all(serves)
        for fh in serve_fhs:
            fh.close()
    assert (demo / "mesh-run.json").read_bytes() == (split / "mesh-run.json").read_bytes()
