import subprocess
import sys
from pathlib import Path


def test_record_demo_reproduces_official_v3_output(monkeypatch):
    """SEC-S16-P02: scripts.record_demo의 S1–S3 감사 루트와 단계 수가 v3와 같고, 두 번 출력이 같다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    command = [sys.executable, "-m", "scripts.record_demo"]
    package_root = Path(__file__).resolve().parents[1]

    first = subprocess.run(command, cwd=package_root, check=True, capture_output=True)
    second = subprocess.run(command, cwd=package_root, check=True, capture_output=True)
    assert first.stdout == second.stdout
    assert first.stderr == second.stderr == b""

    trace, summary = first.stdout.split(b"\n\n", maxsplit=1)
    assert trace.splitlines()[0] == "\x1b[1;36m제안 → 검증 → 서명 → 실행\x1b[0m".encode("utf-8")
    assert summary == (
        b"scenario pass steps_auto steps_held audit_root\n"
        b"S1 true 7 1 sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996\n"
        b"S2 true 2 0 sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177\n"
        b"S3 true 1 2 sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0\n"
    )
