"""LIVE-P506. 시드 42의 감사 루트를 네 실행 환경에서 핀과 대조한다."""

import json
import os
import runpy
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
OFFICIAL = runpy.run_path(str(ROOT / "scripts/ci_audit_roots.py"))
EXTENDED = runpy.run_path(str(ROOT / "scripts/ci_scenario_roots.py"))
PINS = json.loads(EXTENDED["PINS"].read_text(encoding="utf-8"))
RUN_NAMES = (*OFFICIAL["EXPECTED"], *EXTENDED["RUN_NAMES"])

# 메시 런은 여러 노드 기동, 순차 도구 호출, 노드 종료를 한 자식에서 수행한다.
MESH_RUN_NAMES = EXTENDED["MESH_RUNS"].keys() | EXTENDED["MESH_VARIANTS"].keys()
MESH_TIMEOUT = 120
DEFAULT_TIMEOUT = 25

# 제외한 런의 이름과 실측 초를 기록한다.
SLOW = {}
# 불일치가 확인된 (런 이름, 조합)과 결함 사유를 기록한다.
XFAIL_STRICT = {}
ENVIRONMENTS = {
    "A": ("0", "Asia/Seoul", "C"),
    "B": ("12345", "UTC", "C"),
    "C": ("0", "UTC", "C.UTF-8"),
    "D": ("12345", "Asia/Seoul", "C.UTF-8"),
}


def _run_roots(name, directory, hash_seed, timezone, locale, monkeypatch):
    env = dict(os.environ, DEMO_MODE="1", PYTHONHASHSEED=hash_seed, TZ=timezone, LC_ALL=locale)
    for key in ("GATEWAY_SERVER_SECRET", "GATEWAY_SQLITE_PATH"):
        env.pop(key, None)

    timeout = MESH_TIMEOUT if name in MESH_RUN_NAMES else DEFAULT_TIMEOUT

    def check_output(command, *, cwd, encoding):
        # CI 실행 모듈의 검색 경로를 유지하고 작업 디렉터리를 바꾼다.
        return subprocess.check_output(
            command, cwd=directory, encoding=encoding,
            timeout=timeout,
            env=dict(env, PYTHONPATH=str(cwd)),
        )

    if name in OFFICIAL["EXPECTED"]:
        document = json.loads(check_output(
            [sys.executable, "-B", "-c", OFFICIAL["RUN_ONE"], name],
            cwd=ROOT / "gateway", encoding="utf-8",
        ))
        assert document["pass"] is True
        return {"gateway": document["audit_root"]}

    run_roots = EXTENDED["run_roots"]
    with monkeypatch.context() as patch:
        patch.setitem(run_roots.__globals__, "subprocess", SimpleNamespace(check_output=check_output))
        return run_roots(name)


def _case(name, combination):
    reason = XFAIL_STRICT.get((name, combination))
    marks = () if reason is None else pytest.mark.xfail(
        strict=True, raises=AssertionError, reason=reason,
    )
    return pytest.param(name, combination, id=f"{name}-{combination}", marks=marks)


@pytest.mark.parametrize(
    ("name", "combination"),
    [
        _case(name, combination)
        for name in RUN_NAMES if name not in SLOW
        for combination in ENVIRONMENTS
    ],
)
def test_live_p506_scenario_roots_env_independence(name, combination, tmp_path, monkeypatch):
    hash_seed, timezone, locale = ENVIRONMENTS[combination]
    actual = _run_roots(name, tmp_path, hash_seed, timezone, locale, monkeypatch)
    expected = {"gateway": OFFICIAL["EXPECTED"][name][0]} if name in OFFICIAL["EXPECTED"] else PINS[name]
    assert actual == expected
