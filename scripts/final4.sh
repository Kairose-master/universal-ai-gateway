#!/bin/bash
# 릴리스 게이트. 저장소 루트 또는 R=/path 로 실행한다.
# pytest(양쪽 TMPDIR), web, sdk, deploy, mesh, web/mesh, ci_attacks, repro, roots, m9 roots,
# gitleaks, P23 expected_tree, git diff --check.
set -u

if [[ $# == 1 && ( $1 == --help || $1 == -h ) ]]; then
  printf '%s\n' 'Usage: bash scripts/final4.sh' \
      'R, PY, LOGDIR 환경 변수로 저장소, Python, 로그 경로를 지정한다.'
  exit 0
fi

R="${R:-$(cd "$(dirname "$0")/.." && pwd)}"
PY="${PY:-$R/gateway/.venv/bin/python}"
if [ ! -x "$PY" ]; then
  echo "final4.sh: Python interpreter not found: $PY (create gateway/.venv or set PY=/path/to/python)" >&2
  exit 2
fi
LOGDIR="${LOGDIR:-/tmp/r13-verify}"
mkdir -p "$LOGDIR" /home/box/tmp-rev
L="$LOGDIR/final4.log"
export HOME=/home/box
log(){ echo "$(date '+%F %T') $*" | tee -a "$L"; }
fail=0
cd "$R" || exit 1
: > "$L"
log "start HEAD=$(git rev-parse --short HEAD) tree=$(git rev-parse HEAD:gateway) R=$R"

run_pytest() {
  local name="$1" dir="$2" extra="${3:-}" logfile="$4"
  local rc
  (cd "$dir" && eval "$extra" $PY -m pytest -o addopts= -p no:cacheprovider -q $5) > "$logfile" 2>&1
  rc=$?
  echo "exit=$rc" >> "$logfile"
  log "$name: $(grep -E 'passed|failed|error' "$logfile" | tail -1) exit=$rc"
  grep -E '^(FAILED|ERROR) ' "$logfile" >> "$L" || true
  if [ "$rc" -ne 0 ]; then fail=1; fi
}

for mode in default tmp; do
  if [ "$mode" = default ]; then export TMPDIR=/home/box/tmp-rev; else export TMPDIR=/tmp; fi
  (cd "$R/gateway" && $PY -m pytest -o addopts= -p no:cacheprovider -m 'not mutation' -q --durations=15 --basetemp=$TMPDIR/bt-e-$mode > "$LOGDIR/e-pt-$mode.log" 2>&1
   echo "exit=$?" >> "$LOGDIR/e-pt-$mode.log")
  log "pytest $mode: $(grep -E 'passed|failed|error' "$LOGDIR/e-pt-$mode.log" | tail -1) | $(tail -1 "$LOGDIR/e-pt-$mode.log")"
  grep -E '^(FAILED|ERROR) ' "$LOGDIR/e-pt-$mode.log" >> "$L" || true
  grep -q '^exit=0$' "$LOGDIR/e-pt-$mode.log" || fail=1
done

export TMPDIR=/home/box/tmp-rev
run_pytest web "$R" "PYTHONPATH=$R/gateway:$R" "$LOGDIR/e-web.log" "web/chat/tests"
run_pytest sdk "$R/sdk" "PYTHONPATH=$R/gateway:$R" "$LOGDIR/e-sdk.log" "tests conformance"
run_pytest deploy "$R" "PYTHONPATH=$R/gateway:$R" "$LOGDIR/e-deploy.log" "deploy/tests"
run_pytest mesh "$R" "PYTHONPATH=$R/gateway:$R" "$LOGDIR/e-mesh.log" "mesh/tests"
run_pytest web-mesh "$R" "PYTHONPATH=$R/gateway:$R" "$LOGDIR/e-webmesh.log" "web/mesh/tests"

TMPDIR=/tmp $PY scripts/ci_attacks.py --python $PY --jobs 1 --no-netns > "$LOGDIR/e-atk.log" 2>&1
atk=$?
log "ci_attacks exit=$atk $(head -1 "$LOGDIR/e-atk.log")"
[ "$atk" -eq 0 ] || fail=1

DEMO_PYTHON=$PY bash demo/repro.sh > "$LOGDIR/e-repro.log" 2>&1
repro=$?
log "repro exit=$repro $(grep -cE '\| 10/10 \|' "$LOGDIR/e-repro.log") scenarios 10/10"
[ "$repro" -eq 0 ] || fail=1

(cd "$R/gateway" && PYTHONPATH=. $PY "$R/scripts/ci_audit_roots.py" > "$LOGDIR/e-roots.log" 2>&1)
roots=$?
log "roots: $(grep -E '^ROOTS ' "$LOGDIR/e-roots.log" | tail -1) exit=$roots"
[ "$roots" -eq 0 ] || fail=1

# M9 광장 시나리오: 같은 시드로 두 번 실행해 감사 루트가 서로 같고 핀과 같은지.
(cd "$R" && "$PY" scripts/ci_scenario_roots.py M9) > "$LOGDIR/e-m9-roots.log" 2>&1
m9=$?
log "m9 roots exit=$m9 $(tail -1 "$LOGDIR/e-m9-roots.log")"
[ "$m9" -eq 0 ] || fail=1

# P23 expected_tree 핀: gateway/ 트리 해시가 워크플로 값과 같은지.
expected="$(grep -Eo 'expected_tree=[[:xdigit:]]+' .github/workflows/live-p23.yml | head -1)"
expected="${expected#expected_tree=}"
actual="$(git rev-parse HEAD:gateway)"
if [ "$actual" = "$expected" ]; then
  log "P23 expected_tree=$actual match"
else
  log "P23 FAIL expected=$expected actual=$actual"
  fail=1
fi

# gitleaks
bin="$(command -v gitleaks || echo /home/box/.local/bin/gitleaks)"
if [ -x "$bin" ] && [ -f gateway/.gitleaks.toml ] && [ -f security/gitleaks-baseline.json ]; then
  $bin git --no-banner --redact --config gateway/.gitleaks.toml --baseline-path security/gitleaks-baseline.json --report-format json --report-path "$LOGDIR/gitleaks-git.json" . > "$LOGDIR/e-gitleaks-git.log" 2>&1
  gl_git=$?
  $bin dir --no-banner --redact --config gateway/.gitleaks.toml --report-format json --report-path "$LOGDIR/gitleaks-dir.json" . > "$LOGDIR/e-gitleaks-dir.log" 2>&1
  gl_dir=$?
  log "gitleaks git exit=$gl_git dir exit=$gl_dir"
  # gitleaks exits 0 when no (new) leaks; 1 when leaks found.
  [ "$gl_git" -eq 0 ] && [ "$gl_dir" -eq 0 ] || fail=1
else
  log "gitleaks SKIP (binary or config missing)"
  fail=1
fi

git diff --check HEAD > "$LOGDIR/e-diffcheck.log" 2>&1
dc=$?
log "git diff --check exit=$dc"
[ "$dc" -eq 0 ] || fail=1

# ci_attacks가 source_commit만 고치면 되돌린다. 그 밖의 변경은 실패.
if ! git diff --quiet -- gateway/docs/live-regression-attacks.json; then
  if git diff -- gateway/docs/live-regression-attacks.json | grep -vE '^(diff |index |--- |\+\+\+ |@@ | |[+-][[:space:]]*"source_commit"|[+-]$)' | grep -q .; then
    log "attacks JSON changed beyond source_commit"
    fail=1
  else
    git checkout -- gateway/docs/live-regression-attacks.json
    log "reverted attacks JSON source_commit rewrite"
  fi
fi

{
  for mode in default tmp; do
    printf '느린 시험 상위 15 (pytest %s)\n' "$mode"
    grep -E '^[[:space:]]*[0-9]+\.[0-9]+s[[:space:]]+(setup|call|teardown)[[:space:]]+' "$LOGDIR/e-pt-$mode.log" || true
  done
} > "$LOGDIR/slow-tests.txt"
cat "$LOGDIR/slow-tests.txt" >> "$L"

log "git status: $(git status --porcelain | tr '\n' ' ')"
if [ "$fail" -eq 0 ]; then
  log "DONE OVERALL=PASS"
  exit 0
fi
log "DONE OVERALL=FAIL"
exit 1
