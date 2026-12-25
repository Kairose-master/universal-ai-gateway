"""(속성 ID 없음) LIVE-P723. 시드 42 세 주인 재현의 노드별 감사 루트를 확인한다."""

from web.harness.tests.test_audit_step_blank_rows import ROOTS, _run


def test_live_p723_same_seed_audit_root(tmp_path):
    """(속성 ID 없음) 시드 42로 세 주인 재현을 두 번 실행하면 노드별 감사 루트가 같다."""
    first = _run(tmp_path / "first")
    second = _run(tmp_path / "second")
    assert first["roots"] == second["roots"] == ROOTS
