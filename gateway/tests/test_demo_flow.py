"""SEC-DEMO-FLOW-P01: 공식 S1 데모 렌더 출력이 바이트 단위로 같다."""

from gateway.demo import run
from scripts.demo_flow import render


def test_demo_flow_s1_output_bytes_are_reproducible(monkeypatch):
    """SEC-DEMO-FLOW-P01: scripts.demo_flow의 S1 기본·전체 렌더 출력이 고정 바이트와 같다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    first, _ = run("S1", seed=42)
    second, _ = run("S1", seed=42)

    first_output = render(first["trace"])
    assert first_output == (
        "\x1b[1;36m제안 → 검증 → 서명 → 실행\x1b[0m\n"
        "IR sha256:936ffc7dc78a…\n"
        "\x1b[1;36m제안\x1b[0m  ir_hash sha256:936ffc7dc78a…\n"
        "\x1b[1;36m검증\x1b[0m  gw.plan.load  allow / ok\n"
        "      — → 0x0001  record sha256:70923bc41abe…\n"
        "\x1b[1;36m서명\x1b[0m  gw.intent.verify CA  allow / ok\n"
        "      0x0e00 → 0x0e00  record sha256:b28942f6b198…\n"
        "\x1b[1;36m실행\x1b[0m  gw.calendar.create CA  allow / ok\n"
        "      0x0e00 → 0x1c00  record sha256:34009efe8134…\n"
    ).encode("utf-8")
    assert first_output == render(second["trace"])
    assert render(first["trace"], full=True) == first_output + (
        "gw.memory.write WD  pending / held_pending_declassification\n"
        "      0x8000 → 0x8000  record sha256:94e8126a1474…\n"
        "gw.calendar.create CA  deny / transition_not_enabled\n"
        "      0x8000 → 0x8000  record sha256:27183bff058e…\n"
    ).encode("utf-8")
