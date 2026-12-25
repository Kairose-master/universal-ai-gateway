"""LIVE-P119: 루프백 외 바인드 + TLS 없음 → 기동 거부."""

from __future__ import annotations

import subprocess
import sys

from mesh.launch import init
from mesh.run_demo import REPO, child_env


def test_live_p119_non_loopback_bind_without_tls_refused(tmp_path):
    """LIVE-P119: --host 0.0.0.0 또는 topology의 비루프백 호스트에 TLS 인자가 없으면 기동 거부."""
    init(tmp_path / "a")
    init(tmp_path / "b", host_hub="192.0.2.10", host_a="192.0.2.11")
    cases = [
        (tmp_path / "a" / "hub", "gateway", ["--host", "0.0.0.0"]),
        (tmp_path / "a" / "machine-A", "private", ["--host", "10.0.0.5"]),
        (tmp_path / "b" / "hub", "shared", []),
        (tmp_path / "b" / "machine-A", "private", ["--tls-cert", "only-cert.pem"]),
    ]
    for bundle, role, extra in cases:
        proc = subprocess.run([sys.executable, "-m", "mesh.node", "--bundle", str(bundle), "--role", role, *extra],
                              capture_output=True, text=True, env=child_env(), cwd=str(REPO), timeout=30)
        assert proc.returncode != 0, (bundle, role)
        assert "refused: non-loopback bind requires --tls-cert and --tls-key" in proc.stderr
        assert not (bundle / ("gateway" if role == "gateway" else role) / "audit.jsonl").exists()
