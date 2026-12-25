"""LIVE-P97 장부 대조의 유니코드 정규화 규칙(r16 F-6, r17 F-9)을 고정한다.

규칙 순서: NFKD, 서식 문자(Cf)·결합 부호(Mn)·둘러싸는 부호(Me)·한글 채움 글자·Default_Ignorable 보충 글자
삭제, 대시 구두점(Pd)을 ASCII '-'로·십진 숫자(Nd)를 ASCII 숫자로, NFC, casefold.
장부 원자와 제안 원자에 같은 정규화가 적용된다. 악센트 글자는 기본 글자로 접힌다.
유지: casefold 대조, base64 대소 보존, 길이 4 미만 규칙(정규화 전 길이), 빈 정규화 결과 제외,
순수 십진 값의 자릿수 경계 규칙. 호모글리프는 바꾸지 않는다.
"""

from __future__ import annotations

import base64
import sys
import unicodedata

import pytest

from gateway.confidential_ledger import _CHAR_MAP, _IGNORABLE_EXTRA, _normalize, contains_confidential

_SECRET = "mock-merchant-secret-of-B"
_SHORT = "oak"


def _doc(text: str) -> dict:
    return {"name": text}


def _insert(ch: str, at: int = 13) -> str:
    return _SECRET[:at] + ch + _SECRET[at:]


# 보안검증 참조 구현(fold_ref.py)의 Default_Ignorable 보충 집합. r18 F-11로 U+2065와 U+FFF0–U+FFF8을 더했다.
_DI_EXTRA = ({0x115F, 0x1160, 0x3164, 0xFFA0, 0x034F, 0x17B4, 0x17B5, 0x2065}
             | set(range(0x180B, 0x1810)) | set(range(0xFE00, 0xFE10)) | set(range(0xFFF0, 0xFFF9))
             | set(range(0xE0000, 0xE1000)))
# r18 F-11: 범주 Cn인 Default_Ignorable_Code_Point(Unicode 15.1 기준 미할당 칸).
_DI_UNASSIGNED_F11 = (0x2065, *range(0xFFF0, 0xFFF9))
# DerivedCoreProperties.txt의 Default_Ignorable_Code_Point 구간(Unicode 15.1).
_DEFAULT_IGNORABLE_RANGES = (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
    (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
    (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF),
)


def _reference(text: str) -> str:
    """빠른 경로와 글자 표 없이 규칙을 글자마다 적용한 참조 구현(보안검증 fold_ref.py의 fold와 같은 규칙)."""
    decomposed = unicodedata.normalize("NFKD", text)
    out = []
    for char in decomposed:
        category = unicodedata.category(char)
        if category in ("Cf", "Mn", "Me") or ord(char) in _DI_EXTRA:
            continue
        if category == "Pd":
            out.append("-")
        elif category == "Nd":
            out.append(str(unicodedata.decimal(char)))
        else:
            out.append(char)
    return unicodedata.normalize("NFC", "".join(out))


def _composing_mark(letter: str) -> str | None:
    """U+0300–U+036F 중 ``letter``와 NFC로 한 글자가 되는 첫 결합 부호."""
    for codepoint in range(0x0300, 0x0370):
        if len(unicodedata.normalize("NFC", letter + chr(codepoint))) == 1:
            return chr(codepoint)
    return None


_COMPOSING_LETTERS = [c for c in "abcdefghijklmnopqrstuvwxyz" if c != "q"]


# LIVE-P97: confidential_ledger 모듈 문서의 Unicode 15.1 표와 같은 값(unicodedata.unidata_version 15.1.0).
def test_live_p97_unidata_version_pinned():
    """LIVE-P97: unicodedata.unidata_version은 15.1.0이다."""
    assert unicodedata.unidata_version == "15.1.0", (
        "Default_Ignorable 하드코딩 구간(_IGNORABLE_EXTRA)과 test 의 DI 구간을 새 판 표로 다시 대조한다"
    )


# ---------------------------------------------------------------- Cf 제거

@pytest.mark.parametrize("char", ["​", "‌", "‍", "⁠", "﻿", "­", "᠎", "⁦"])
def test_live_p97_cf_format_char_removed(char):
    """LIVE-P97: 장부 값 가운데의 서식 문자(Cf) 한 글자는 빠지고 맞는다."""
    assert unicodedata.category(char) == "Cf"
    assert _normalize(char) == ""
    assert contains_confidential([_SECRET], _doc(_insert(char)))
    assert contains_confidential([_SECRET], _doc(_insert(char).upper()))


# ---------------------------------------------------------------- Mn 제거

def test_live_p97_mn_combining_mark_removed():
    """LIVE-P97: 앞 글자와 합성되지 않는 결합 부호(Mn)는 빠지고 맞는다."""
    assert contains_confidential([_SECRET], _doc(_insert("́")))
    assert contains_confidential([_SECRET], _doc(_insert("̶́‍")))
    assert _normalize("t́") == "t"


def test_live_p97_accent_folded_nfkd_first():
    """LIVE-P97(F-9): NFKD가 먼저 분해하므로 분해형·합성형·악센트 없는 형태가 같은 값이 된다(순서 고정).

    장부 값과 문서 어느 쪽에 악센트가 있어도 맞는다. 앞 글자와 합성되는 결합 부호(t + U+0323)도 빠진다.
    """
    decomposed, precomposed, plain = "cafe\u0301", "caf\u00e9", "cafe"
    assert _normalize(decomposed) == _normalize(precomposed) == _normalize(plain) == "cafe"
    assert contains_confidential(["cafe-key"], _doc(precomposed + "-key"))
    assert contains_confidential(["cafe-key"], _doc(decomposed + "-key"))
    assert contains_confidential([precomposed + "-key"], _doc("cafe-key"))
    assert contains_confidential([decomposed + "-key"], _doc(precomposed + "-key"))
    assert contains_confidential(["cafe-key"], _doc("CAF\u00c9-KEY"))
    assert _normalize("t\u0323") == _normalize("\u1e6d") == "t"
    assert contains_confidential([_SECRET], _doc(_insert("\u0323")))


@pytest.mark.parametrize("letter", _COMPOSING_LETTERS)
def test_live_p97_composing_mark_on_each_letter_removed(letter):
    """LIVE-P97(F-9): q를 뺀 라틴 소문자 25자 각각에 합성되는 결합 부호 한 글자를 붙여도 맞는다."""
    mark = _composing_mark(letter)
    assert mark is not None
    assert len(unicodedata.normalize("NFC", letter + mark)) == 1
    assert _normalize(letter + mark) == letter
    secret = f"ledger-{letter}{letter}-value"
    assert contains_confidential([secret], _doc(f"ledger-{letter}{mark}{letter}-value"))
    assert contains_confidential([secret], _doc(f"ledger-{letter}{letter}{mark}-value"))


def test_live_p97_composing_letter_set_is_25():
    """LIVE-P97(F-9): 위 시험의 대상 집합. q에는 U+0300–U+036F에서 합성되는 결합 부호가 없다."""
    assert _composing_mark("q") is None
    assert len(_COMPOSING_LETTERS) == 25


@pytest.mark.parametrize("word,plain", [
    ("m\u00e9rchant", "merchant"), ("m\u00f6ck", "mock"), ("s\u00eacr\u00e8t", "secret"),
    ("\u00f8f", "\u00f8f"), ("M\u00c9RCHANT", "merchant"), ("\u01ff", "\u00f8"),
])
def test_live_p97_precomposed_accent_folded(word, plain):
    """LIVE-P97(F-9): 미리 합성된 악센트 글자는 NFKD로 기본 글자가 된다. 분해가 없는 ø는 그대로다."""
    assert _normalize(word).casefold() == plain
    if plain.isascii():
        assert contains_confidential([_SECRET], _doc(_SECRET.replace(plain, word)))


@pytest.mark.parametrize("char", ["\u3164", "\uffa0", "\u115f", "\u1160"])
def test_live_p97_hangul_filler_removed(char):
    """LIVE-P97(F-9): 보이지 않는 한글 채움 글자(범주 Lo)는 빠지고 맞는다."""
    assert unicodedata.category(char) == "Lo"
    assert _normalize(char) == ""
    assert contains_confidential([_SECRET], _doc(_insert(char)))
    assert contains_confidential(["가맹점비밀"], _doc("가맹" + char + "점비밀"))


def test_live_p97_enclosing_mark_removed():
    """LIVE-P97(F-9): 둘러싸는 부호 U+20DD(범주 Me)는 빠지고 맞는다."""
    assert unicodedata.category("\u20dd") == "Me"
    assert _normalize("\u20dd") == ""
    assert _normalize("a\u20dd") == "a"
    assert contains_confidential([_SECRET], _doc(_insert("\u20dd")))


def test_live_p97_default_ignorable_supplement_without_duplicates():
    """LIVE-P97: Default_Ignorable 보충 집합 전부가 빠진다. 범주 Cf·Mn·Me 글자는 보충 상수에 겹쳐 넣지 않는다."""
    for codepoint in _DI_EXTRA:
        assert _CHAR_MAP[codepoint] is None, hex(codepoint)
    for codepoint in _IGNORABLE_EXTRA:
        assert unicodedata.category(chr(codepoint)) not in ("Cf", "Mn", "Me"), hex(codepoint)
    for codepoint in (0x034F, 0x17B4, 0x17B5, *range(0x180B, 0x1810), *range(0xFE00, 0xFE10)):
        assert codepoint not in _IGNORABLE_EXTRA
        assert unicodedata.category(chr(codepoint)) in ("Cf", "Mn"), hex(codepoint)
    assert {0x115F, 0x1160, 0x3164, 0xFFA0} <= _IGNORABLE_EXTRA
    assert set(_DI_UNASSIGNED_F11) <= _IGNORABLE_EXTRA
    assert _IGNORABLE_EXTRA <= _DI_EXTRA


@pytest.mark.parametrize("codepoint", _DI_UNASSIGNED_F11, ids=lambda c: f"U+{c:04X}")
def test_live_p97_unassigned_default_ignorable_insertion_matches(codepoint):
    """LIVE-P97(r18 F-11): 범주 Cn인 Default_Ignorable 글자를 값 중간에 끼워도 장부와 맞는다.

    정규화 결과는 삽입 없는 값과 같다. 길이 4 미만 규칙은 정규화 전 장부 값 길이로 판단한다.
    """
    char = chr(codepoint)
    assert unicodedata.category(char) == "Cn"
    assert _normalize(char) == ""
    assert _normalize(_insert(char)) == _SECRET
    assert _normalize(_insert(char)) == _reference(_insert(char))
    assert contains_confidential([_SECRET], _doc(_insert(char)))
    assert contains_confidential([_SECRET], _doc("batch " + _insert(char).upper() + " local"))
    assert contains_confidential(["가맹점비밀"], _doc("가맹" + char + "점비밀"))
    # 짧은 장부 값: 필드 전체·독립 토큰만 맞는다.
    assert contains_confidential([_SHORT], _doc("o" + char + "ak"))
    assert contains_confidential([_SHORT], _doc("batch o" + char + "ak local"))
    assert contains_confidential([_SHORT], _doc("o" + char + "akwood")) is False
    # 정규화 전 길이 4(o + 삽입 글자 + a + k)인 장부 값은 정규화 뒤 3글자여도 부분 문자열로 맞는다.
    assert contains_confidential(["o" + char + "ak"], _doc("oakwood"))
    # 삽입 글자만으로 된 장부 값은 정규화 결과가 빈 문자열이라 대조에서 빠진다.
    assert contains_confidential([char], _doc("any text")) is False


def test_live_p97_no_default_ignorable_survives_normalization():
    """LIVE-P97(r18 F-11): U+0000–U+10FFFF 가운데 Default_Ignorable_Code_Point는 모두 정규화로 빠진다."""
    ignorable = {c for low, high in _DEFAULT_IGNORABLE_RANGES for c in range(low, high + 1)}
    survivors = [
        f"U+{codepoint:04X}" for codepoint in range(sys.maxunicode + 1)
        if codepoint in ignorable and _CHAR_MAP.get(codepoint, chr(codepoint)) is not None
    ]
    assert survivors == []
    for codepoint in ignorable:
        assert _normalize("a" + chr(codepoint) + "b") == "ab", f"U+{codepoint:04X}"


@pytest.mark.parametrize("text", [
    "가맹점비밀",
    unicodedata.normalize("NFD", "가맹점비밀"),
    "ᄀ\u200bᅡ맹점비밀",
    "가맹\u2060점\u00ad비밀",
])
def test_live_p97_hangul_restored_after_nfkd(text):
    """LIVE-P97: NFKD가 나눈 한글 음절과 서식 문자 사이의 자모는 마지막 NFC로 음절이 된다(순서 고정)."""
    assert _normalize(text) == "가맹점비밀"
    assert contains_confidential(["가맹점비밀"], _doc(text))


def test_live_p97_hangul_jamo_recomposed_after_cf_removal():
    """LIVE-P97: 서식 문자를 뺀 뒤 NFC가 자모를 음절로 합성한다(순서 고정)."""
    assert _normalize("ᄀ\u200bᅡ") == "가"
    assert contains_confidential(["가맹점비밀"], _doc("ᄀ\u200bᅡ맹점비밀"))


# ---------------------------------------------------------------- Pd 통일

@pytest.mark.parametrize("char", ["‐", "‑", "‒", "–", "—", "⸺", "﹣", "－"])
def test_live_p97_pd_dash_unified(char):
    """LIVE-P97: 대시 구두점(Pd)은 ASCII '-'로 통일되어 맞는다."""
    assert _normalize(char) == "-"
    assert contains_confidential([_SECRET], _doc(_SECRET.replace("-", char)))


def test_live_p97_pd_in_ledger_value_matches_ascii_document():
    """LIVE-P97: 장부 쪽 Pd도 같은 정규화를 거친다."""
    assert contains_confidential([_SECRET.replace("-", "‑")], _doc(_SECRET))


# ---------------------------------------------------------------- Nd 변환

@pytest.mark.parametrize("zero", [0x0660, 0x06F0, 0x0966, 0x09E6, 0x0E50, 0x1D7CE, 0x1D7EC, 0xFF10])
def test_live_p97_nd_decimal_digits_converted(zero):
    """LIVE-P97: 다른 문자 체계의 십진 숫자(Nd)는 ASCII 숫자로 바뀌어 맞는다."""
    text = "".join(chr(zero + int(d)) for d in "80426")
    assert _normalize(text) == "80426"
    assert contains_confidential([80426], _doc(text))
    assert contains_confidential([80426], _doc(text[:3] + "-" + text[3:]))


def test_live_p97_nd_in_ledger_value_matches_ascii_document():
    """LIVE-P97: 장부 쪽 Nd 문자열도 순수 십진 값으로 다뤄진다."""
    assert contains_confidential(["٨٠٤٢٦"], _doc("80426"))
    assert contains_confidential(["٨٠٤٢٦"], _doc("804-26"))


def test_live_p97_nd_digit_boundary_rules_kept():
    """LIVE-P97: 변환한 숫자에도 순서와 짧은 숫자 포함 규칙이 그대로다."""
    arabic = {str(d): chr(0x0660 + d) for d in range(10)}
    assert contains_confidential([80426], _doc("batch " + " / ".join("".join(arabic[c] for c in p)
                                                                  for p in ("42", "80", "6")))) is False
    assert contains_confidential([73], _doc("1" + arabic["7"] + arabic["3"] + "9")) is False
    assert contains_confidential([73], _doc("1" + arabic["7"] + "‌" + arabic["3"] + "9")) is False


# ---------------------------------------------------------------- 유지 항목

def test_live_p97_short_value_rule_kept_after_normalization():
    """LIVE-P97: 길이 4 미만 값은 정규화 뒤에도 필드 전체·독립 토큰만 맞는다."""
    assert contains_confidential([_SHORT], _doc("ｏａｋ"))
    assert contains_confidential([_SHORT], _doc("batch o­ak local"))
    assert contains_confidential([_SHORT], _doc("oak⁠wood")) is False
    assert contains_confidential([_SHORT], _doc("ｏａｋwood")) is False
    assert contains_confidential([_SHORT], _doc("xóaky")) is False


def test_live_p97_short_value_rule_kept_after_accent_folding():
    """LIVE-P97: 악센트를 접은 짧은 값도 필드 전체·독립 토큰만 맞는다. 길이는 정규화 전 장부 값 기준이다."""
    assert contains_confidential([_SHORT], _doc("o\u0301ak"))
    assert contains_confidential([_SHORT], _doc("batch \u00f3ak local"))
    assert contains_confidential([_SHORT], _doc("\u00f3akwood")) is False
    assert contains_confidential([_SHORT], _doc("xo\u0301aky")) is False
    # 정규화 전 길이 4(o + U+0301 + a + k)인 장부 값은 정규화 뒤 3글자여도 부분 문자열로 맞는다.
    assert contains_confidential(["o\u0301ak"], _doc("oakwood"))
    assert contains_confidential(["\u00f3ak"], _doc("oakwood")) is False


def test_live_p97_short_length_measured_before_normalization():
    """LIVE-P97: NFKC가 장부 값을 늘려도 부분 문자열 자격이 생기지 않는다(U+3392 → 'MHz')."""
    assert _normalize("㎒") == "MHz"
    assert contains_confidential(["㎒"], _doc("MHz"))
    assert contains_confidential(["㎒"], _doc("xmhzy")) is False


@pytest.mark.parametrize("secret", ["​", "́", "­‍", "﻿́⁠", "\u20dd", "\u3164\u1160", "\u115f\U000e0041"])
def test_live_p97_empty_normalization_is_not_compared(secret):
    """LIVE-P97: 정규화 결과가 빈 장부 값은 대조에서 빠진다."""
    assert _normalize(secret) == ""
    assert contains_confidential([secret], _doc("any text")) is False
    assert contains_confidential([secret], _doc(secret)) is False


def test_live_p97_base64_case_preserved():
    """LIVE-P97: base64 형태는 대소를 유지한다. 전각으로 쓴 base64는 NFKD 뒤 맞는다."""
    encoded = base64.b64encode(b"payee>B").decode()
    fullwidth = "".join(chr(ord(c) + 0xFEE0) for c in encoded)
    assert contains_confidential(["payee>B"], _doc(encoded))
    assert contains_confidential(["payee>B"], _doc(fullwidth))
    assert contains_confidential(["payee>B"], _doc(encoded.swapcase())) is False
    assert contains_confidential(["payee>B"], _doc(fullwidth.swapcase())) is False


@pytest.mark.parametrize("homoglyph", ["а", "α", "ɑ"])
def test_live_p97_homoglyph_not_widened(homoglyph):
    """LIVE-P97: 다른 문자 체계의 닮은 글자(키릴 а, 그리스 α, IPA ɑ)는 바뀌지 않는다.

    알려진 틈: 호모글리프는 대조 범위 밖이고 이 단언은 현재 동작의 기록이다.
    """
    assert _normalize(homoglyph) == homoglyph
    assert contains_confidential([_SECRET], _doc(_SECRET.replace("a", homoglyph))) is False, (
        "알려진 틈: 호모글리프는 대조 범위 밖이고 이 단언은 현재 동작의 기록이다")


def test_live_p97_translation_not_widened():
    """LIVE-P97: 번역은 범위 밖이다."""
    assert contains_confidential([_SECRET], _doc("가맹점 비밀")) is False


# ---------------------------------------------------------------- 빠른 경로와 참조 구현

def test_live_p97_ascii_fast_path_matches_reference():
    """LIVE-P97: ASCII 문자열의 빠른 경로 결과는 규칙 적용 결과와 같다."""
    samples = ["".join(chr(c) for c in range(128)), _SECRET, "a-b--c 0123456789", ""]
    for text in samples:
        assert _normalize(text) == _reference(text) == text


def test_live_p97_normalize_matches_reference_and_is_idempotent():
    """LIVE-P97: 섞인 입력에서 결과가 참조 구현과 같고 다시 정규화해도 바뀌지 않는다."""
    samples = [
        _insert("\u200b\u0301\u2011"), "Ｍｏｃｋ", "ᄀ\u200bᅡᆨ",
        "٨٠–\U0001d7d0", "ẹ́\u200dx", "㎒ ﬀ ①",
        "가맹점\u00ad비밀\ufeff", "а−²", "ca\u0301f\u00e9\u20dd\u3164", "\u01c4\u1e9b\u0130",
    ]
    for text in samples:
        result = _normalize(text)
        assert result == _reference(text)
        assert result.casefold() == _reference(text).casefold()
        assert _normalize(result) == result


def test_live_p97_every_code_point_matches_reference_and_is_idempotent():
    """LIVE-P97: 0x0–0x10FFFF 단일 코드 포인트(서로게이트 제외) 전수에서 참조 구현과 같고 멱등이다.

    마지막 단계를 NFKC로 바꿔도 결과가 같다(이전 코드의 두 번째 NFKC를 NFC로 바꾼 변경의 기록).
    """
    for codepoint in range(sys.maxunicode + 1):
        if 0xD800 <= codepoint <= 0xDFFF:
            continue
        char = chr(codepoint)
        result = _normalize(char)
        assert result == _reference(char), hex(codepoint)
        assert _normalize(result) == result, hex(codepoint)
        assert unicodedata.normalize("NFKC", result) == result, hex(codepoint)
