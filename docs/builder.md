# 빌더용 ASGI 어댑터

빌더 엔드포인트는 기본 MCP 프로세스에서 제공한다. 고정 데모는 별도 프로세스에서 제공한다. 운영에서는 데모 경로를 MCP와 같은 프로세스에 넣지 않는다. 데모 프로세스의 FastAPI 앱은 기동할 때 공식 S1·S2·S3의 seed 42 응답을 캐시에 채운다. 같은 입력에는 같은 본문 바이트를 반환한다.

| 메서드와 경로 | 표면 | 처리 |
| --- | --- | --- |
| `GET /healthz` | MCP, 데모 | 어댑터가 도구 호출과 DB 접근 없이 `200 {"ok":true,"mode":"demo-fixed"}`를 반환한다. |
| `GET /health` | MCP | MCP 서버의 상태 확인으로 위임한다. |
| `GET, POST, DELETE /mcp` | MCP | MCP Streamable HTTP 서버로 위임한다. 연결 인증에 `Authorization: Bearer` 헤더를 사용한다. MCP 프로세스는 ASGI lifespan에서 세션 관리자를 시작한다. |
| `POST /demo/run` | 데모 | FastAPI가 S1·S2·S3의 seed 42 요청에 캐시된 판정과 감사 루트를 반환한다. |
| `GET /demo/health` | 데모 | FastAPI 데모 상태를 반환한다. |
| `GET /demo/state` | 데모 | FastAPI가 최근 데모 실행의 상태를 반환한다. |
| `GET /demo/approval` | 데모 | FastAPI가 데모 승인 화면을 반환한다. |
| 현재 표면에 등록되지 않은 경로 | MCP, 데모 | 어댑터가 `404 {"error":"not_found"}`를 반환한다. |

MCP 프로세스는 데모 앱 생성과 공식 캐시 준비를 생략한다. 데모 프로세스는 FastAPI 앱만 시작한다.

## 환경변수

| 이름 | 기본값 및 설정 |
| --- | --- |
| `BUILDER_SURFACE` | 미설정 시 `mcp`다. `mcp`와 `demo`를 허용하고 나머지 값이면 기동을 거부한다. |
| `BUILDER_MCP_SERVER_NAME` | 미설정 또는 빈 값이면 서버명 `kakao-gateway`를 유지한다. 값이 있으면 MCP `initialize`의 `serverInfo.name`에 적용한다. |
| `BUILDER_TOOL_NAME_ALIAS` | 값이 정확히 `1`일 때 MCP 도구 목록의 이름에서 점을 밑줄로 바꾼다. 기본은 꺼짐이다. |
| `BUILDER_MESH_MESSAGING` | 미설정 시 `1`이다. `mcp` 표면에 mesh 메시징 도구 3개를 붙인다. `0`이면 붙이지 않고 그 밖의 값이면 기동을 거부한다. 격리 켬(기본)에서 메시지는 같은 MCP 세션 안에서만 보이고, 재연결하면 시드 메시지 3건만 있는 처음 상태로 돌아간다. 격리 끔에서는 토큰 주인끼리 노드 하나를 쓴다. |
| `DEMO_MODE` | `1`이 필수다. 로컬 실행 스크립트와 이미지에서 `1`을 설정한다. |
| `GATEWAY_SCENARIO` | 기본 `S1`이다. MCP 서버의 공식 시나리오를 `S1`, `S2`, `S3` 중에서 선택한다. `LIVE`이면 기동을 거부한다. |
| `GATEWAY_MCP_HTTP_HOST` | 기본 `127.0.0.1`이다. 이미지는 컨테이너 안에서 `0.0.0.0`으로 바인드한다. |
| `BUILDER_PORT` | 기본 `8765`다. 정수 `1`–`65535`를 받는다. |
| `GATEWAY_ALLOWED_HOSTS` | 기본 `localhost,127.0.0.1`이다. 허용할 Host 이름을 쉼표로 구분한다. 포트는 보지 않고 대소문자를 무시해 정확히 비교한다. 와일드카드는 없다. 목록 밖 Host는 `/healthz`를 포함해 `400 {"error":"invalid_host"}`다. 값을 주면 기본값을 대체하므로, 공개 호스트 이름과 함께 컨테이너 HEALTHCHECK용 `127.0.0.1`도 넣는다(예: `gw.example.com,127.0.0.1`). 형식이 틀리면 기동을 거부한다. |
| `BUILDER_MAX_BODY_BYTES` | 기본 `65536`이다. 정수 `1`부터 파이썬의 `sys.maxsize - 1`까지 받는다. |
| `BUILDER_REQUEST_TIMEOUT_SECONDS` | 기본 `30`이다. 정수 `1`–`300`을 받는다. |
| `GATEWAY_CONNECTION_TOKEN` | 연결 토큰 표를 지정한다. 로컬 스크립트는 임시 파일 경로를 설정한다. 컨테이너에는 읽기 전용 파일의 컨테이너 경로를 설정한다. |
| `GATEWAY_SQLITE_PATH` | MCP 상태 저장용 SQLite 파일 경로다. 로컬 스크립트는 임시 경로를 설정하고, 이미지는 `/tmp/gateway.sqlite3`을 사용한다. |
| `PYTHON` | 로컬 실행 스크립트의 기본값은 `python`이다. `env_check.py`는 빈 값과 공백만 있는 값을 거부한다. |

도구 별칭을 켜면 공식 도구 13개, 메시징 도구 3개(`BUILDER_MESH_MESSAGING=0`이면 제외), 등록된 외부 도구의 목록을 기준으로 기동 시 매핑을 만든다. 예를 들어 `gw.calendar.availability`가 `gw_calendar_availability`로 표시된다. 여러 도구가 같은 별칭을 쓰게 되면 기동을 거부한다. 별칭으로 받은 `tools/call`은 계약의 원래 도구 ID로 집행하며 감사 레코드의 `tool`에도 원래 ID를 기록한다.

어댑터는 위임 대상인 POST·PUT·PATCH·DELETE 요청의 선언 길이와 실제 수신 길이를 검사한다. 초과하면 `413 {"error":"body_too_large"}`를 반환한다. `/demo/run`은 FastAPI가 기본 1024바이트 상한과 자체 시간 제한 5초를 적용한다. 어댑터는 본문 수신을 포함한 POST 요청에 별도로 시간 상한을 적용한다. 이 상한의 기본값은 30초이며 `BUILDER_REQUEST_TIMEOUT_SECONDS`로 설정한다. 응답 시작 전에 시간을 넘기면 `504 {"error":"request_timeout"}`를 반환한다. `GET /mcp`의 SSE 스트림은 어댑터 시간 제한에서 제외한다.

## 배포 전 점검

저장소 루트에서 게이트웨이 의존성이 설치된 파이썬으로 두 점검을 실행한다. 실제 설정을 확인할 때는 점검 대상 환경변수를 설정한 상태에서 실행한다.

### 환경변수 점검

`env_check.py`는 필수 설정과 선택 설정의 형식 및 범위를 검사한다. `GATEWAY_ALLOWED_HOSTS`의 형식이 잘못되면 기동 시 `gateway/gateway/host_check.py`의 `allowed_hosts`가 거부한다. `GATEWAY_CONNECTION_TOKEN`은 공백 이외의 문자가 있는지만 확인하며 토큰 표 파일은 열지 않는다. 다음 예는 활성 가상환경의 파이썬을 찾을 수 있도록 `PATH`를 전달한다. 토큰 표는 예시 경로를 사용한다.

```sh
env -i PATH="$PATH" DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/tmp/builder-token-table.json \
  python -B deploy/env_check.py
```

위 실행은 출력 없이 종료 코드 `0`을 반환했다. 필수 설정을 빼고 실행하면 종료 코드 `1`을 반환하고 누락되거나 잘못된 변수의 이름만 표준 오류에 한 줄씩 출력한다.

```sh
env -i PATH="$PATH" python -B deploy/env_check.py
```

```text
DEMO_MODE
GATEWAY_CONNECTION_TOKEN
```

### 기동 조건 점검

`startup_check.py`는 Python 3.11 이상, 의존성 임포트, 데이터 디렉터리 쓰기, IPv4 루프백 포트 바인드를 검사한다. 데이터 디렉터리는 `GATEWAY_SQLITE_PATH`의 상위 디렉터리이며, 경로를 지정하지 않으면 시스템 임시 디렉터리를 사용한다. 로컬 프로세스와 `startup_check.py`의 기본 포트는 `8765`이며 `BUILDER_PORT`로 바꿀 수 있다. 이미지의 `HEALTHCHECK`는 포트 `8765`로 고정되어 있으므로 컨테이너의 `BUILDER_PORT`는 `8765`로 둔다. 점검용 임시 파일과 소켓은 점검이 끝나면 정리한다. 서버 종료 직후 포트에 TIME-WAIT 소켓만 남아 있어도 포트 바인드 점검은 통과한다.

```sh
env -i PATH="$PATH" BUILDER_PORT=18765 python -B deploy/startup_check.py
```

```text
OK python
OK imports
OK data_directory
OK port
```

모든 점검을 통과하면 종료 코드 `0`을 반환한다. 실패한 항목이 하나라도 있으면 종료 코드 `1`을 반환하고 표준 출력에 항목별 결과를 표시한다. 다음은 `BUILDER_PORT=65536`으로 실행했을 때의 출력이다.

```text
OK python
OK imports
OK data_directory
FAIL port: BUILDER_PORT must be an integer between 1 and 65535
```

## 로컬 실행

저장소 루트에서 게이트웨이가 설치된 파이썬을 지정해 실행한다. 실행 스크립트는 임시 토큰 표를 권한 `0600`으로 만들고 임시 SQLite 경로를 지정한다. 종료 시 임시 디렉터리를 정리한다.

```sh
PYTHON=python ./deploy/run_local.sh
```

위 명령은 기본 MCP 프로세스를 실행한다. 데모가 필요하면 다른 터미널에서 다른 포트를 지정해 별도 프로세스를 시작한다.

```sh
BUILDER_SURFACE=demo BUILDER_PORT=8766 PYTHON=python ./deploy/run_local.sh
```

로컬 스모크는 별도 루프백 포트에서 두 프로세스를 확인한다. 두 프로세스 모두 `HEAD /healthz`가 본문 없이 200을 반환하는지 확인한다. MCP에서는 `/healthz`의 200, Bearer 없는 `/mcp`의 401, 65537바이트 본문의 413, 미등록 경로와 `POST /demo/run`의 404를 검사한다. 데모에서는 공식 시나리오별로 seed 42 응답을 세 번 받아 바이트 동일성, `pass`, `EXPECTED_V3` 감사 루트를 검사한다. 본문 SHA-256과 감사 루트를 출력한다. 데모 표면에는 `endpoint_check.py`의 점검 11건을 적용한다. seed 42로 `S1, S2, S3, S1, S3, S2` 순서로 교차 실행해 시나리오별 응답 바이트가 같고 각 실행 직후 `GET /demo/state`의 스냅샷이 직전 응답의 `state`와 같은지 확인한다. 데모 프로세스의 `POST /mcp`와 `GET /health`가 각각 404를 반환하는지도 확인한다.

```sh
python deploy/smoke_local.py
```

## 컨테이너

저장소 루트를 빌드 컨텍스트로 사용한다.

```sh
docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
```

호스트에서 절대 경로 `TOKEN_TABLE`에 별도로 준비한 토큰 표를 지정한다. 컨테이너 UID `10001`이 읽을 수 있도록 파일 권한을 설정한다. 호스트에는 루프백으로만 게시한다.

```sh
docker run --rm -p 127.0.0.1:8765:8765 \
  --mount "type=bind,src=${TOKEN_TABLE:?},dst=/run/gateway-tokens.json,readonly" \
  -e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json \
  kakao-gateway-builder:local
```

데모가 필요하면 같은 이미지를 호스트 포트 `8766`에 한 번 더 띄운다. 컨테이너 안에서는 두 인스턴스 모두 이미지 기본 포트 `8765`를 사용한다.

```sh
docker run --rm -p 127.0.0.1:8766:8765 \
  --mount "type=bind,src=${TOKEN_TABLE:?},dst=/run/gateway-tokens.json,readonly" \
  -e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json \
  -e BUILDER_SURFACE=demo \
  kakao-gateway-builder:local
```

GitHub Actions의 컨테이너 스모크는 임시 토큰 표를 사용해 기본 MCP 표면의 `/healthz` 200, Bearer 없는 `/mcp` 401, `POST /demo/run` 404를 검사한다.

예시 명령 `./deploy/deploy.sh registry.example.com/team`은 이미지 빌드·태그·푸시 명령을 `DRY RUN:` 줄로 출력한다. `REGISTRY[/NAMESPACE]`는 레지스트리와 선택 네임스페이스를 나타내는 사용법 표기다.

## 빌더에서 확인한 사실 (2026-12-05)

워크스페이스 이름 `범용 AI 게이트웨이`는 만들어 두었다. 외부 도구는 리소스 > MCP Server로만 붙인다.

| 항목 | 확인한 내용 |
| --- | --- |
| 엔드포인트 형식 | Streamable HTTP MCP만 등록할 수 있다. REST나 웹훅을 등록하는 화면은 없다. |
| 배포 경로 | (a) Git 소스 빌드: Git URL, 브랜치/ref(기본 `main`), Dockerfile 경로(기본 `Dockerfile`), 비공개 저장소용 PAT. (b) 컨테이너 이미지 등록. (c) 외부 MCP 연결: MCP URL과 인증 헤더 키/값을 최대 10개. |
| 인증 | 이 저장소의 MCP는 `Authorization: Bearer` 연결 토큰을 쓴다. 빌더 (c) 화면은 인증 헤더 키/값을 최대 10개까지 받는다. |
| Agent | 이름, Slug(변경 불가), 설명으로 만든다. 주소는 `https://{slug}.{domain}/agent/v1/run`이다. |
| 도구 메타데이터 | 서버명·도구명의 문자 규칙과 annotations 필수 여부는 안내서에 아직 없다. |
| 제출 뒤 운영 | 12/21까지 유지·재배포 범위는 운영 안내를 추가로 확인한다. |

이 저장소의 기본 MCP 표면은 `POST /mcp`(Streamable HTTP)다. 구현은 `gateway/adapters/mcp_server.py`의 `StreamableHTTPGateway`와 `deploy/builder_app.py`(기본 `BUILDER_SURFACE=mcp`)다. 공식 시나리오(S1~S3) 도구는 `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`다. 호출은 `Gateway.call`·`propose_plan`으로 기존 집행점을 거친다. T2 도구는 오너 승인 레코드를 인자로 넘기며, 승인이나 grant를 우회하는 도구는 없다. 이미지 기본값은 `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`이다.

빌더 엔드포인트(`deploy/builder_app.py`)의 `gw.*` 도구 13개는 위 목록 그대로다. 비서 간 메시지는 mesh 게이트웨이 노드(:9100) 경로이며, `POST /v1/message/send`, `POST /v1/message/inbox`, `POST /v1/message/ack`, `POST /v1/message/outbox`를 쓴다.

## 배포 유형별 사용

| 유형 | 사용 방법 |
| --- | --- |
| (a) Git 소스 빌드 | 추천. Git URL은 비공개 저장소 주소, 브랜치는 `feat/r21-multihost`, Dockerfile 경로는 `deploy/Dockerfile`로 넣는다. 빌드 컨텍스트는 저장소 루트와 맞다. `deploy/`를 컨텍스트로 두면 COPY 경로가 없다. 저장소는 공개로 바꾸지 않는다. PAT는 빌더 폼에 직접 넣고, 값은 문서에 적지 않는다. 컨테이너 포트는 8765다. |
| (b) 컨테이너 이미지 등록 | `deploy/Dockerfile`로 만든 이미지를 레지스트리에 올린 뒤 등록한다. 레지스트리 로그인 정보가 더 필요하다. |
| (c) 외부 MCP 연결 | 공개 HTTPS의 `/mcp`와 `Authorization` 헤더를 등록한다. 공개 터널은 별도 확인 없이 열지 않는다. |

## 실제 배포에 필요한 사용자 확인

- 빌더 계정과 대상 환경의 배포 권한을 확인한다.
- 비공개 저장소 읽기용 PAT를 빌더 Git 소스 폼에 직접 입력한다. 저장소는 공개로 바꾸지 않는다.
- `GATEWAY_CONNECTION_TOKEN` 토큰 표를 시크릿으로 주입한다. 값은 문서에 적지 않는다.
- 배포 후 부여된 호스트 이름을 `GATEWAY_ALLOWED_HOSTS`에 `127.0.0.1`과 함께 넣는다. 값을 주면 기본값 `localhost,127.0.0.1`을 대체한다.
- 심사위원 접근 정보 제출 방식을 확인한다.
- Agent 이름·Slug·설명을 확정한다. Slug는 나중에 바꿀 수 없다. 후보 예는 [빌더 인수인계](../handoff/BUILDER_HANDOFF.md) 3절이다.

## 배포 당일 점검

[빌더 배포 엔드포인트 점검 절차](builder-endpoint-runbook.md)에 따라 배포한 표면을 점검한다.

저장소 루트에서 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`를 실행한다. `--base`에는 점검할 주소를 지정하고, 데모 표면은 `--surface demo`를 사용한다.

## 제한 사항

도구 annotations와 서버명·도구 이름 문자 규칙은 안내서에 명시되면 맞춘다. 고정 데모 HTTP 경로(`BUILDER_SURFACE=demo`)는 현재 FastAPI의 인증 정책을 따르며, 빌더에는 MCP 표면만 등록한다. 컨테이너 점검 절차는 GitHub Actions의 `deploy-smoke.yml`에 있다. 이 작업 박스에는 Docker 데몬이 없어 여기서 이미지를 띄우지 못했다.

q116 병합 뒤 기존 `gateway/docs/deploy.md`에 이 문서로 연결하는 한 줄 링크를 추가한다.
