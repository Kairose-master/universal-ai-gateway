"""(속성 ID 없음) Gitleaks 전역 허용 정규식의 범위를 고정한다."""

import re
import tomllib
from pathlib import Path


def test_global_allowlist_matches_only_the_two_decision_keys():
    config_path = Path(__file__).resolve().parents[1] / ".gitleaks.toml"
    with config_path.open("rb") as config_file:
        allowlist = tomllib.load(config_file)["allowlist"]

    assert allowlist["regexTarget"] == "match"
    assert allowlist["regexes"] == [r'^key":\s*"decision-tue-1500-[ab]"$']
    pattern = re.compile(allowlist["regexes"][0])

    assert pattern.search('key":"decision-tue-1500-a"')
    assert pattern.search('key": "decision-tue-1500-b"')

    token = "tok_" + "example123456789"
    rejected_keys = (
        "decision-tue-1500-c",
        "other-tue-1500-a",
        "decision-tue-1500-aa",
        token,
    )
    for key in rejected_keys:
        assert pattern.search(f'key": "{key}"') is None, key

    for candidate in (
        'key": "decision-tue-1500-a" trailing',
        'prefix key": "decision-tue-1500-b"',
        token,
    ):
        assert pattern.search(candidate) is None, candidate
