#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf 'Usage: %s [반복 횟수] [부하 프로세스 수]\n' "$0"
    printf '기본값은 10회와 4개다. 부하 프로세스 수 0은 부하 생성을 생략한다.\n'
}

if (( $# == 1 )) && [[ $1 == --help || $1 == -h ]]; then
    usage
    exit 0
fi

repeats=${1-10}
workers=${2-4}
if (( $# > 2 )) || [[ ! $repeats =~ ^[1-9][0-9]*$ || ! $workers =~ ^(0|[1-9][0-9]*)$ ]]; then
    usage >&2
    exit 2
fi

python_bin=${PYTHON:-/home/box/gate-venv-t/bin/python}
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../gateway"
log_dir=$(mktemp -d "${TMPDIR:-/tmp}/roots-load-repro.XXXXXXXX")
pids=()
cleanup() {
    if (( ${#pids[@]} )); then
        kill -- "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for ((i = 0; i < workers; i++)); do
    yes >/dev/null &
    pids+=("$!")
done

printf '반복 %s회, 부하 %s개, 로그 %s\n' "$repeats" "$workers" "$log_dir"
failures=0
for ((i = 1; i <= repeats; i++)); do
    if PYTEST_ADDOPTS= "$python_bin" -m pytest tests/test_scenario_roots_env_independence.py \
        -q -n 1 --tb=long -vv >"$log_dir/run-$i.log" 2>&1; then
        printf '%s/%s 통과\n' "$i" "$repeats"
    else
        status=$?
        failures=$((failures + 1))
        printf '%s/%s 실패 (종료 %s)\n' "$i" "$repeats" "$status"
    fi
done
printf '실패 %s/%s회, 로그 %s\n' "$failures" "$repeats" "$log_dir"
(( failures == 0 ))
