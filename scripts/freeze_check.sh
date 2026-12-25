#!/usr/bin/env bash
set -uo pipefail

usage() {
    printf '%s\n' 'Usage: freeze_check.sh [--root PATH] [--json] [--help]' \
        '동결 점검을 읽기 전용으로 실행한다. 기본 경로는 스크립트가 있는 저장소다.'
}

json=0
root="$(dirname -- "${BASH_SOURCE[0]}")/.."
while (( $# )); do
    case "$1" in
        --help) usage; exit 0 ;;
        --json) json=1 ;;
        --root)
            if (( $# < 2 )) || [[ -z "$2" || "$2" == --* ]]; then
                printf '%s\n' '--root에 경로가 필요하다.' >&2
                exit 1
            fi
            root="$2"
            shift
            ;;
        *) printf '지원하지 않는 옵션 %s\n' "$1" >&2; exit 1 ;;
    esac
    shift
done

if ! cd -- "$root" || [[ "$(git rev-parse --show-prefix 2>/dev/null)" != '' ]] \
    || [[ "$(git rev-parse --is-inside-work-tree 2>/dev/null)" != true ]]; then
    printf '%s\n' '저장소 루트가 필요하다.' >&2
    exit 1
fi

overall=PASS
names=()
statuses=()
details=()
report() {
    statuses+=("$1")
    names+=("$2")
    details+=("$3")
    if [[ "$1" == FAIL ]]; then
        overall=FAIL
    fi
}

if status=$(git --no-optional-locks status --porcelain 2>/dev/null) && [[ -z "$status" ]]; then
    report PASS a '작업 트리가 깨끗하다.'
else
    report FAIL a '작업 트리에 변경이 있거나 상태를 읽지 못했다.'
fi

if ! integration=$(git rev-parse --verify refs/heads/integration/r21 2>/dev/null) ||
    ! feature=$(git rev-parse --verify refs/heads/feat/r21-multihost 2>/dev/null); then
    report SKIP b '비교할 로컬 브랜치가 하나 이상 없다.'
elif [[ "$integration" == "$feature" ]]; then
    report PASS b "두 브랜치가 같은 커밋 ${integration:0:12}을 가리킨다."
else
    report FAIL b "integration/r21=${integration:0:12} feat/r21-multihost=${feature:0:12}"
fi

# 각 키는 값이 있는 할당 행 하나로 정의해야 한다.
assignment() {
    local key="$1" file="$2"
    awk -v key="$key" '
        $0 ~ ("^[[:blank:]]*" key "=") {
            count++
            sub("^[[:blank:]]*" key "=", "")
            sub(/[[:space:]]+$/, "")
            value = $0
        }
        END {
            if (count != 1 || value == "") exit 1
            print value
        }
    ' "$file"
}

if expected_tree=$(assignment expected_tree .github/workflows/live-p23.yml 2>/dev/null) &&
    gateway_tree=$(git rev-parse --verify HEAD:gateway 2>/dev/null) &&
    [[ "$expected_tree" == "$gateway_tree" ]]; then
    report PASS c "P23 expected_tree와 HEAD:gateway가 일치한다 (${gateway_tree:0:12})."
else
    report FAIL c 'P23 expected_tree와 HEAD:gateway의 일치를 확인하지 못했다.'
fi

request=handoff/security-audit-r22-request.md
if [[ ! -e "$request" && ! -L "$request" ]]; then
    report SKIP d '보안 감사 요청서가 없다.'
elif expected=$(assignment expected "$request" 2>/dev/null) &&
    actual=$(assignment actual "$request" 2>/dev/null) &&
    [[ "$expected" == "$actual" ]]; then
    report PASS d '보안 감사 요청서의 expected와 actual이 일치한다.'
else
    report FAIL d '보안 감사 요청서의 expected와 actual을 대조하지 못했다.'
fi

if git rev-parse -q --verify '716bcf8^{commit}' >/dev/null 2>&1; then
    diff_range=(716bcf8..HEAD)
    range_detail='716bcf8..HEAD'
elif snapshot=$(git rev-list --max-parents=0 HEAD 2>/dev/null) &&
    [[ "$snapshot" == 07b04378aeabc0a9c67b733390aad21e6d31e2ef ]] &&
    message=$(git log -1 --format=%B "$snapshot") &&
    [[ "$message" == *공개본* || "$message" == *"이력 없이"* ]]; then
    diff_range=("$snapshot..HEAD")
    range_detail='기준 커밋 716bcf8이 없어 공개본 루트 07b0437..HEAD'
else
    diff_range=(4b825dc642cb6eb9a060e54bf8d69288fbee4904 HEAD)
    range_detail='기준 커밋 716bcf8이 없어 빈 트리부터 HEAD까지'
fi
if git diff --no-ext-diff --no-textconv --check "${diff_range[@]}" -- >/dev/null 2>&1; then
    report PASS e "${range_detail}의 공백 검사를 통과했다."
else
    report FAIL e "${range_detail}에 공백 오류가 있거나 범위를 읽지 못했다."
fi

if stages=$(scripts/ci_gate.sh --list 2>/dev/null) &&
    [[ "$(awk 'NF { count++ } END { print count+0 }' <<< "$stages")" == 7 ]]; then
    report PASS f 'ci_gate.sh --list가 7개 단계를 출력했다.'
else
    report FAIL f 'ci_gate.sh --list에서 7개 단계를 확인하지 못했다.'
fi

emit_text() {
    local i
    for ((i = 0; i < ${#names[@]}; i++)); do
        printf '%s (%s) %s\n' "${statuses[$i]}" "${names[$i]}" "${details[$i]}"
    done
    printf 'OVERALL: %s\n' "$overall"
}

emit_json() {
    local passed=0 failed=0 skipped=0 status i
    for status in "${statuses[@]}"; do
        case "$status" in
            PASS) passed=$((passed + 1)) ;;
            FAIL) failed=$((failed + 1)) ;;
            SKIP) skipped=$((skipped + 1)) ;;
        esac
    done
    if ! command -v python3 >/dev/null 2>&1; then
        printf '%s\n' 'JSON 출력에 python3가 필요하다.' >&2
        return 1
    fi
    {
        for ((i = 0; i < ${#names[@]}; i++)); do
            printf '%s\0%s\0%s\0' "${names[$i]}" "${statuses[$i]}" "${details[$i]}"
        done
    } | FC_PASSED="$passed" FC_FAILED="$failed" FC_SKIPPED="$skipped" python3 -B -I -c '
import json, os, sys
raw = sys.stdin.buffer.read().split(b"\0")
if raw and raw[-1] == b"":
    raw.pop()
checks = []
for offset in range(0, len(raw), 3):
    name, status, detail = (part.decode() for part in raw[offset:offset + 3])
    checks.append({
        "name": name,
        "pass": status == "PASS",
        "status": status,
        "detail": detail,
    })
payload = {
    "checks": checks,
    "summary": {
        "passed": int(os.environ["FC_PASSED"]),
        "failed": int(os.environ["FC_FAILED"]),
        "skipped": int(os.environ["FC_SKIPPED"]),
    },
}
sys.stdout.buffer.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())
sys.stdout.buffer.write(b"\n")
'
}

if ((json)); then
    emit_json || exit 1
else
    emit_text
fi
[[ "$overall" == PASS ]]
