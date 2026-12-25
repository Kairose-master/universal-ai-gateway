"""(속성 ID 없음) LIVE-P595에 연결된 하네스 브라우저 점검을 검사한다."""

import importlib.util
import io
import json
import subprocess
import sys
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/harness_browser_smoke.py"
SPEC = importlib.util.spec_from_file_location("harness_browser_smoke", SCRIPT)
smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)


def command(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True, timeout=10,
    )


def test_live_p595_help():
    result = command("--help")
    assert result.returncode == 0
    assert result.stdout.startswith("Usage:")
    assert "--shots DIR" in result.stdout
    assert not result.stderr


@pytest.mark.parametrize("args", [("--unknown",), ("--shots",)])
def test_live_p595_invalid_arguments(args):
    result = command(*args)
    assert result.returncode == 2
    assert "usage:" in result.stderr
    assert not result.stdout


def require_chromium():
    if smoke.find_chromium() is None:
        pytest.skip(smoke.SKIPPED)


def test_live_p595_missing_chromium(monkeypatch, capsys):
    monkeypatch.setattr(smoke.shutil, "which", lambda name: None)
    assert smoke.main([]) == 1
    output = capsys.readouterr()
    assert not output.out
    assert output.err == "Chromium 건너뜀: 실행 파일을 찾지 못했다.\n"
    with pytest.raises(pytest.skip.Exception, match="Chromium 건너뜀"):
        require_chromium()


class BrowserStub:
    def __init__(self, executable, directory):
        self.attached = []
        self.pressed = []

    @contextmanager
    def open(self):
        yield self

    def navigate(self, url):
        assert url.endswith("/plaza/")

    def choose(self, owner, adapter, keyboard):
        self.attached.append((owner, adapter))

    def press(self, selector, keyboard):
        self.pressed.append(selector)

    def wait(self, expression):
        if self.pressed[-1] == "#advance":
            return "owner-A"
        if self.pressed[-1].startswith("button[data-action=confirm]"):
            return "done"
        return True

    def evaluate(self, expression, *, await_promise=False):
        nodes = {"gateway": "0123456789abcdef"}
        if await_promise:
            return nodes
        return {
            "audit_rows": 1,
            "audit_links": 0,
            "chain_verdict": "ok",
            "displayed_roots": nodes,
        }


def test_live_p595_json_keys(monkeypatch, capsys):
    @contextmanager
    def server(directory):
        yield "http://127.0.0.1:1/plaza/"

    monkeypatch.setattr(smoke, "find_chromium", lambda: "chromium-stub")
    assert smoke.main([], browser_factory=BrowserStub, server_factory=server) == 0
    output = capsys.readouterr()
    assert not output.err
    assert len(output.out.splitlines()) == 1
    assert set(json.loads(output.out)) == {
        "audit_rows", "audit_links", "chain_verdict", "audit_roots", "displayed_roots",
    }


@pytest.fixture(scope="module")
def chromium_runs():
    require_chromium()
    roots = []

    @contextmanager
    def observe_audit(directory):
        with smoke.serve(directory) as url:
            yield url
            from mesh.scenarios.m9_plaza import verify_nodes

            audit = verify_nodes(directory / "store" / "run-0")
            assert audit["ok"], audit["errors"]
            assert "private-C" in audit["nodes"]
            roots.append({node: info["audit_root"] for node, info in audit["nodes"].items()})

    runs = []
    for _ in range(2):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = smoke.main([], server_factory=observe_audit)
        if not stdout.getvalue() and "Chromium 실행" in stderr.getvalue():
            pytest.skip("이 환경에서는 Chromium이 시작되지 않는다: " + stderr.getvalue().strip())
        assert stdout.getvalue(), stderr.getvalue()
        runs.append((code, stdout.getvalue(), stderr.getvalue()))
    return runs, roots


def test_live_p595_browser_reproducible(chromium_runs):
    runs, roots = chromium_runs
    assert len(roots) == 2
    assert roots[0] == roots[1]
    assert runs[0] == runs[1]
    code, output, stderr = runs[0]
    audit = json.loads(output)
    assert audit["audit_rows"] > 0
    assert audit["audit_links"] > 0
    for node, prefix in audit["audit_roots"].items():
        assert roots[0][node].startswith(prefix)
    if code:
        assert code == 1
        assert stderr.startswith("감사 표:")


def test_live_p595_browser_chain_verdict(chromium_runs):
    runs, _ = chromium_runs
    assert json.loads(runs[0][1])["chain_verdict"] == "ok"


def test_live_p595_browser_displayed_roots(chromium_runs):
    runs, roots = chromium_runs
    assert json.loads(runs[0][1])["displayed_roots"].keys() == roots[0].keys()
