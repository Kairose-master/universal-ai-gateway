"""Offline deployment reference contracts for SEC-C1-P04 and SEC-AM1-P08."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "gateway/scripts/builder_preflight.py"
CHECKS = {"environment_variables", "docker_copy_sources", "healthcheck_route", "deploy_scripts"}


def run_preflight(root):
    args = [] if root == ROOT else ["--root", str(root)]
    process = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=root,
        env={},
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert process.stderr == ""
    results = json.loads(process.stdout)
    assert results.keys() == CHECKS
    for result in results.values():
        assert result["status"] == ("fail" if result["missing"] else "ok")
    assert process.returncode == int(any(result["status"] == "fail" for result in results.values()))
    return process.returncode, results


@pytest.fixture(scope="module")
def repository_preflight():
    return run_preflight(ROOT)


@pytest.fixture
def repository_copy(tmp_path):
    # A minimal copy of the input layout uses source text and no credentials.
    files = {
        "docs/builder.md": "## 환경변수\n| `DEMO_MODE` | Required |\n| `BUILDER_PORT` | Port |\n",
        "gateway/Dockerfile": "COPY pyproject.toml ./\n",
        "gateway/pyproject.toml": "[project]\n",
        "gateway/gateway/settings.py": 'import os\nmode = os.getenv("DEMO_MODE")\n',
        "gateway/gateway/api.py": 'app.add_api_route("/healthz", health, methods=["GET"])\n',
        "deploy/builder_app.py": (
            "import os\n"
            "def _int_env(name, default):\n"
            "    return int(os.environ.get(name, str(default)))\n"
            'port = _int_env("BUILDER_PORT", 8765)\n'
            "class BuilderApp:\n"
            "    async def __call__(self, scope, receive, send):\n"
            '        path, method = scope["path"], scope["method"]\n'
            '        if path == "/healthz" and method == "GET":\n'
            "            return await health(scope, receive, send)\n"
        ),
        "deploy/Dockerfile": (
            "HEALTHCHECK CMD curl http://localhost/healthz\n"
            'CMD ["python", "-m", "deploy.builder_app"]\n'
        ),
        "gateway/docs/deploy.md": "`bash scripts/smoke.sh`\n",
        "gateway/scripts/smoke.sh": "#!/bin/sh\n",
    }
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return tmp_path


def test_sec_c1_p04_sec_am1_p08_repository_file_references(repository_preflight):
    """SEC-C1-P04 / SEC-AM1-P08, contract §7. Current deployment files exist."""
    _, results = repository_preflight
    for name in ("docker_copy_sources", "deploy_scripts"):
        assert results[name] == {"status": "ok", "missing": []}


def test_sec_c1_p04_repository_environment_reads(repository_preflight):
    """SEC-C1-P04, contract §1.1 and §3.3. Documented names have runtime readers."""
    _, results = repository_preflight
    assert results["environment_variables"] == {"status": "ok", "missing": []}


def test_sec_am1_p08_repository_healthcheck_route(repository_preflight):
    """SEC-AM1-P08, contract §1.4. The builder adapter serves the container's GET probe."""
    _, results = repository_preflight
    assert results["healthcheck_route"] == {"status": "ok", "missing": []}


def test_sec_c1_p04_sec_am1_p08_complete_copy_exits_zero(repository_copy):
    """SEC-C1-P04 / SEC-AM1-P08, contract §1.1, §1.4 and §7. All references resolve."""
    status, results = run_preflight(repository_copy)
    assert status == 0
    assert all(result == {"status": "ok", "missing": []} for result in results.values())


@pytest.mark.parametrize(
    ("removed", "failed_check", "missing"),
    [
        ("gateway/gateway/settings.py", "environment_variables", "DEMO_MODE"),
        ("deploy/builder_app.py", "environment_variables", "BUILDER_PORT"),
        ("gateway/pyproject.toml", "docker_copy_sources", "pyproject.toml"),
        ("deploy/builder_app.py", "healthcheck_route", "/healthz"),
        ("gateway/scripts/smoke.sh", "deploy_scripts", "gateway/scripts/smoke.sh"),
    ],
    ids=[
        "SEC-C1-P04-env", "SEC-C1-P04-builder-env", "SEC-C1-P04-copy",
        "SEC-AM1-P08-health", "SEC-AM1-P08-script",
    ],
)
def test_sec_c1_p04_sec_am1_p08_missing_reference_exits_one(
    repository_copy, removed, failed_check, missing
):
    """SEC-C1-P04 / SEC-AM1-P08, contract §1.1, §1.4 and §7. Detect one missing reference."""
    path = repository_copy / removed
    if failed_check == "healthcheck_route":
        # Keep the environment reader so only the probe route check fails.
        path.write_text(path.read_text(encoding="utf-8").replace("/healthz", "/other"), encoding="utf-8")
    elif removed == "deploy/builder_app.py":
        # Keep the probe route so only the builder environment read is missing.
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        path.write_text("".join(line for line in lines if "_int_env(\"BUILDER_PORT\"" not in line),
                        encoding="utf-8")
    else:
        path.unlink()
    status, results = run_preflight(repository_copy)
    assert status == 1
    assert results[failed_check] == {"status": "fail", "missing": [missing]}
    assert all(result["status"] == "ok" for name, result in results.items() if name != failed_check)


def test_sec_c1_p04_documented_name_without_reader_exits_one(repository_copy):
    """SEC-C1-P04, contract §1.1 and §3.3. A documented name requires a reader."""
    doc = repository_copy / "docs/builder.md"
    with doc.open("a", encoding="utf-8") as stream:
        stream.write("| `BUILDER_UNUSED_SETTING` | Unused |\n")
    status, results = run_preflight(repository_copy)
    assert status == 1
    assert results["environment_variables"] == {
        "status": "fail", "missing": ["BUILDER_UNUSED_SETTING"],
    }


def test_sec_am1_p08_builder_probe_requires_get(repository_copy):
    adapter = repository_copy / "deploy/builder_app.py"
    source = adapter.read_text(encoding="utf-8")
    adapter.write_text(source.replace('"GET"', '"POST"'), encoding="utf-8")

    status, results = run_preflight(repository_copy)
    assert status == 1
    assert results["healthcheck_route"] == {"status": "fail", "missing": ["/healthz"]}
