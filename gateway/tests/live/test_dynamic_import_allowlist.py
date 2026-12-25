"""B50 stdlib import allow list for the external MCP static check.

LIVE-P58 covers a read of a module outside ``_ALLOWED_STDLIB_MODULES`` and a
call outside ``_ALLOWED_BUILTIN_CALLS``.
LIVE-P55 covers an allow-listed import beside a static local import.
"""

import sys
from pathlib import Path

import pytest

from gateway.external_mcp import _extra_code_files

from .test_generic_path_p0 import live_p

PYTHON = sys.executable


def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text("VALUE = 1\n", encoding="utf-8")
    path = directory / name
    path.write_text(body, encoding="utf-8")
    path.chmod(0o600)
    return path


def _rejected(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([PYTHON, str(script)])


# B50 / LIVE-P58: a read of these modules is outside the import allow list.
_UNLISTED_IMPORTS = {
    "importlib": 'import importlib\nimportlib.import_module("helper_dyn")\n',
    "pkgutil": 'import pkgutil\npkgutil.resolve_name("helper_dyn:VALUE")\n',
    "pickle": 'import pickle\npickle.loads(b"")\n',
    "marshal": 'import marshal\nmarshal.loads(b"")\n',
    "code": 'import code\ncode.InteractiveInterpreter()\n',
    "codeop": 'import codeop\ncodeop.compile_command("1")\n',
    "runpy": 'import runpy\nrunpy.run_path("helper_dyn.py")\n',
    "builtins": 'import builtins\nbuiltins.__import__("helper_dyn")\n',
    "zipimport": 'import zipimport\nzipimport.zipimporter("x")\n',
    "ctypes": 'import ctypes\nctypes.sizeof(ctypes.c_int)\n',
    "imp": 'import imp\nimp.load_source("h", "helper_dyn.py")\n',
    "pdb": 'import pdb\npdb.set_trace()\n',
}

# B50 / LIVE-P58: builtin calls and builtins-path access outside the call allow list.
_UNLISTED_CALLS = {
    "eval": 'eval("1")\n',
    "exec": 'exec("VALUE = 1")\n',
    "compile": 'compile("1", "<s>", "eval")\n',
    "dunder-import": '__import__("helper_dyn")\n',
    "vars": 'vars()\n',
    "globals": 'globals()\n',
    "locals": 'locals()\n',
    "builtins-subscript": '__builtins__["__import__"]("helper_dyn")\n',
    "alias": 'e = eval\ne("1")\n',
    "container-arg": 'print([eval])\n',
    "getattribute": 'class M:\n    pass\nM().__getattribute__("__class__")\n',
    "dict-subscript": 'class M:\n    pass\nM().__dict__["x"]()\n',
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_UNLISTED_IMPORTS))
def test_unlisted_import_read_is_rejected(tmp_path, name):
    """LIVE-P58: 허용 목록 밖 모듈 이름을 읽으면 동적 적재로 거부된다."""
    _rejected(tmp_path, "entry.py", _UNLISTED_IMPORTS[name])


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_UNLISTED_CALLS))
def test_unlisted_builtin_call_is_rejected(tmp_path, name):
    """LIVE-P58: 허용 목록 밖 내장 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "entry.py", _UNLISTED_CALLS[name])


@live_p("LIVE-P55")
def test_allowlisted_imports_pin_only_the_local_module(tmp_path):
    """LIVE-P55: 허용 목록 안 표준 모듈은 고정하지 않고 지역 import만 고정한다."""
    body = "\n".join((
        "import asyncio",
        "import concurrent.futures",
        "import datetime",
        "import functools",
        "import hashlib",
        "import json",
        "import operator",
        "import os",
        "import pathlib",
        "import re",
        "import shlex",
        "import subprocess",
        "import sys",
        "import tempfile",
        "import threading",
        "import time",
        "import helper_dyn",
        "json.loads('1')",
        "os.getcwd()",
        "pathlib.Path('.')",
        "sys.argv",
        "time.time()",
        "re.compile('a')",
        "asyncio.get_event_loop_policy()",
        "functools.partial(len, [])",
        "operator.itemgetter(0)",
        "hashlib.sha256(b'a')",
        "datetime.date.today()",
        "subprocess.list2cmdline(['a'])",
        "shlex.quote('a')",
        "tempfile.gettempdir()",
        "threading.Event()",
        "concurrent.futures.ThreadPoolExecutor",
        "helper_dyn.VALUE",
        "",
    ))
    script = _script(tmp_path, "allowed.py", body)
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [path.name for path in pinned] == ["helper_dyn.py"]


@live_p("LIVE-P55")
def test_unread_unlisted_import_still_pins_static_local_import(tmp_path):
    """LIVE-P55: `from importlib import import_module` 과 `import helper_dyn` 만 있는 파일은 helper_dyn.py 를 고정한다."""
    script = _script(
        tmp_path, "unread.py", "from importlib import import_module\nimport helper_dyn\n")
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [path.name for path in pinned] == ["helper_dyn.py"]


@live_p("LIVE-P58")
def test_method_named_eval_is_allowed(tmp_path):
    """F-7: 지역 객체의 eval 속성 호출은 등록을 통과한다."""
    script = _script(
        tmp_path, "m.py", "class M:\n    def eval(self):\n        return self\nM().eval()\n")
    assert _extra_code_files([PYTHON, str(script)]) == []


@live_p("LIVE-P58")
def test_getattr_re_compile_is_allowed(tmp_path):
    """F-7: getattr(re, 'compile') 은 등록을 통과한다."""
    script = _script(
        tmp_path, "g.py", 'import re\nc = getattr(re, "compile")\nc("x")\n')
    assert _extra_code_files([PYTHON, str(script)]) == []


@live_p("LIVE-P58")
def test_local_method_named_import_module_is_rejected(tmp_path):
    """LIVE-P58: 적재 속성 이름 import_module 의 읽기는 수신자와 무관하게 거부된다."""
    body = (
        "class L:\n"
        "    def import_module(self, name):\n"
        "        return name\n"
        "L().import_module('helper_dyn')\n"
    )
    _rejected(tmp_path, "local_method.py", body)


# B50 / LIVE-P58: r17 허용 목록이 통과시키던 적재 형태 (F-8).
_F8_VALUE_LOADS = {
    "sys-modules-importlib": 'import sys\nsys.modules["importlib"].import_module("helper_dyn")\n',
    "getattr-sys-modules-builtins": 'import sys\ngetattr(sys.modules["builtins"], "exec")("1")\n',
    "attrgetter-sys-modules-builtins": (
        'import operator, sys\n'
        'operator.attrgetter("exec")(sys.modules["builtins"])("1")\n'
    ),
    "class-attribute-eval": "class L:\n    f = eval\n",
    "default-argument-eval": "def g(e=eval):\n    return e\n",
    "returned-eval": "def h():\n    return eval\n",
    "dict-dispatch-exec": 'd = {"run": exec}\n',
    "spec-loader": '__spec__.loader.load_module("helper_dyn")\n',
    "meta-path-finder": 'import sys\nfor f in sys.meta_path:\n    f.find_spec("helper_dyn", ["."])\n',
    "path-hooks": "import sys\nprint(sys.path_hooks)\n",
    "logging-config-factory": 'import logging.config\nlogging.config.dictConfig({"version": 1})\n',
    "typing-get-type-hints": 'import typing\ndef f(x: "int"):\n    pass\ntyping.get_type_hints(f)\n',
    "inspect-eval-str": 'import inspect\ndef f(x: "int"):\n    pass\ninspect.get_annotations(f, eval_str=True)\n',
    "inspect-signature-eval-str": 'import inspect\ndef f(x: int) -> int:\n    return x\ninspect.signature(f, eval_str=True)\n',
    "singledispatch": "import functools\n@functools.singledispatch\ndef f(x):\n    return x\n",
    "forward-ref": 'import typing\ntyping.ForwardRef("int")\n',
    "list-of-eval": "fns = [eval]\n",
    "from-sys-modules": "from sys import modules\nprint(modules)\n",
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_F8_VALUE_LOADS))
def test_remaining_dynamic_load_forms_are_rejected(tmp_path, name):
    """LIVE-P58: F-8 적재 형태는 dynamic code load is rejected 로 거부된다."""
    _rejected(tmp_path, "f8_" + name.replace("-", "_") + ".py", _F8_VALUE_LOADS[name])


_F10_AND_ORDINARY = {
    "os-path": "import os.path, helper_dyn\nprint(os.path.join('a', 'b'), helper_dyn.VALUE)\n",
    "collections-abc": "from collections.abc import Mapping\nimport helper_dyn\nprint(Mapping, helper_dyn.VALUE)\n",
    "contextvars": "import contextvars, helper_dyn\nprint(contextvars.ContextVar('v'), helper_dyn.VALUE)\n",
    "codecs-lookup": "import codecs, helper_dyn\nprint(codecs.lookup('utf-8'), helper_dyn.VALUE)\n",
    "ast-parse": "import ast, helper_dyn\nast.parse('1')\nprint(helper_dyn.VALUE)\n",
    "tomllib": "import tomllib, helper_dyn\nprint(tomllib, helper_dyn.VALUE)\n",
    "configparser": "import configparser, helper_dyn\nconfigparser.ConfigParser()\nprint(helper_dyn.VALUE)\n",
    "difflib": "import difflib, helper_dyn\ndifflib.SequenceMatcher(None, 'a', 'b')\nprint(helper_dyn.VALUE)\n",
    "bisect": "import bisect, helper_dyn\nbisect.bisect([1], 1)\nprint(helper_dyn.VALUE)\n",
    "zipfile": "import zipfile, helper_dyn\nprint(zipfile.ZIP_STORED, helper_dyn.VALUE)\n",
    "tarfile": "import tarfile, helper_dyn\nprint(tarfile.TarFile, helper_dyn.VALUE)\n",
    "selectors": "import selectors, helper_dyn\nprint(selectors.EVENT_READ, helper_dyn.VALUE)\n",
    "mimetypes": "import mimetypes, helper_dyn\nmimetypes.guess_type('a.txt')\nprint(helper_dyn.VALUE)\n",
    "binascii": "import binascii, helper_dyn\nbinascii.hexlify(b'a')\nprint(helper_dyn.VALUE)\n",
    "atexit": "import atexit, helper_dyn\natexit.register(len)\nprint(helper_dyn.VALUE)\n",
    "logging-handlers": "import logging.handlers, helper_dyn\nprint(logging.handlers, helper_dyn.VALUE)\n",
}


@live_p("LIVE-P55")
@pytest.mark.parametrize("name", sorted(_F10_AND_ORDINARY))
def test_common_stdlib_imports_pin_only_the_local_module(tmp_path, name):
    """LIVE-P55: 허용한 표준 모듈은 고정하지 않고 지역 import만 고정한다."""
    script = _script(tmp_path, "std_" + name.replace("-", "_") + ".py", _F10_AND_ORDINARY[name])
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [path.name for path in pinned] == ["helper_dyn.py"]


_STILL_UNLISTED = {
    "unittest": "import unittest\nprint(unittest)\n",
    "multiprocessing": "import multiprocessing\nprint(multiprocessing)\n",
    "logging-config": "import logging.config\nprint(logging)\n",
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_STILL_UNLISTED))
def test_unblocked_load_path_modules_stay_unlisted(tmp_path, name):
    """LIVE-P58: unittest, multiprocessing, logging.config 의 읽기는 거부된다."""
    _rejected(tmp_path, "unlisted_" + name.replace("-", "_") + ".py", _STILL_UNLISTED[name])


@live_p("LIVE-P58")
def test_local_eval_rebind_is_allowed(tmp_path):
    """LIVE-P58: 모듈이 eval 이름을 지역으로 다시 묶으면 그 적재는 통과한다."""
    script = _script(tmp_path, "rebind.py", "eval = len\nprint(eval([]))\n")
    assert _extra_code_files([PYTHON, str(script)]) == []


@live_p("LIVE-P58")
def test_inspect_signature_without_eval_str_is_allowed(tmp_path):
    """LIVE-P58: eval_str 기본값의 signature 와 get_annotations 는 통과한다."""
    body = (
        "import inspect\n"
        "def f(x: int) -> int:\n"
        "    return x\n"
        "inspect.signature(f)\n"
        "inspect.get_annotations(f)\n"
        "inspect.signature(f, eval_str=False)\n"
    )
    script = _script(tmp_path, "sig.py", body)
    assert _extra_code_files([PYTHON, str(script)]) == []


@live_p("LIVE-P58")
def test_sys_path_stays_allowed(tmp_path):
    """LIVE-P58: sys.path 와 sys.argv 읽기는 통과한다."""
    script = _script(tmp_path, "syspath.py", "import sys\nprint(sys.path, sys.argv)\n")
    assert _extra_code_files([PYTHON, str(script)]) == []


# B50 / LIVE-P58: 거부가 한 분기에 매인 F-8 형태.
# __builtins__.exec 속성 호출, getattr·attrgetter, 대입 사슬, 컨테이너 인자.
_F8_SINGLE_BRANCH = {
    "builtins-exec-attr": '__builtins__.exec("VALUE = 1")\n',
    "getattr-sys-modules": 'import sys\ngetattr(sys, "modules")\n',
    "attrgetter-exec": 'import operator\noperator.attrgetter("exec")\n',
    "attrgetter-from-import": 'from operator import attrgetter\nattrgetter("exec")\n',
    "getattr-bound-string": 'import sys\nkey = "modules"\ngetattr(sys, key)\n',
    "container-getattribute": "class M:\n    pass\nprint([M().__getattribute__])\n",
    "assigned-getattribute": "class M:\n    pass\ne = M().__getattribute__\ne('__class__')\n",
    "build-class": "__build_class__()\n",
    "importlib-read": "import importlib\nprint(importlib)\n",
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_F8_SINGLE_BRANCH))
def test_single_branch_dynamic_load_is_rejected(tmp_path, name):
    """LIVE-P58: 거부 분기가 하나인 동적 적재 형태를 dynamic code load is rejected 로 거부한다."""
    _rejected(tmp_path, "one_" + name.replace("-", "_") + ".py", _F8_SINGLE_BRANCH[name])


@live_p("LIVE-P58")
def test_function_parameter_named_eval_is_allowed(tmp_path):
    """LIVE-P58: 함수 매개변수 이름 eval 의 적재는 지역 재바인딩으로 통과한다."""
    script = _script(tmp_path, "param_eval.py", "def f(eval):\n    return eval\nf(len)\n")
    assert _extra_code_files([PYTHON, str(script)]) == []


# B50 / LIVE-P58: F-12. 내장 함수의 __self__, 프레임·함수 전역, methodcaller,
# reduce(getattr), getattr_static, help, breakpoint, warnings 필터.
_F12_ESCAPE_FORMS = {
    "self-builtins-eval": 'len.__self__.eval("__import__(\'helper_dyn\')")\n',
    "self-builtins-dunder-import": 'print.__self__.__import__("helper_dyn")\n',
    "getattr-self-exec": 'getattr(len.__self__, "exec")(open("helper_dyn.py").read())\n',
    "getattr-const-self": 'getattr(len, "__self__")\n',
    "attrgetter-self": 'import operator\noperator.attrgetter("__self__")\n',
    "methodcaller-exec": 'import operator\noperator.methodcaller("exec", "1")\n',
    "methodcaller-alias": 'from operator import methodcaller as mc\nmc("__self__")\n',
    "methodcaller-assigned": 'import operator\nmc = operator.methodcaller\nmc("load_module")\n',
    "reduce-getattr-self": (
        'import functools\n'
        'functools.reduce(getattr, ["exec"], len.__self__)\n'
    ),
    "reduce-sequence-self": 'import functools\nfunctools.reduce(getattr, ["__self__", "exec"], len)\n',
    "reduce-alias-sequence": 'from functools import reduce as r\nr(getattr, ["__self__"], len)\n',
    "reduce-sequence-modules": 'import functools, sys\nfunctools.reduce(getattr, ["modules"], sys)\n',
    "getattr-static": 'import inspect\ninspect.getattr_static(len, "__name__")\n',
    "getattr-static-alias": 'from inspect import getattr_static as g\ng(len, "__name__")\n',
    "getattr-static-bare": 'getattr_static(len, "__name__")\n',
    "function-globals": '(lambda: 0).__globals__["__builtins__"]\n',
    "f-globals": "frame.f_globals\n",
    "f-builtins": "frame.f_builtins\n",
    "getframe": "import sys\nsys._getframe()\n",
    "getframe-alias": "from sys import _getframe as gf\ngf()\n",
    "globals-alias": "from types import __globals__ as g\nprint(g)\n",
    "breakpointhook": "import sys\nsys.breakpointhook\n",
    "dunder-breakpointhook": "import sys\nsys.__breakpointhook__\n",
    "getattr-breakpointhook": 'import sys\ngetattr(sys, "breakpointhook")\n',
    "help-call": 'help("helper_dyn")\n',
    "breakpoint-call": "breakpoint()\n",
    "builtins-help-attr": '__builtins__.help("helper_dyn")\n',
    "getattr-builtins-help": 'getattr(__builtins__, "help")\n',
    "builtins-breakpoint-attr": "__builtins__.breakpoint()\n",
    "warnings-setoption": 'import warnings\nwarnings._setoption("ignore::helper_dyn.W")\n',
    "warnings-getcategory": 'import warnings\nwarnings._getcategory("helper_dyn.W")\n',
    "setoption-alias": 'from warnings import _setoption as s\ns("ignore::helper_dyn.W")\n',
    "getcategory-alias": 'from warnings import _getcategory as g\ng("helper_dyn.W")\n',
    "local-method-self": "class L:\n    def __self__(self):\n        return 1\nL().__self__()\n",
    "local-method-getframe": "class L:\n    def _getframe(self):\n        return 1\nL()._getframe()\n",
    "atexit-deferred-self-exec": (
        "import atexit\n"
        "f = len.__self__.exec\n"
        'atexit.register(f, open("helper_dyn.py").read())\n'
    ),
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_F12_ESCAPE_FORMS))
def test_f12_escape_forms_are_rejected(tmp_path, name):
    """LIVE-P58: F-12 우회 형태는 dynamic code load is rejected 로 거부된다."""
    _rejected(tmp_path, "f12_" + name.replace("-", "_") + ".py", _F12_ESCAPE_FORMS[name])


_F12_STILL_ALLOWED = {
    "methodcaller-join": 'import operator\nprint(operator.methodcaller("join", ",")(["a", "b"]))\n',
    "methodcaller-second-arg-exec": 'import operator\noperator.methodcaller("join", "exec")\n',
    "reduce-add": "import functools, operator\nprint(functools.reduce(operator.add, [1, 2]))\n",
    "reduce-getattr-stdout": (
        "import functools, sys\n"
        'functools.reduce(getattr, ["stdout", "write"], sys)\n'
    ),
    "local-reduce-method": (
        "class L:\n"
        "    def reduce(self, fn, seq):\n"
        "        return seq\n"
        'L().reduce(getattr, ["__self__"])\n'
    ),
    "warnings-warn": 'import warnings\nwarnings.warn("note")\n',
    "local-help-method": "class M:\n    def help(self):\n        return 1\nM().help()\n",
    "getattr-re-help": 'import re\ngetattr(re, "help")\n',
    "input-call": 'value = input("prompt")\n',
    "exit-call": "exit(0)\n",
    "quit-call": "quit(0)\n",
    "copyright-call": "copyright()\n",
    "credits-call": "credits()\n",
    "license-call": "license()\n",
    "environ-without-breakpoint": 'import os\nos.environ["PYTHONBREAKPOINT"] = "helper_dyn.make"\n',
}


@live_p("LIVE-P58")
@pytest.mark.parametrize("name", sorted(_F12_STILL_ALLOWED))
def test_f12_ordinary_forms_stay_allowed(tmp_path, name):
    """LIVE-P58: F-12 가 남긴 평범한 호출은 등록을 통과한다."""
    script = _script(tmp_path, "ok_" + name.replace("-", "_") + ".py", _F12_STILL_ALLOWED[name])
    assert _extra_code_files([PYTHON, str(script)]) == []


@live_p("LIVE-P55")
def test_f12_unread_escape_import_pins_local_module(tmp_path):
    """LIVE-P55: 읽지 않은 escape from-import 옆의 지역 import 는 고정한다."""
    script = _script(
        tmp_path,
        "unread_escape.py",
        "from warnings import _setoption\nfrom sys import _getframe\nimport helper_dyn\n",
    )
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [path.name for path in pinned] == ["helper_dyn.py"]
