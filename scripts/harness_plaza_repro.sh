#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf '%s\n' \
        'Usage: harness_plaza_repro.sh [--help]' \
        'mesh.harness_plaza --auto --json을 임시 디렉터리 두 곳에서 실행하고 JSON을 비교한다.'
}

if [[ "${1:-}" == "--help" ]]; then
    usage
    exit 0
fi
if [[ $# -ne 0 ]]; then
    usage >&2
    exit 2
fi

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${root}/gateway:${root}${PYTHONPATH:+:${PYTHONPATH}}"
py="${PYTHON:-python3}"

work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
dir_a="${work}/a"
dir_b="${work}/b"
out_a="${work}/a.json"
out_b="${work}/b.json"
mkdir -p -- "$dir_a" "$dir_b"

run_plaza() {
    local dir="$1"
    local out="$2"
    local status=0
    if [[ -n "${HARNESS_PLAZA_CMD:-}" ]]; then
        if [[ ! -f "${HARNESS_PLAZA_CMD}" ]]; then
            printf '%s\n' '주입한 모의 실행 파일이 없다.' >&2
            return 2
        fi
        (
            cd -- "$dir"
            "${HARNESS_PLAZA_CMD}" --dir "$dir" --auto --json
        ) >"$out" || status=$?
        return "$status"
    fi
    if ! "$py" -c 'import importlib; importlib.import_module("mesh.harness_plaza")' >/dev/null 2>&1; then
        printf '%s\n' 'mesh.harness_plaza 모듈을 불러오지 못한다.' >&2
        return 2
    fi
    (
        cd -- "$dir"
        "$py" -m mesh.harness_plaza --dir "$dir" --auto --json
    ) >"$out" || status=$?
    return "$status"
}

status=0
run_plaza "$dir_a" "$out_a" || status=$?
if [[ "$status" -eq 2 ]]; then
    exit 2
fi
if [[ "$status" -ne 0 ]]; then
    exit 1
fi
status=0
run_plaza "$dir_b" "$out_b" || status=$?
if [[ "$status" -eq 2 ]]; then
    exit 2
fi
if [[ "$status" -ne 0 ]]; then
    exit 1
fi
if cmp -s "$out_a" "$out_b"; then
    printf '%s\n' 'harness-plaza repro OK'
    exit 0
fi
exit 1
