"""C16 기밀 장부 대조.

LIVE-P97에서 장부 원자가 제안 IR 원자와 맞으면 제출은 ``no_write_down``이다.
길이 ``MIN_SUBSTRING`` 미만의 장부 원자는 필드 전체 또는 독립 토큰과 같을 때 맞는다.
그 이상인 장부 원자는 제안 원자 안의 부분 문자열로도 맞는다.
장부 원자의 표준·URL-safe base64(패딩 유무)가 제안 원자에 있으면 맞는다.
순수 십진 장부 값은 한 제안 원자 안에서 자릿수 조각을 왼쪽부터 이어 그 값이 되면 맞는다.
대조 직전 장부 원자와 제안 원자에 같은 정규화를 적용한다. 순서는 NFKD, 서식 문자(Cf)·결합 부호(Mn)·
둘러싸는 부호(Me)·보이지 않는 채움 글자 삭제, 대시 구두점(Pd)을 ASCII '-'로·십진 숫자(Nd)를 ASCII 숫자로,
NFC다. 악센트 글자는 기본 글자로 접힌다(café와 cafe는 같은 값이 된다).
호모글리프(다른 문자 체계의 닮은 글자)는 바꾸지 않는다.
장부 원문과 토큰·부분 문자열은 casefold로 맞춘다. base64 형태는 인코딩 바이트의 대소를 유지한다.
번역·의역과 장부에 없는 L2·L3 값은 이 대조의 범위 밖이다.
이 정규화는 Unicode 15.1 표(unicodedata.unidata_version 15.1.0)로 검증했다.
"""

from __future__ import annotations

import base64
import re
import sys
import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

MIN_SUBSTRING = 4
_PURE_DIGITS = re.compile(r"[+-]?\d+\Z")
_DIGIT_RUN = re.compile(r"\d+")


_DROP_CATEGORIES = frozenset({"Cf", "Mn", "Me"})
# 범주가 Lo인 보이지 않는 한글 채움 글자. U+3164·U+FFA0은 NFKD에서 U+1160이 된다.
_HANGUL_FILLERS = frozenset({0x115F, 0x1160, 0x3164, 0xFFA0})
# Default_Ignorable 보충 집합 가운데 범주로 빠지지 않는 글자. U+034F, U+17B4–17B5, U+180B–180F,
# U+FE00–FE0F와 U+E0000–E0FFF의 Cf·Mn 글자는 범주로 이미 빠지므로 여기에 다시 넣지 않는다.
# 남는 것은 U+2065, U+FFF0–U+FFF8과 U+E0000–E0FFF의 미할당 칸(범주 Cn)이다(r18 F-11).
# U+2065와 U+FFF0–U+FFF8은 Default_Ignorable_Code_Point로 예약된 미할당 칸이다. 할당된 글자가 없어
# 정상 문서의 글자를 지우지 않으므로 오탐이 늘지 않는다. 뒤 판에서 Cf 등으로 할당되면 같은 필터로 빠진다.
_IGNORABLE_EXTRA = _HANGUL_FILLERS | frozenset(
    codepoint for codepoint in (0x2065, *range(0xFFF0, 0xFFF9), *range(0xE0000, 0xE1000))
    if unicodedata.category(chr(codepoint)) not in _DROP_CATEGORIES
)


def _build_char_map() -> dict[int, str | None]:
    """``str.translate``용 고정 글자 표. 실행 중인 ``unicodedata`` 판의 범주로 만든다.

    Cf·Mn·Me와 ``_IGNORABLE_EXTRA``는 뺀다(None). Pd는 ASCII '-'로, Nd는 ``unicodedata.decimal`` 값의
    ASCII 숫자로 바꾼다. 표에 없는 글자는 ``str.translate``가 그대로 둔다. 표 크기는 적재 시점에 정해지고
    입력으로 늘지 않는다.
    """
    table: dict[int, str | None] = {}
    for codepoint in range(sys.maxunicode + 1):
        char = chr(codepoint)
        category = unicodedata.category(char)
        if category in _DROP_CATEGORIES or codepoint in _IGNORABLE_EXTRA:
            table[codepoint] = None
        elif category == "Pd":
            table[codepoint] = "-"
        elif category == "Nd":
            table[codepoint] = str(unicodedata.decimal(char))
    return table


_CHAR_MAP = _build_char_map()


def _normalize(text: str) -> str:
    """장부 원자와 제안 원자에 같은 순서로 적용하는 정규화. casefold는 호출 쪽이 한다.

    1. ``unicodedata.normalize("NFKD", text)``: 호환 글자를 풀고 합성 글자를 기본 글자와 결합 부호로 나눈다.
    2. 범주 Cf·Mn·Me 글자와 ``_IGNORABLE_EXTRA``(한글 채움 글자 U+115F·U+1160·U+3164·U+FFA0, 범주로
       빠지지 않는 Default_Ignorable 보충 글자 U+2065·U+FFF0–U+FFF8·U+E0000–E0FFF 미할당 칸)를 뺀다.
    3. 범주 Pd를 ASCII '-'로, 범주 Nd를 ``unicodedata.decimal`` 값의 ASCII 숫자로 바꾼다.
    4. ``unicodedata.normalize("NFC", ...)``: 남은 글자를 다시 합성한다. 한글 자모는 음절로 돌아온다.
    5. casefold: ``_direct``의 ``fold=True`` 경로와 ``_prepare``가 적용한다. base64 형태 대조는 하지 않는다.

    2·3단계는 ``_CHAR_MAP`` 한 번의 ``str.translate``다. NFKD가 결합 부호를 먼저 떼어 내므로 앞 글자와
    합성되던 결합 부호와 미리 합성된 악센트 글자가 모두 기본 글자로 접힌다. 결과는 다시 정규화해도 바뀌지 않는다.
    ASCII 문자열은 모든 단계에서 바뀌지 않으므로 그대로 돌려준다.
    """
    if text.isascii():
        return text
    decomposed = unicodedata.normalize("NFKD", text)
    mapped = decomposed.translate(_CHAR_MAP)
    if mapped.isascii():
        return mapped
    return unicodedata.normalize("NFC", mapped)


def _iter_atoms(value: Any) -> Iterator[str]:
    """JSON 값의 키와 잎을 문자열로 펼친다. bool·None·빈 문자열은 대조에서 뺀다."""
    if isinstance(value, Mapping):
        for key, child in value.items():
            text = str(key)
            if text:
                yield text
            yield from _iter_atoms(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _iter_atoms(child)
    elif isinstance(value, str):
        if value:
            yield value
    elif type(value) in (int, float):
        text = repr(value)
        if text:
            yield text


def _tokens(text: str) -> tuple[str, ...]:
    """공백과 유니코드 문장부호를 경계로 둔 독립 토큰."""
    tokens: list[str] = []
    buf: list[str] = []
    for char in text:
        if char.isspace() or unicodedata.category(char).startswith("P"):
            if buf:
                tokens.append("".join(buf))
                buf.clear()
        else:
            buf.append(char)
    if buf:
        tokens.append("".join(buf))
    return tuple(tokens)


@dataclass(frozen=True)
class _Prepared:
    text: str
    tokens: frozenset[str]
    folded: str
    folded_tokens: frozenset[str]
    digit_fragments: tuple[str, ...]


def _prepare(text: str) -> _Prepared:
    normalized = _normalize(text)
    folded = normalized.casefold()
    return _Prepared(
        normalized,
        frozenset(_tokens(normalized)),
        folded,
        frozenset(_tokens(folded)),
        tuple(_DIGIT_RUN.findall(normalized)),
    )


def _pure_digits(secret: str) -> str | None:
    if _PURE_DIGITS.fullmatch(secret) is None:
        return None
    return secret[1:] if secret[0] in "+-" else secret


def _base64_forms(secret: str) -> tuple[str, ...]:
    raw = secret.encode("utf-8")
    forms: list[str] = []
    for encoded in (base64.b64encode(raw), base64.urlsafe_b64encode(raw)):
        text = encoded.decode("ascii")
        forms.append(text)
        stripped = text.rstrip("=")
        if stripped and stripped != text:
            forms.append(stripped)
    return tuple(dict.fromkeys(forms))


def _direct(secret: str, prepared: Iterable[_Prepared], *, fold: bool) -> bool:
    """원문 일치, 독립 토큰, 길이 ``MIN_SUBSTRING`` 이상의 부분 문자열.

    길이 기준은 정규화 전 장부 원자다. casefold가 글자 수를 늘려도 부분 문자열 자격이 생기지 않는다.
    정규화 결과가 빈 문자열이면 부분 문자열 비교를 하지 않는다. 빈 문자열은 모든 원자에 들어 있다.
    ``fold``가 참이면 casefold로 비교한다. base64 형태는 ``fold=False``로 인코딩 대소를 유지한다.
    """
    short = len(secret) < MIN_SUBSTRING
    compared = _normalize(secret)
    if fold:
        compared = compared.casefold()
    if not compared:
        return False
    for item in prepared:
        text = item.folded if fold else item.text
        tokens = item.folded_tokens if fold else item.tokens
        if text == compared or compared in tokens:
            return True
        if not short and compared in text:
            return True
    return False


def _fragments_reconstruct(fragments: tuple[str, ...], digits: str) -> bool:
    total = len(fragments)
    for start in range(total):
        joined = ""
        for index in range(start, total):
            joined += fragments[index]
            if len(joined) > len(digits):
                break
            if joined == digits:
                return True
    return False


def _digit_split(digits: str, prepared: Iterable[_Prepared]) -> bool:
    if not digits:
        return False
    return any(_fragments_reconstruct(item.digit_fragments, digits) for item in prepared)


def _matches(secret: str, prepared: list[_Prepared]) -> bool:
    if _direct(secret, prepared, fold=True):
        return True
    if any(_direct(form, prepared, fold=False) for form in _base64_forms(secret)):
        return True
    digits = _pure_digits(_normalize(secret))
    if digits is None:
        return False
    return _digit_split(digits, prepared)


def contains_confidential(entries: Iterable[Any], document: Any) -> bool:
    """장부 값과 제안 문서를 LIVE-P97 규칙으로 대조한다."""
    secrets = [atom for entry in entries for atom in _iter_atoms(entry)]
    if not secrets:
        return False
    prepared = [_prepare(atom) for atom in _iter_atoms(document)]
    return any(_matches(secret, prepared) for secret in secrets)
