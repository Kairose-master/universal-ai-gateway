# 빌더 배포 엔드포인트 점검 절차

r22 묶음 3 통합 커밋 `89f9662` 이후에 적용한다. 동결일은 2026-12-09다. (속성 ID 없음)

2026-12-05 확인: 빌더는 Streamable HTTP MCP만 등록한다. 점검 대상은 기본 표면 `mcp`의 `/mcp`다. 형식과 배포 유형은 [빌더용 ASGI 어댑터](builder.md)와 [빌더 인수인계](../handoff/BUILDER_HANDOFF.md) 3절을 본다.

## 배포 당일 실행

1. 배포한 빌더와 같은 리비전의 저장소 루트에서 `httpx`가 설치된 Python으로 실행한다. `deploy/Dockerfile` 27행의 COPY가 `deploy/endpoint_check.py`를 이미지의 `/app/deploy/`에 복사하므로 컨테이너 안에서도 `docker exec`로 같은 명령을 실행할 수 있다.
2. 배포 설정의 `BUILDER_SURFACE`와 리스너 주소를 확인한다. 아래 예시는 점검 프로세스에서 루프백 포트 8765로 빌더에 접속할 수 있는 경우다. 포트 매핑을 사용하면 `--base`에 점검 프로세스 기준 주소와 포트를 넣는다.
3. 배포한 표면의 행만 실행하고 표준 출력 JSON과 종료 코드를 보관한다. 종료 코드가 1이면 아래 순서대로 확인하고 수정 후 다시 실행한다.

| 표면 | 명령 |
| --- | --- |
| `mcp` | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp` |
| `demo` | 호스트에서 `python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo`. `docs/builder.md`의 데모 컨테이너는 호스트 포트 8766을 컨테이너 포트 8765에 게시한다. 컨테이너 안에서는 `docker exec <데모 컨테이너> python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`로 실행한다. |

실행 직후 `rc=$?; printf 'exit=%s\n' "$rc"`로 종료 코드를 기록한다.

MCP 빌더를 재배포한 뒤 S1 오너의 연결 토큰을 환경 변수에 주입해 `BUILDER_PROBE_TOKEN=... python -m deploy.tool_probe --base https://<주소>`를 실행한다. 빌더가 밑줄 별칭을 사용하면 `--alias`를 붙인다. 도구 16개와 일정 읽기 뒤 발신 거부, 새 세션의 수신 확인과 발신, 세션 삭제가 모두 통과하고 종료 코드가 0인지 확인한다. JSON 기록이 필요하면 `--json`을 붙인다.

| 옵션 | 기본값 | 처리 |
| --- | --- | --- |
| `--surface {mcp,demo}` | `mcp` | 점검 대상 표면을 고른다. 서버 표면은 `BUILDER_SURFACE`가 결정한다. |
| `--base URL` | `http://127.0.0.1:8765` | 루트 HTTPS URL을 받으며 루프백 주소에는 HTTP도 허용한다. 사용자 정보, 루트 이외의 경로, 쿼리, 프래그먼트를 거부한다. 포트는 지정할 경우 1–65535다. |
| `-h`, `--help` | 해당 없음 | 도움말을 출력하고 종료한다. |

요청 제한 시간은 10초다. 클라이언트는 환경 프록시를 사용하지 않고 리다이렉트를 따르지 않는다. 요청마다 쿠키를 비운다.

## 표면별 점검 항목

점검 항목은 출력의 `method`, `path`, `expected_status`로 식별한다. 같은 `GET /healthz`가 두 번 나오므로 기대 상태 200과 400을 함께 확인한다.

### `mcp`

| 항목 | 기대 상태 및 확인 내용 |
| --- | --- |
| `GET /healthz` (기본 Host) | 200. JSON `{"ok":true,"mode":"demo-fixed"}`와 실제 바이트 길이에 맞는 `Content-Length` |
| `HEAD /healthz` | 200. 빈 본문. `Content-Type`과 `Content-Length`가 앞선 GET 응답과 일치 |
| `GET /health` | 200. JSON `ok`가 참 |
| `POST /mcp` | 401. 인증 없이 빈 JSON 객체를 보낸다. `WWW-Authenticate` 값은 대소문자 구분 없이 `Bearer`이며, JSON은 `{"jsonrpc":"2.0","id":null,"error":{"code":-32001,"message":"authentication_failed"}}`다. |
| `POST /demo/run` | 404 |
| `GET /demo/state` | 404 |
| `GET /demo/health` | 404 |
| `GET /demo/approval` | 404 |
| `GET /admin` | 404 |
| `GET /docs` | 404 |
| `GET /healthz` (목록 밖 Host) | 400과 본문 `{"error":"invalid_host"}`, 미디어 타입 `application/json`을 검사한다. 접속 주소는 그대로 두고 Host 헤더에 `builder-endpoint-check.invalid`를 보낸다. |

### `demo`

| 항목 | 기대 상태 및 확인 내용 |
| --- | --- |
| `GET /healthz` (기본 Host) | 200. JSON `{"ok":true,"mode":"demo-fixed"}`와 실제 바이트 길이에 맞는 `Content-Length` |
| `HEAD /healthz` | 200. 빈 본문. `Content-Type`과 `Content-Length`가 앞선 GET 응답과 일치 |
| `POST /demo/run` | 200. `X-Demo-Read-Only: 1`과 `{"scenario":"S1","seed":42}`를 보낸다. JSON은 `scenario`가 S1, `pass`가 참, `audit_root`가 `sha256:` 뒤에 소문자 16진수 64자리, `state`가 객체여야 한다. |
| `GET /demo/state` | 200. JSON의 `scenario`는 `null` 또는 S1·S2·S3, `seed`는 42, `ended`는 불리언, `memory`와 `counters`는 객체다. |
| `GET /demo/health` | 200. JSON의 `ok`와 `demo_mode`가 참 |
| `GET /demo/approval` | 200. 미디어 타입 `text/html`, 대소문자 구분 없이 `<!doctype html>`로 시작하는 본문, 정확한 `<title>S3 승인 대기</title>` 포함 |
| `GET /health` | 404 |
| `POST /mcp` | 404 |
| `GET /admin` | 404 |
| `GET /docs` | 404 |
| `GET /healthz` (목록 밖 Host) | 400과 본문 `{"error":"invalid_host"}`, 미디어 타입 `application/json`을 검사한다. 접속 주소는 그대로 두고 Host 헤더에 `builder-endpoint-check.invalid`를 보낸다. |

표의 모든 404는 JSON 본문 `{"error":"not_found"}`까지 검사한다. `/demo/run`의 감사 루트 점검 범위는 형식이다.

| 종료 코드 | 출력과 의미 |
| --- | --- |
| 0 | 모든 항목이 참이면 `ok: true`, `surface`, `checks`를 JSON으로 출력한다. 도움말 요청은 도움말 텍스트를 출력한다. |
| 1 | 항목 하나라도 실패하면 `ok: false`, `surface`, `checks`를 출력한다. 인자 오류는 `{"ok": false, "error": "invalid_arguments"}`, URL 검증 오류는 `{"ok": false, "error": "invalid_base"}`를 출력한다. |

`checks`의 각 행에는 실제 `status`, 응답 본문의 바이트 수 `length`, 판정 `ok`가 들어간다. HTTP 요청 예외가 발생한 행은 `status`와 `length`가 `null`이다.

## 로컬 실측

| 출력의 `surface` | `--base` | 출력 요약 | 종료 코드 |
| --- | --- | --- | --- |
| `mcp` | `http://127.0.0.1:34233` | `ok: true`, 11/11 참. 200 3건, 401 1건, 404 6건, 400 1건 | 0 |
| `demo` | `http://127.0.0.1:48697` | `ok: true`, 11/11 참. 200 6건, 404 4건, 400 1건 | 0 |

작업 기준 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`에서 `python -m deploy.builder_app`을 표면별로 한 번씩 실행했다. 임시 디렉터리에 합성 토큰 표와 표면별 SQLite 파일을 두고 `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `GATEWAY_ALLOWED_HOSTS=127.0.0.1`을 설정했다. 준비 응답을 확인한 뒤 해당 표면의 점검 명령을 한 번 실행했다. 모든 HTTP 연결은 루프백으로 보냈다. 점검이 끝난 뒤 직접 띄운 두 PID를 종료하고 회수했다.

## 실패 확인 순서

오류 JSON에 `error`가 있으면 명령의 옵션과 URL을 먼저 바로잡는다. `checks`가 있으면 다음 순서로 확인한다.

| 순서 | 점검 항목 | 확인할 내용 |
| --- | --- | --- |
| 1. 포트 | `GET /healthz` (200), `HEAD /healthz` | 상태가 `null`이면 `--base`의 포트와 `BUILDER_PORT`, 포트 매핑, 바인드 주소, 기동 로그를 확인한다. 다른 서비스 응답이 섞였는지 GET 본문과 HEAD 헤더를 대조한다. 이미지의 HEALTHCHECK는 컨테이너 포트 8765를 사용한다. |
| 2. Host 거절 응답 | `GET /healthz` (200 및 400) | 기본 Host는 200이어야 한다. 목록 밖 Host는 400과 본문 `{"error":"invalid_host"}`, 미디어 타입 `application/json`이어야 한다. `GATEWAY_ALLOWED_HOSTS`의 정확한 호스트 이름과 프록시의 Host 전달 설정을 확인한다. |
| 3. 토큰 표 | `POST /mcp` (401), `GET /healthz` (200) | `GATEWAY_CONNECTION_TOKEN`이 없으면 서버는 종료하지 않고 "토큰 표 없음" 상태로 떠서 `initialize`·`tools/list`만 응답하고 `tools/call`은 모두 401이다. 토큰을 넣었는데 리스너가 열리지 않으면 기동 로그에서 `GATEWAY_CONNECTION_TOKEN` 적재 오류를 찾는다. 인라인 JSON 객체 또는 빌더 프로세스에서 읽을 수 있는 파일 경로인지, 필수 행위자별 토큰이 있고 값이 서로 다른지 확인한다. 값은 출력하지 않는다. 리스너가 열리면 인증 헤더 없이 받은 401의 Bearer 챌린지와 JSON-RPC 오류를 확인한다. `POST /mcp`가 404라면 서버 표면과 `--surface`를 대조한다. |
| 4. 정적 파일 경로 | `GET /demo/approval` (200), `GET /docs` (404) | `/demo/approval`은 `gateway/gateway/api.py`가 등록하고 `gateway/gateway/demo_approval.py`가 HTML과 인라인 CSS를 렌더링한다. 404 또는 다른 HTML이면 표면 설정, 프록시의 경로 재작성 및 정적 문서 루트 설정, 이미지의 `/app/gateway/demo_approval.py` 포함 여부를 확인한다. `/docs`의 404도 확인해 다른 웹 앱이나 파일 제공 경로에 연결되었는지 확인한다. |
