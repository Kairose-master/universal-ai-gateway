"""LIVE-P568. 메시 감사 루트 시험의 실행 제한과 시드 재현성을 확인한다."""

import subprocess

from .test_scenario_roots_env_independence import ENVIRONMENTS, PINS, _run_roots


def test_live_p568_mesh_timeout_and_seed_reproducibility(tmp_path, monkeypatch):
    check_output = subprocess.check_output
    timeouts = []

    def record_timeout(command, *, timeout, **kwargs):
        timeouts.append(timeout)
        return check_output(command, timeout=timeout, **kwargs)

    monkeypatch.setattr(subprocess, "check_output", record_timeout)
    roots = []
    for attempt in (1, 2):
        directory = tmp_path / str(attempt)
        directory.mkdir()
        roots.append(_run_roots("M9", directory, *ENVIRONMENTS["A"], monkeypatch))

    care_directory = tmp_path / "m7"
    care_directory.mkdir()
    assert _run_roots("M7", care_directory, *ENVIRONMENTS["D"], monkeypatch) == PINS["M7"]

    assert timeouts == [120, 120, 120]
    assert roots[0] == roots[1] == PINS["M9"]
