#!/usr/bin/env bash
set -uo pipefail

stages=(pytest mutants roots gitleaks p23 rerecord diffcheck)
only=' '
skip=' '

usage() {
    printf '%s\n' 'Usage: ci_gate.sh [--only a,b,...] [--skip a,b,...] [--skip-mutants]' \
        '                  [--list] [-h|--help]'
    printf 'Stages: %s\n' "${stages[*]}"
    cat <<'HELP'
Environment: GATE_PYTHON GATE_VENV GATE_JOBS GATE_MUTANTS_RUNNER
             GATE_MUTANTS_LOCK GATE_MUTANT_SHARDS GATE_MIN_KILLED
             GATE_DIFF_BASE GATE_OUT
HELP
}

add_stages() {
    local option="$1" csv="$2" stage
    local -a names
    if [[ ! "$csv" =~ ^[a-z0-9]+(,[a-z0-9]+)*$ ]]; then
        printf 'Invalid stage list for %s: %s\n' "$option" "$csv" >&2
        exit 2
    fi
    IFS=, read -r -a names <<< "$csv"
    for stage in "${names[@]}"; do
        if [[ " ${stages[*]} " != *" $stage "* ]]; then
            printf 'Unknown stage: %s\n' "$stage" >&2
            exit 2
        fi
        if [[ "$option" == --only ]]; then
            only+="$stage "
        else
            skip+="$stage "
        fi
    done
}

list=false
help=false
while (( $# )); do
    case "$1" in
        --only|--skip)
            if (( $# < 2 )); then
                printf 'Missing stage list for %s\n' "$1" >&2
                exit 2
            fi
            add_stages "$1" "$2"
            shift
            ;;
        --skip-mutants) skip+='mutants ' ;;
        --list) list=true ;;
        -h|--help) help=true ;;
        *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
    esac
    shift
done
if "$help"; then
    usage
    exit 0
fi
if "$list"; then
    printf '%s\n' "${stages[@]}"
    exit 0
fi

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)" || exit 1
out="${GATE_OUT:-}"
if [[ -z "$out" ]]; then
    out="$(mktemp -d)" || exit 1
fi
mkdir -p -- "$out" || exit 1
out="$(cd -- "$out" && pwd -P)" || exit 1
py="${GATE_PYTHON:-}"
if [[ -z "$py" ]]; then
    py=python3
    if [[ -n "${GATE_VENV:-}" && -x "$GATE_VENV/bin/python" ]]; then
        py="$GATE_VENV/bin/python"
    fi
fi
# The mutation runner is tracked in the repository since integration/r12b.
runner="${GATE_MUTANTS_RUNNER:-$root/security/live-regression/mutants/run_mutants.py}"
gitleaks_config="$root/gateway/.gitleaks.toml"
gitleaks_baseline="$root/security/gitleaks-baseline.json"
# No machine-specific default: the mutants stage requires GATE_MUTANTS_LOCK.
lock="${GATE_MUTANTS_LOCK:-}"
summary="${GITHUB_STEP_SUMMARY:-}"
# Preserve caller-relative paths before moving to the repository.
case "$py" in /*) ;; */*) py="$PWD/$py" ;; esac
case "$runner" in /*) ;; *) runner="$PWD/$runner" ;; esac
case "$lock" in ''|/*) ;; *) lock="$PWD/$lock" ;; esac
case "$summary" in ''|/*) ;; *) summary="$PWD/$summary" ;; esac
cd -- "$root" || exit 1

cap_workers() {
    local count="$1"
    if [[ ! "$count" =~ ^[1-9][0-9]*$ ]]; then
        printf 'Invalid worker count: %s\n' "$count" >&2
        return 1
    fi
    case "$count" in
        [1-4]) printf '%s\n' "$count" ;;
        *) printf '4\n' ;;
    esac
}

json_len() {
    "$py" -c 'import json, sys
report = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(report, list):
    sys.exit("Expected a JSON array")
print(len(report))' "$1"
}

run_pytest() {
    local jobs code=0 counts passed failed skipped errors
    local -a parallel=()
    jobs="$(cap_workers "${GATE_JOBS:-4}")" || return 1
    if "$py" -c 'import xdist' >/dev/null 2>&1; then
        parallel=(-n "$jobs")
    else
        note='xdist unavailable, serial'
    fi
    # Exclude test_attacks_c4.py only when the C4 session-split module is absent.
    local -a ignore=()
    if [[ ! -f "$root/gateway/tests/live/test_c4_session_split.py" ]]; then
        ignore=(--ignore-glob='*/test_attacks_c4.py')
    fi
    (cd gateway && unset GATEWAY_SQLITE_PATH GATEWAY_SERVER_SECRET &&
        DEMO_MODE=1 PYTHONDONTWRITEBYTECODE=1 "$py" -m pytest "${parallel[@]}" -p no:cacheprovider \
            "${ignore[@]}") || code=$?
    counts="$("$py" - "$log" <<'PY'
import re
import sys

with open(sys.argv[1], encoding="utf-8", errors="replace") as log:
    text = re.sub(r"\x1b\[[0-9;]*m", "", log.read())
for line in reversed(text.splitlines()):
    summary = line.strip("= ")
    if re.fullmatch(r"\d+ [a-z ]+(?:, \d+ [a-z ]+)* in \d+(?:\.\d+)?s(?: \([^)]*\))?", summary):
        counts = {name.rstrip("s"): int(count) for count, name in
                  re.findall(r"(\d+) (passed|failed|skipped|errors?)\b", summary)}
        print(*(counts.get(name, 0) for name in ("passed", "failed", "skipped", "error")))
        break
PY
    )" || return 1
    if [[ -z "$counts" ]]; then
        note="${note:+$note; }pytest summary missing"
        return 1
    fi
    read -r passed failed skipped errors <<< "$counts"
    value="$passed passed, $failed failed, $skipped skipped, $errors errors"
    (( code == 0 && failed == 0 && errors == 0 ))
}

run_mutants() {
    local shards code=0 line
    local -a min_killed_arg=()
    shards="$(cap_workers "${GATE_MUTANT_SHARDS:-4}")" || return 1
    if [[ ! -f "$runner" ]]; then
        note='runner missing'
        printf 'Runner missing: %s\n' "$runner"
        return 1
    fi
    if [[ -z "$lock" ]]; then
        note='GATE_MUTANTS_LOCK unset'
        printf '%s\n' 'GATE_MUTANTS_LOCK is not set; point it at a flock file shared by concurrent mutant runs (or use --skip-mutants).'
        return 1
    fi
    if ! command -v flock >/dev/null; then
        note='flock missing'
        printf '%s\n' "$note"
        return 1
    fi
    mkdir -p -- "$(dirname -- "$lock")" && touch -- "$lock" || return 1
    # The shard wrapper writes the report under its work directory.
    # 기본 문턱은 전체 변이 수 − 동등 목록 수이다. GATE_MIN_KILLED가 있으면 그 값으로 덮어쓴다.
    rm -f -- "$out/mutants.json" || return 1
    if [[ -n "${GATE_MIN_KILLED:-}" ]]; then
        min_killed_arg=(--min-killed "$GATE_MIN_KILLED")
    fi
    flock --no-fork -- "$lock" "$py" "$root/scripts/ci_mutants_sharded.py" \
        --runner "$runner" --src "$root/gateway" --work "$out/mutants" \
        --python "$py" --shards "$shards" "${min_killed_arg[@]}" || code=$?
    if [[ -f "$out/mutants/mutants.json" ]]; then
        cp -- "$out/mutants/mutants.json" "$out/mutants.json" || return 1
    fi
    line="$(grep '^MUTANTS ' "$log" | tail -n 1)"
    if [[ "$line" =~ ^MUTANTS\ killed=([0-9]+)\ total=([0-9]+)\ not_applied=([0-9]+)\ survived=(.*)$ ]]; then
        value="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
        note="NOT_APPLIED=${BASH_REMATCH[3]}; survived=${BASH_REMATCH[4]:--}"
    fi
    return "$code"
}

run_roots() {
    local code=0 scenario status hash rest
    (cd gateway && "$py" "$root/scripts/ci_audit_roots.py") || code=$?
    # M9 광장 시나리오를 같은 시드로 두 번 실행해 두 감사 루트와 핀을 대조한다.
    "$py" "$root/scripts/ci_scenario_roots.py" M9 || code=$?
    while read -r scenario status hash rest; do
        case "$scenario" in
            ROOTS) value="$status match" ;;
            M9) [[ "$status $hash $rest" == "감사 루트 일치" ]] && note="${note:+$note }M9=match" ;;
            S1|S2|S3)
                if [[ "$hash" == root=sha256:* ]]; then
                    hash="${hash#root=sha256:}"
                    note="${note:+$note }$scenario=${hash:0:16}"
                fi
                ;;
        esac
    done < "$log"
    return "$code"
}

run_gitleaks() {
    local bin hist_code=0 tree_code=0 hist tree baseline_count
    bin="$(command -v gitleaks)" || bin=/home/box/.local/bin/gitleaks
    if [[ ! -x "$bin" ]]; then
        note='gitleaks missing'
        printf '%s\n' "$note"
        return 1
    fi
    if [[ ! -f "$gitleaks_config" || ! -f "$gitleaks_baseline" ]]; then
        note='gitleaks config or baseline missing'
        printf '%s\n' "$note"
        return 1
    fi
    baseline_count="$("$py" -c 'import json, sys; print(len(json.load(open(sys.argv[1], encoding="utf-8"))))' \
        "$gitleaks_baseline")" || return 1
    note="baseline=$baseline_count"
    if [[ "$(git rev-parse --is-shallow-repository)" == true ]]; then
        note="$note; shallow"
    fi
    rm -f -- "$out/gitleaks-git.json" "$out/gitleaks-dir.json" || return 1
    # History scan: the baseline lists the published test canaries (published test canaries)
    # in security/live-regression of commit 074eb22. Only this scan uses it.
    "$bin" git --no-banner --redact --config "$gitleaks_config" \
        --baseline-path "$gitleaks_baseline" --report-format json \
        --report-path "$out/gitleaks-git.json" . || hist_code=$?
    # Working tree scan: no baseline.
    "$bin" dir --no-banner --redact --config "$gitleaks_config" \
        --report-format json --report-path "$out/gitleaks-dir.json" . || tree_code=$?
    hist="$(json_len "$out/gitleaks-git.json")" || hist=-
    tree="$(json_len "$out/gitleaks-dir.json")" || tree=-
    value="history=$hist tree=$tree"
    [[ "$hist" == 0 && "$tree" == 0 ]] && (( hist_code == 0 && tree_code == 0 ))
}

run_p23() {
    local expected entries
    if ! bash scripts/check_p23_origin.sh; then
        note='invalid P23 origin'
        return 1
    fi
    value="$(git rev-parse HEAD:gateway)" || return 1
    expected="$(grep -Eo 'expected_tree=[[:xdigit:]]+' .github/workflows/live-p23.yml)" || {
        note='expected_tree missing'
        return 1
    }
    expected="${expected#expected_tree=}"
    entries="$(git ls-tree HEAD -- core .gitmodules)" || return 1
    printf 'expected=%s\nactual=%s\n%s\n' "$expected" "$value" "$entries"
    if [[ "$expected" != "$value" ]]; then
        note='tree mismatch'
    fi
    if [[ -n "$entries" ]]; then
        note="${note:+$note; }core or .gitmodules present"
    fi
    [[ -z "$note" ]]
}

run_rerecord() {
    "$py" scripts/rerecord_scan.py --scan-dir media/explainer
}

run_diffcheck() {
    local base="${GATE_DIFF_BASE:-}" code=0 range_code=0
    git diff --check HEAD || code=$?
    if [[ -n "$base" && ! "$base" =~ ^0+$ ]]; then
        git diff --check "$base...HEAD" -- || range_code=$?
    fi
    if (( code == 0 && range_code == 0 )); then
        value=clean
        return 0
    fi
    value="$(awk '/^[^+].*:[0-9]+: / { count++ } END { print count+0 }' "$log")"
    if [[ "$value" == 0 ]]; then
        note='diff check error'
    fi
    return 1
}

overall=PASS
rows=()
markdown=()
failed_stages=()
for stage in "${stages[@]}"; do
    value=-
    note=
    result=SKIP
    if [[ ( "$only" == ' ' || "$only" == *" $stage "* ) && "$skip" != *" $stage "* ]]; then
        log="$out/$stage.log"
        start="$SECONDS"
        printf '%s %s start\n' "$(date -Is)" "$stage" >&2
        if "run_$stage" >"$log" 2>&1; then
            result=PASS
        else
            result=FAIL
            overall=FAIL
            failed_stages+=("$stage")
            note="${note:+$note; }see $stage.log"
        fi
        printf '%s %s %s (%ss)\n' "$(date -Is)" "$stage" "$result" "$(( SECONDS - start ))" >&2
    fi
    rows+=("$(printf '%-9s | %-6s | %-43s | %s' "$stage" "$result" "$value" "${note:--}")")
    markdown+=("| $stage | $result | ${value//|/\\|} | ${note//|/\\|} |")
done

{
    printf '%-9s | %-6s | %-43s | %s\n' STAGE RESULT VALUE NOTE
    printf '%s\n' "${rows[@]}"
    printf '\nOVERALL: %s\nLogs: %s\n' "$overall" "$out"
} | tee "$out/summary.txt" || exit 1

# Show why a stage failed in the job log: failed test ids, or the end of the stage log.
for stage in "${failed_stages[@]}"; do
    printf '\n--- %s failures (first 60 lines) ---\n' "$stage"
    if ! grep -E '^(FAILED|ERROR) ' "$out/$stage.log" | head -n 60 | grep .; then
        tail -n 15 "$out/$stage.log"
    fi
done

if [[ -n "$summary" ]]; then
    {
        printf '\n| STAGE | RESULT | VALUE | NOTE |\n| --- | --- | --- | --- |\n'
        printf '%s\n' "${markdown[@]}"
        printf '\nOVERALL: %s\n\nLogs: %s\n' "$overall" "$out"
    } >> "$summary" || exit 1
fi
[[ "$overall" == PASS ]]
