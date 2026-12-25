#!/usr/bin/env bash
# 내 컴퓨터에서 게이트웨이 노드를 띄우고 로그인된 Claude Code·Codex를 mesh.mcp_adapter로 연결한다.
# 사용: scripts/local_mcp_quickstart.sh {setup|up|creds|register|status|down} [옵션]
# macOS(bash 3.2)와 Linux에서 돈다. 외부 서비스와 API 키는 쓰지 않는다.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE="${KG_LOCAL_DIR:-$HOME/.kakao-gateway/local}"
RUN_ID="${KG_RUN_ID:-m1}"
SEED="${KG_SEED:-42}"
PORT_GATEWAY="${KG_PORT_GATEWAY:-9100}"
PORT_SHARED="${KG_PORT_SHARED:-9101}"
PORT_PRIVATE="${KG_PORT_PRIVATE:-9111}"
MCP_NAME_CLAUDE="mesh-memory"
MCP_NAME_CODEX="mesh_memory"
PY="${KG_PYTHON:-}"

usage() {
    cat <<'HELP'
Usage: local_mcp_quickstart.sh COMMAND [options]

Commands:
  setup               gateway/.venv를 만들고 의존성을 설치한다(Python 3.11 이상 필요)
  up                  게이트웨이·공용·개인 노드를 띄운다(기본 포트 9100, 9101, 9111)
  creds               비서 자격 증명 assistant.json을 0600으로 만든다
  register [--apply] [--target claude|codex|all]
                      기본은 dry-run으로 등록 명령과 설정 항목을 출력한다.
                      --apply를 주면 claude mcp add 실행과 ~/.codex/config.toml 추가를 한다.
  status              노드 상태와 자격 증명 파일을 보여 준다
  down                이 스크립트가 띄운 노드만 프로세스 그룹 단위로 내린다

Options (명령 앞이나 뒤에 둔다):
  --dir DIR           상태 디렉터리(기본 ~/.kakao-gateway/local, 환경 변수 KG_LOCAL_DIR)
  --python PATH       사용할 Python(기본 gateway/.venv/bin/python, 없으면 python3)

Environment: KG_LOCAL_DIR KG_PYTHON KG_RUN_ID KG_SEED KG_PORT_GATEWAY KG_PORT_SHARED
             KG_PORT_PRIVATE CODEX_HOME
HELP
}

say() { printf '%s\n' "$*"; }
err() { printf '%s\n' "$*" >&2; }

resolve_python() {
    if [ -z "$PY" ]; then
        if [ -x "$REPO/gateway/.venv/bin/python" ]; then
            PY="$REPO/gateway/.venv/bin/python"
        else
            PY="$(command -v python3 || true)"
        fi
    fi
    if [ -z "$PY" ] || [ ! -x "$PY" ]; then
        err "Python을 찾지 못했다. 'scripts/local_mcp_quickstart.sh setup'을 먼저 실행한다."
        return 1
    fi
}

need_deps() {
    resolve_python || return 1
    if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
        err "Python 3.11 이상이 필요하다: $PY"
        return 1
    fi
    if ! "$PY" -c 'import mcp, cryptography, jsonschema' 2>/dev/null; then
        err "의존성이 없다($PY). 'scripts/local_mcp_quickstart.sh setup'을 먼저 실행한다."
        return 1
    fi
}

node_env() { PYTHONPATH="$REPO/gateway:$REPO" "$@"; }

topo_value() { # topo_value node field
    "$PY" - "$STATE/bundle/topology.json" "$1" "$2" <<'PYEOF'
import json, sys
topo = json.load(open(sys.argv[1]))
print(topo["run_id"] if sys.argv[2] == "run_id" else topo["nodes"][sys.argv[2]][sys.argv[3]])
PYEOF
}

healthz() { # healthz port -> exit 0 when HTTP 200
    "$PY" - "$1" <<'PYEOF'
import sys, urllib.request
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{sys.argv[1]}/healthz", timeout=1) as r:
        sys.exit(0 if r.status == 200 else 1)
except Exception:
    sys.exit(1)
PYEOF
}

port_free() {
    "$PY" - "$1" <<'PYEOF'
import socket, sys
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    s.bind(("127.0.0.1", int(sys.argv[1])))
except OSError:
    sys.exit(1)
finally:
    s.close()
PYEOF
}

proc_cmd() { ps -ww -o command= -p "$1" 2>/dev/null; }
proc_pgid() { ps -o pgid= -p "$1" 2>/dev/null | tr -d ' '; }

owned_leader() { # owned_leader pid -> 살아 있고 mesh.node + 상태 묶음 경로를 가진 프로세스인지
    local cmd
    cmd="$(proc_cmd "$1")"
    case "$cmd" in
        *"mesh.node"*"$STATE/bundle"*) return 0 ;;
    esac
    return 1
}

cmd_setup() {
    local cand v=""
    for cand in python3.13 python3.12 python3.11 python3; do
        if command -v "$cand" >/dev/null 2>&1 \
            && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
            v="$(command -v "$cand")"
            break
        fi
    done
    if [ -z "$v" ]; then
        err "Python 3.11 이상을 찾지 못했다. macOS는 'brew install python@3.12'로 설치한다."
        return 1
    fi
    say "venv 생성: $REPO/gateway/.venv ($v)"
    "$v" -m venv "$REPO/gateway/.venv" || return 1
    "$REPO/gateway/.venv/bin/python" -m pip install --quiet --upgrade pip || return 1
    "$REPO/gateway/.venv/bin/python" -m pip install --quiet -e "$REPO/gateway" || return 1
    say "설치 완료. 다음 단계: scripts/local_mcp_quickstart.sh up"
}

cmd_up() {
    need_deps || return 1
    mkdir -p "$STATE" && chmod 700 "$STATE"
    if [ -f "$STATE/pids" ]; then
        local live=0 role pgid
        while read -r role pgid; do
            [ -n "${pgid:-}" ] && owned_leader "$pgid" && live=1
        done < "$STATE/pids"
        if [ "$live" = 1 ]; then
            err "이미 실행 중이다. 'status'로 확인하거나 'down' 뒤에 다시 'up'을 실행한다."
            return 1
        fi
        rm -f "$STATE/pids"
    fi
    if [ ! -f "$STATE/bundle/topology.json" ]; then
        node_env "$PY" -m mesh.launch init --out "$STATE/bundle" --seed "$SEED" --run-id "$RUN_ID" \
            --port-gateway "$PORT_GATEWAY" --port-shared "$PORT_SHARED" --port-private-a "$PORT_PRIVATE" \
            >/dev/null || { err "묶음 생성에 실패했다."; return 1; }
    fi
    local pg ps pp
    pg="$(topo_value gateway port)"; ps="$(topo_value shared port)"; pp="$(topo_value private-A port)"
    local p
    for p in "$pg" "$ps" "$pp"; do
        if ! port_free "$p"; then
            err "포트 $p 가 사용 중이다. 다른 프로세스를 정리하거나 KG_PORT_* 로 포트를 바꾼다."
            return 1
        fi
    done
    mkdir -p "$STATE/logs"
    : > "$STATE/pids.tmp"
    # 작업 제어를 켜면 백그라운드 작업마다 새 프로세스 그룹이 만들어진다(그룹 번호 = 리더 pid).
    set -m
    local role bundle pid pgid
    for role in "gateway:hub" "shared:hub" "private:machine-A"; do
        bundle="$STATE/bundle/${role#*:}"
        PYTHONPATH="$REPO/gateway:$REPO" nohup "$PY" -m mesh.node --bundle "$bundle" --role "${role%%:*}" \
            >"$STATE/logs/${role%%:*}.log" 2>&1 </dev/null &
        pid=$!
        pgid="$(proc_pgid "$pid")"
        printf '%s %s\n' "${role%%:*}" "${pgid:-$pid}" >> "$STATE/pids.tmp"
    done
    set +m
    mv "$STATE/pids.tmp" "$STATE/pids"
    local i ok=1
    for i in $(seq 1 100); do
        if healthz "$pg" && healthz "$ps" && healthz "$pp"; then ok=0; break; fi
        sleep 0.1
    done
    if [ "$ok" != 0 ]; then
        err "노드가 제시간에 응답하지 않았다. 로그: $STATE/logs"
        cmd_down >/dev/null
        return 1
    fi
    say "노드 기동 완료: 게이트웨이 $pg, 공용 $ps, 개인 $pp (상태: $STATE)"
    say "다음 단계: scripts/local_mcp_quickstart.sh creds"
}

cmd_creds() {
    resolve_python || return 1
    [ -f "$STATE/bundle/machine-A/secrets.json" ] || { err "묶음이 없다. 'up'을 먼저 실행한다."; return 1; }
    "$PY" - "$STATE/bundle/machine-A/secrets.json" "$STATE/assistant.json" <<'PYEOF' || return 1
import json, os, sys
src, dst = sys.argv[1], sys.argv[2]
assistant = json.load(open(src))["assistant"]
data = {k: assistant[k] for k in ("owner", "token", "intent_key")}
tmp = dst + ".tmp"
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as fh:
    json.dump(data, fh)
os.chmod(tmp, 0o600)
os.replace(tmp, dst)
PYEOF
    say "자격 증명 파일: $STATE/assistant.json (권한 0600, 값은 출력하지 않는다)"
    say "다음 단계: scripts/local_mcp_quickstart.sh register --apply"
}

toml_str() { printf '"%s"' "$(printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g')"; }

register_env_pairs() { # KEY=VALUE 줄들
    local runid
    runid="$(topo_value run_id _)"
    printf 'PYTHONPATH=%s\n' "$REPO/gateway:$REPO"
    printf 'MESH_RUN_ID=%s\n' "$runid"
    printf 'MESH_PRIVATE_URL=http://127.0.0.1:%s\n' "$(topo_value private-A port)"
    printf 'MESH_SHARED_URL=http://127.0.0.1:%s\n' "$(topo_value shared port)"
    printf 'MESH_GATEWAY_URL=http://127.0.0.1:%s\n' "$(topo_value gateway port)"
    printf 'MESH_ASSISTANT_KEY_FILE=%s\n' "$STATE/assistant.json"
}

cmd_register() {
    local apply=0 target=all
    while [ $# -gt 0 ]; do
        case "$1" in
            --apply) apply=1 ;;
            --target) target="${2:-}"; shift ;;
            *) err "알 수 없는 옵션: $1"; return 2 ;;
        esac
        shift
    done
    case "$target" in claude|codex|all) ;; *) err "--target은 claude, codex, all 중 하나다."; return 2 ;; esac
    resolve_python || return 1
    [ -f "$STATE/bundle/topology.json" ] || { err "묶음이 없다. 'up'을 먼저 실행한다."; return 1; }
    [ -f "$STATE/assistant.json" ] || { err "assistant.json이 없다. 'creds'를 먼저 실행한다."; return 1; }

    local -a claude_cmd
    claude_cmd=(claude mcp add --transport stdio --scope user "$MCP_NAME_CLAUDE")
    local line
    while IFS= read -r line; do claude_cmd+=(-e "$line"); done < <(register_env_pairs)
    claude_cmd+=(-- "$PY" -m mesh.mcp_adapter)

    local codex_dir="${CODEX_HOME:-$HOME/.codex}" codex_cfg
    codex_cfg="$codex_dir/config.toml"
    local codex_block
    codex_block="[mcp_servers.$MCP_NAME_CODEX]
command = $(toml_str "$PY")
args = [\"-m\", \"mesh.mcp_adapter\"]

[mcp_servers.$MCP_NAME_CODEX.env]"
    local k v
    while IFS= read -r line; do
        k="${line%%=*}"; v="${line#*=}"
        codex_block="$codex_block
$k = $(toml_str "$v")"
    done < <(register_env_pairs)

    if [ "$apply" = 0 ]; then
        say "# dry-run: 아무것도 바꾸지 않는다. 적용하려면 --apply를 붙인다."
        if [ "$target" != codex ]; then
            say "# Claude Code"
            printf '%q ' "${claude_cmd[@]}"; printf '\n'
        fi
        if [ "$target" != claude ]; then
            say "# Codex: $codex_cfg 에 추가할 항목"
            say "$codex_block"
        fi
        return 0
    fi

    local rc=0
    if [ "$target" != codex ]; then
        if ! command -v claude >/dev/null 2>&1; then
            err "claude CLI를 찾지 못해 Claude Code 등록을 건너뛴다."
        elif claude mcp get "$MCP_NAME_CLAUDE" >/dev/null 2>&1; then
            say "Claude Code에 '$MCP_NAME_CLAUDE' 항목이 이미 있어 덮어쓰지 않는다. 바꾸려면 'claude mcp remove $MCP_NAME_CLAUDE' 뒤에 다시 실행한다."
        elif "${claude_cmd[@]}" >/dev/null; then
            say "Claude Code 등록 완료: $MCP_NAME_CLAUDE"
        else
            err "claude mcp add 실행에 실패했다."; rc=1
        fi
    fi
    if [ "$target" != claude ]; then
        if [ -f "$codex_cfg" ] && grep -Eq "^\[mcp_servers\.($MCP_NAME_CODEX|\"$MCP_NAME_CODEX\")(\.env)?\]" "$codex_cfg"; then
            say "Codex 설정에 '$MCP_NAME_CODEX' 항목이 이미 있어 덮어쓰지 않는다: $codex_cfg"
        else
            mkdir -p "$codex_dir"
            if [ -s "$codex_cfg" ]; then printf '\n' >> "$codex_cfg"; fi
            printf '%s\n' "$codex_block" >> "$codex_cfg"
            say "Codex 설정에 추가했다: $codex_cfg"
        fi
    fi
    return $rc
}

cmd_status() {
    resolve_python || return 1
    if [ ! -f "$STATE/bundle/topology.json" ]; then
        say "상태 디렉터리에 묶음이 없다: $STATE (먼저 'up')"
        return 1
    fi
    local bad=0 role pgid port
    for role in gateway shared private; do
        pgid=""
        [ -f "$STATE/pids" ] && pgid="$(awk -v r="$role" '$1 == r {print $2}' "$STATE/pids")"
        case "$role" in private) port="$(topo_value private-A port)" ;; *) port="$(topo_value "$role" port)" ;; esac
        if [ -n "$pgid" ] && owned_leader "$pgid" && healthz "$port"; then
            say "$role  포트 $port  그룹 $pgid  정상"
        else
            say "$role  포트 $port  중지"; bad=1
        fi
    done
    if [ -f "$STATE/assistant.json" ]; then say "assistant.json  있음"; else say "assistant.json  없음"; fi
    return $bad
}

cmd_down() {
    [ -f "$STATE/pids" ] || { say "실행 중인 노드가 없다."; return 0; }
    resolve_python >/dev/null 2>&1
    local role pgid i
    while read -r role pgid; do
        [ -n "${pgid:-}" ] || continue
        if ! owned_leader "$pgid"; then
            say "$role: 이미 멈췄다(그룹 $pgid)."
            continue
        fi
        kill -TERM -- "-$pgid" 2>/dev/null
        for i in $(seq 1 50); do
            kill -0 "$pgid" 2>/dev/null || break
            sleep 0.1
        done
        if kill -0 "$pgid" 2>/dev/null; then
            kill -KILL -- "-$pgid" 2>/dev/null
        fi
        say "$role: 종료(그룹 $pgid)."
    done < "$STATE/pids"
    rm -f "$STATE/pids"
}

main() {
    local cmd="" a
    local -a rest
    rest=()
    while [ $# -gt 0 ]; do
        a="$1"; shift
        case "$a" in
            --dir) STATE="${1:?--dir 값이 필요하다}"; shift ;;
            --python) PY="${1:?--python 값이 필요하다}"; shift ;;
            -h|--help) usage; return 0 ;;
            *) if [ -z "$cmd" ]; then cmd="$a"; else rest+=("$a"); fi ;;
        esac
    done
    case "$STATE" in /*) ;; *) STATE="$PWD/$STATE" ;; esac
    case "$cmd" in
        setup) cmd_setup ;;
        up) cmd_up ;;
        creds) cmd_creds ;;
        register) cmd_register ${rest[@]+"${rest[@]}"} ;;
        status) cmd_status ;;
        down) cmd_down ;;
        "") usage; return 2 ;;
        *) err "알 수 없는 명령: $cmd"; usage >&2; return 2 ;;
    esac
}

main "$@"
