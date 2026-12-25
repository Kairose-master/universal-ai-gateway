#!/usr/bin/env python3
import argparse
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EQUIVALENT = REPO_ROOT / "security" / "live-regression" / "mutants" / "equivalent_mutants.json"
EXACT_STATUSES = ("SURVIVED", "NOT_APPLIED", "ERROR(collect)", "UNDETECTED")


def load_ids(runner):
    spec = importlib.util.spec_from_file_location("ci_mutants_runner", runner)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load runner: {runner}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    ids = [mutant["id"] for mutant in module.MUTANTS]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Runner must define unique mutant IDs")
    return ids


def run_shards(args, ids):
    pending_signal = None

    def request_stop(signum, _frame):
        nonlocal pending_signal
        pending_signal = signum

    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, request_stop)

    processes = {}
    results = {}
    shard_count = min(args.shards, len(ids))
    try:
        for index in range(shard_count):
            if pending_signal is not None:
                break
            shard_ids = ids[index::shard_count]
            work = args.work / f"shard-{index + 1}"
            try:
                (work / "mutants.json").unlink(missing_ok=True)
                with work.with_suffix(".log").open("w", encoding="utf-8") as log:
                    processes[work] = (subprocess.Popen(
                        [args.python, str(args.runner), "--src", str(args.src),
                         "--work", str(work), "--python", args.python,
                         "--only", ",".join(shard_ids)],
                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                    ), shard_ids)
            except OSError as exc:
                print(f"{work.name}: {exc}", file=sys.stderr)

        for work, (process, shard_ids) in processes.items():
            while pending_signal is None:
                try:
                    code = process.wait(timeout=0.2)
                    break
                except subprocess.TimeoutExpired:
                    continue
            if pending_signal is not None:
                break
            try:
                if code != 0:
                    raise ValueError(f"runner exited {code}")
                rows = json.loads((work / "mutants.json").read_text(encoding="utf-8"))
                if not isinstance(rows, list) or any(
                    not isinstance(row, dict) or not isinstance(row.get("id"), str)
                    or not isinstance(row.get("status"), str) for row in rows
                ):
                    raise ValueError("invalid mutant rows")
                if sorted(row["id"] for row in rows) != sorted(shard_ids):
                    raise ValueError("mutant IDs do not match shard")
                results.update((row["id"], row) for row in rows)
            except (OSError, ValueError) as exc:
                print(f"{work.name}: {exc}", file=sys.stderr)
    finally:
        if pending_signal is not None:
            for process, _ in processes.values():
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            for process, _ in processes.values():
                process.wait()

    return results, pending_signal


def load_equivalent(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load equivalent mutants: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Equivalent mutants file must be an object: {path}")
    for mutant_id, entry in data.items():
        if not isinstance(mutant_id, str) or not mutant_id:
            raise ValueError("Equivalent mutant id must be a non-empty string")
        if not isinstance(entry, dict):
            raise ValueError(f"Equivalent entry must be an object: {mutant_id}")
        if not isinstance(entry.get("basis"), str) or not entry.get("basis"):
            raise ValueError(f"Equivalent entry basis must be a string: {mutant_id}")
        if not isinstance(entry.get("accepted_by"), str) or not entry.get("accepted_by"):
            raise ValueError(f"Equivalent entry accepted_by must be a string: {mutant_id}")
        recheck = entry.get("recheck_if")
        if not isinstance(recheck, list) or any(not isinstance(item, str) or not item for item in recheck):
            raise ValueError(f"Equivalent entry recheck_if must be a list of strings: {mutant_id}")
    return data


def summarize(rows, equivalent, min_killed, pending_signal):
    killed = [row["id"] for row in rows if row["status"].startswith("KILLED")]
    survived = [row["id"] for row in rows if row["status"] == "SURVIVED"]
    not_applied = [row["id"] for row in rows if row["status"] == "NOT_APPLIED"]
    error_collect = [row["id"] for row in rows if row["status"] == "ERROR(collect)"]
    undetected = [row["id"] for row in rows if row["status"] == "UNDETECTED"]
    other = [
        row for row in rows
        if not row["status"].startswith("KILLED") and row["status"] not in EXACT_STATUSES
    ]
    equivalent_survived = [mutant_id for mutant_id in survived if mutant_id in equivalent]
    survived_outside = [mutant_id for mutant_id in survived if mutant_id not in equivalent]
    equivalent_killed = [mutant_id for mutant_id in killed if mutant_id in equivalent]
    print(
        f"MUTANTS killed={len(killed)} total={len(rows)} not_applied={len(not_applied)} "
        f"survived={','.join(survived)} error_collect={len(error_collect)} "
        f"equivalent_survived={','.join(equivalent_survived)} "
        f"equivalent_killed={','.join(equivalent_killed)} min_killed={min_killed}"
    )
    if undetected:
        print(f"Undetected mutants: {len(undetected)}", file=sys.stderr)
        sys.stderr.flush()
    if pending_signal is not None:
        code = 128 + pending_signal
        print(f"exit {code}: interrupted signal={pending_signal}")
        return code
    reasons = []
    if survived_outside:
        reasons.append("survived_outside=" + ",".join(survived_outside))
    if error_collect:
        reasons.append(f"error_collect={len(error_collect)}")
    if not_applied:
        reasons.append(f"not_applied={len(not_applied)}")
    if undetected:
        reasons.append(f"undetected={len(undetected)}")
    if other:
        reasons.append("other=" + ",".join(f"{row['id']}:{row['status']}" for row in other))
    if len(killed) < min_killed:
        reasons.append(f"killed_below_min={len(killed)}/{min_killed}")
    if reasons:
        print("exit 1: fail " + ", ".join(reasons))
        return 1
    print(f"exit 0: pass killed={len(killed)} min_killed={min_killed} disallowed=0")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Run mutation checks in up to four shards.")
    parser.add_argument("--runner", required=True, type=Path)
    parser.add_argument("--src", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--shards", type=int, choices=range(1, 5), default=4)
    parser.add_argument("--min-killed", type=int, default=None)
    parser.add_argument("--equivalent", type=Path, default=DEFAULT_EQUIVALENT)
    args = parser.parse_args()
    if args.min_killed is not None and args.min_killed < 0:
        parser.error("--min-killed must be nonnegative")

    try:
        args.runner = args.runner.resolve()
        args.equivalent = args.equivalent.resolve()
        equivalent = load_equivalent(args.equivalent)
        args.work.mkdir(parents=True, exist_ok=True)
        report = args.work / "mutants.json"
        report.unlink(missing_ok=True)
        ids = load_ids(args.runner)
        # 기본 문턱은 전체 변이 수 − 동등 목록 수이다.
        listed = sum(mutant_id in equivalent for mutant_id in ids)
        min_killed = len(ids) - listed if args.min_killed is None else args.min_killed
        results, pending_signal = run_shards(args, ids)
        rows = [results.get(mid, {"id": mid, "status": "UNDETECTED"}) for mid in ids]
        report.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"Mutants: {exc}", file=sys.stderr)
        sys.stderr.flush()
        print("exit 1: fail load_failed")
        return 1

    return summarize(rows, equivalent, min_killed, pending_signal)


if __name__ == "__main__":
    sys.exit(main())
