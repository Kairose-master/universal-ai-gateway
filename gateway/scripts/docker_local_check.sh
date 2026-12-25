#!/usr/bin/env bash
# 로컬 컨테이너로 데모 API를 확인한다(review-2 N-8).
#
#   DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json scripts/docker_local_check.sh 2>&1 \
#       | tee docs/evidence/docker-check.log
#
# 컨테이너가 받는 환경 변수(review-2 반영 뒤 기동 규칙):
#   DEMO_MODE=1                 '/demo/run'을 등록한다. 0/1 외의 값이면 기동하지 않는다.
#   GATEWAY_CONNECTION_TOKEN    행위자→토큰 JSON 객체. 호스트 값이 파일 경로면 내용을 읽어 넘긴다
#                               (이미지 안에는 비밀 파일이 없다). 값은 0600 임시 --env-file로만 넘기고
#                               명령줄·로그에 남기지 않는다.
# GATEWAY_SERVER_SECRET은 N-1 반영으로 기동 규칙에서 빠졌으므로 넘기지 않는다.
# 컨테이너 API는 /demo/run(요청별 메모리 SQLite)·/demo/state·/demo/health만 열어 GATEWAY_SQLITE_PATH가 필요 없다.
set -euo pipefail

# 현재 머신의 컨테이너 엔진을 사용한다.
if command -v docker >/dev/null 2>&1; then
    engine=(env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock)
elif command -v podman >/dev/null 2>&1; then
    engine=(podman --remote=false)
else
    printf '%s\n' '로컬 확인에는 Docker 또는 Podman 설치가 필요합니다.' >&2
    exit 1
fi

if ! "${engine[@]}" info >/dev/null 2>&1; then
    printf '%s\n' '로컬 확인에는 실행 중이며 접근 가능한 컨테이너 엔진이 필요합니다.' >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' '데모 API 확인에는 호스트의 python3가 필요합니다.' >&2
    exit 1
fi

demo_mode="${DEMO_MODE:-1}"
if [[ "$demo_mode" != "1" ]]; then
    printf '%s\n' '데모 API 확인에는 DEMO_MODE=1이 필요합니다.' >&2
    exit 1
fi

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
run_name="kakao-gateway-local-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
image="$run_name:check"
env_file=$(umask 077 && mktemp "${TMPDIR:-/tmp}/kakao-gateway-env.XXXXXX")

cleanup() {
    rm -f "$env_file"
    "${engine[@]}" rm -f "$run_name" >/dev/null 2>&1 || true
    "${engine[@]}" image rm "$image" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# 증거 로그 머리말: 어떤 트리를 확인했는지 남긴다(값·비밀은 남기지 않는다).
commit=$(git -C "$root_dir" rev-parse HEAD 2>/dev/null || echo unknown)
dirty=$(git -C "$root_dir" status --porcelain --untracked-files=no 2>/dev/null | wc -l | tr -d ' ')
printf '== docker_local_check %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '== commit %s (tracked files modified: %s)\n' "$commit" "$dirty"
printf '== engine %s\n' "$("${engine[@]}" version --format '{{.Server.Version}}' 2>/dev/null || echo unknown)"
printf '== container env: DEMO_MODE=%s, GATEWAY_CONNECTION_TOKEN=<table via env-file>\n' "$demo_mode"

token_source="${GATEWAY_CONNECTION_TOKEN:-}"
# 머신 전용 기본 경로는 두지 않는다. GATEWAY_SECRETS_DIR이 있으면 그 안의 tokens.json만 쓴다.
if [[ -z "$token_source" && -n "${GATEWAY_SECRETS_DIR:-}" && -f "$GATEWAY_SECRETS_DIR/tokens.json" ]]; then
    token_source="$GATEWAY_SECRETS_DIR/tokens.json"
fi
if [[ -z "$token_source" ]]; then
    printf '%s\n' '컨테이너 기동에는 GATEWAY_CONNECTION_TOKEN(토큰 표 JSON 또는 경로) 또는 tokens.json이 있는 GATEWAY_SECRETS_DIR이 필요합니다.' >&2
    exit 1
fi
# 호스트에서 먼저 같은 규칙으로 검사한다(행위자 누락·중복·옛 데모 토큰이면 여기서 멈춘다).
# 결과는 한 줄 JSON으로 env-file에만 쓴다.
if ! GATEWAY_CONNECTION_TOKEN="$token_source" PYTHONPATH="$root_dir" python3 - "$env_file" <<'PY'
import json
import sys

from gateway.types import load_connection_tokens

try:
    tokens = load_connection_tokens()
except Exception as exc:  # 값은 출력하지 않는다
    sys.exit(f"GATEWAY_CONNECTION_TOKEN 검사 실패: {type(exc).__name__}: {exc}")
with open(sys.argv[1], "w", encoding="utf-8") as env:
    env.write("DEMO_MODE=1\n")
    env.write("GATEWAY_CONNECTION_TOKEN=" + json.dumps(tokens, separators=(",", ":"), sort_keys=True) + "\n")
PY
then
    exit 1
fi

"${engine[@]}" build --tag "$image" "$root_dir"
"${engine[@]}" run --detach --name "$run_name" --publish 127.0.0.1:18000:8000 \
    --env-file "$env_file" "$image" >/dev/null
rm -f "$env_file"
printf '%s\n' '== container started, waiting for /demo/health after official cache warmup'

if ! python3 - <<'PY'
import json
import sys
import time
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

base_url = "http://127.0.0.1:18000"
opener = build_opener(ProxyHandler({}))


def get_json(request):
    with opener.open(request, timeout=10) as response:
        return json.load(response)


deadline = time.monotonic() + 30
while True:
    try:
        health = get_json(f"{base_url}/demo/health")
        break
    except OSError:
        if time.monotonic() >= deadline:
            sys.exit("GET /demo/health 응답 대기 시간(30초)이 지났습니다.")
        time.sleep(0.5)
    except ValueError:
        sys.exit("GET /demo/health 응답에는 JSON이 필요합니다.")

if not isinstance(health, dict) or health.get("ok") is not True or health.get("demo_mode") is not True:
    sys.exit("GET /demo/health 응답에는 ok: true와 demo_mode: true가 필요합니다.")
print("GET /demo/health ->", json.dumps(health, sort_keys=True))

expected = {
    "S1": ("sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996", 7, 1),
    "S2": ("sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177", 2, 0),
    "S3": ("sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0", 1, 2),
}
for scenario, official in expected.items():
    request = Request(
        f"{base_url}/demo/run",
        data=json.dumps({"scenario": scenario, "seed": 42}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        result = get_json(request)
    except HTTPError as exc:
        sys.exit(f"POST /demo/run {scenario} 요청에 HTTP {exc.code} 응답을 받았습니다.")
    except (OSError, ValueError):
        sys.exit(f"POST /demo/run {scenario} 확인에는 유효한 JSON 응답이 필요합니다.")
    if not isinstance(result, dict) or result.get("pass") is not True:
        sys.exit(f"POST /demo/run {scenario}(seed 42) 응답에는 pass: true가 필요합니다.")
    print(f"POST /demo/run {scenario} seed=42 -> pass={result['pass']} "
          f"steps_auto={result.get('steps_auto')} steps_held={result.get('steps_held')} "
          f"audit_root={result.get('audit_root')}")
    actual = (result.get("audit_root"), result.get("steps_auto"), result.get("steps_held"))
    if any(type(count) is not int for count in actual[1:]) or actual != official:
        sys.exit(f"POST /demo/run {scenario}(seed 42) expected audit_root, steps_auto, steps_held: {official}")
PY
then
    "${engine[@]}" logs "$run_name" >&2 || true
    exit 1
fi

printf '%s\n' '로컬 데모 확인 성공. /demo/health 정상, S1·S2·S3(seed 42) pass: true.'
