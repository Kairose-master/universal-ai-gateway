#!/bin/bash
set -uo pipefail

export PATH=/usr/bin:/bin
unset CDPATH

defaults=(
    gateway/tests/test_rec_day_check.py
    gateway/tests/test_harness_browser_smoke.py
    web/harness/tests
    mesh/tests/test_harness_plaza.py
)
tests=()
list=false
keep=false
json=false
dry_run=false

usage() {
    printf '%s\n' 'Usage  ci_env_parity.sh [--list] [--tests PATH...] [--keep] [--json] [--dry-run]'
}

usage_error() {
    printf '%s\n' "$1" '--help로 사용법을 확인한다.' >&2
    exit 2
}

while (( $# )); do
    case "$1" in
        --list) list=true ;;
        --keep) keep=true ;;
        --json) json=true ;;
        --dry-run) dry_run=true ;;
        -h|--help) usage; exit 0 ;;
        --tests)
            shift
            if (( $# == 0 )) || [[ -z "$1" || "$1" == -* ]]; then
                usage_error '--tests에 시험 경로가 필요하다.'
            fi
            while (( $# )) && [[ "$1" != -* ]]; do
                [[ -n "$1" ]] || usage_error '빈 시험 경로를 사용할 수 없다.'
                tests+=("$1")
                shift
            done
            continue
            ;;
        *) usage_error "지원하지 않는 인자 $1이다." ;;
    esac
    shift
done
if (( ${#tests[@]} == 0 )); then
    tests=("${defaults[@]}")
fi
if "$list" && "$dry_run"; then
    usage_error '--list와 --dry-run은 함께 사용할 수 없다.'
fi

json_python=(env -i PATH="$PATH" python3 -I)
if "$list"; then
    if "$json"; then
        "${json_python[@]}" -c 'import json, sys; print(json.dumps(sys.argv[1:]))' "${tests[@]}"
    else
        printf '%s\n' "${tests[@]}"
    fi
    exit $?
fi

work=
cleanup() {
    if ! "$keep" && [[ -n "$work" ]]; then
        rm -rf -- "$work"
    fi
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

report() {
    local status=$1 summary=$2 action=${3:-} saved=
    if "$keep"; then
        saved=$work
    fi
    if "$json"; then
        "${json_python[@]}" -c '
import json
import sys

code, summary, action, workdir = sys.argv[1:]
print(json.dumps(dict(code=int(code), summary=summary, action=action or None,
                      workdir=workdir or None), ensure_ascii=False))
' "$status" "$summary" "$action" "$saved" || exit 1
    else
        if [[ -n "$saved" ]]; then
            summary+=" 보존 폴더는 $saved 이다."
        fi
        printf '%s\n' "$summary"
        if [[ -n "$action" ]]; then
            printf '%s\n' "$action"
        fi
    fi
    exit "$status"
}

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P) &&
    temp_root=$(cd -- "${TMPDIR:-/tmp}" && pwd -P) &&
    work=$(mktemp -d "$temp_root/ci-env-parity.XXXXXXXX") &&
    mkdir -- "$work/home" "$work/tmp" &&
    cd -- "$root" ||
    report 1 '실패. 실행 폴더를 준비하지 못했다.' '저장소와 임시 폴더의 접근 권한을 확인한다.'

venv="$work/venv"
bootstrap=(env -i HOME="$work/home" PATH="$PATH" TMPDIR="$work/tmp")
clean=(env -i HOME="$work/home" PATH="$venv/bin:$PATH" TMPDIR="$work/tmp")
create=("${bootstrap[@]}" python3 -m venv --copies "$venv")
install=("${clean[@]}" "$venv/bin/python" -m pip install -e 'gateway[dev]' pytest-xdist)
run=("${clean[@]}" "$venv/bin/python" -B -m pytest -q -n 2 -p no:cacheprovider
     --junitxml="$work/pytest.xml" -- "${tests[@]}")
browser_check=("${clean[@]}" "$venv/bin/python" -I -c '
import sys
from xml.etree import ElementTree

for case in ElementTree.parse(sys.argv[1]).iter("testcase"):
    if case.get("name") == "test_live_p595_browser_reproducible":
        skipped = case.find("skipped")
        if skipped is not None and skipped.get("type") == "pytest.skip":
            print(skipped.get("message"), file=sys.stderr)
            sys.exit(1)
' "$work/pytest.xml")

if "$dry_run"; then
    for command in create install run browser_check; do
        declare -n argv="$command"
        # JSON 모드에서도 stdout은 결과 객체 한 줄을 유지한다.
        if "$json"; then
            { printf '%q ' "${argv[@]}"; printf '\n'; } >&2
        else
            printf '%q ' "${argv[@]}"
            printf '\n'
        fi
    done
    if "$json"; then
        report 0 '통과. 실행할 명령을 출력했다.'
    fi
    exit 0
fi

if ! "${create[@]}" >"$work/venv.log" 2>&1; then
    cat -- "$work/venv.log" >&2
    report 1 '실패. 임시 가상환경을 만들지 못했다.' '시스템 Python의 venv와 ensurepip 설치를 확인한다.'
fi
# pip의 격리 빌드도 같은 제약을 읽도록 임시 HOME에 둔다.
if ! mkdir -p -- "$work/home/.config/pip" ||
    ! printf '[global]\nconstraint = %s\n' "$root/constraints-gateway.txt" >"$work/home/.config/pip/pip.conf"; then
    report 1 '실패. 설치 제약을 설정하지 못했다.' '임시 홈에 쓸 수 있는지 확인한다.'
fi

if ! "${clean[@]}" "$venv/bin/python" -m pip install pip==25.1.1 >"$work/pip-bootstrap.log" 2>&1; then
    cat -- "$work/pip-bootstrap.log" >&2
    report 1 '실패. 고정 버전의 pip를 설치하지 못했다.' 'pip 로그에서 패키지 인덱스 연결을 확인한다.'
fi

if ! "${install[@]}" >"$work/pip.log" 2>&1; then
    cat -- "$work/pip.log" >&2
    report 1 '실패. 시험 의존성을 설치하지 못했다.' 'pip 로그에서 의존성 오류와 패키지 인덱스 연결을 확인한다.'
fi
if ! "${run[@]}" >"$work/pytest.log" 2>&1; then
    cat -- "$work/pytest.log" >&2
    report 1 '실패. 격리된 환경에서 시험을 마치지 못했다.' 'pytest 출력을 확인하고 같은 시험 경로로 다시 실행한다.'
fi
if ! "${browser_check[@]}"; then
    report 1 '실패. 실제 브라우저 재현을 확인하지 못했다.' 'Chromium 실행 파일과 시작 권한을 확인한 뒤 다시 실행한다.'
fi
report 0 '통과. 격리된 환경에서 지정한 시험을 마쳤다.'
