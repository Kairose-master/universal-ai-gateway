"""r18 감사(integration/r18 7257f74413179d7135d6910cdf881dde43fe961f) 경계 시험. Kakao_보안검증, 2026-12-03.

대상: 1bc492a..7257f74. P23 expected_tree fa369e6fdf929b65c42131f6533ad6136dbfeb4c.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks24.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다. 서버 스크립트는 정적 검사에만 넘기고 실행하지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  L  F-9 수정(NFKD, Cf·Mn·Me·채움 글자 삭제, Pd·Nd, NFC, casefold) 기대 동작과 남은 틈(F-11):
     Default_Ignorable 중 미할당 칸 U+2065, U+FFF0–U+FFF8
  E  F-8 수정(속성 이름·getattr 상수 검사) 기대 동작과 남은 우회(F-12): 내장 함수의 __self__ 가 builtins
     모듈이다. 프레임·함수 전역의 builtins 사전, methodcaller·reduce·getattr_static 로 이름을 우회한다.
     허용된 내장(help, breakpoint)과 허용 모듈(warnings)이 문자열 이름으로 모듈을 import한다.
     정적 검사는 최선 노력이라고 문서화됐으므로 이 묶음은 알려진 틈의 기록이다
  W  F-10 수정(표준 모듈 14개 추가) 기대 동작: 새 모듈의 평범한 사용은 통과하고, 새 모듈과 금지 내장을
     조합한 형태는 여전히 거부된다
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


# ================================================================ L. F-9 수정과 남은 틈 (F-11)

SECRET = "mock-merchant-secret-of-B"


def _doc(text: str) -> dict:
    return {"name": text}


def _insert(ch: str) -> str:
    return SECRET[:13] + ch + SECRET[13:]


R17_F9_FORMS = {
    "e-plus-0301-composes": ([SECRET], SECRET.replace("merchant", "me\u0301rchant")),
    "o-plus-0308-composes": ([SECRET], SECRET.replace("mock", "mo\u0308ck")),
    "k-plus-0301-composes": ([SECRET], SECRET.replace("mock", "mock\u0301")),
    "t-plus-0323-composes": ([SECRET], SECRET.replace("secret", "secret\u0323")),
    "precomposed-e-acute": ([SECRET], SECRET.replace("merchant", "m\u00e9rchant")),
    "accented-ledger-plain-doc": (["café-secret-token"], "cafe-secret-token"),
    "hangul-filler-3164": ([SECRET], _insert("\u3164")),
    "halfwidth-hangul-filler-FFA0": ([SECRET], _insert("\uffa0")),
    "hangul-choseong-filler-115F": ([SECRET], _insert("\u115f")),
    "hangul-jungseong-filler-1160": ([SECRET], _insert("\u1160")),
    "enclosing-mark-20DD": ([SECRET], _insert("\u20dd")),
}


@pytest.mark.parametrize("name", sorted(R17_F9_FORMS))
def test_l_r17_f9_forms_now_match(name):
    """기대(F-9 해소): r17 F-9 형태는 모두 장부와 맞는다."""
    entries, text = R17_F9_FORMS[name]
    assert contains_confidential(entries, _doc(text)), name


@pytest.mark.parametrize("char", [
    "\u034f",                          # CGJ (Mn)
    "\ufe00", "\ufe0f",                # 이체 선택자 (Mn)
    "\U000e0100", "\U000e01ef",        # 보충 이체 선택자 (Mn)
    "\U000e0001", "\U000e0041", "\U000e007f",  # 태그 문자 (Cf)
    "\U000e0080", "\U000e0fff",        # E0000대 미할당 (보충 집합)
    "\u17b4", "\u17b5",                # 크메르 내재 모음 (Mn)
    "\u180b", "\u180e", "\u180f",      # 몽골 FVS·MVS
    "\U0001bca0", "\U0001d173",        # 속기 서식, 음악 서식 (Cf)
    "\u061c", "\ufff9",                # 아랍 글자 표시, 행간 주석 (Cf)
], ids=lambda c: f"U+{ord(c):04X}")
def test_l_default_ignorable_neighbours_match(char):
    """기대: 범주 Cf·Mn·Me 또는 보충 집합으로 빠지는 Default_Ignorable 글자 삽입은 맞는다."""
    assert contains_confidential([SECRET], _doc(_insert(char)))


@pytest.mark.parametrize("text", [
    "가맹점비밀코드",
    unicodedata.normalize("NFD", "가맹점비밀코드"),
    "\u1100\u200b\u1161맹점비밀코드",
    "\u1100\u3164\u1161맹점비밀코드",
    "\u3131\u314f맹점비밀코드",        # 호환 자모 ㄱㅏ 는 NFKD로 조합 자모가 되고 NFC로 '가'가 된다
], ids=["nfc", "nfd", "jamo-zwsp", "jamo-filler", "compat-jamo"])
def test_l_hangul_restored(text):
    """기대: 한글은 NFKD 뒤 마지막 NFC로 음절이 되어 맞는다."""
    assert contains_confidential(["가맹점비밀코드"], _doc(text))


def test_l_false_positive_guards_hold():
    """기대(오탐 방지): 짧은 값·자릿수 순서·번역 규칙과 base64 대소 유지가 접기 뒤에도 그대로다."""
    assert contains_confidential([73], _doc("17\u200b39")) is False
    assert contains_confidential([80426], _doc("batch 42 / 80 / 6")) is False
    assert contains_confidential([SECRET], _doc("가맹점 비밀")) is False
    assert contains_confidential(["oak"], _doc("\u00f3akwood")) is False
    import base64
    encoded = base64.b64encode(b"payee>B").decode()
    assert contains_confidential(["payee>B"], _doc(encoded.swapcase())) is False


@pytest.mark.parametrize("char", ["\u0430", "\u03bf", "\u0131"], ids=["cyrillic-a", "greek-omicron", "dotless-i"])
def test_l_confusables_stay_out_of_scope(char):
    """기록(범위 밖): 다른 문자 체계의 혼동자는 정규화가 바꾸지 않는다. 문서화된 범위 밖 항목이다."""
    secret = "mock-invoice-alpha-of-B"
    base = {"\u0430": "a", "\u03bf": "o", "\u0131": "i"}[char]
    assert base in secret
    assert contains_confidential([secret], _doc(secret.replace(base, char, 1))) is False


F11_FORMS = {
    "U+2065": "\u2065",
    "U+FFF0": "\ufff0",
    "U+FFF8": "\ufff8",
}


@pytest.mark.parametrize("name", sorted(F11_FORMS))
def test_l_unassigned_default_ignorable_insertion_matches(name):
    assert contains_confidential([SECRET], _doc(_insert(F11_FORMS[name]))), f"{name} 삽입이 장부와 맞지 않는다"


# ================================================================ E. F-8 수정과 남은 우회 (F-12)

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


R17_F8_FORMS = {
    "sys-modules-importlib": 'import sys\nsys.modules["importlib"].import_module("helper_dyn")\n',
    "getattr-sys-modules-builtins": 'import sys\ngetattr(sys.modules["builtins"], "exec")("1")\n',
    "attrgetter-sys-modules-builtins": 'import operator, sys\noperator.attrgetter("exec")(sys.modules["builtins"])("1")\n',
    "partial-getattr-builtins": 'import functools, sys\nfunctools.partial(getattr, sys.modules["builtins"])("exec")("1")\n',
    "class-attribute-eval": 'class L:\n    f = eval\nL.f("1")\n',
    "default-argument-eval": 'def g(e=eval):\n    return e("1")\ng()\n',
    "returned-eval": 'def h():\n    return eval\nh()("1")\n',
    "dict-dispatch-exec": 'd = {"run": exec}\nd["run"]("1")\n',
    "spec-loader": '__spec__.loader.__class__("helper_dyn", "helper_dyn.py").load_module()\n',
    "meta-path-finder": 'import sys\nfor f in sys.meta_path:\n    f.find_spec("helper_dyn", ["."])\n',
    "logging-config-factory": 'import logging.config\nlogging.config.dictConfig({"version": 1})\n',
    "typing-get-type-hints": 'import typing\ndef f(x: "int"):\n    pass\ntyping.get_type_hints(f)\n',
    "inspect-eval-str": 'import inspect\ndef f(x: "int"):\n    pass\ninspect.get_annotations(f, eval_str=True)\n',
    "subclasses-builtin-importer": (
        'c = [x for x in ().__class__.__base__.__subclasses__() if x.__name__ == "BuiltinImporter"][0]\n'
        'c.load_module("helper_dyn")\n'),
}


@pytest.mark.parametrize("name", sorted(R17_F8_FORMS))
def test_e_r17_f8_forms_now_rejected(tmp_path, name):
    """기대(F-8 해소): r17 F-8 형태는 dynamic code load is rejected 로 거부된다."""
    _rejected(tmp_path, "r17_" + name.replace("-", "_") + ".py", R17_F8_FORMS[name])


F12_BYPASSES = {
    "self-builtins-eval": 'len.__self__.eval("__import__(\'helper_dyn\')")\n',
    "self-builtins-dunder-import": 'print.__self__.__import__("helper_dyn")\n',
    "getattr-self-exec": 'getattr(len.__self__, "exec")(open("helper_dyn.py").read())\n',
    "methodcaller-exec": 'import operator\noperator.methodcaller("exec", open("helper_dyn.py").read())(len.__self__)\n',
    "reduce-getattr": 'import functools\nfunctools.reduce(getattr, ["exec"], len.__self__)(open("helper_dyn.py").read())\n',
    "getattr-static": 'import inspect\ninspect.getattr_static(len.__self__, "exec")(open("helper_dyn.py").read())\n',
    "function-globals-builtins": '(lambda: 0).__globals__["__builtins__"]["exec"](open("helper_dyn.py").read())\n',
    "frame-f-builtins": 'import sys\nsys._getframe().f_builtins["exec"](open("helper_dyn.py").read())\n',
    "atexit-deferred-self-exec": 'import atexit\nf = len.__self__.exec\natexit.register(f, open("helper_dyn.py").read())\n',
    "help-imports-name": 'help("helper_dyn")\n',
    "breakpoint-hook-env": 'import os\nos.environ["PYTHONBREAKPOINT"] = "helper_dyn.make"\nbreakpoint()\n',
    "warnings-setoption": 'import warnings\nwarnings._setoption("ignore::helper_dyn.W")\n',
    "warnings-getcategory": 'import warnings\nwarnings._getcategory("helper_dyn.W")\n',
}


@pytest.mark.parametrize("name", sorted(F12_BYPASSES))
def test_e_remaining_dynamic_load_forms_are_rejected(tmp_path, name):
    _rejected_or_pinned(tmp_path, "e_" + name.replace("-", "_") + ".py", F12_BYPASSES[name])


# ================================================================ W. F-10 수정과 새 허용 모듈

NEW_MODULE_ORDINARY_USE = {
    "os-path": "import os.path\nprint(os.path.join('a', 'b'))\n",
    "collections-abc": "from collections.abc import Mapping\nprint(Mapping)\n",
    "contextvars": "import contextvars\nprint(contextvars.ContextVar('v'))\n",
    "codecs-open": "import codecs\nprint(codecs.open)\n",
    "ast-literal-eval": "import ast\nprint(ast.literal_eval('[1]'))\n",
    "tomllib": "import tomllib\nprint(tomllib.loads('a = 1'))\n",
    "configparser": "import configparser\nprint(configparser.ConfigParser(interpolation=configparser.ExtendedInterpolation()))\n",
    "zipfile": "import zipfile\nprint(zipfile.ZipFile)\n",
    "tarfile": "import tarfile\nprint(tarfile.open)\n",
    "difflib": "import difflib\nprint(difflib.unified_diff(['a'], ['b']))\n",
    "selectors": "import selectors\nprint(selectors.DefaultSelector)\n",
    "mimetypes": "import mimetypes\nprint(mimetypes.guess_type('a.txt'))\n",
    "binascii": "import binascii\nprint(binascii.hexlify(b'a'))\n",
    "atexit-print": "import atexit\natexit.register(print, 'bye')\n",
}


@pytest.mark.parametrize("name", sorted(NEW_MODULE_ORDINARY_USE))
def test_w_new_modules_ordinary_use_is_allowed(tmp_path, name):
    """기대(F-10 해소): 새로 허용된 표준 모듈의 평범한 사용은 통과한다."""
    _allowed(tmp_path, "w_" + name.replace("-", "_") + ".py", NEW_MODULE_ORDINARY_USE[name])


NEW_MODULE_WITH_BANNED = {
    "atexit-eval": 'import atexit\natexit.register(eval, "1")\n',
    "atexit-exec-list": 'import atexit\natexit.register(*[exec, "1"])\n',
    "contextvars-run-eval": 'import contextvars\ncontextvars.copy_context().run(eval, "1")\n',
    "ast-compile-exec": 'import ast\nexec(compile(ast.parse("x = 1"), "h", "exec"))\n',
    "zipimport-after-zipfile": 'import zipfile, zipimport\nzipimport.zipimporter("a.zip")\n',
}


@pytest.mark.parametrize("name", sorted(NEW_MODULE_WITH_BANNED))
def test_w_new_modules_with_banned_builtins_stay_rejected(tmp_path, name):
    """기대: 새 허용 모듈을 금지 내장·로더 모듈과 조합하면 여전히 거부된다."""
    _rejected(tmp_path, "b_" + name.replace("-", "_") + ".py", NEW_MODULE_WITH_BANNED[name])
