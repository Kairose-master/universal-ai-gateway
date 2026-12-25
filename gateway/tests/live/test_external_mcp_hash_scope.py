"""LIVE-P55 and LIVE-P58 coverage for the external MCP code hash scope.

Load resolves python -m modules, relative entry scripts, and local imports.
Forms that load cannot resolve, including site-packages code and dynamic loaders, are rejected.
"""

import json
import os
import sys
import time
from pathlib import Path

import pytest

from gateway.external_mcp import (
    ExternalMCPConnector, ExternalMCPError, _command_hashes, _file_hash, _python_version, _read_pyvenv, definition_hash,
    load_external_tools,
)
from gateway.types import ReasonCode as R

from .test_generic_path_p0 import live_p

PYTHON = sys.executable
DEFINITION = {"name": "lookup", "description": "Local fixture", "inputSchema": {"type": "object"}}
STDLIB_IMPORTS = """
import json
import os
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
"""


def _legacy_hashes(command: list[str]) -> dict:
    paths = dict.fromkeys(arg for arg in command[1:] if Path(arg).is_absolute() and Path(arg).is_file())
    hashes = {"executable_hash": _file_hash(command[0])}
    if paths:
        hashes["argument_hashes"] = {path: _file_hash(path) for path in paths}
    return hashes


def _pin(path: Path) -> str:
    return os.path.abspath(path)


def _registry(path: Path, command: list[str], definition: dict = DEFINITION, digest: str | None = None) -> None:
    if digest is None:
        digest = definition_hash(definition, command)
    path.write_text(json.dumps({"servers": [{"transport": "stdio", "command": command, "tools": [{
        "name": "gw.external.lookup",
        "upstream_name": definition["name"],
        "definition_hash": digest,
        "tier": "T0",
        "conf": "L1_TEAM",
        "integ": "HIGH",
        "cedar_action": "external.lookup",
    }]}]}))
    path.chmod(0o600)


def _server(marker: Path) -> str:
    tools = json.dumps([DEFINITION])
    return "\n".join((
        "import json",
        "import sys",
        "from pathlib import Path",
        f"Path({str(marker)!r}).write_text('started')",
        f"TOOLS = json.loads({tools!r})",
        "for line in sys.stdin:",
        "    request = json.loads(line)",
        "    if 'id' not in request:",
        "        continue",
        "    method = request['method']",
        "    if method == 'initialize':",
        "        result = {'protocolVersion': request['params']['protocolVersion'],",
        "                  'serverInfo': {'name': 's', 'version': '1'},",
        "                  'capabilities': {'tools': {}}}",
        "    elif method == 'tools/list':",
        "        result = {'tools': TOOLS}",
        "    elif method == 'tools/call':",
        "        result = {'content': []}",
        "    else:",
        "        continue",
        "    sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': request['id'], 'result': result}) + '\\n')",
        "    sys.stdout.flush()",
        "",
    ))


def _run(tool):
    return ExternalMCPConnector().execute(tool, {}, time.monotonic() + 5)


@live_p("LIVE-P55")
def test_live_p55_legacy_command_hash_inputs_stay_on_absolute_files(tmp_path):
    """LIVE-P55: 기존 등록 형태의 definition_hash 입력은 절대 경로 실행 파일과 절대 경로 파일 인자로 유지된다."""
    script = tmp_path / "peer.py"
    script.write_text(f"#!{PYTHON}\n{STDLIB_IMPORTS}")
    script.chmod(0o700)
    data = tmp_path / "definitions.json"
    data.write_text("[]")
    relative_data = "definitions.json"
    missing_log = "calls.log"
    commands = [
        [str(script), relative_data, missing_log],
        [str(Path(PYTHON).resolve()), str(script), str(data), missing_log],
        [PYTHON, "-c", "import json, sys\nraise SystemExit(0)"],
        [str(Path(PYTHON).resolve()), "-c", "raise SystemExit(1)"],
    ]
    for command in commands:
        assert _command_hashes(command, check_permissions=True) == _legacy_hashes(command)


@live_p("LIVE-P58")
@pytest.mark.parametrize("argv", [
    ["-m", "no_such_module_b50"],
    ["-"],
    ["-c", "import importlib; importlib.import_module('helper')"],
])
def test_live_p58_rejects_unresolvable_python_forms(tmp_path, argv):
    """LIVE-P58: 로드 시점에 해석할 수 없는 python -m, 표준입력, 동적 적재 등록을 거부한다."""
    _registry(tmp_path / "registration.json", [PYTHON, *argv], digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="external MCP hash scope"):
        load_external_tools(tmp_path / "registration.json")


@live_p("LIVE-P58")
def test_live_p58_rejects_isolated_module_outside_the_search_path(tmp_path, monkeypatch):
    """LIVE-P58: -I 로 작업 디렉터리가 검색 경로에서 빠진 python -m 모듈 등록을 거부한다."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "srv.py").write_text("VALUE = 1\n")
    _registry(tmp_path / "registration.json", [PYTHON, "-I", "-m", "srv"], digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="python module is not resolvable"):
        load_external_tools(tmp_path / "registration.json")


@live_p("LIVE-P58")
def test_live_p58_rejects_missing_relative_entry_script(tmp_path, monkeypatch):
    """LIVE-P58: 로드 시점에 파일이 없는 상대 경로 진입 스크립트 등록을 거부한다."""
    monkeypatch.chdir(tmp_path)
    _registry(tmp_path / "registration.json", [PYTHON, "missing_server.py"], digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="relative code path is not resolvable"):
        load_external_tools(tmp_path / "registration.json")


@live_p("LIVE-P58")
@pytest.mark.parametrize("argv", [
    ["-m", "mcp"],
    None,
])
def test_live_p58_rejects_site_packages_code(tmp_path, argv):
    """LIVE-P58: site-packages 안의 진입 모듈과 site-packages 정적 import 등록을 거부한다."""
    if argv is None:
        script = tmp_path / "uses_site.py"
        script.write_text("import mcp\n")
        script.chmod(0o600)
        command = [PYTHON, str(script)]
    else:
        command = [PYTHON, *argv]
    _registry(tmp_path / "registration.json", command, digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="site-packages code is rejected"):
        load_external_tools(tmp_path / "registration.json")


@live_p("LIVE-P58")
def test_live_p58_rejects_dynamic_loader_in_entry_script(tmp_path):
    """LIVE-P58: exec 로 코드를 읽는 진입 스크립트 등록을 거부한다."""
    script = tmp_path / "dynamic.py"
    script.write_text("exec('VALUE = 1')\n")
    script.chmod(0o600)
    _registry(tmp_path / "registration.json", [PYTHON, str(script)], digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        load_external_tools(tmp_path / "registration.json")


@live_p("LIVE-P55")
def test_live_p55_pins_python_module_bytes_before_start(tmp_path, monkeypatch):
    """LIVE-P55: 해석된 python -m 모듈 바이트가 바뀌면 프로세스 시작 전에 external_mcp_definition_changed 로 거부한다."""
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "started"
    module = tmp_path / "srv.py"
    module.write_text(_server(marker))
    module.chmod(0o600)
    registry = tmp_path / "registration.json"
    command = [PYTHON, "-m", "srv"]
    _registry(registry, command)
    tool = load_external_tools(registry)["gw.external.lookup"]
    assert _pin(module) in tool.argument_hashes
    result = _run(tool)
    assert result["content"] == []
    assert marker.read_text() == "started"
    marker.unlink()
    previous = definition_hash(DEFINITION, command)
    module.write_text(module.read_text() + "\n# replacement\n")
    assert definition_hash(DEFINITION, command) != previous
    with pytest.raises(ExternalMCPError) as caught:
        _run(tool)
    assert caught.value.reason is R.EXTERNAL_MCP_DEFINITION_CHANGED
    assert not marker.exists()


@live_p("LIVE-P55")
def test_live_p55_pins_local_import_and_relative_entry(tmp_path, monkeypatch):
    """LIVE-P55: 상대 경로 진입 스크립트와 그 로컬 import 파일의 바이트가 바뀌면 시작 전에 거부한다."""
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "started"
    helper = tmp_path / "helper.py"
    helper.write_text("N = 1\n")
    helper.chmod(0o600)
    entry = tmp_path / "app.py"
    entry.write_text(_server(marker).replace("import json\n", "import json\nimport helper\n", 1))
    entry.chmod(0o600)
    registry = tmp_path / "registration.json"
    command = [PYTHON, "app.py"]
    _registry(registry, command)
    tool = load_external_tools(registry)["gw.external.lookup"]
    pinned = tool.argument_hashes
    assert _pin(entry) in pinned
    assert _pin(helper) in pinned
    _run(tool)
    assert marker.read_text() == "started"
    marker.unlink()
    helper.write_text("N = 2\n")
    with pytest.raises(ExternalMCPError) as caught:
        _run(tool)
    assert caught.value.reason is R.EXTERNAL_MCP_DEFINITION_CHANGED
    assert not marker.exists()


@live_p("LIVE-P55")
def test_live_p55_pins_package_main_and_sibling_module(tmp_path, monkeypatch):
    """LIVE-P55: python -m 패키지의 __main__ 과 패키지 안 로컬 모듈을 함께 해시 고정한다."""
    monkeypatch.chdir(tmp_path)
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("MARKER = 1\n")
    (package / "worker.py").write_text("N = 1\n")
    (package / "__main__.py").write_text("from . import worker\n")
    command = [PYTHON, "-m", "pkg"]
    pinned = _command_hashes(command, check_permissions=True)["argument_hashes"]
    assert set(pinned) == {
        _pin(package / "__init__.py"),
        _pin(package / "__main__.py"),
        _pin(package / "worker.py"),
    }
    (package / "worker.py").write_text("N = 2\n")
    assert _command_hashes(command)["argument_hashes"][_pin(package / "worker.py")] != pinned[_pin(package / "worker.py")]


@live_p("LIVE-P55")
def test_live_p55_later_absolute_data_file_stays_outside_the_pin(tmp_path, monkeypatch):
    """LIVE-P55: 등록 뒤에 생기는 절대 경로 데이터 인자는 시작 전 재확인 대상에 들어가지 않는다."""
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "started"
    module = tmp_path / "srv.py"
    module.write_text(_server(marker))
    module.chmod(0o600)
    log = tmp_path / "calls.log"
    command = [PYTHON, "-m", "srv", str(log)]
    registry = tmp_path / "registration.json"
    _registry(registry, command)
    tool = load_external_tools(registry)["gw.external.lookup"]
    assert str(log) not in tool.argument_hashes
    assert _pin(module) in tool.argument_hashes
    _run(tool)
    marker.unlink()
    log.write_text("call\n")
    _run(tool)
    assert marker.read_text() == "started"


def _copies_venv(root: Path, cfg_lines: list[str]) -> Path:
    (root / "bin").mkdir(parents=True)
    executable = root / "bin" / "python"
    executable.write_bytes(b"")
    (root / "pyvenv.cfg").write_text("home = /usr/bin\n" + "".join(f"{line}\n" for line in cfg_lines))
    return executable


@live_p("LIVE-P58")
def test_live_p58_copies_venv_version_key_resolves(tmp_path):
    """LIVE-P58: version 키만 있고 실행 파일 이름이 python 인 venv 는 (3, 13) 으로 풀린다."""
    executable = _copies_venv(tmp_path / "venv", ["version = 3.13.5"])
    venv = _read_pyvenv(executable)
    assert venv is not None
    assert _python_version(executable, venv[1]) == (3, 13)
    assert _python_version(executable, {"version": "3.13"}) == (3, 13)


@live_p("LIVE-P58")
@pytest.mark.parametrize("value", ["3.x", "abc", "", "3.13; rm", "3.13.5.final.0", "3", "3.13.5-dev", "\uff13.\uff11\uff13"])
def test_live_p58_malformed_version_key_stays_unresolvable(tmp_path, value):
    """LIVE-P58: 규칙에 맞지 않는 version 값은 파일 이름 규칙으로도 못 풀면 그대로 거부된다."""
    executable = _copies_venv(tmp_path / "venv", [f"version = {value}"])
    venv = _read_pyvenv(executable)
    assert venv is not None and venv[1]["version"] == value
    with pytest.raises(ValueError, match="python module is not resolvable"):
        _python_version(executable, venv[1])


@live_p("LIVE-P58")
def test_live_p58_version_info_takes_precedence_over_version(tmp_path):
    """LIVE-P58: version_info 와 version 이 함께 있으면 version_info 를 따른다."""
    executable = _copies_venv(tmp_path / "venv", ["version_info = 3.12.1.final.0", "version = 3.13.5"])
    venv = _read_pyvenv(executable)
    assert venv is not None
    assert _python_version(executable, venv[1]) == (3, 12)
