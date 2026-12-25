"""B50 indirect dynamic loaders stay inside the hash-scope rejection.

LIVE-P58 covers a getattr retrieval, a loader passed as a call value, and
builtins.__import__.
LIVE-P55 covers a static local import beside ordinary map, getattr, and re.compile.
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


@live_p("LIVE-P58")
@pytest.mark.parametrize("body", [
    'import importlib\ngetattr(importlib, "import_module")("helper_dyn")\n',
    'import importlib\ngetattr(importlib, name="import_module")("helper_dyn")\n',
    'import importlib\nkey = "import_module"\ngetattr(importlib, key)("helper_dyn")\n',
    'import importlib\nloader = getattr(importlib, "import_module")\nloader("helper_dyn")\n',
    'import builtins\ngetattr(builtins, "exec")("VALUE = 1")\n',
], ids=["getattr", "getattr-keyword", "name-string", "assigned-getattr", "getattr-exec"])
def test_getattr_loader_call_is_rejected(tmp_path, body):
    """LIVE-P58: getattr로 꺼낸 적재 함수 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "ga.py", body)


@live_p("LIVE-P58")
@pytest.mark.parametrize("body", [
    'from importlib import import_module\nlist(map(import_module, ["helper_dyn"]))\n',
    'from importlib import import_module as im\nlist(map(im, ["helper_dyn"]))\n',
    'import importlib\nlist(map(importlib.import_module, ["helper_dyn"]))\n',
    'import builtins\nlist(map(builtins.__import__, ["helper_dyn"]))\n',
], ids=["map", "alias", "attribute", "dunder-import"])
def test_loader_passed_as_value_is_rejected(tmp_path, body):
    """LIVE-P58: 적재 함수를 호출 인자로 넘기면 동적 적재로 거부된다."""
    _rejected(tmp_path, "mp.py", body)


@live_p("LIVE-P58")
@pytest.mark.parametrize("body", [
    'import builtins\nbuiltins.__import__("helper_dyn")\n',
    'import builtins as b\nb.__import__("helper_dyn")\n',
    'from builtins import __import__ as imp\nimp("helper_dyn")\n',
    'import builtins\nbuiltins.exec("VALUE = 1")\n',
], ids=["builtins", "alias", "from-import", "exec-attr"])
def test_builtin_loader_attribute_is_rejected(tmp_path, body):
    """LIVE-P58: builtins 적재 함수의 속성 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "bi.py", body)


@live_p("LIVE-P55")
def test_ordinary_calls_still_pin_static_local_import(tmp_path):
    """LIVE-P55: 로더가 아닌 map·getattr·re.compile 옆의 정적 지역 import는 고정된다."""
    body = (
        "import pathlib\n"
        "import re\n"
        "import sys\n"
        "import helper_dyn\n"
        "definitions, calls = map(pathlib.Path, sys.argv[1:])\n"
        "values = {'n': 1}\n"
        "getattr(values, 'get')('n')\n"
        "pattern = re.compile(r'a')\n"
        "compiled = re.compile\n"
        "compiled(r'b')\n"
    )
    script = _script(tmp_path, "static_indirect.py", body)
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [p.name for p in pinned] == ["helper_dyn.py"]
