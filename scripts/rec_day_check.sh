#!/usr/bin/env bash
# 녹화 당일 아침 준비 점검. 출력에 시각을 넣지 않는다.
# 임시 묶음은 점검 뒤에 지우고, 그 경로와 내용은 출력하지 않는다.
set -uo pipefail

export PYTHONDONTWRITEBYTECODE=1
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

usage() {
    printf '%s\n' \
        'Usage: rec_day_check.sh [--json] [--help] [--root PATH] [--ports START-END]' \
        '녹화 당일 아침에 파이썬, 19000번대 포트, 메시 사전 점검, 엔드포인트 점검, 작업 트리를 확인한다.'
}

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd -- "$script_dir/.." && pwd)
git_root=$repo
json=0
port_start=19000
port_end=19999

while (( $# )); do
    case "$1" in
        --help) usage; exit 0 ;;
        --json) json=1 ;;
        --root)
            if (( $# < 2 )) || [[ -z "${2:-}" || "$2" == --* ]]; then
                printf '%s\n' '--root에 경로가 필요하다.' >&2
                exit 1
            fi
            git_root=$2
            shift
            ;;
        --ports)
            if (( $# < 2 )) || [[ ! "${2:-}" =~ ^([0-9]+)-([0-9]+)$ ]]; then
                printf '%s\n' '--ports는 시작-끝 형식이다.' >&2
                exit 1
            fi
            port_start=$((10#${BASH_REMATCH[1]}))
            port_end=$((10#${BASH_REMATCH[2]}))
            if (( port_start < 1 || port_end > 65535 || port_start > port_end )); then
                printf '%s\n' '--ports 범위는 1부터 65535까지다.' >&2
                exit 1
            fi
            shift
            ;;
        *)
            printf '%s\n' "지원하지 않는 옵션 $1" >&2
            exit 1
            ;;
    esac
    shift
done

if [[ -n "${PY:-}" ]]; then
    py=$PY
elif [[ -x /home/box/gate-venv-t/bin/python ]]; then
    py=/home/box/gate-venv-t/bin/python
elif command -v python3 >/dev/null 2>&1; then
    py=$(command -v python3)
else
    py=
fi

export PYTHONPATH="${repo}/gateway:${repo}${PYTHONPATH:+:${PYTHONPATH}}"

names=()
verdicts=()
actions=()
record() {
    names+=("$1")
    verdicts+=("$2")
    actions+=("$3")
}

check_python() {
    if [[ -z "$py" ]]; then
        record python FAIL "파이썬 3.11 이상을 설치한 뒤 다시 실행한다."
        return
    fi
    local output
    if output=$(cd -- "$repo" && "$py" -c '
import importlib
import sys
from pathlib import Path

modules = (
    "mesh.launch",
    "mesh.run_demo",
    "mesh.verify_audit",
    "mesh.m9_nodes",
    "mesh.scenarios.a2_decision",
    "mesh.scenarios.a4_protect",
    "mesh.scenarios.b4_care",
    "mesh.scenarios.m9_plaza",
    "deploy.endpoint_check",
    "httpx",
)
files = (
    "web/chat/server.py",
    "web/mesh/server.py",
    "web/x402view/server.py",
    "gateway/scripts/scenario_b3_copurchase.py",
    "scripts/ci_scenario_roots.py",
    "deploy/endpoint_check.py",
)
if sys.version_info < (3, 11):
    print("version")
    raise SystemExit(1)
missing_modules = []
for name in modules:
    try:
        importlib.import_module(name)
    except Exception:
        missing_modules.append(name)
missing_files = [path for path in files if not Path(path).is_file()]
if missing_modules or missing_files:
    parts = []
    if missing_modules:
        parts.append("모듈 " + ", ".join(missing_modules))
    if missing_files:
        parts.append("파일 " + ", ".join(missing_files))
    print("; ".join(parts))
    raise SystemExit(1)
'); then
        record python PASS ""
    elif [[ "$output" == version ]]; then
        record python FAIL "파이썬 3.11 이상으로 다시 실행한다."
    elif [[ -n "$output" ]]; then
        record python FAIL "${output} 준비를 마친 뒤 다시 실행한다."
    else
        record python FAIL "파이썬 3.11 이상에서 필수 모듈을 불러온 뒤 다시 실행한다."
    fi
}

check_ports() {
    if [[ -z "$py" ]]; then
        record ports-19000 FAIL "파이썬으로 19000번대 포트를 확인한 뒤 다시 실행한다."
        return
    fi
    local busy
    if ! busy=$("$py" -c '
import socket
import sys

start = int(sys.argv[1])
end = int(sys.argv[2])
busy = []
for port in range(start, end + 1):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", port))
    except OSError:
        busy.append(str(port))
    finally:
        sock.close()
print(",".join(busy))
' "$port_start" "$port_end"); then
        record ports-19000 FAIL "루프백 소켓으로 포트 확인을 다시 실행한다."
        return
    fi
    if [[ -z "$busy" ]]; then
        record ports-19000 PASS ""
        return
    fi
    local shown=${busy//,/, }
    record ports-19000 FAIL "${shown} 포트의 수신을 종료한 뒤 다시 실행한다."
}

bundle_dir=
cleanup() {
    if [[ -n "${bundle_dir}" && -d "${bundle_dir}" ]]; then
        rm -rf -- "${bundle_dir}"
    fi
}
trap cleanup EXIT

check_preflight() {
    if [[ -z "$py" ]]; then
        record mesh-preflight FAIL "파이썬 3.11 이상에서 python -m mesh.launch preflight를 다시 실행한다."
        return
    fi
    # 기본 M9 포트를 동시에 점검하면 바인드가 서로 실패한다.
    exec 9>>/tmp/rec-day-check-preflight.lock
    flock 9
    local verdict=PASS action="" pre_out failed_items
    bundle_dir=$(mktemp -d) || {
        verdict=FAIL
        action="임시 묶음 디렉터리를 만든 뒤 python -m mesh.launch preflight를 다시 실행한다."
    }
    if [[ "$verdict" == PASS ]] && ! (cd -- "$repo" && "$py" -m mesh.launch init --out "$bundle_dir" --run-id m9 >/dev/null 2>&1); then
        verdict=FAIL
        action="python -m mesh.launch init 오류를 확인한 뒤 preflight를 다시 실행한다."
    fi
    if [[ "$verdict" == PASS ]]; then
        if pre_out=$(cd -- "$repo" && "$py" -m mesh.launch preflight --dir "$bundle_dir" --json 2>/dev/null); then
            verdict=PASS
        else
            failed_items=$("$py" -c '
import json
import sys

try:
    rows = json.loads(sys.argv[1])
except (ValueError, RecursionError):
    rows = None
if not isinstance(rows, list):
    print("")
else:
    names = [
        row["item"] for row in rows
        if isinstance(row, dict) and row.get("verdict") == "FAIL" and isinstance(row.get("item"), str)
    ]
    print(", ".join(names))
' "$pre_out") || failed_items=
            verdict=FAIL
            if [[ -n "$failed_items" ]]; then
                action="실패한 ${failed_items} 항목을 해소한 뒤 python -m mesh.launch preflight를 다시 실행한다."
            else
                action="python -m mesh.launch preflight 오류를 확인한 뒤 다시 실행한다."
            fi
        fi
    fi
    if [[ -n "${bundle_dir}" && -d "${bundle_dir}" ]]; then
        rm -rf -- "$bundle_dir"
    fi
    bundle_dir=
    flock -u 9
    record mesh-preflight "$verdict" "$action"
}

check_endpoint() {
    if [[ -z "$py" ]]; then
        record endpoint-check FAIL "파이썬으로 deploy/endpoint_check.py를 실행할 수 있게 맞춘 뒤 다시 실행한다."
        return
    fi
    if (cd -- "$repo" && "$py" -c '
import deploy.endpoint_check as endpoint_check
from pathlib import Path
from urllib.parse import urlparse

parsed = urlparse(endpoint_check.DEFAULT_BASE)
ready = (
    Path("deploy/endpoint_check.py").is_file()
    and callable(endpoint_check.check_endpoints)
    and parsed.scheme == "http"
    and parsed.hostname in {"127.0.0.1", "localhost"}
    and parsed.path in {"", "/"}
)
raise SystemExit(0 if ready else 1)
' && "$py" deploy/endpoint_check.py --help >/dev/null); then
        record endpoint-check PASS ""
    else
        record endpoint-check FAIL "deploy/endpoint_check.py를 루프백 기본 주소로 실행할 수 있게 모듈과 파일을 맞춘 뒤 다시 실행한다."
    fi
}

check_worktree() {
    local status
    if status=$(git -C "$git_root" --no-optional-locks status --porcelain 2>/dev/null) && [[ -z "$status" ]]; then
        record worktree PASS ""
    else
        record worktree FAIL "작업 트리의 변경을 정리한 뒤 다시 실행한다."
    fi
}

check_python
check_ports
check_preflight
check_endpoint
check_worktree

passed=0
failed=0
payload=""
for i in "${!names[@]}"; do
    if [[ "${verdicts[$i]}" == FAIL ]]; then
        failed=$((failed + 1))
    else
        passed=$((passed + 1))
    fi
    payload+="${names[$i]}"$'\t'"${verdicts[$i]}"$'\t'"${actions[$i]}"$'\n'
done

if (( json )); then
    printf '%s' "$payload" | "$py" -c '
import json
import sys

items = []
for line in sys.stdin.read().splitlines():
    if not line:
        continue
    name, verdict, action = line.split("\t", 2)
    item = {"name": name, "verdict": verdict}
    if action:
        item["action"] = action
    items.append(item)
passed = sum(item["verdict"] == "PASS" for item in items)
failed = len(items) - passed
sys.stdout.write(json.dumps(
    {"items": items, "summary": {"passed": passed, "failed": failed}},
    ensure_ascii=False,
    separators=(",", ":"),
) + "\n")
'
else
    for i in "${!names[@]}"; do
        printf '%s %s\n' "${names[$i]}" "${verdicts[$i]}"
        if [[ "${verdicts[$i]}" == FAIL ]]; then
            printf '조치: %s\n' "${actions[$i]}"
        fi
    done
    printf '집계 통과 %s 실패 %s\n' "$passed" "$failed"
fi

if (( failed )); then
    exit 1
fi
exit 0
