#!/usr/bin/env bash
set +x
set -eo pipefail

if [[ ${1:-} == "--help" && $# -eq 1 ]]; then
    printf '%s
' 'Usage: scripts/plaza_live_ai_smoke.sh [--help]'
    exit 0
fi
if (( $# != 0 )); then
    printf '%s
' 'Usage: scripts/plaza_live_ai_smoke.sh [--help]' >&2
    exit 2
fi

key_present=${OMNIROUTE_API_KEY:-}
if [[ -z ${key_present//[[:space:]]/} ]]; then
    printf '%s\n' '실제 AI 스모크 건너뜀'
    exit 0
fi
unset key_present

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
exec "${PYTHON:-python3}" -m mesh.harness_plaza_live --auto --json
