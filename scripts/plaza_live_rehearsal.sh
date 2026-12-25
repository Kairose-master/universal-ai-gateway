#!/usr/bin/env bash
# 광장 실제 AI 예행 연습. 키 값은 출력하지 않는다.
set +x
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
py="${PYTHON:-python3}"
cd -- "$root"
export PYTHONPATH="${root}/gateway:${root}${PYTHONPATH:+:${PYTHONPATH}}"
export PYTHONDONTWRITEBYTECODE=1

usage() {
    printf '%s\n' \
        'Usage: bash scripts/plaza_live_rehearsal.sh [--list] [--fault MODE] [--real] [--help]' \
        'MODE: none wrong-tool delay http-500 truncated'
}

fault="none"
fault_set=0
real=0
list=0
help=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --list) list=1 ;;
        --help|-h) help=1 ;;
        --real) real=1 ;;
        --fault)
            shift
            fault="${1:-}"
            case "$fault" in
                none|wrong-tool|delay|http-500|truncated) fault_set=1 ;;
                *) usage >&2; exit 2 ;;
            esac
            ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

if [[ "$list" -eq 1 || "$help" -eq 1 ]]; then
    if [[ "$list" -eq 1 && "$help" -eq 1 ]] || [[ "$real" -eq 1 || "$fault_set" -eq 1 ]]; then
        usage >&2
        exit 2
    fi
    if [[ "$help" -eq 1 ]]; then
        usage
        exit 0
    fi
    printf '%s\n' 'faults:' none wrong-tool delay http-500 truncated
    exit 0
fi

blank() {
    local value="${1:-}"
    [[ -z "${value//[[:space:]]/}" ]]
}

if [[ "$real" -eq 1 ]]; then
    if blank "${OMNIROUTE_API_KEY:-}" || blank "${GATEWAY_LLM_BASE_URL:-}" || blank "${GATEWAY_LLM_MODEL:-}"; then
        printf '%s\n' '실제 AI 예행 연습 건너뜀'
        exit 0
    fi
fi

if [[ "$real" -eq 0 ]] && blank "${OMNIROUTE_API_KEY:-}"; then
    OMNIROUTE_API_KEY="$("$py" -c 'import secrets; print(secrets.token_urlsafe(32), end="")')"
    export OMNIROUTE_API_KEY
fi
if [[ "$real" -eq 0 ]] && blank "${GATEWAY_LLM_MODEL:-}"; then
    export GATEWAY_LLM_MODEL="rehearsal-model"
fi

work="$(mktemp -d)"
pids=()

stop_children() {
    local pid n
    if [[ ${#pids[@]} -eq 0 ]]; then
        return 0
    fi
    for pid in "${pids[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill -TERM "$pid" 2>/dev/null || true
            n=0
            while kill -0 "$pid" 2>/dev/null && [[ "$n" -lt 50 ]]; do
                sleep 0.05
                n=$((n + 1))
            done
            if kill -0 "$pid" 2>/dev/null; then
                kill -KILL "$pid" 2>/dev/null || true
            fi
        fi
    done
    pids=()
}

cleanup() {
    stop_children
    rm -rf -- "$work"
}
trap cleanup EXIT INT TERM

wait_ready() {
    local log="$1" pattern="$2" pid="$3" i line
    for i in $(seq 1 200); do
        if [[ -s "$log" ]]; then
            line="$(head -n 1 "$log" || true)"
            if [[ "$line" == $pattern ]]; then
                printf '%s\n' "$line"
                return 0
            fi
        fi
        if ! kill -0 "$pid" 2>/dev/null; then
            return 1
        fi
        sleep 0.05
    done
    return 1
}

child_env() {
    local base_url="$1"
    shift
    exec env -i \
        PATH="$PATH" \
        HOME="${HOME:-/tmp}" \
        LANG="${LANG:-C.UTF-8}" \
        TMPDIR="${TMPDIR:-/tmp}" \
        PYTHONPATH="$PYTHONPATH" \
        PYTHONDONTWRITEBYTECODE=1 \
        DEMO_MODE=1 \
        HARNESS_ALLOWED_HOSTS=127.0.0.1 \
        OMNIROUTE_API_KEY="$OMNIROUTE_API_KEY" \
        GATEWAY_LLM_BASE_URL="$base_url" \
        GATEWAY_LLM_MODEL="$GATEWAY_LLM_MODEL" \
        "$@"
}

if [[ "$real" -eq 0 ]]; then
    fake_log="$work/fake.out"
    child_env "http://127.0.0.1" \
        "$py" -u -B "$root/scripts/fake_openai_server.py" \
        --port 0 --fault "$fault" --delay 1.0 --seed 42 \
        >"$fake_log" 2>"$work/fake.err" &
    pids+=("$!")
    fake_line="$(wait_ready "$fake_log" 'ready 127.0.0.1 *' "${pids[-1]}")" || {
        printf '%s\n' '가짜 서버를 시작하지 못했다.' >&2
        exit 1
    }
    fake_port="${fake_line##* }"
    export GATEWAY_LLM_BASE_URL="http://127.0.0.1:${fake_port}/v1"
    timeout=2
    attempts=1
    recover=0
    if [[ "$fault" == "delay" ]]; then
        timeout=0.2
        recover=3
    fi
    if [[ "$fault" == "http-500" ]]; then
        attempts=2
    fi
    probe_code=0
    "$py" -B "$root/scripts/fake_openai_server.py" \
        --probe-url "$GATEWAY_LLM_BASE_URL" --fault "$fault" \
        --timeout "$timeout" --attempts "$attempts" --recover-timeout "$recover" \
        >"$work/probe.json" || probe_code=$?
else
    printf '%s\n' '{"fault":"real","http":[],"timed_out":false,"recovered_http":null,"json_ok":false,"tool_name":"","error_ko":"가짜 서버를 띄우지 않음","step_ko":"없음","contract_continues":true,"matched":true,"key_hits":0}' \
        >"$work/probe.json"
fi

harness_port="$("$py" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')"
harness_log="$work/harness.out"
child_env "$GATEWAY_LLM_BASE_URL" \
    "$py" -u -B -m web.harness.server --port "$harness_port" \
    >"$harness_log" 2>"$work/harness.err" &
pids+=("$!")
harness_line="$(wait_ready "$harness_log" 'http://127.0.0.1:*/plaza/' "${pids[-1]}")" || {
    printf '%s\n' '하네스 서버를 시작하지 못했다.' >&2
    exit 1
}

"$py" -B "$root/scripts/fake_openai_server.py" \
    --harness-url "http://127.0.0.1:${harness_port}" \
    >"$work/harness.json" || true

stop_children

pin_status="skip"
if [[ "$real" -eq 0 && "$fault_set" -eq 0 ]]; then
    pin_code=0
    "$py" -B "$root/scripts/harness_plaza_pin_check.py" >"$work/pin.out" 2>"$work/pin.err" || pin_code=$?
    cat "$work/pin.out" "$work/pin.err" >"$work/pin.txt"
    if [[ "$pin_code" -eq 0 ]]; then
        pin_status="ok"
    else
        pin_status="fail"
    fi
else
    printf '%s\n' '생략' >"$work/pin.txt"
fi

"$py" -B "$root/scripts/fake_openai_server.py" --report \
    --probe-json "$work/probe.json" \
    --harness-json "$work/harness.json" \
    --pin-status "$pin_status" \
    --pin-file "$work/pin.txt"
