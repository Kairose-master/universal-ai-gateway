#!/usr/bin/env bash
# CPython 3.13 빌더 이미지 또는 게이트 환경을 재현한다.
set -euo pipefail

usage() {
    printf 'Usage: %s {image|gate} 대상_디렉터리\n' "$0"
}

if [[ $# == 1 && ( $1 == --help || $1 == -h ) ]]; then
    usage
    exit 0
fi
if [[ $# != 2 || ( $1 != image && $1 != gate ) ]]; then
    usage >&2
    exit 2
fi

mode=$1
target=$2
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
gateway_path="$root/gateway"

# mkdir가 기존 디렉터리와 심볼릭 링크를 거부한다.
mkdir -- "$target"
target=$(cd -- "$target" && pwd)
/usr/bin/python3.13 -m venv "$target"
pip=("$target/bin/python" -m pip)
if [[ $mode == image ]]; then
    "${pip[@]}" install --no-cache-dir --no-compile --no-deps --require-hashes -r "$root/deploy/requirements.lock"
else
    PIP_CONSTRAINT="$root/constraints-gateway.txt" "${pip[@]}" install -e "${gateway_path}[dev]" pytest-xdist
fi
"${pip[@]}" check
