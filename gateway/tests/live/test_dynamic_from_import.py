"""B50 from-import bindings of dynamic loaders stay inside the hash-scope rejection.

LIVE-P58 covers calls through an imported loader name, including aliases.
LIVE-P55 covers a static local import that remains pinned when a loader name is bound and unused.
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
def test_from_import_alias_import_module_is_rejected(tmp_path):
    """LIVE-P58: `from importlib import import_module as im` 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "alias_im.py", 'from importlib import import_module as im\nim("helper_dyn")\n')


@live_p("LIVE-P58")
def test_from_import_alias_run_path_is_rejected(tmp_path):
    """LIVE-P58: `from runpy import run_path as rp` 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "alias_rp.py", 'from runpy import run_path as rp\nrp("helper_dyn.py")\n')


@live_p("LIVE-P58")
def test_from_import_alias_run_module_is_rejected(tmp_path):
    """LIVE-P58: `from runpy import run_module as rm` 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "alias_rm.py", 'from runpy import run_module as rm\nrm("helper_dyn")\n')


@live_p("LIVE-P58")
def test_from_import_alias_spec_from_file_location_is_rejected(tmp_path):
    """LIVE-P58: `spec_from_file_location` 별칭 호출은 동적 적재로 거부된다."""
    body = (
        "from importlib.util import spec_from_file_location as spec\n"
        "spec('helper_dyn', 'helper_dyn.py')\n"
    )
    _rejected(tmp_path, "alias_spec.py", body)


@live_p("LIVE-P58")
def test_star_import_import_module_is_rejected(tmp_path):
    """LIVE-P58: `from importlib import *` 로 묶인 import_module 호출은 동적 적재로 거부된다."""
    _rejected(tmp_path, "star_im.py", 'from importlib import *\nimport_module("helper_dyn")\n')


@live_p("LIVE-P58")
def test_assigned_loader_name_is_rejected(tmp_path):
    """LIVE-P58: from-import 로더를 다른 이름에 대입한 호출은 동적 적재로 거부된다."""
    body = 'from importlib import import_module\nloader = import_module\nloader("helper_dyn")\n'
    _rejected(tmp_path, "assign_im.py", body)


@live_p("LIVE-P58")
def test_attribute_loader_assignment_is_rejected(tmp_path):
    """LIVE-P58: 로더 속성을 이름에 대입한 호출은 동적 적재로 거부된다."""
    body = "import importlib\nloader = importlib.import_module\nloader('helper_dyn')\n"
    _rejected(tmp_path, "attr_alias.py", body)


@live_p("LIVE-P55")
def test_uninvoked_from_import_still_pins_static_local_import(tmp_path):
    """LIVE-P55: 호출되지 않은 from-import 와 함께 있는 정적 지역 import 는 고정 집합에 들어간다."""
    script = _script(
        tmp_path, "static_with_binding.py", "from importlib import import_module\nimport helper_dyn\n")
    pinned = _extra_code_files([PYTHON, str(script)])
    assert [p.name for p in pinned] == ["helper_dyn.py"]
