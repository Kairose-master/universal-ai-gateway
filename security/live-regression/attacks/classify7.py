import importlib.util, shutil, subprocess, os, sys, re, json
from pathlib import Path
spec = importlib.util.spec_from_file_location("rm", "/workspace/kakao-gateway/security/live-regression/mutants/run_mutants.py")
rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
src = Path("/tmp/gw-review10/r7/gateway"); work = Path("/tmp/gw-review10/mut-cls7"); work.mkdir(exist_ok=True)
ids = sys.argv[1:]
atk = Path("/workspace/kakao-gateway/security/live-regression/attacks")
out = {}
for m in rm.MUTANTS:
    if m["id"] not in ids: continue
    dst = work / m["id"]
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".venv", "__pycache__"))
    ok = rm._apply(dst, m["file"], m["old"], m["new"], m["n"])
    for f, o, nw, n in m.get("also", []): ok = ok and rm._apply(dst, f, o, nw, n)
    for f in ("test_attacks11.py", "test_attacks10.py", "test_attacks9.py", "test_attacks8.py"): shutil.copy(atk / f, dst / "tests/live" / f)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWAY_") and k != "DEMO_MODE"}
    env.update(DEMO_MODE="1", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run(["/workspace/kakao-gateway/gateway/.venv/bin/python", "-m", "pytest", "-p", "no:cacheprovider",
                        "-o", "addopts=", "-q", "--tb=no", "-rf", "tests/live/test_attacks11.py", "tests/live/test_attacks10.py", "tests/live/test_attacks9.py", "tests/live/test_attacks8.py"],
                       cwd=dst, env=env, capture_output=True, text=True)
    failed = sorted(set(re.findall(r"^FAILED (\S+)", p.stdout, re.M)))
    out[m["id"]] = {"applied": ok, "tail": p.stdout.strip().splitlines()[-1], "failed": failed}
    print(m["id"], ok, out[m["id"]]["tail"]); [print("   ", f) for f in failed]
    shutil.rmtree(dst)
json.dump(out, open("/tmp/gw-review10/classify7.json", "w"), ensure_ascii=False, indent=1)
