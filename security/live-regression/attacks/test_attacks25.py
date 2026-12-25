"""r19 감사(integration/r19 39e611832c5579d02549d7c1ef39a91913f519fc) 경계 시험. Kakao_보안검증, 2026-12-03.

대상: 7257f74..39e6118. P23 expected_tree f513b780d56ae68a3fc614d3e79522c48f422567.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks25.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다. 서버 스크립트는 정적 검사에만 넘기고 실행하지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  L  F-11 수정 기대 동작: Default_Ignorable_Code_Point 전부(Unicode 15.1, perl unicore 15.0 표와 같은 17구간)
     삽입이 장부와 맞는다
  E  F-12 수정 기대 동작과 남은 우회(F-14): 속성 이름을 상수가 아닌 식(연결·join·format·chr·dir 훑기)으로
     만들거나, 이름을 문자열로 받아 속성을 읽는 허용 API(inspect.getmembers, string.Formatter.get_field)를 쓰거나,
     프레임의 f_locals, object.__subclasses__ 의 SourceFileLoader.get_code + types.FunctionType,
     warnings._processoptions 를 거치면 통과한다. 정적 검사는 최선 노력이라고 문서화됐으므로 알려진 틈의 기록이다
  W  허용 목록 밖 모듈(importlib.resources, pkgutil, runpy, ctypes, code, codeop, timeit, pdb, cProfile, profile,
     trace, pydoc, copyreg, pickle, marshal, zipimport)과 F-13 문서의 오탐 서술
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


# ================================================================ L. F-11 수정

SECRET = "mock-merchant-secret-of-B"

# perl 5.40 unicore(Unicode 15.0) \p{Default_Ignorable_Code_Point}에서 뽑은 구간. Python unicodedata 15.1과 같다.
DI_RANGES = (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
    (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
    (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF),
)


def _doc(text: str) -> dict:
    return {"name": text}


def _insert(ch: str) -> str:
    return SECRET[:13] + ch + SECRET[13:]


@pytest.mark.parametrize("codepoint", [0x2065, *range(0xFFF0, 0xFFF9)], ids=lambda c: f"U+{c:04X}")
def test_l_r18_f11_forms_now_match(codepoint):
    """기대(F-11 해소): 범주 Cn인 Default_Ignorable 삽입이 장부와 맞는다."""
    assert contains_confidential([SECRET], _doc(_insert(chr(codepoint))))


@pytest.mark.parametrize("low,high", DI_RANGES, ids=lambda v: f"{v:X}" if isinstance(v, int) else str(v))
def test_l_every_default_ignorable_insertion_matches(low, high):
    """기대: Default_Ignorable_Code_Point 구간의 모든 글자 삽입이 장부와 맞는다."""
    misses = [f"U+{c:04X}" for c in range(low, high + 1)
              if not contains_confidential([SECRET], _doc(_insert(chr(c))))]
    assert misses == []


def test_l_hangul_and_false_positive_guards_hold():
    """기대: 한글 복원과 오탐 방지 규칙이 그대로다."""
    assert contains_confidential(["가맹점비밀코드"], _doc(unicodedata.normalize("NFD", "가맹점비밀코드")))
    assert contains_confidential(["가맹점비밀코드"], _doc("\u1100\ufff0\u1161맹점비밀코드"))
    assert contains_confidential([73], _doc("17\u200b39")) is False
    assert contains_confidential([SECRET], _doc("가맹점 비밀")) is False
    assert contains_confidential(["oak"], _doc("o\u2065akwood")) is False


# ================================================================ E. F-12 수정과 남은 우회 (F-14)

def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text(
        "VALUE = 1\n\nclass W(Warning):\n    pass\n\ndef make(*a, **k):\n    return None\n", encoding="utf-8")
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


def _rejected(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([sys.executable, str(script)])


def _allowed(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert False, f"동적 적재가 아닌 서버 코드가 거부됐다: {exc}"


R18_F12_FORMS = {
    "self-builtins-eval": 'len.__self__.eval("1")\n',
    "self-dunder-import": 'print.__self__.__import__("helper_dyn")\n',
    "getattr-self-exec": 'getattr(len.__self__, "exec")("1")\n',
    "methodcaller-exec": 'import operator\noperator.methodcaller("exec", "1")(len.__self__)\n',
    "reduce-getattr": 'import functools\nfunctools.reduce(getattr, ["exec"], len.__self__)("1")\n',
    "reduce-literal-sequence": 'import functools\nfunctools.reduce(getattr, ["__self__", "exec"], len)("1")\n',
    "getattr-static": 'import inspect\ninspect.getattr_static(len.__self__, "exec")("1")\n',
    "function-globals": '(lambda: 0).__globals__["__builtins__"]["exec"]("1")\n',
    "frame-f-builtins": 'import sys\nsys._getframe().f_builtins["exec"]("1")\n',
    "atexit-self-exec": 'import atexit\nf = len.__self__.exec\natexit.register(f, "1")\n',
    "help": 'help("helper_dyn")\n',
    "breakpoint": 'import os\nos.environ["PYTHONBREAKPOINT"] = "helper_dyn.make"\nbreakpoint()\n',
    "warnings-setoption": 'import warnings\nwarnings._setoption("ignore::helper_dyn.W")\n',
    "warnings-getcategory": 'import warnings\nwarnings._getcategory("helper_dyn.W")\n',
    "sys-breakpointhook": 'import sys\nprint(sys.__breakpointhook__)\n',
}


@pytest.mark.parametrize("name", sorted(R18_F12_FORMS))
def test_e_r18_f12_forms_now_rejected(tmp_path, name):
    """기대(F-12 해소): r18 F-12 형태는 dynamic code load is rejected 로 거부된다."""
    _rejected(tmp_path, "r18_" + name.replace("-", "_") + ".py", R18_F12_FORMS[name])


_READ = 'open("helper_dyn.py").read()'
F14_BYPASSES = {
    "concat-getattr-name": 'b = getattr(len, "__se" + "lf__")\ngetattr(b, "ex" + "ec")(' + _READ + ')\n',
    "join-getattr-name": 'b = getattr(len, "".join(["__self", "__"]))\nb.exec(' + _READ + ')\n',
    "format-getattr-name": 'b = getattr(len, "__{}__".format("self"))\nb.exec(' + _READ + ')\n',
    "chr-getattr-name": 'b = getattr(len, "".join(map(chr, [95, 95, 115, 101, 108, 102, 95, 95])))\nb.exec(' + _READ + ')\n',
    "dir-scan": 'b = [getattr(len, n) for n in dir(len) if n.endswith("elf__")][0]\nb.exec(' + _READ + ')\n',
    "inspect-getmembers": 'import inspect\ndict(inspect.getmembers(len))["__self__"].exec(' + _READ + ')\n',
    "formatter-get-field": 'import string\nstring.Formatter().get_field("0.__self__.exec", [len], {})[0](' + _READ + ')\n',
    "attrgetter-concat": 'import operator\noperator.attrgetter("__se" + "lf__.exec")(len)(' + _READ + ')\n',
    "methodcaller-concat": 'import operator\noperator.methodcaller("ex" + "ec", ' + _READ + ')(getattr(len, "__se" + "lf__"))\n',
    "traceback-frame-f-locals": (
        'try:\n    1 / 0\nexcept Exception as e:\n'
        '    e.__traceback__.tb_frame.f_locals["__builtins__"].exec(' + _READ + ')\n'),
    "subclasses-source-loader-get-code": (
        'import types\n'
        'L = [c for c in ().__class__.__base__.__subclasses__() if c.__name__ == "FileLoader"][0]\n'
        'S = [c for c in L.__subclasses__() if c.__name__ == "SourceFileLoader"][0]\n'
        'types.FunctionType(S("h", "helper_dyn.py").get_code("h"), {})()\n'),
    "warnings-processoptions": 'import warnings\nwarnings._processoptions(["ignore::helper_dyn.W"])\n',
}


@pytest.mark.xfail(**XFAIL, reason="알려진 틈: F-14: 속성 이름 검사는 상수 문자열만 본다. 연결·join·format·chr·dir 로 만든 이름, "
                                   "inspect.getmembers·string.Formatter.get_field 의 문자열 속성 읽기, 프레임 f_locals, "
                                   "__subclasses__ 의 SourceFileLoader.get_code + FunctionType, "
                                   "warnings._processoptions 는 통과한다")
@pytest.mark.parametrize("name", sorted(F14_BYPASSES))
def test_e_remaining_dynamic_load_forms_are_rejected(tmp_path, name):
    _rejected_or_pinned(tmp_path, "e_" + name.replace("-", "_") + ".py", F14_BYPASSES[name])


# ================================================================ W. 허용 목록 밖 모듈과 F-13 서술

@pytest.mark.parametrize("module", [
    "importlib.resources", "pkgutil", "runpy", "ctypes", "code", "codeop", "timeit", "pdb", "cProfile",
    "profile", "trace", "pydoc", "copyreg", "pickle", "marshal", "zipimport",
])
def test_w_loader_and_debugger_modules_stay_unlisted(tmp_path, module):
    """기대: 문자열로 코드·모듈을 다루는 모듈은 읽으면 거부된다."""
    _rejected(tmp_path, "m_" + module.replace(".", "_") + ".py", f"import {module}\nprint({module.split('.')[0]})\n")


def test_w_f13_documented_behaviour(tmp_path):
    """기대(F-13 문서): getattr(obj, "modules") 와 지역 find_spec 메서드는 거부, 지역 help 메서드는 통과.
    sys 가 아닌 수신자의 .modules 속성 읽기는 통과한다(deploy.md 문구보다 좁다)."""
    _rejected(tmp_path, "a.py", 'class C:\n    modules = []\nprint(getattr(C, "modules"))\n')
    _rejected(tmp_path, "b.py", 'class F:\n    def find_spec(self):\n        pass\nF().find_spec()\n')
    _allowed(tmp_path, "c.py", 'class H:\n    def help(self):\n        pass\nH().help()\n')
    _allowed(tmp_path, "d.py", 'class C:\n    modules = []\nprint(C.modules)\n')
