#!/usr/bin/env bash
# 12/7 첫 릴리스 전 빌더 점검을 로컬에서 순서대로 실행한다.
set -uo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
PYTHON=${REHEARSAL_PYTHON:-/home/box/gate-venv-t/bin/python}
if [[ ! -x "$PYTHON" ]]; then
    PYTHON=$(command -v python3 || true)
fi
API_KEY=rehearsal-1207-local
CHECKS=(
    agent-guide
    open-guide
    hosting-runbook
    git-build-root
    git-build-deploy
    prep-check
    mcp-smoke
    mcp-conformance
    tools-list
    run-mimic
    demo-link-tools
    demo-link-mimic
    demo-link-audit
)
JSON=0
OVERALL=PASS
PIDS=()
WORKDIRS=()
CLEANED=0
RESULT=""
RUNDIR=""

usage() {
    printf '%s\n' \
        'usage: scripts/builder_rehearsal_1207.sh [--json] [--list] [--help]' \
        '12/7 첫 릴리스 전 빌더 점검을 로컬에서 순서대로 실행한다.' \
        '로그인, 배포, 키 등록, 외부 전송은 하지 않는다.' \
        '--list는 점검 이름을 출력한다. --json은 결과를 JSON으로 출력한다.'
}

print_list() {
    local name
    for name in "${CHECKS[@]}"; do
        printf '%s\n' "$name"
    done
}

if [[ $# -gt 1 ]]; then
    printf '%s\n' '지원하지 않는 옵션이다.' >&2
    exit 2
fi
case "${1:-}" in
    --help) usage; exit 0 ;;
    --list) print_list; exit 0 ;;
    --json) JSON=1 ;;
    "") JSON=0 ;;
    *) printf '%s\n' '지원하지 않는 옵션이다.' >&2; exit 2 ;;
esac

if [[ -z "$PYTHON" || ! -x "$PYTHON" ]]; then
    printf '%s\n' 'Python 실행 파일이 필요하다.' >&2
    exit 1
fi
if ! cd -- "$ROOT"; then
    printf '%s\n' '저장소 루트로 이동하지 못했다.' >&2
    exit 1
fi

sanitize() {
    local text="$1" dir
    text=${text//"$ROOT"/[저장소]}
    for dir in "${WORKDIRS[@]}"; do
        text=${text//"$dir"/[작업공간]}
    done
    text=${text//"$API_KEY"/[가림]}
    text=${text//$'\t'/ }
    text=${text//$'\r'/ }
    text=${text//$'\n'/ }
    text=${text//|/ }
    printf '%s' "${text:0:180}"
}

record() {
    local name="$1" status="$2" detail="$3"
    detail=$(sanitize "$detail")
    printf '%s\t%s\t%s\n' "$name" "$status" "$detail" >> "$RESULT"
    if [[ "$status" == FAIL ]]; then
        OVERALL=FAIL
    fi
}

cleanup() {
    local pid dir i alive
    if [[ "$CLEANED" == 1 ]]; then
        return
    fi
    CLEANED=1
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill -TERM "$pid" 2>/dev/null || true
        fi
    done
    for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        alive=0
        for pid in "${PIDS[@]}"; do
            if kill -0 "$pid" 2>/dev/null; then
                alive=1
            fi
        done
        if [[ "$alive" == 0 ]]; then
            break
        fi
        sleep 0.2
    done
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill -KILL "$pid" 2>/dev/null || true
        fi
        wait "$pid" 2>/dev/null || true
    done
    for dir in "${WORKDIRS[@]}"; do
        rm -rf -- "$dir"
    done
}
trap cleanup EXIT INT TERM

RUNDIR=$(mktemp -d "${TMPDIR:-/tmp}/builder-rehearsal-1207.XXXXXX")
WORKDIRS+=("$RUNDIR")
RESULT="$RUNDIR/results.tsv"
: > "$RESULT"

run_checked() {
    local name="$1"
    shift
    local out="$RUNDIR/${name}.out" err="$RUNDIR/${name}.err" code=0 cause warn
    env -i \
        PATH="$PATH" \
        HOME="${HOME:-/tmp}" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        TMPDIR="${TMPDIR:-/tmp}" \
        PYTHONUNBUFFERED=1 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}/gateway:${ROOT}" \
        timeout --kill-after=5 300 "$@" >"$out" 2>"$err" || code=$?
    if [[ "$code" -eq 0 ]]; then
        warn=$(grep -m1 '^WARN ' "$out" || true)
        record "$name" PASS "$warn"
        return
    fi
    if [[ "$code" -eq 124 || "$code" -eq 137 ]]; then
        cause="제한 시간 안에 끝나지 않았다."
    else
        cause=$(grep -m1 '=fail' "$out" || true)
        if [[ -z "$cause" ]]; then
            cause=$(grep -m1 '^FAIL ' "$out" || true)
        fi
        if [[ -z "$cause" ]]; then
            cause=$(grep -v '^$' "$err" | head -n 1 || true)
        fi
        if [[ -z "$cause" ]]; then
            cause=$(grep -v '^$' "$out" | head -n 1 || true)
        fi
        if [[ -z "$cause" ]]; then
            cause="종료 코드 ${code}"
        fi
    fi
    record "$name" FAIL "$cause"
}

free_port() {
    "$PYTHON" -B -c 'import socket
sock = socket.socket()
sock.bind(("127.0.0.1", 0))
print(sock.getsockname()[1])
sock.close()'
}

write_tokens() {
    local workspace="$1"
    env -i \
        PATH="$PATH" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}" \
        REHEARSAL_ROOT="$ROOT" \
        WORKSPACE="$workspace" \
        "$PYTHON" -B - <<'PY'
import os
import sys
from pathlib import Path

sys.path.insert(0, os.environ["REHEARSAL_ROOT"])
from deploy.local_support import write_token_table

write_token_table(Path(os.environ["WORKSPACE"]) / "tokens.json")
PY
}

wait_http() {
    local port="$1" pid="$2" path="$3" expect="$4"
    local i
    for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 \
        21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 \
        41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 \
        61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78 79 80 \
        81 82 83 84 85 86 87 88 89 90 91 92 93 94 95 96 97 98 99 100 \
        101 102 103 104 105 106 107 108 109 110 111 112 113 114 115 116 117 118 119 120; do
        if ! kill -0 "$pid" 2>/dev/null; then
            return 1
        fi
        if "$PYTHON" -B -c 'import sys, http.client
port, path, expect = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.5)
try:
    conn.request("GET", path)
    ok = conn.getresponse().status == expect
except OSError:
    ok = False
finally:
    conn.close()
raise SystemExit(0 if ok else 1)' "$port" "$path" "$expect"; then
            return 0
        fi
        sleep 0.25
    done
    return 1
}

log_cause() {
    local log="$1" line=""
    if [[ -f "$log" ]]; then
        line=$(grep -v '^$' "$log" | tail -n 1 || true)
    fi
    if [[ -z "$line" ]]; then
        line="서버가 준비되지 않았다."
    fi
    printf '%s' "$line"
}

start_builder() {
    local workspace="$1" demo="$2" meta="$3"
    local port pid log demo_tools demo_links
    port=$(free_port) || return 1
    log="$workspace/server.log"
    demo_tools=0
    demo_links=0
    if [[ "$demo" == 1 ]]; then
        demo_tools=1
        demo_links=1
    fi
    env -i \
        PATH="$PATH" \
        HOME="${HOME:-/tmp}" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        TMPDIR="${TMPDIR:-/tmp}" \
        PYTHONUNBUFFERED=1 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}/gateway:${ROOT}" \
        DEMO_MODE=1 \
        BUILDER_SURFACE=mcp \
        BUILDER_PORT="$port" \
        BUILDER_DEMO_TOOLS="$demo_tools" \
        BUILDER_LINK_ROUTES="$demo_links" \
        BUILDER_SESSION_ISOLATION="$((1 - demo_links))" \
        BUILDER_TOOL_NAME_ALIAS=0 \
        GATEWAY_SCENARIO=S1 \
        GATEWAY_MCP_HTTP_HOST=127.0.0.1 \
        GATEWAY_ALLOWED_HOSTS=localhost,127.0.0.1 \
        GATEWAY_CONNECTION_TOKEN="$workspace/tokens.json" \
        GATEWAY_SQLITE_PATH="$workspace/gateway.sqlite3" \
        "$PYTHON" -B -m deploy.builder_app >"$log" 2>&1 &
    pid=$!
    PIDS+=("$pid")
    printf '%s %s\n' "$pid" "$port" > "$meta"
    if wait_http "$port" "$pid" /healthz 200; then
        return 0
    fi
    return 1
}

stop_pid() {
    local pid="$1" i
    if ! kill -0 "$pid" 2>/dev/null; then
        return 0
    fi
    kill -TERM "$pid" 2>/dev/null || true
    for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if ! kill -0 "$pid" 2>/dev/null; then
            wait "$pid" 2>/dev/null || true
            return 0
        fi
        sleep 0.2
    done
    kill -KILL "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
}

list_tools() {
    local port="$1" workspace="$2" demo="$3" out="$4"
    env -i \
        PATH="$PATH" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}/gateway:${ROOT}" \
        "$PYTHON" -B - "$port" "$workspace/tokens.json" "$demo" >"$out" <<'PY'
import asyncio
import json
import sys
from pathlib import Path

port, table_path, demo = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
table = json.loads(Path(table_path).read_text(encoding="utf-8"))
token = table["owner-A"]
demo_names = (
    "plaza_schedule",
    "plaza_share_doc",
    "plaza_pay",
    "plaza_message",
    "approval_link",
    "audit_link",
)

async def names():
    from mcp import ClientSession
    from mcp.client import streamable_http as transport

    url = f"http://127.0.0.1:{port}/mcp"
    async with asyncio.timeout(20):
        async with transport.httpx2.AsyncClient(
            headers={"Authorization": f"Bearer {token}"},
            trust_env=False,
        ) as http_client:
            async with transport.streamable_http_client(url, http_client=http_client) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    listed = await session.list_tools()
                    return sorted(item.name for item in listed.tools)

try:
    found = asyncio.run(names())
except Exception:
    print("도구 목록을 읽지 못했다.")
    raise SystemExit(1)
present = [name for name in demo_names if name in found]
missing = [name for name in demo_names if name not in found]
blob = "\n".join(found)
if token in blob:
    print("도구 목록에 자격 값이 있다.")
    raise SystemExit(1)
if demo:
    ok = not missing and len(found) == 19
else:
    ok = not present and len(found) == 13
print(f"도구 {len(found)} 시연 {len(present)}")
raise SystemExit(0 if ok else 1)
PY
}

audit_route() {
    local port="$1" workspace="$2" out="$3"
    "$PYTHON" -B - "$port" "$workspace/tokens.json" >"$out" <<'PY'
import http.client
import json
import sys
from pathlib import Path

port = int(sys.argv[1])
table = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
token = table["owner-A"].encode("utf-8")
conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
try:
    conn.request("GET", "/link/audit")
    response = conn.getresponse()
    raw = response.read()
    headers = {name.lower(): value for name, value in response.getheaders()}
finally:
    conn.close()
ok = (
    response.status == 200
    and "text/html" in headers.get("content-type", "")
    and headers.get("cache-control") == "no-store"
    and headers.get("x-content-type-options") == "nosniff"
    and token not in raw
    and b"<form" not in raw.lower()
    and b"<script" not in raw.lower()
)
print("GET /link/audit 200" if ok else f"GET /link/audit {response.status}")
raise SystemExit(0 if ok else 1)
PY
}

fail_names() {
    local cause="$1"
    shift
    local name
    for name in "$@"; do
        record "$name" FAIL "$cause"
    done
}

run_phase() {
    local demo="$1"
    shift
    local names=("$@")
    local workspace meta pid port cause out code
    workspace=$(mktemp -d "${TMPDIR:-/tmp}/builder-rehearsal-1207.XXXXXX")
    WORKDIRS+=("$workspace")
    if ! write_tokens "$workspace"; then
        fail_names "토큰 표를 만들지 못했다." "${names[@]}"
        return
    fi
    meta="$workspace/server.meta"
    if ! start_builder "$workspace" "$demo" "$meta"; then
        cause=$(log_cause "$workspace/server.log")
        fail_names "$cause" "${names[@]}"
        if [[ -f "$meta" ]]; then
            pid=$(awk '{print $1}' "$meta")
            stop_pid "$pid"
        fi
        return
    fi
    pid=$(awk '{print $1}' "$meta")
    port=$(awk '{print $2}' "$meta")
    out="$workspace/list.out"
    code=0
    list_tools "$port" "$workspace" "$demo" "$out" || code=$?
    if [[ "$code" -eq 0 ]]; then
        record "${names[0]}" PASS "$(head -n 1 "$out" || true)"
    else
        cause=$(head -n 1 "$out" || true)
        if [[ -z "$cause" ]]; then
            cause="도구 목록 호출에 실패했다."
        fi
        record "${names[0]}" FAIL "$cause"
    fi
    out="$workspace/mimic.out"
    code=0
    mimic_once "$port" "$workspace" "$out" || code=$?
    if [[ "$code" -eq 0 ]]; then
        record "${names[1]}" PASS "$(head -n 1 "$out" || true)"
    else
        cause=$(head -n 1 "$out" || true)
        if [[ -z "$cause" ]]; then
            cause="모사 호출에 실패했다."
        fi
        record "${names[1]}" FAIL "$cause"
    fi
    if [[ "$#" -eq 3 ]]; then
        out="$workspace/audit.out"
        code=0
        audit_route "$port" "$workspace" "$out" || code=$?
        if [[ "$code" -eq 0 ]]; then
            record "${names[2]}" PASS "$(head -n 1 "$out" || true)"
        else
            cause=$(head -n 1 "$out" || true)
            if [[ -z "$cause" ]]; then
                cause="감사 경로 호출에 실패했다."
            fi
            record "${names[2]}" FAIL "$cause"
        fi
    fi
    stop_pid "$pid"
}

wait_post_401() {
    local port="$1" pid="$2"
    local i
    for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 \
        21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 \
        41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 \
        61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78 79 80; do
        if ! kill -0 "$pid" 2>/dev/null; then
            return 1
        fi
        if "$PYTHON" -B -c 'import sys, http.client
port = int(sys.argv[1])
conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.5)
try:
    conn.request("POST", "/agent/v1/run", body=b"")
    ok = conn.getresponse().status == 401
except OSError:
    ok = False
finally:
    conn.close()
raise SystemExit(0 if ok else 1)' "$port"; then
            return 0
        fi
        sleep 0.25
    done
    return 1
}

mimic_once() {
    local mcp_port="$1" workspace="$2" out="$3"
    local mimic_port mimic_pid code=0 cause
    mimic_port=$(free_port) || {
        printf '%s\n' '빈 포트를 찾지 못했다.' >"$out"
        return 1
    }
    env -i \
        PATH="$PATH" \
        HOME="${HOME:-/tmp}" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}/gateway:${ROOT}" \
        PYTHONUNBUFFERED=1 \
        MIMIC_API_KEY="$API_KEY" \
        "$PYTHON" -B - "$workspace/tokens.json" "$mimic_port" "$mcp_port" "$ROOT" \
        >"$workspace/mimic.log" 2>&1 <<'PY' &
import json
import os
import runpy
import sys
from pathlib import Path

token_path, port, mcp_port, root = sys.argv[1:5]
token = json.loads(Path(token_path).read_text(encoding="utf-8"))["owner-A"]
os.environ["MIMIC_MCP_TOKEN"] = token
os.chdir(root)
sys.path.insert(0, str(Path(root) / "scripts"))
sys.path.insert(0, root)
sys.argv = [
    "builder_run_mimic.py",
    "--port",
    port,
    "--mcp-url",
    f"http://127.0.0.1:{mcp_port}/mcp",
]
runpy.run_path(str(Path(root) / "scripts" / "builder_run_mimic.py"), run_name="__main__")
PY
    mimic_pid=$!
    PIDS+=("$mimic_pid")
    if ! wait_post_401 "$mimic_port" "$mimic_pid"; then
        cause=$(log_cause "$workspace/mimic.log")
        printf '%s\n' "$cause" >"$out"
        stop_pid "$mimic_pid"
        return 1
    fi
    env -i \
        PATH="$PATH" \
        LANG=C.UTF-8 \
        LC_ALL=C.UTF-8 \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONPATH="${ROOT}/gateway:${ROOT}" \
        AGENTFLOW_API_KEY="$API_KEY" \
        "$PYTHON" -B scripts/builder_endpoint_call.py \
        --url "http://127.0.0.1:${mimic_port}/agent/v1/run" \
        --input "일정" \
        --timeout 20 \
        --json >"$workspace/mimic-call.out" 2>"$workspace/mimic-call.err" || code=$?
    stop_pid "$mimic_pid"
    if [[ "$code" -ne 0 ]]; then
        cause=$(grep -v '^$' "$workspace/mimic-call.err" | head -n 1 || true)
        if [[ -z "$cause" ]]; then
            cause="모사 호출 종료 코드 ${code}"
        fi
        printf '%s\n' "$cause" >"$out"
        return 1
    fi
    "$PYTHON" -B - "$workspace/mimic-call.out" "$workspace/tokens.json" "$API_KEY" >"$out" <<'PY'
import json
import re
import sys
from pathlib import Path

body = Path(sys.argv[1]).read_text(encoding="utf-8")
table = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
token = table["owner-A"]
key = sys.argv[3]
if token and (token in body or key in body):
    print("응답에 자격 값이 있다.")
    raise SystemExit(1)
try:
    text = json.loads(body)["text"]
except (TypeError, ValueError, KeyError):
    print("응답 JSON을 읽지 못했다.")
    raise SystemExit(1)
matched = re.fullmatch(
    r"gw\.calendar\.read 판정=(allow|deny|pending), 사유=([a-z0-9_]{1,80})(?:, 감사 도구=gw\.calendar\.read)?",
    text,
)
if matched is None or token in text or key in text:
    print("판정 문장이 없다.")
    raise SystemExit(1)
print(f"판정={matched.group(1)} 사유={matched.group(2)}")
PY
}

run_checked agent-guide "$PYTHON" -B scripts/builder_agent_guide_check.py
run_checked open-guide "$PYTHON" -B scripts/builder_open_guide_check.py
run_checked hosting-runbook "$PYTHON" -B scripts/builder_hosting_runbook_check.py
run_checked git-build-root "$PYTHON" -B scripts/builder_git_build_check.py --context root
run_checked git-build-deploy "$PYTHON" -B scripts/builder_git_build_check.py --context deploy
run_checked prep-check "$PYTHON" -B scripts/builder_prep_check.py
run_checked mcp-smoke "$PYTHON" -B scripts/builder_mcp_smoke.py
run_checked mcp-conformance "$PYTHON" -B scripts/mcp_conformance_check.py
run_phase 0 tools-list run-mimic
run_phase 1 demo-link-tools demo-link-mimic demo-link-audit

emit() {
    if [[ "$JSON" == 1 ]]; then
        "$PYTHON" -B - "$RESULT" <<'PY'
import json
import sys

checks = []
overall = "PASS"
for line in open(sys.argv[1], encoding="utf-8"):
    name, status, detail = line.rstrip("\n").split("\t", 2)
    item = {"name": name, "status": status}
    if detail:
        item["detail"] = detail
    if status != "PASS":
        overall = "FAIL"
    checks.append(item)
json.dump({"overall": overall, "checks": checks}, sys.stdout, ensure_ascii=False, separators=(",", ":"))
sys.stdout.write("\n")
PY
        return
    fi
    local name status detail
    while IFS=$'\t' read -r name status detail; do
        if [[ -n "$detail" ]]; then
            printf '%s %s %s\n' "$status" "$name" "$detail"
        else
            printf '%s %s\n' "$status" "$name"
        fi
    done < "$RESULT"
    printf 'OVERALL %s\n' "$OVERALL"
}

emit
if [[ "$OVERALL" == PASS ]]; then
    exit 0
fi
exit 1
