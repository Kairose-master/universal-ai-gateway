"""LIVE-P776. 빌더 자동 검수 재현 점검이 OVERALL PASS를 낸다."""

from scripts.builder_review_check import review


def test_live_p776_builder_review_overall_pass():
    """점검 스크립트의 종합 결과가 PASS다."""
    report = review()
    assert report["overall"] == "PASS"
