"""LIVE-P13: 범용 경로를 추가해도 공식 S1~S3 결과가 바뀌지 않는다(리뷰 R1·R2).

이 파일은 feature/live-flow의 첫 커밋에 들어간다. 이후 커밋에서 이 값이 바뀌면 병합하지 않는다.
"""

from __future__ import annotations

import pytest

from gateway.audit import verify_chain
from tests.test_demo_run import CONTRACT_VERDICTS

V3_AUDIT_ROOT = {
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}
V3_STEPS = {"S1": (7, 1), "S2": (2, 0), "S3": (1, 2)}


@pytest.mark.parametrize("scenario", ["S1", "S2", "S3"])
def test_live_p13_official_v3_roots_pinned(monkeypatch, scenario):
    """LIVE-P13: seed 42 공식 실행의 audit_root·판정·단계 수가 v3 값과 같다."""
    monkeypatch.setenv("DEMO_MODE", "1")
    from gateway.demo import run

    roots = set()
    for _ in range(10):
        response, gw = run(scenario, 42, demo_mode=True)
        assert response["pass"] is True
        assert (response["steps_auto"], response["steps_held"]) == V3_STEPS[scenario]
        assert response["verdicts"] == [
            {"step": step, "expected": verdict, "actual": verdict}
            for step, verdict in CONTRACT_VERDICTS[scenario]
        ]
        assert verify_chain(gw.audit.records) == response["audit_root"]
        roots.add(response["audit_root"])
    assert roots == {V3_AUDIT_ROOT[scenario]}
