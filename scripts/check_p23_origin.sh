#!/usr/bin/env bash
set -eu

if [[ "${1:-}" == --help || "${1:-}" == -h ]]; then
    echo 'Usage: check_p23_origin.sh [--help]'
    echo 'origin이 https://github.com/Kairose-master/universal-ai-gateway 또는 kakao-ai-gateway(.git 포함)인지 확인한다.'
    exit 0
fi

origin=$(git remote get-url origin) || {
    echo "LIVE-P23 requires a configured origin" >&2
    exit 1
}
case "${origin%.git}" in
    https://github.com/Kairose-master/universal-ai-gateway|https://github.com/Kairose-master/kakao-ai-gateway)
        ;;
    *)
        echo "LIVE-P23 requires the HTTPS origin for Kairose-master/universal-ai-gateway or Kairose-master/kakao-ai-gateway" >&2
        exit 1
        ;;
esac
