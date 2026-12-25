#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf 'Usage: %s [반복 횟수] [부하 프로세스 수]\n' "$0"
    printf '기본값은 주인 수별 5회와 부하 0개다.\n'
}

if (( $# == 1 )) && [[ $1 == --help || $1 == -h ]]; then
    usage
    exit 0
fi

repeats=${1-5}
workers=${2-0}
if (( $# > 2 )) || [[ ! $repeats =~ ^[1-9][0-9]*$ || ! $workers =~ ^(0|[1-9][0-9]*)$ ]]; then
    usage >&2
    exit 2
fi

default_python=python3
if [[ -x /home/box/gate-venv-t/bin/python ]]; then
    default_python=/home/box/gate-venv-t/bin/python
fi
python_bin=${PYTHON:-$default_python}
case "$python_bin" in /*) ;; */*) python_bin="$PWD/$python_bin" ;; esac
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
workdir=$(mktemp -d)
mkdir -- "$workdir/results"
pids=()
cleanup() {
    if (( ${#pids[@]} )); then
        kill -- "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi
    rm -rf -- "$workdir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for ((worker = 0; worker < workers; worker++)); do
    "$python_bin" -c 'from hashlib import pbkdf2_hmac
while True:
    pbkdf2_hmac("sha256", b"harness", b"plaza", 100000)' &
    pids+=("$!")
done

printf '주인\t회차\t해시\t초\n'
failed=0
for owners in 3 2; do
    expected=
    matches=1
    for ((run = 1; run <= repeats; run++)); do
        result="$workdir/results/owners$owners-$run.json"
        start=$EPOCHREALTIME
        status=0
        timeout --signal=INT --kill-after=5s 90s "$python_bin" -m mesh.harness_plaza \
            --dir "$workdir/owners$owners-$run" --seed 42 --owners "$owners" --auto --json \
            >"$result" || status=$?
        stop=$EPOCHREALTIME
        if (( status == 0 )) && row=$("$python_bin" - "$result" "$start" "$stop" <<'PY'
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

document = json.loads(Path(sys.argv[1]).read_bytes())
canonical = json.dumps(document, ensure_ascii=False, sort_keys=True).encode("utf-8")
elapsed = Decimal(sys.argv[3]) - Decimal(sys.argv[2])
print(f"sha256:{hashlib.sha256(canonical).hexdigest()}\t{elapsed:.3f}")
PY
        ); then
            printf '%s\t%s\t%s\n' "$owners" "$run" "$row"
            hash=${row%%$'\t'*}
            expected=${expected:-$hash}
            if [[ $hash != "$expected" ]]; then
                matches=0
            fi
        else
            printf '주인 %s, 회차 %s 실행 또는 해시 계산 실패 (CLI 종료 %s)\n' "$owners" "$run" "$status" >&2
            matches=0
        fi
    done
    if (( matches )); then
        printf '주인 %s 일치\n' "$owners"
    else
        printf '주인 %s 불일치\n' "$owners"
        failed=1
    fi
done
if (( failed == 0 )); then
    printf '일치\n'
else
    diagnostics=$(mktemp -d "${TMPDIR:-/tmp}/harness-plaza-results.XXXXXXXX")
    mv -- "$workdir/results" "$diagnostics/"
    printf '공개 결과 JSON %s/results\n' "$diagnostics" >&2
    printf '불일치\n'
fi
exit "$failed"
