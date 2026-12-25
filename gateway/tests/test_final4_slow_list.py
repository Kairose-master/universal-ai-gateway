"""LIVE-P512 운영 게이트 스크립트의 시험 참조를 검증한다."""

import os
import re
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_GATEWAY = _ROOT / "gateway"
_SCRIPTS = ("scripts/final4.sh", "scripts/ci_gate.sh")
_TEST_PATH = re.compile(
    r"""(?:^|[\s"']|--deselect=["']?)"""
    r"""(?:(?:\$root|\$R)/)?(?P<path>(?:[\w.-]+/)*tests(?:/[\w.-]+)*|conformance)"""
    r"""(?P<node>::[^\s"']+)?(?=$|[\s"'])"""
)
_KEYWORD = re.compile(
    r"""(?:^|\s)-k(?:\s+|=)(?:"([^"]+)"|'([^']+)'|([^\s"']+))"""
)


def test_live_p512_gate_test_references():
    references = []
    keywords = []
    files = set()
    for script in _SCRIPTS:
        source = (_ROOT / script).read_text(encoding="utf-8")
        source = re.sub(r"\\\n", " ", source)
        script_paths = set()
        for line in source.splitlines():
            if line.lstrip().startswith("#"):
                continue
            command_files = set()
            command_dirs = set()
            for match in _TEST_PATH.finditer(line):
                raw_path, node = match.group("path", "node")
                parts = Path(raw_path).parts
                if line.startswith('run_pytest sdk "') and parts[0] in {"tests", "conformance"}:
                    raw_path = f"sdk/{raw_path}"
                elif parts[0] == "tests":
                    raw_path = f"gateway/{raw_path}"
                path = _ROOT / raw_path
                script_paths.add(path)
                if path.suffix == ".py" or node:
                    assert path.is_file(), f"{script} 시험 파일 누락: {raw_path}"
                    command_files.add(path)
                    references.append((script, path, node))
                else:
                    assert path.is_dir(), f"{script} 시험 디렉터리 누락: {raw_path}"
                    command_dirs.add(path)
            files.update(command_files)
            for match in _KEYWORD.finditer(line):
                expression = next(group for group in match.groups() if group is not None)
                scope = command_files | {
                    path for directory in command_dirs for path in directory.rglob("test_*.py")
                }
                if not scope and not command_dirs:
                    scope = set((_GATEWAY / "tests").rglob("test_*.py"))
                files.update(scope)
                terms = set(re.findall(r"[^\s()]+", expression)) - {"and", "or", "not"}
                assert terms, f"{script} -k 대상 누락: {expression}"
                keywords.extend((script, scope, term) for term in sorted(terms))
        assert script_paths, f"{script} 시험 경로 누락"
    assert files, "수집할 시험 파일 누락"

    env = os.environ.copy()
    env.pop("PYTEST_ADDOPTS", None)
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-o", "addopts=",
         "-p", "no:cacheprovider", f"--rootdir={_ROOT}", "--color=no",
         *sorted(str(path) for path in files)],
        cwd=_GATEWAY,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert collected.returncode == 0, collected.stdout + collected.stderr
    nodes = {path: set() for path in files}
    for line in collected.stdout.splitlines():
        relative, separator, node = line.partition("::")
        path = _ROOT / relative
        if separator and path in nodes:
            nodes[path].add(node)

    for script, path, node in references:
        assert nodes[path], f"{script} 수집된 시험 누락: {path.relative_to(_ROOT)}"
        if node:
            name = node.removeprefix("::")
            assert any(
                item == name or item.startswith((f"{name}[", f"{name}::"))
                for item in nodes[path]
            ), f"{script} 수집된 노드 누락: {path.relative_to(_ROOT)}{node}"

    for script, scope, term in keywords:
        assert any(
            term.lower() in f"{path.name}::{node}".lower()
            for path in scope
            for node in nodes[path]
        ), f"{script} -k 대상 누락: {term}"
