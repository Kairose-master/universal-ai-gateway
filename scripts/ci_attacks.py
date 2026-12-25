#!/usr/bin/env python3
"""Run the live regression attack tests and record a deterministic result file.

The result file (gateway/docs/live-regression-attacks.json) is read by
gateway/scripts/metrics.py through gateway/scripts/metrics_attacks.py.
The file holds counts, file hashes and the excluded files. It holds no times,
paths, process ids or host names, so a rerun with the same inputs gives the same bytes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "security/live-regression/attacks"
C4 = "test_attacks_c4.py"
C4_MODULE = ROOT / "gateway/tests/live/test_c4_session_split.py"
HELPERS = ("classify7.py", "why.py")
COUNTS = ("passed", "xfail_strict", "xpass", "failed", "errors", "skipped")
C4_REASON = "imports c4 session-split modules that are not in this branch (test_c4_session_split)"


def selected():
    included, excluded = [], []
    for path in sorted(SOURCE.glob("test_attacks*.py")):
        if path.name == C4 and not C4_MODULE.is_file():
            excluded.append({"file": path.name, "reason": C4_REASON})
        elif ".pre-" in path.name:
            excluded.append({"file": path.name, "reason": "superseded pre-fix snapshot"})
        else:
            included.append(path)
    probe = SOURCE / "test_probe_e2r7.py"
    if probe.is_file():
        excluded.append({"file": probe.name, "reason": "probe script outside the test_attacks* set"})
    return included, sorted(excluded, key=lambda entry: entry["file"])


def netns_available():
    if shutil.which("unshare") is None:
        return False
    return subprocess.run(["unshare", "-n", "-U", "--map-current-user", "true"],
                          capture_output=True).returncode == 0


def classify(case):
    for child in case:
        kind = child.tag
        if kind == "skipped":
            if child.get("type") == "pytest.xfail" or "xfail" in (child.get("message") or ""):
                return "xfail_strict"
            return "skipped"
        if kind in ("failure", "error"):
            if "XPASS(strict)" in (child.get("message") or "") + (child.text or ""):
                return "xpass"
            return "failed" if kind == "failure" else "errors"
    return "passed"


def parse_junit(path):
    totals = dict.fromkeys(COUNTS, 0)
    per_file = {}
    for case in ET.parse(path).getroot().iter("testcase"):
        name = re.sub(r"^tests\.live\.", "", case.get("classname") or "").split(".")[0] + ".py"
        outcome = classify(case)
        totals[outcome] += 1
        row = per_file.setdefault(name, dict.fromkeys(COUNTS, 0))
        row[outcome] += 1
    totals["collected"] = sum(totals.values())
    return totals, dict(sorted(per_file.items()))


def source_commit():
    result = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def run(args):
    included, excluded = selected()
    if not included:
        print("no attack tests found", file=sys.stderr)
        return None, 2
    work = Path(tempfile.mkdtemp(dir=Path.home(), prefix="ci-attacks-"))
    try:
        gateway = work / "src/gateway"
        shutil.copytree(ROOT / "gateway", gateway, ignore=shutil.ignore_patterns(
            "__pycache__", ".venv", ".pytest_cache", "*.pyc"))
        # test_attacks_ui_sdk.py loads web/chat and sdk relative to the copied tree.
        # test_attacks19.py V-M1 배치는 저장소 루트의 security/와 docs/를 찾는다.
        for extra in ("web", "sdk", "security", "docs"):
            if (ROOT / extra).is_dir():
                shutil.copytree(ROOT / extra, work / "src" / extra, ignore=shutil.ignore_patterns(
                    "__pycache__", ".pytest_cache", "*.pyc", ".venv"))
        live = gateway / "tests/live"
        for path in included:
            shutil.copy2(path, live / path.name)
        for helper in HELPERS:
            if (SOURCE / helper).is_file():
                shutil.copy2(SOURCE / helper, live / helper)
        (work / "home").mkdir()
        (work / "tmp").mkdir()
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(work / "home"),
               "TMPDIR": str(work / "tmp"), "DEMO_MODE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        # In an unprivileged user namespace "/" is owned by the overflow uid, and the
        # external MCP trust check (gateway/external_mcp.py) rejects it. --no-netns runs
        # without the namespace and records "netns": false.
        netns = netns_available() and not args.no_netns
        junit = work / "junit.xml"
        command = [args.python, "-m", "pytest", "-o", "addopts=", "-p", "no:cacheprovider", "-q",
                   "--tb=no", f"--junitxml={junit}"]
        if args.jobs > 1:
            command += ["-n", str(args.jobs)]
        command += [f"tests/live/{path.name}" for path in included]
        if netns:
            command = ["unshare", "-n", "-U", "--map-current-user"] + command
        proc = subprocess.run(command, cwd=gateway, env=env, timeout=3600,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if not junit.is_file():
            print(proc.stdout[-2000:], file=sys.stderr)
            return None, 2
        totals, per_file = parse_junit(junit)
        report = {
            "schema": 1,
            "source": "security/live-regression/attacks",
            "netns": netns,
            "files": {path.name: "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in included},
            "excluded": excluded,
            "totals": dict(sorted(totals.items())),
            "per_file": per_file,
            "source_commit": source_commit(),
        }
        if args.keep:
            print(f"work directory kept: {work}", file=sys.stderr)
        return report, 0
    finally:
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)


def render(report):
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--out", type=Path, default=ROOT / "gateway/docs/live-regression-attacks.json")
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 5))
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--no-netns", action="store_true",
                        help="run without unshare -n even when it is available")
    parser.add_argument("--check", action="store_true",
                        help="compare a new run with the recorded file, write nothing")
    args = parser.parse_args()
    report, code = run(args)
    if report is None:
        return code
    totals = report["totals"]
    print("attacks " + " ".join(f"{key}={totals[key]}" for key in sorted(totals)))
    print("excluded " + ",".join(entry["file"] for entry in report["excluded"]))
    if args.check:
        try:
            old = json.loads(args.out.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print("recorded file missing or invalid", file=sys.stderr)
            return 1
        same = all(old.get(key) == report[key] for key in ("totals", "files", "excluded"))
        print("check " + ("same" if same else "different"))
        return 0 if same else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(report), encoding="utf-8")
    clean = totals["failed"] == totals["errors"] == totals["xpass"] == 0
    return 0 if clean else 1


if __name__ == "__main__":
    sys.exit(main())
