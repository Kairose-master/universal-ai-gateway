"""LIVE-P97 장부 대조의 기계적 변형을 검증한다.

원문, 길이 4 이상의 부분 문자열, 표준 base64, 한 원자 안의 자릿수 조각은 맞는다.
대소문자와 유니코드 정규화(NFKD, Cf·Mn·Me·채움 글자 제거, Pd·Nd 통일, NFC) 변형도 맞는다
(test_confidential_ledger_unicode.py). 악센트 글자는 기본 글자로 접힌다.
길이 4 미만은 필드 전체와 독립 토큰만 맞는다.
자릿수 조각은 왼쪽부터 이어진 순서만 맞는다.
base64 형태는 인코딩의 대소를 유지한다.
호모글리프와 번역 문장은 이 대조의 범위 밖이다.
"""

from __future__ import annotations

import base64

from gateway.confidential_ledger import contains_confidential

_SECRET = "mock-merchant-secret-of-B"
_SHORT = "oak"
_BOUNDARY = "oakw"


def test_live_p97_documented_forms_match():
    """LIVE-P97: 원문 부분 문자열, 전체 base64, 한 원자 안의 자릿수 조각은 맞는다."""
    encoded = base64.b64encode(_SECRET.encode()).decode()
    assert contains_confidential([_SECRET], {"name": f"x {_SECRET} y"})
    assert contains_confidential([_SECRET], {"name": encoded})
    assert contains_confidential([80426], {"name": "804-26"})


def test_live_p97_case_variant_matches():
    """LIVE-P97: 대소문자만 바꾼 장부 값은 필드 전체, 독립 토큰, 길이 4 이상의 부분 문자열에서 맞는다."""
    assert contains_confidential([_SECRET], {"name": _SECRET.upper()})
    assert contains_confidential([_SHORT], {"name": _SHORT.upper()})
    assert contains_confidential([_SHORT], {"name": f"batch {_SHORT.upper()} local"})
    assert contains_confidential([_BOUNDARY], {"name": _BOUNDARY.upper() + "OOD"})


def test_live_p97_case_keeps_short_value_off_substrings():
    """LIVE-P97: 길이 4 미만의 장부 값은 대문자로 바꾼 더 긴 필드의 부분 문자열과 맞지 않는다."""
    assert contains_confidential([_SHORT], {"name": _SHORT.upper() + "WOOD"}) is False
    assert contains_confidential([_SHORT], {"name": "x" + _SHORT.upper() + "y"}) is False


def test_live_p97_zero_width_variant_matches():
    """LIVE-P97: 장부 값 가운데의 U+200B 한 글자는 맞는다."""
    assert contains_confidential([_SECRET], {"name": _SECRET[:13] + "\u200b" + _SECRET[13:]})


def test_live_p97_zero_width_keeps_short_value_off_substrings():
    """LIVE-P97: U+200B를 뺀 뒤에도 길이 4 미만은 더 긴 필드의 부분 문자열과 맞지 않는다."""
    assert contains_confidential([_SHORT], {"name": "xoa\u200bky"}) is False
    assert contains_confidential([_SHORT], {"name": "oak\u200bwood"}) is False


def test_live_p97_fullwidth_digits_match():
    """LIVE-P97: 전각 숫자 U+FF10–U+FF19는 십진 장부 값과 맞는다."""
    assert contains_confidential([80426], {"name": "８０４２６"})
    assert contains_confidential([80426], {"name": "８０４-２６"})


def test_live_p97_unrelated_forms_stay_clear():
    """LIVE-P97: 순서 바뀐 자릿수, 짧은 숫자의 포함, base64 대소 변경, 호모글리프, 번역은 맞지 않는다."""
    assert contains_confidential([80426], {"name": "batch 42 / 80 / 6"}) is False
    assert contains_confidential([73], {"name": "batch 1739"}) is False
    assert contains_confidential([73], {"name": "17\u200b39"}) is False
    encoded = base64.b64encode(b"payee>B").decode()
    assert contains_confidential(["payee>B"], {"name": encoded.swapcase()}) is False
    # 알려진 틈: 호모글리프는 대조 범위 밖이고 이 단언은 현재 동작의 기록이다.
    assert contains_confidential([_SECRET], {"name": _SECRET.replace("a", "\u0430")}) is False, (
        "알려진 틈: 호모글리프는 대조 범위 밖이고 이 단언은 현재 동작의 기록이다")
    assert contains_confidential([_SECRET], {"name": "가맹점 비밀"}) is False
