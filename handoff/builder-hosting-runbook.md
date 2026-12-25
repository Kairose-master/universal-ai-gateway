# 빌더 외부 MCP 공인 HTTPS 호스팅 런북 초안

2026-12-09에 코드를 동결한다. 제출 시점인 2026-12-11 15:00부터 2026-12-21 14:00 KST까지 같은 공개 주소와 검수한 이미지를 유지한다.

빌더 흐름은 채팅 입력 → 에이전트 → MCP 도구 카드 → 채팅 출력이다. 외부 MCP 연결은 `https://<공개 호스트>/mcp`로 Streamable HTTP를 호출한다. 연결 설정에 `Authorization: Bearer <연결 토큰>`을 등록한다. 호출자 신원은 연결 토큰으로 결정하며 본문에 담긴 신원 주장은 무시한다. 주인 확인과 서명은 기존 확인 경로에서 주인이 수행한다. 공개 리스너는 MCP 표면과 헬스 경로만 제공한다.

## 후보 비교

유지 난이도는 기존 운영 자원과 당직 담당자가 있는지를 기준으로 추정했다. 비용 단가, 공급자별 프록시 제한과 실제 복구 시간은 확인 필요다. 앱의 공통 동작은 아래 로컬 점검에서 확인했다.

| 후보 | 공인 HTTPS 방법 | 비용 구조 | 준비물 | 12/21까지 유지 난이도 | 장애 시 복구 | 사용자가 해야 할 일 |
| --- | --- | --- | --- | --- | --- | --- |
| KakaoCloud VM 또는 로드밸런서 | VM에서 TLS 종료 또는 HTTPS 로드밸런서에서 TLS를 종료하고 사설 백엔드의 8765로 전달 | VM·디스크·공인 IP·네트워크 및 선택한 로드밸런서 사용량. 단가 확인 필요 | 프로젝트, VM, 보안 그룹, DNS, 인증서, 볼륨. 로드밸런서 사용 시 리스너와 대상 그룹 | 중간. 인증서, 대상 헬스, VM 상태를 확인한다 | 기존 DNS와 인증서를 유지하고 같은 이미지와 상태 볼륨으로 백엔드를 재기동한다. 대상 그룹의 헬스를 확인한다 | 프로젝트·과금 승인, DNS와 인증서 관리 권한 지정 |
| Fly.io | 플랫폼 HTTPS 프런트에서 TLS 종료, 내부 서비스 포트 8765로 전달 | Machine 실행, 볼륨, 네트워크 및 선택한 IP 자원. 단가 확인 필요 | 조직, 앱, 이미지 접근 권한, 쓰기 볼륨, 공개 호스트, 상시 실행 정책 | 중간. Machine 하나의 가용성과 재기동 상태를 확인한다 | 같은 Machine 또는 볼륨을 다시 붙일 수 있는 배치에서 검수 이미지로 복구한다 | 조직·과금 승인, 앱 관리 담당자 지정, 상시 실행 설정 확인 |
| Railway | 공개 도메인의 플랫폼 TLS를 사용하고 대상 포트 8765로 전달 | 플랜, 연산·메모리·볼륨·네트워크 사용량. 단가 확인 필요 | 프로젝트, 이미지 접근 권한, 공개 도메인, 볼륨, 상시 실행 정책 | 낮음~중간. 일시 정지 조건, 한도와 상태 볼륨을 확인한다 | 같은 서비스에서 같은 이미지와 볼륨을 사용해 재기동하거나 직전 정상 배포로 되돌린다 | 프로젝트·과금 승인, 서비스 한도와 상시 실행 설정 확인 |
| 기존 공인 VM | 기존 TLS 프록시에 전용 호스트를 추가하고 루프백 8765로 전달 | 기존 VM 운영비, 추가 DNS·트래픽·저장 공간. 증분 단가 확인 필요 | VM 여유 용량, 프록시 설정 권한, DNS, 신뢰되는 인증서, 상태 디렉터리 | 낮음. 운영 담당자와 자동 갱신 체계가 있다는 전제다 | 프록시 설정을 검증하고 기존 주소에서 같은 이미지와 볼륨으로 재기동한다 | VM 사용 승인, 운영 담당자와 심사 종료까지의 용량 확보 |

## 추천 순서

1. 기존 공인 VM을 우선한다. 운영 담당자와 인증서 갱신 체계가 있으면 신규 인프라를 준비하는 시간이 줄어든다.
2. KakaoCloud VM 또는 로드밸런서를 다음으로 검토한다. 기존 조직 계정과 권한을 사용할 수 있으면 DNS, 인증서, 백엔드 접근을 직접 관리할 수 있다.
3. Railway는 기존 VM을 확보하기 어려울 때 검토한다. 단일 서비스에 도메인과 볼륨을 붙이는 구성이며, 휴면 조건과 MCP 스트리밍 지속 시간을 확인한 뒤 선택한다.
4. Fly.io는 Machine 실행 정책과 볼륨 복구를 관리할 담당자가 있을 때 검토한다. 상시 기동과 같은 공개 주소에서의 복구를 확인한 뒤 선택한다.

## 후보별 환경 변수

아래 표는 네 후보에 공통으로 적용한다. 필수 여부는 저장소에서 직접 기동하는 기본 MCP 기준이다. 공개 운영에서는 `GATEWAY_ALLOWED_HOSTS`도 명시한다. 기본값 열은 이미지, 앱, 로컬 실행기 중 어디에서 기본을 제공하는지 표시한다. 설정값 자체는 표에서 생략한다.

| 이름 | 필수 여부 | 기본값 유무 | 값 출처 종류 |
| --- | --- | --- | --- |
| `BUILDER_MAX_BODY_BYTES` | 선택 | 있음(앱) | 요청 크기 정책 |
| `BUILDER_MCP_SERVER_NAME` | 선택 | 있음(어댑터 이름) | 서비스 식별자 |
| `BUILDER_PORT` | 선택 | 있음(이미지·앱) | 서비스 리스너 |
| `BUILDER_REQUEST_LOG` | 선택 | 있음(앱) | 운영 로그 정책 |
| `BUILDER_REQUEST_TIMEOUT_SECONDS` | 선택 | 있음(앱) | POST 처리 정책 |
| `BUILDER_SURFACE` | 선택 | 있음(앱) | 배포 표면 |
| `BUILDER_TOOL_NAME_ALIAS` | 선택 | 있음(앱) | 빌더 도구 이름 호환성 |
| `DEMO_MODE` | 필수 | 있음(이미지) | 고정 데모 기동 모드 |
| `FORWARDED_ALLOW_IPS` | 선택 | 있음(Uvicorn) | 신뢰할 프록시의 실제 주소 |
| `GATEWAY_ALLOWED_HOSTS` | 선택(공개 운영 필수) | 있음(앱) | 공개 DNS와 헬스체크 호스트 |
| `GATEWAY_AUDIT_CHECKPOINT_EVERY` | 선택 | 있음(파일 감사 사용 시) | 감사 운영 정책 |
| `GATEWAY_AUDIT_PATH` | 선택 | 없음 | 감사 저장소의 파일 경로 |
| `GATEWAY_AUDIT_PUBLIC_KEY_HEX` | 선택(파일 감사 사용 시 필수) | 없음 | 감사 서명 검증 공개키 |
| `GATEWAY_AUDIT_SIGNER_SOCKET` | 선택(파일 감사 사용 시 필수) | 없음 | 기존 서명기 소켓 위치 |
| `GATEWAY_BROWSER` | 선택 | 있음(어댑터) | 브라우저 어댑터 정책 |
| `GATEWAY_CONNECTION_TOKEN` | 필수 | 없음 | 운영자가 승인한 연결 토큰 표 |
| `GATEWAY_EXTERNAL_TOOLS` | 선택 | 있음(데모 등록부) | 데모용 등록부 위치 |
| `GATEWAY_MCP_HTTP_HOST` | 선택 | 있음(이미지·앱) | 컨테이너 바인드 설정 |
| `GATEWAY_OWNER_PUBKEYS` | 선택 | 없음 | 주인 서명 검증 공개키 |
| `GATEWAY_SCENARIO` | 선택 | 있음(이미지·앱) | 동결한 공식 시나리오 |
| `GATEWAY_SQLITE_PATH` | 필수 | 있음(이미지) | 쓰기 가능한 상태 볼륨의 SQLite 경로 |
| `PYTHON` | 선택 | 있음(로컬 실행기) | 로컬 인터프리터 경로 |
| `WEB_CONCURRENCY` | 선택 | 있음(Uvicorn) | 단일 워커 설정 |

| 후보 | `GATEWAY_CONNECTION_TOKEN` 주입 경로 | `GATEWAY_SQLITE_PATH`와 `GATEWAY_ALLOWED_HOSTS` 출처 |
| --- | --- | --- |
| KakaoCloud VM 또는 로드밸런서 | VM에서 읽기 전용 마운트 | VM 상태 볼륨, 공개 DNS 및 헬스 요청의 실제 Host |
| Fly.io | 플랫폼 비밀 변수 | 서비스 볼륨, 플랫폼 또는 사용자 공개 DNS |
| Railway | 플랫폼 비밀 변수 | 서비스 볼륨, 플랫폼 또는 사용자 공개 DNS |
| 기존 공인 VM | VM에서 읽기 전용 마운트 | VM 상태 볼륨, 기존 프록시의 공개 DNS |

한 인스턴스와 한 워커를 유지한다. SQLite를 지정한 쓰기 볼륨에 두고 재기동 시 같은 볼륨을 사용한다. MCP 세션은 프로세스 재시작 후 다시 초기화한다. 토큰 표는 비밀 저장소에서 주입하고 로그·이미지·문서에 포함하지 않는다.

## 컨테이너 기동과 종료 예시

다음은 소유자 승인 후 VM에서 쓰는 예시다. 저장소 루트가 빌드 컨텍스트다. 심사에 사용할 이미지의 다이제스트를 기록해 재기동에 같은 이미지를 사용한다. 현재 기반 이미지 참조는 태그이므로 같은 소스에서 다시 빌드하면 의존 이미지가 달라질 수 있다.

```sh
docker build -f deploy/Dockerfile -t builder-mcp:review .
docker run -d --name builder-mcp --restart unless-stopped \
  -p 127.0.0.1:8765:8765 \
  --mount 'type=bind,source=<토큰 표 파일>,target=/run/builder/token-table,readonly' \
  --mount 'type=bind,source=<상태 디렉터리>,target=/state' \
  -e GATEWAY_CONNECTION_TOKEN=/run/builder/token-table \
  -e GATEWAY_SQLITE_PATH=/state/gateway.sqlite3 \
  -e 'GATEWAY_ALLOWED_HOSTS=<공개 호스트>,127.0.0.1' \
  builder-mcp:review
docker exec builder-mcp python -m deploy.healthcheck
docker stop builder-mcp
docker start builder-mcp
```

마운트한 토큰 표는 컨테이너 UID 10001에 읽기 권한을 주고 상태 디렉터리는 같은 UID에 쓰기 권한을 준다. 허용 목록은 스킴·포트·경로를 생략한 정확한 호스트 이름의 쉼표 목록이다. 이미지 헬스체크를 위해 `127.0.0.1`을 포함한다. 로드밸런서가 별도 헬스 Host를 쓰면 먼저 실제 값을 확인한다. VM 외부 로드밸런서가 직접 접근할 때는 대상의 사설 인터페이스에 포트를 게시하고 로드밸런서에서만 접근하도록 제한한다. 관리형 플랫폼에는 내부 포트 8765와 GET `/healthz`를 지정하고 공개 프런트에서만 TLS를 받는다.

GET·HEAD `/healthz`는 프로세스의 HTTP 응답을 확인한다. 연결 준비는 인증된 MCP 초기화와 도구 목록 조회로 별도 판정한다.

## nginx 리버스 프록시 예시

공인 인증서를 설치한 VM에서 사용한다. `<공개 호스트>`와 인증서 경로 자리 표시자를 운영 설정으로 바꾼다. MCP의 Host, 인증 헤더와 세션 헤더를 전달하고 프록시의 응답 버퍼링을 끈다. 인증 헤더와 요청 본문은 로그 형식에 추가하지 않는다.

```nginx
server {
    listen 443 ssl;
    server_name <공개 호스트>;
    ssl_certificate "<인증서 체인 경로>";
    ssl_certificate_key "<인증서 개인키 경로>";

    location = /mcp {
        proxy_pass http://127.0.0.1:8765;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Connection "";
        proxy_set_header Authorization $http_authorization;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
        proxy_buffering off;
        proxy_request_buffering off;
        proxy_read_timeout 1800s;
    }

    location = /healthz {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
    }

    location / {
        return 404;
    }
}
```

관리형 TLS 또는 로드밸런서를 쓸 때도 원래 Host, 인증 헤더, 세션 헤더 전달과 스트리밍 동작을 확인한다. 유휴 스트림과 POST 요청의 시간 제한을 각각 확인한다. 이 설정 예시와 Docker 명령은 실행 환경을 마련한 뒤 확인한다.

## 배포 전 로컬 점검

저장소 루트에서 아래 블록을 실행한다. 외부 환경을 상속하지 않는 셸에서 임시 합성 토큰 표만 사용한다. 포트 8765는 점검 전에 비어 있어야 한다.

```bash
env -i PATH=/usr/bin:/bin bash <<'LOCAL_CHECK'
set -euo pipefail
py=/home/box/gate-venv-t/bin/python
work=$(mktemp -d)
pid=
trap 'if [ -n "$pid" ]; then kill -TERM "$pid" 2>/dev/null || true; wait "$pid" || true; fi; rm -rf -- "$work"' EXIT
export PYTHONPATH=gateway:. PYTHONDONTWRITEBYTECODE=1
export DEMO_MODE=1 BUILDER_SURFACE=mcp BUILDER_PORT=8765
export GATEWAY_SCENARIO=S1 GATEWAY_MCP_HTTP_HOST=127.0.0.1
export GATEWAY_ALLOWED_HOSTS=127.0.0.1,builder.example.invalid
export GATEWAY_CONNECTION_TOKEN="$work/tokens.json"
export GATEWAY_SQLITE_PATH="$work/gateway.sqlite3"

"$py" -B -c 'import os; from pathlib import Path; from deploy.local_support import write_token_table; write_token_table(Path(os.environ["GATEWAY_CONNECTION_TOKEN"]))'
"$py" deploy/env_template.py --print > "$work/template"
awk 'BEGIN {for (name in ENVIRON) allowed[name]=1} /^[A-Z_]+=$/ {name=substr($0, 1, length($0)-1); if (name in allowed) print name "=" ENVIRON[name]}' "$work/template" > "$work/builder.env"
"$py" deploy/env_template.py --check "$work/builder.env"
"$py" deploy/env_check.py --strict
"$py" deploy/startup_check.py --strict

start_builder() {
    "$py" -m deploy.builder_app > "$work/builder.log" 2>&1 &
    pid=$!
    for attempt in {1..30}; do
        if "$py" -m deploy.healthcheck 2>"$work/health.log"; then return; fi
        sleep 1
    done
    "$py" -m deploy.healthcheck
}

stop_builder() {
    kill -TERM "$pid"
    wait "$pid" || test "$?" -eq 143
    pid=
}

start_builder
"$py" deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp --extra
test "$(curl --noproxy '*' -fsS -o /dev/null -w '%{http_code}' -H 'Host: builder.example.invalid' http://127.0.0.1:8765/healthz)" = 200
test "$(curl --noproxy '*' -sS -o /dev/null -w '%{http_code}' -H 'Host: rejected.example.invalid' http://127.0.0.1:8765/healthz)" = 400
stop_builder
if "$py" -m deploy.healthcheck; then exit 1; fi
"$py" deploy/startup_check.py --strict
start_builder
stop_builder
"$py" deploy/smoke_local.py --only mcp --only S1 --only S2 --only S3
LOCAL_CHECK
```

템플릿, 환경, 기동 점검이 모두 종료 코드 0이었다. 엔드포인트 점검 14개가 통과했고 허용 Host는 200, 허용 목록 밖 Host는 400이었다. 종료 후 헬스체크에서 연결 거절을 확인했다. 같은 SQLite 경로로 재기동한 뒤 헬스체크가 통과했다. MCP 스모크와 공식 S1~S3 감사 루트 확인도 통과했다.

## 장애 대응

| 증상 | 확인 | 복구 |
| --- | --- | --- |
| 서버 내려감 | 프로세스 종료 상태, 루프백 `/healthz`, 헬스 로그와 볼륨 권한을 본다. 로컬에서 종료 후 연결 거절과 재기동 후 200을 확인했다 | 검수 이미지와 기존 볼륨으로 단일 인스턴스를 재기동하고 헬스, MCP 초기화, 도구 목록을 순서대로 확인한다 |
| 인증서 만료 | 공개 호스트의 만료일, 도메인 일치 여부와 인증서 체인을 확인한다. 루프백 TLS에서 만료 인증서 거절과 교체 후 연결을 확인했다 | 인증서를 갱신하거나 관리형 도메인 검증을 복구하고 같은 호스트에서 신뢰 체인을 확인한다 |
| 호스트 거절 | 400 `invalid_host`와 앱이 받은 Host를 확인한다. 로컬 재현에서 허용 200, 거절 400을 확인했다 | 프록시의 Host 전달과 정확한 호스트 이름 목록을 고치고 루프백 헬스와 공개 URL을 재확인한다 |
| 연결 시간 초과 | TCP 접속, TLS 협상, 헬스 응답, MCP 초기화, 첫 스트림 응답 중 지연 구간을 구분한다. 기존 로컬 시험에서 POST 시간 초과 504와 GET 스트림 동작을 확인했다 | 백엔드 상태와 프록시 버퍼링·유휴 제한을 확인하고 마지막 정상 설정을 복구한다. 쓰기 요청을 재시도하기 전에 기존 호출 결과를 확인한다 |

## 사용자 확인 대기

| 항목 | 사용자 확인 또는 작업 |
| --- | --- |
| 운영 후보와 비용 | 호스팅 후보, 계정, 과금 및 심사 종료 시각까지의 운영을 승인한다 |
| 공개 주소 | DNS, TLS 인증서 소유권과 복구 담당자를 확정한다 |
| 연결 토큰 | 행위자에 맞는 토큰의 비밀 주입과 빌더 연결 헤더 입력을 수행한다 |
| 빌더 접근 | 워크스페이스와 외부 MCP 연결 권한을 확인한다. 연결 후 도구 목록을 확인한다 |
| 검수와 심사 | Agent 릴리즈 검수·배포 일정과 심사위원 접근 정보 전달 경로를 확인한다 |
