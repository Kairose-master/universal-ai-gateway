"""Compare seed-42 demo runs with the recorded verdicts, counts, and roots."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "demo" / "traces"
STEP_COUNTS = ("steps_auto", "steps_held")


def _run_cli(entrypoint, work, *args):
    process = subprocess.run(
        [sys.executable, str(entrypoint), "--json", *args],
        cwd=work,
        env={
            "HOME": str(work),
            "TMPDIR": str(work),
            "PATH": os.defpath,
            "LC_ALL": "C",
            "TZ": "UTC",
            "PYTHONUTF8": "1",
            "PYTHONHASHSEED": "42",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=90,
    )
    return {row["scenario"]: row for row in json.loads(process.stdout)["scenarios"]}


def _read_trace(directory, scenario):
    path = directory / f"{scenario.lower()}.json"
    assert path.is_file(), f"Missing trace for {scenario}: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_recorded_result(result, counts, trace, *, root_field="audit_root"):
    assert trace["seed"] == 42
    assert result["pass"] is trace["run"]["pass"]
    assert result["result_hash"] == trace["trace"]["result_hash"]
    assert {key: counts[key] for key in STEP_COUNTS} == {
        key: trace["run"][key] for key in STEP_COUNTS
    }
    assert result[root_field] == trace["run"]["audit_root"]


@pytest.fixture(scope="module")
def workflow_run(tmp_path_factory):
    work = tmp_path_factory.mktemp("seven-workflows")
    (work / "gateway").symlink_to(ROOT / "gateway", target_is_directory=True)
    demo = work / "demo"
    demo.mkdir()
    entrypoint = demo / "run_scenarios.py"
    entrypoint.write_bytes((ROOT / "demo" / entrypoint.name).read_bytes())
    return _run_cli(entrypoint, work, "--write-traces"), demo / "traces"


def _assert_workflow(workflow_run, scenario, *, root_field="audit_root"):
    results, generated = workflow_run
    actual = _read_trace(generated, scenario)
    expected = _read_trace(TRACES, scenario)
    assert actual["seed"] == 42
    _assert_recorded_result(results[scenario], actual["run"], expected, root_field=root_field)


def test_s1_p19_qa_6_w1_recorded_result(workflow_run):
    """S1-P19, QA-6, QA-10. W1 matches the stored verdicts, counts, and audit root."""
    _assert_workflow(workflow_run, "W1")


def test_live_p56_qa_6_w2_recorded_result(workflow_run):
    """LIVE-P56, QA-6. W2 matches the recorded counts, verdicts, and flow audit root."""
    _assert_workflow(workflow_run, "W2", root_field="flow_audit_root")


def test_live_p54_qa_6_w3_recorded_result(workflow_run):
    """LIVE-P54, QA-6. W3 matches the recorded verdicts, counts, and audit root."""
    _assert_workflow(workflow_run, "W3")


@pytest.fixture
def standalone_result(request, tmp_path):
    scenario = request.param
    return _run_cli(ROOT / "demo" / "demo_run.py", tmp_path, "--scenario", scenario)[scenario]


@pytest.mark.parametrize(
    "standalone_result",
    [
        pytest.param("S1", id="S1-P19-S1"),
        pytest.param("S2", id="S2-P15-S2"),
        pytest.param("S3", id="S3-P16-S3"),
        pytest.param("X1", id="LIVE-P54-X1"),
    ],
    indirect=True,
)
def test_qa_6_standalone_recorded_result(standalone_result):
    """QA-6, S1-P19, S2-P15, S3-P16, LIVE-P54. Compare each CLI run with its own trace."""
    trace = _read_trace(TRACES, standalone_result["scenario"])
    _assert_recorded_result(standalone_result, standalone_result, trace)
