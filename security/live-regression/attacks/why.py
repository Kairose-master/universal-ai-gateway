import importlib.util, shutil, subprocess, sys, os, re
from pathlib import Path
s = importlib.util.spec_from_file_location("rm", "/tmp/gw-review11/run_mutants.r11.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm)
M = {m["id"]: m for m in rm.MUTANTS}
tests = {
 "N-E1": ["tests/live/test_live_endorse.py::test_p41_low_session_denied_with_valid_approval"],
 "N-E6": ["tests/live/test_live_endorse.py::test_p10_changed_intent_requires_fresh_approval"],
 "N-E7a": ["tests/live/test_live_endorse.py::test_p10_changed_intent_requires_fresh_approval"],
 "N-E2r7": ["tests/live/test_live_endorse.py::test_p40_other_lane_is_denied_before_quote_validation"],
 "N-M71j": ["tests/live/test_live_endorse.py::test_p34_resolved_payment_precheck_validates_other_arguments"],
 "N-E2": ["tests/live"], "N-E8c": ["tests/live"],
}
src = Path("/tmp/gw-review11/mr7/gateway")
env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWAY_")}; env["DEMO_MODE"] = "1"
for mid, t in tests.items():
    dst = Path(f"/tmp/gw-review11/why/{mid}"); shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".venv", "__pycache__"))
    m = M[mid]; ok = rm._apply(dst, m["file"], m["old"], m["new"], m["n"])
    for f, o, nw, n in m.get("also", []): ok = ok and rm._apply(dst, f, o, nw, n)
    p = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-o", "addopts=", "-q", "--tb=short", *t],
                       cwd=dst, env=env, capture_output=True, text=True)
    lines = [l for l in p.stdout.splitlines() if re.match(r"^(E |>|FAILED|\d+ (passed|failed))", l) or "assert" in l]
    print(f"===== {mid} applied={ok}"); print("\n".join(lines[:14]))
