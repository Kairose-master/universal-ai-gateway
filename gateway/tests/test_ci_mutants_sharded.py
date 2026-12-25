"""R-1·R-3 변이 단계의 종료 코드를 스텁 러너로 확인한다."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARDED = ROOT / "scripts" / "ci_mutants_sharded.py"
GATE = ROOT / "scripts" / "ci_gate.sh"
EQUIVALENT = ROOT / "security" / "live-regression" / "mutants" / "equivalent_mutants.json"
VERDICT = ROOT / "handoff" / "security-verdict-r14b.md"
LEGACY_SUMMARY = re.compile(
    r"^MUTANTS killed=([0-9]+) total=([0-9]+) not_applied=([0-9]+) survived=(.*)$"
)
BASIS_PHRASES = (
    "`live.py:530`의 `label.conf`는 보증 분기에서 항상 `L1_TEAM`이다.",
    "근거는 경험치(40회)가 아니라 코드 구조다.",
    "S1 `variable_labels`의 기록자는 `enforce.py:1240` 하나이고 쓰는 라벨의 conf는 코드에 `L1_TEAM`으로 박혀 있다(`live.py:57·384-387`, `enforce.py:1254-1257`).",
    "setattr·dict 갱신·별칭·`__dict__`·`pickle` 우회 없음.",
    "S2 호출자가 참조 키를 얹을 수 없다.",
    "노드 키 고정(`live_plan.py:63·96`)만으로는 부족하고, 호출 키 집합 일치(`live.py:358`)가 `_policy`(`enforce.py:789`, 호출처 하나)보다 먼저 돈다.",
    "이 고리는 개발총괄 근거에 빠져 있었다.",
    "변이 미적용 원본에서 결제 호출에 참조 키 7종을 얹은 탐침이 모두 `args_not_in_plan`이었다.",
    "S3 LOW 변수 라벨이 `EXTERNAL_LOW`가 아니면 보증을 만들지 않는다(`live.py:475`, 기존 `test_p40…[L3-LOW-EXTERNAL]`).",
    "이 동등은 현재 코드에서 도달 불가라는 뜻이다.",
)
# 판정서 원문은 r14b 당시 줄 번호를 유지한다. 동등 목록의 줄 번호는 r15 위치다.
VERDICT_PHRASES = (
    "`live.py:506`의 `label.conf`는 보증 분기에서 항상 `L1_TEAM`이다.",
    "근거는 경험치(40회)가 아니라 코드 구조다.",
    "S1 `variable_labels`의 기록자는 `enforce.py:1296` 하나이고 쓰는 라벨의 conf는 코드에 `L1_TEAM`으로 박혀 있다(`live.py:56·360-363`, `enforce.py:1310-1313`).",
    "setattr·dict 갱신·별칭·`__dict__`·`pickle` 우회 없음.",
    "S2 호출자가 참조 키를 얹을 수 없다.",
    "노드 키 고정(`live_plan.py:63·96`)만으로는 부족하고, 호출 키 집합 일치(`live.py:336`)가 `_policy`(`enforce.py:849`, 호출처 하나)보다 먼저 돈다.",
    "이 고리는 개발총괄 근거에 빠져 있었다.",
    "변이 미적용 원본에서 결제 호출에 참조 키 7종을 얹은 탐침이 모두 `args_not_in_plan`이었다.",
    "S3 LOW 변수 라벨이 `EXTERNAL_LOW`가 아니면 보증을 만들지 않는다(`live.py:451`, 기존 `test_p40…[L3-LOW-EXTERNAL]`).",
    "이 동등은 현재 코드에서 도달 불가라는 뜻이다.",
)
RECHECK_IF = (
    "변수 라벨 기록자 추가",
    "결제 인자 키 확장",
    "호출 키 일치 제거",
    "_policy 호출처 추가",
    "live.py:475 제거",
)
VERDICT_RECHECK_IF = (
    "변수 라벨 기록자 추가",
    "결제 인자 키 확장",
    "호출 키 일치 제거",
    "_policy 호출처 추가",
    "live.py:451 제거",
)


def write_runner(path: Path, statuses: dict[str, str]) -> None:
    mutants = [{"id": mutant_id} for mutant_id in statuses]
    path.write_text(
        f"""import argparse, json
from pathlib import Path
MUTANTS = {mutants!r}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--src")
    parser.add_argument("--work", required=True)
    parser.add_argument("--python")
    parser.add_argument("--only", required=True)
    args = parser.parse_args()
    table = {statuses!r}
    rows = [{{"id": mutant_id, "status": table[mutant_id]}} for mutant_id in args.only.split(",")]
    dest = Path(args.work) / "mutants.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rows), encoding="utf-8")

if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )


def write_equivalent(path: Path, mutant_ids: list[str]) -> None:
    payload = {
        mutant_id: {
            "basis": "구조적 동등",
            "accepted_by": "security-verdict-r14b",
            "recheck_if": ["재검토"],
        }
        for mutant_id in mutant_ids
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def run_case(tmp_path: Path, statuses: dict[str, str], equivalent_ids: list[str], min_killed: int | None = None):
    runner = tmp_path / "runner.py"
    equivalent = tmp_path / "equivalent.json"
    work = tmp_path / "work"
    write_runner(runner, statuses)
    write_equivalent(equivalent, equivalent_ids)
    command = [
        sys.executable,
        str(SHARDED),
        "--runner", str(runner),
        "--src", str(tmp_path),
        "--work", str(work),
        "--shards", "1",
        "--equivalent", str(equivalent),
    ]
    if min_killed is not None:
        command.extend(["--min-killed", str(min_killed)])
    result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    stdout_lines = result.stdout.splitlines()
    summary = next(line for line in stdout_lines if line.startswith("MUTANTS "))
    assert LEGACY_SUMMARY.match(summary)
    assert stdout_lines[-1].startswith("exit ")
    return result, summary, stdout_lines[-1]


def test_r1_all_killed_exits_0(tmp_path):
    """R-1 전부 KILLED이면 종료 코드 0이다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(P0)", "M-B": "KILLED(live)", "M-C": "KILLED(full)"},
        [],
    )
    assert result.returncode == 0
    assert summary.startswith("MUTANTS killed=3 total=3 not_applied=0 survived= ")
    assert "error_collect=0" in summary
    assert re.search(r"equivalent_killed=([^ ]*)", summary).group(1) == ""
    assert "min_killed=3" in summary
    assert exit_line == "exit 0: pass killed=3 min_killed=3 disallowed=0"


def test_r1_survived_outside_equivalent_list_exits_1(tmp_path):
    """R-1 동등 목록 밖 SURVIVED 1건이면 종료 코드 1이다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(live)", "N-OUT": "SURVIVED"},
        [],
        min_killed=1,
    )
    assert result.returncode == 1
    assert "survived=N-OUT " in summary
    assert exit_line == "exit 1: fail survived_outside=N-OUT"


def test_r1_survived_on_equivalent_list_exits_0(tmp_path):
    """R-1 동등 목록 안 SURVIVED이면 종료 코드 0이다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(live)", "N-E8c": "SURVIVED"},
        ["N-E8c"],
    )
    assert result.returncode == 0
    assert "survived=N-E8c " in summary
    assert "equivalent_survived=N-E8c " in summary
    assert exit_line == "exit 0: pass killed=1 min_killed=1 disallowed=0"


def test_r3_error_collect_exits_1(tmp_path):
    """R-3 ERROR(collect) 1건이면 종료 코드 1이고 요약에 error_collect 건수를 적는다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(full)", "N-ERR": "ERROR(collect)"},
        [],
        min_killed=1,
    )
    assert result.returncode == 1
    assert "error_collect=1 " in summary
    assert exit_line == "exit 1: fail error_collect=1"


def test_r1_equivalent_killed_announces_and_exits_0(tmp_path):
    """R-1 동등 목록 안 변이가 KILLED이면 종료 코드 0이고 equivalent_killed를 요약에 적는다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(P0)", "N-E8c": "KILLED(live)"},
        ["N-E8c"],
    )
    assert result.returncode == 0
    assert "equivalent_killed=N-E8c " in summary
    assert exit_line == "exit 0: pass killed=2 min_killed=1 disallowed=0"


def test_r1_not_applied_exits_1(tmp_path):
    """R-1 NOT_APPLIED 1건이면 종료 코드 1이다."""
    result, summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(live)", "N-NA": "NOT_APPLIED"},
        [],
        min_killed=1,
    )
    assert result.returncode == 1
    assert "not_applied=1 " in summary
    assert exit_line == "exit 1: fail not_applied=1"


def test_r1_undetected_exits_1(tmp_path):
    """R-1 UNDETECTED 1건이면 종료 코드 1이다."""
    result, _summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(P0)", "N-MISS": "UNDETECTED"},
        [],
        min_killed=1,
    )
    assert result.returncode == 1
    assert exit_line == "exit 1: fail undetected=1"


def test_r1_killed_below_min_exits_1(tmp_path):
    """R-1 killed가 문턱보다 작으면 종료 코드 1이다."""
    result, _summary, exit_line = run_case(
        tmp_path,
        {"M-A": "KILLED(live)"},
        [],
        min_killed=2,
    )
    assert result.returncode == 1
    assert exit_line == "exit 1: fail killed_below_min=1/2"


def test_r1_equivalent_file_matches_verdict_n_e8c():
    """R-1 동등 목록의 N-E8c 근거는 r15 줄 번호이고, 판정서 원문은 r14b 당시 줄 번호를 유지한다."""
    data = json.loads(EQUIVALENT.read_text(encoding="utf-8"))
    assert list(data) == ["N-E8c"]
    entry = data["N-E8c"]
    assert entry["accepted_by"] == "security-verdict-r14b"
    assert entry["basis"] == " ".join(BASIS_PHRASES)
    assert entry["recheck_if"] == list(RECHECK_IF)
    section = VERDICT.read_text(encoding="utf-8").split("## N-E8c: 수용", 1)[1].split("\n## ", 1)[0]
    for phrase in VERDICT_PHRASES:
        assert phrase in section
    plain = section.replace("`", "")
    for item in VERDICT_RECHECK_IF:
        assert item in plain


def test_r1_ci_gate_mutants_stage_stub_runner_exits_0(tmp_path):
    """R-1 ci_gate.sh 변이 단계는 스텁 러너와 기본 문턱으로 종료 코드 0이다."""
    runner = tmp_path / "runner.py"
    out = tmp_path / "out"
    lock = tmp_path / "mutants.lock"
    write_runner(runner, {"N-E8c": "SURVIVED", "M-A": "KILLED(live)"})
    result = subprocess.run(
        ["bash", str(GATE), "--only", "mutants"],
        cwd=ROOT,
        env={
            "HOME": "/home/box",
            "TMPDIR": "/tmp",
            "DEMO_MODE": "1",
            "PATH": "/usr/bin:/bin",
            "GATE_PYTHON": sys.executable,
            "GATE_MUTANTS_RUNNER": str(runner),
            "GATE_MUTANTS_LOCK": str(lock),
            "GATE_MUTANT_SHARDS": "1",
            "GATE_OUT": str(out),
            "PYTHONDONTWRITEBYTECODE": "1",
            "LANG": "C.UTF-8",
        },
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    log = (out / "mutants.log").read_text(encoding="utf-8")
    summary = next(line for line in log.splitlines() if line.startswith("MUTANTS "))
    assert result.returncode == 0, result.stderr
    assert LEGACY_SUMMARY.match(summary)
    assert summary == (
        "MUTANTS killed=1 total=2 not_applied=0 survived=N-E8c "
        "error_collect=0 equivalent_survived=N-E8c equivalent_killed= min_killed=1"
    )
    assert "exit 0: pass killed=1 min_killed=1 disallowed=0" in log
    assert "OVERALL: PASS" in (out / "summary.txt").read_text(encoding="utf-8")
