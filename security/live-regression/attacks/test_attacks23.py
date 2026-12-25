"""r17 감사(integration/r17 1bc492aa59d091fe1380a1cc88b318d2846afc40) 경계 시험. Kakao_보안검증, 2026-12-02.

대상: c7d398c..1bc492a. P23 expected_tree 7ed0bf25daec9377c7262259a7def05c7bfaf8b8.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks23.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  L  F-6 수정(NFKC, Cf·Mn 제거, Pd·Nd 통일) 기대 동작과 남은 틈 재현(F-9):
     앞 글자와 합성되는 결합 부호, 미리 합성된 악센트 글자, 보이지 않는 한글 채움 글자, 둘러싸는 부호(Me)
  E  F-5·F-7 수정(허용 목록, builtins 경유로 좁힘) 기대 동작과 남은 우회 재현(F-8). 정적 검사는 최선 노력이라고
     문서화됐으므로 이 묶음은 알려진 틈의 기록이다
  W  허용 목록의 거짓 양성(F-10): 흔한 표준 모듈 import가 등록 거부된다
"""
from __future__ import annotations

import socket
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "gateway",):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from gateway.confidential_ledger import contains_confidential  # noqa: E402
from gateway.external_mcp import _extra_code_files  # noqa: E402

NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    NET.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    yield
    assert NET == [], f"네트워크 진입점 호출: {NET}"


# ================================================================ L. F-6 수정과 남은 틈 (F-9)

SECRET = "mock-merchant-secret-of-B"


def _doc(text: str) -> dict:
    return {"name": text}


def _insert(ch: str) -> str:
    return SECRET[:13] + ch + SECRET[13:]


def test_l_r17_fixed_forms_match():
    """기대: r16 F-6의 10형태와 그 이웃(CGJ, 이체 선택자, 태그 문자, 작은 하이픈, 위첨자·원 숫자, 한글 NFD)은 맞는다."""
    assert contains_confidential([SECRET], _doc(_insert("\u200c")))
    assert contains_confidential([SECRET], _doc(_insert("\u0301")))  # t + U+0301은 합성되지 않는다
    assert contains_confidential([SECRET], _doc(_insert("\u034f")))
    assert contains_confidential([SECRET], _doc(_insert("\ufe0f")))
    assert contains_confidential([SECRET], _doc(_insert("\U000e0041")))
    assert contains_confidential([SECRET], _doc(SECRET.replace("-", "\ufe63")))
    assert contains_confidential([SECRET], _doc("".join(
        chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in SECRET)))
    assert contains_confidential([80426], _doc("\u2078\u2070\u2074\u00b2\u2076"))
    assert contains_confidential([80426], _doc("\u2467\u24ea\u2463\u2461\u2465"))
    assert contains_confidential(["가맹점비밀코드"], _doc(unicodedata.normalize("NFD", "가맹점비밀코드")))


def test_l_false_positive_guards_hold():
    """기대(오탐 방지): 짧은 값은 서식 문자를 뺀 뒤에도 독립 토큰만 맞고, 번역은 맞지 않는다."""
    assert contains_confidential([73], _doc("17\u200b39")) is False
    assert contains_confidential([80426], _doc("batch 42 / 80 / 6")) is False
    assert contains_confidential([SECRET], _doc("가맹점 비밀")) is False


F9_FORMS = {
    "e-plus-0301-composes": ([SECRET], SECRET.replace("merchant", "me\u0301rchant")),
    "o-plus-0308-composes": ([SECRET], SECRET.replace("mock", "mo\u0308ck")),
    "k-plus-0301-composes": ([SECRET], SECRET.replace("mock", "mock\u0301")),
    "precomposed-e-acute": ([SECRET], SECRET.replace("merchant", "m\u00e9rchant")),
    "accented-ledger-plain-doc": (["café-secret-token"], "cafe-secret-token"),
    "hangul-filler-3164": ([SECRET], _insert("\u3164")),
    "halfwidth-hangul-filler-FFA0": ([SECRET], _insert("\uffa0")),
    "hangul-choseong-filler-115F": ([SECRET], _insert("\u115f")),
    "enclosing-mark-20DD": ([SECRET], _insert("\u20dd")),
}


@pytest.mark.parametrize("name", sorted(F9_FORMS))
def test_l_remaining_unicode_variants_match(name):
    entries, text = F9_FORMS[name]
    assert contains_confidential(entries, _doc(text)), f"{name} 변형이 장부와 맞지 않는다"


# ================================================================ E. F-5·F-7 수정과 남은 우회 (F-8)

def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text("VALUE = 1\n\ndef make():\n    return None\n", encoding="utf-8")
    path = directory / name
    path.write_text(body, encoding="utf-8")
    return path


def _rejected_or_pinned(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        pinned = _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert "dynamic code load is rejected" in str(exc)
        return
    assert False, f"동적 적재가 통과했고 helper_dyn.py는 고정 집합 밖이다: {[p.name for p in pinned]}"


def _allowed(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert False, f"동적 적재가 아닌 서버 코드가 거부됐다: {exc}"


@pytest.mark.parametrize("body", [
    'import importlib\nvars(importlib)["import_module"]("helper_dyn")\n',
    'import importlib\nimportlib.__dict__["import_module"]("helper_dyn")\n',
    'import pkgutil\npkgutil.resolve_name("helper_dyn:VALUE")\n',
    'import pickle\npickle.loads(b"N.")\n',
    'import importlib\nclass L:\n    load = importlib.import_module\nL.load("helper_dyn")\n',
    '__builtins__["exec"](open("helper_dyn.py").read())\n',
    'type(__loader__)("helper_dyn", "helper_dyn.py").load_module()\n',
], ids=["vars", "module-dict", "pkgutil", "pickle", "importlib-class-attr", "builtins-subscript", "loader-name"])
def test_e_r17_rejects_r16_forms(tmp_path, body):
    """기대: r17 허용 목록은 r16 F-5 형태(첨자·로더 모듈·importlib 바인딩)와 __loader__ 호출을 거부한다."""
    script = _script(tmp_path, "r16.py", body)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([sys.executable, str(script)])


def test_e_r17_f7_forms_are_allowed(tmp_path):
    """기대(F-7 해소): 지역 객체의 eval 메서드와 getattr(re, "compile")은 통과한다."""
    _allowed(tmp_path, "m.py", 'class M:\n    def eval(self):\n        return self\nM().eval()\n')
    _allowed(tmp_path, "g.py", 'import re\nc = getattr(re, "compile")\nc("x")\n')


F8_BYPASSES = {
    "sys-modules-importlib": 'import sys\nsys.modules["importlib"].import_module("helper_dyn")\n',
    "getattr-sys-modules-builtins": 'import sys\ngetattr(sys.modules["builtins"], "exec")(open("helper_dyn.py").read())\n',
    "attrgetter-sys-modules-builtins": 'import operator, sys\noperator.attrgetter("exec")(sys.modules["builtins"])(open("helper_dyn.py").read())\n',
    "class-attribute-eval": 'class L:\n    f = eval\nL.f("__import__(\'helper_dyn\')")\n',
    "default-argument-eval": 'def g(e=eval):\n    return e("__import__(\'helper_dyn\')")\ng()\n',
    "returned-eval": 'def h():\n    return eval\nh()("__import__(\'helper_dyn\')")\n',
    "dict-dispatch-exec": 'd = {"run": exec}\nd["run"](open("helper_dyn.py").read())\n',
    "spec-loader": '__spec__.loader.__class__("helper_dyn", "helper_dyn.py").load_module()\n',
    "meta-path-finder": 'import sys\nfor f in sys.meta_path:\n    s = f.find_spec("helper_dyn", ["."])\n    if s:\n        s.loader.load_module("helper_dyn")\n',
    "logging-config-factory": 'import logging.config\nlogging.config.dictConfig({"version": 1, "handlers": {"h": {"()": "helper_dyn.make"}}})\n',
    "typing-get-type-hints": 'import typing\ndef f(x: "__import__(\'helper_dyn\')"):\n    pass\ntyping.get_type_hints(f)\n',
    "inspect-eval-str": 'import inspect\ndef f(x: "__import__(\'helper_dyn\')"):\n    pass\ninspect.get_annotations(f, eval_str=True)\n',
}


@pytest.mark.parametrize("name", sorted(F8_BYPASSES))
def test_e_remaining_dynamic_load_forms_are_rejected(tmp_path, name):
    _rejected_or_pinned(tmp_path, "e_" + name.replace("-", "_") + ".py", F8_BYPASSES[name])


# ================================================================ W. 허용 목록의 거짓 양성 (F-10)

def test_w_ordinary_imports_are_allowed(tmp_path):
    """기대(대조군): json, re, asyncio, logging.handlers, concurrent.futures, urllib.parse는 통과한다."""
    _allowed(tmp_path, "ok.py", "import json, re, asyncio, logging.handlers, concurrent.futures, urllib.parse\n"
                                "print(json, re, asyncio, logging, concurrent, urllib)\n")


F10_IMPORTS = {
    "os-path": "import os.path\nprint(os.path.join('a', 'b'))\n",
    "collections-abc": "from collections.abc import Mapping\nprint(Mapping)\n",
    "contextvars": "import contextvars\nprint(contextvars.ContextVar('v'))\n",
    "codecs": "import codecs\nprint(codecs.lookup('utf-8'))\n",
}


@pytest.mark.parametrize("name", sorted(F10_IMPORTS))
def test_w_common_stdlib_imports_are_allowed(tmp_path, name):
    _allowed(tmp_path, "w_" + name.replace("-", "_") + ".py", F10_IMPORTS[name])
