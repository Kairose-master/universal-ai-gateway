#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf '%s\n' 'usage: deploy/run_local.sh [plaza] [--port PORT]'
}

# builder-ready 줄 다음에 광장 주소 한 줄을 출력한다.
emit_plaza_url() {
    trap - EXIT INT TERM
    local line printed=0 ready_port
    while IFS= read -r line || [[ -n ${line:-} ]]; do
        printf '%s\n' "$line"
        if [[ $printed -eq 0 && $line == builder-ready\ * ]]; then
            printed=1
            ready_port=${line#*port=}
            ready_port=${ready_port%% *}
            printf 'http://127.0.0.1:%s/plaza/\n' "$ready_port"
        fi
    done
}

mode=
port=
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            if [[ $# -eq 1 && -z $mode && -z $port ]]; then
                usage
                exit 0
            fi
            usage
            exit 2
            ;;
        --port)
            if [[ $# -lt 2 || -n $port ]]; then
                usage
                exit 2
            fi
            port=$2
            shift 2
            ;;
        plaza)
            if [[ -n $mode ]]; then
                usage
                exit 2
            fi
            mode=plaza
            shift
            ;;
        *)
            usage
            exit 2
            ;;
    esac
done

if [[ -n $port && $mode != plaza ]]; then
    usage
    exit 2
fi
if [[ -n $port && ( ! $port =~ ^[1-9][0-9]{0,4}$ || $port -gt 65535 ) ]]; then
    usage
    exit 2
fi

python=${PYTHON:-python}
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
work_dir=$(mktemp -d)
child=
reader=
cleanup() {
    if [[ -n $child ]]; then
        kill -TERM "$child" 2>/dev/null || true
        wait "$child" || true
        child=
    fi
    if [[ -n $reader ]]; then
        wait "$reader" || true
        reader=
    fi
    rm -rf -- "$work_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

export GATEWAY_CONNECTION_TOKEN="$work_dir/tokens.json"
export GATEWAY_SQLITE_PATH="$work_dir/gateway.sqlite3"
export GATEWAY_MCP_HTTP_HOST=127.0.0.1 DEMO_MODE=1
export GATEWAY_SCENARIO=${GATEWAY_SCENARIO:-S1}
export BUILDER_SURFACE=${BUILDER_SURFACE-mcp}
unset GATEWAY_OWNER_PUBKEYS GATEWAY_EXTERNAL_TOOLS

if [[ $mode == plaza ]]; then
    export BUILDER_SURFACE=demo
    if [[ -n $port ]]; then
        export BUILDER_PORT=$port
    else
        BUILDER_PORT=$("$python" -B -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
        export BUILDER_PORT
    fi
fi

"$python" -B -c 'import os; from pathlib import Path; from deploy.local_support import write_token_table; write_token_table(Path(os.environ["GATEWAY_CONNECTION_TOKEN"]))'

if [[ $mode == plaza ]]; then
    fifo=$work_dir/stdout.fifo
    mkfifo -- "$fifo"
    "$python" -B -m deploy.builder_app >"$fifo" &
    child=$!
    emit_plaza_url <"$fifo" &
    reader=$!
    status=0
    wait "$child" || status=$?
    child=
    wait "$reader" || true
    reader=
    exit "$status"
fi

"$python" -B -m deploy.builder_app &
child=$!
status=0
wait "$child" || status=$?
child=
exit "$status"
