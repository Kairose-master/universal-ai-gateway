"""Read a recorded live regression report.
The allowed count is failed + errors + xpass, the number of attack tests
whose verification expectations failed. Strict xfails are known unresolved
reproductions, signaled by XPASS when fixed.
"""

import hashlib
import json
from pathlib import Path


def measure_attacks(package: Path) -> dict:
    invalid = {"status": "invalid", "allowed": None}
    try:
        report = json.loads(
            (package / "docs/live-regression-attacks.json").read_text(encoding="utf-8")
        )
    except FileNotFoundError:
        return {"status": "not_measured", "allowed": None}
    except (OSError, ValueError):
        return invalid

    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        return invalid

    count_keys = ("passed", "xfail_strict", "xpass", "failed", "errors", "collected")
    try:
        totals = report["totals"]
        counts = {key: totals[key] for key in count_keys}
        files = report["files"]
        excluded = report["excluded"]
        netns = report["netns"]
        if (
            any(type(count) is not int or count < 0 for count in counts.values())
            or not isinstance(files, dict)
            or any(not isinstance(digest, str) for digest in files.values())
            or not isinstance(excluded, list)
            or type(netns) is not bool
        ):
            return invalid
        excluded_files = sorted(entry["file"] for entry in excluded)
        if any(not isinstance(name, str) for name in excluded_files):
            return invalid
    except (KeyError, TypeError):
        return invalid

    source = package.parent / "security/live-regression/attacks"
    status = "recorded_unverified"
    if source.is_dir():
        c4_present = (package / "tests/live/test_c4_session_split.py").is_file()
        current = {
            path.name: path
            for path in source.glob("test_attacks*.py")
            if path.is_file() and ".pre-" not in path.name and (
                path.name != "test_attacks_c4.py" or c4_present
            )
        }
        stale = {"status": "stale", "allowed": None, "recorded": totals}
        try:
            if current.keys() != files.keys() or any(
                "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest() != files[name]
                for name, path in current.items()
            ):
                return stale
        except OSError:
            return stale
        status = "measured"

    return {
        "status": status,
        **counts,
        "allowed": counts["failed"] + counts["errors"] + counts["xpass"],
        "known_open_xfail_strict": counts["xfail_strict"],
        "excluded_files": excluded_files,
        "netns": netns,
        "files": len(files),
    }
