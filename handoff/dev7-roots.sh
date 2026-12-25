#!/usr/bin/env bash
# q94 루트 8개를 10회씩 재현한다. 인자: 소스 gateway 디렉터리, 출력 디렉터리
set -uo pipefail
SRC="$1"; OUT="$2"; mkdir -p "$OUT"
# 인터프리터: PY 환경 변수, 없으면 이 저장소의 gateway/.venv. 둘 다 없으면 멈춘다.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PY:-$REPO_ROOT/gateway/.venv/bin/python}"
if [ ! -x "$PY" ]; then
  echo "dev7-roots.sh: Python interpreter not found: $PY (create gateway/.venv or set PY=/path/to/python)" >&2
  exit 2
fi
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SRC"
SRC="$(cd "$SRC" && pwd)"; export PYTHONPATH="$SRC"; cd "$SRC"
cat > "$OUT/run_once.py" <<'PY'
import sys, json
from gateway.demo import run
r, _ = run(sys.argv[1], 42)
print(json.dumps({"pass": r["pass"], "audit_root": r["audit_root"], "auto": r["steps_auto"], "held": r["steps_held"]}))
PY
JD="$(mktemp -d)"
$PY scripts/judge_setup.py --out "$JD" >/dev/null
for sc in S1 S2 S3; do
  for i in 0 1 2 3 4 5 6 7 8 9; do
    env -u GATEWAY_SQLITE_PATH -u GATEWAY_SERVER_SECRET DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JD/tokens.json" PYTHONHASHSEED=$i \
      $PY "$OUT/run_once.py" $sc > "$OUT/$sc-$i.json" 2> "$OUT/$sc-$i.err"
  done
  echo "$sc $(sort -u $OUT/$sc-?.json | wc -l) distinct, $(cat $OUT/$sc-?.json | wc -l) runs: $(sort -u $OUT/$sc-?.json | head -1)"
done
for ex in default endorse pay-ext split; do
  for i in 0 1 2 3 4 5 6 7 8 9; do
    D="$(mktemp -d)"
    $PY scripts/judge_setup.py --out "$D" >/dev/null
    PYTHONHASHSEED=$i $PY scripts/live_e2e.py --setup "$D" --example $ex > "$OUT/live-$ex-$i.txt" 2>&1
    echo "exit=$?" >> "$OUT/live-$ex-$i.txt"
    rm -rf "$D"
  done
  echo "LIVE $ex:"
  grep -h "audit_root" $OUT/live-$ex-?.txt | sort | uniq -c
done
