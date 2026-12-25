보안 감사 대상

- `deploy/builder_app.py`에서 Host 검사 경계를 포함한 요청 로그의 필드와 신호 처리 후 요청 정리 순서를 확인한다.
- `deploy/tests/test_builder_request_log.py`에서 실제 HTTP 응답, 토큰 누출 여부, 기본 설정, 신호 종료를 확인한다.
- `security/properties.md`에서 LIVE-P551과 시험 노드 연결을 확인한다.

## 기준

`wt-r21`의 시작 HEAD와 작업 사본의 `integration/r21` 기준은 모두 `ab565680f127416c1dbcc07b801f3e6a6fe566ae`다. 기준 커밋에 `f10a873`가 포함되어 있다. 동결일은 2026-12-09다.

## 기존 요청 처리

1. 기동 시 고정 데모 모드와 표면 설정, 본문 크기 및 POST 제한 시간을 검사한다. MCP는 `/health`, `/mcp`, 데모는 `/demo/run`, `/demo/health`, `/demo/state`, `/demo/approval`을 연다. 선택적으로 MCP 이름과 도구 별칭을 적용한다. Uvicorn은 lifespan 시작 후 리스너를 열고 LIVE-P536 준비 줄을 출력한다.
2. Host 검사는 유효하지 않은 HTTP 요청에 JSON 400 `invalid_host`를 반환한다. WebSocket은 1008로 닫는다. 빌더는 lifespan을 하위 앱으로 전달한다.
3. 공통 `/healthz`의 GET은 하위 앱을 거치지 않고 JSON 200을 반환한다. HEAD는 같은 헤더와 빈 본문을 반환한다. 표면에 없는 경로는 JSON 404 `not_found`를 반환한다. `/health`와 데모 GET 경로의 HEAD는 GET 응답 헤더를 재사용한다.
4. POST의 제한 시간이 응답 시작 전에 지나면 JSON 504 `request_timeout`을 반환한다. 시작한 응답에서 발생한 시간 초과는 상위로 전달한다. 일반 본문 메서드는 선언 길이와 실제 길이를 검사하고 초과 시 JSON 413 `body_too_large`를 반환한다. 읽는 중 연결이 끊기면 반환하고, 읽은 본문은 하위 앱에 한 번 재생한다. `/demo/run`에는 하위 앱의 1024바이트 상한을 적용한다.
5. 데모 경로의 허용 메서드가 아니면 JSON 405와 `Allow` 헤더를 반환한다. 데모 실행 200 JSON에는 `summary`를 더해 본문 길이를 다시 계산한다. 데모 상태·건강은 JSON, 승인 화면은 HTML이다. MCP 인증 실패는 401 JSON-RPC와 `WWW-Authenticate: Bearer`를 반환한다. 인증된 요청은 하위 MCP 앱이 JSON-RPC 및 SSE를 처리한다.

기존 시험은 빌더의 요청 경계, 응답 행렬, 준비 줄, 공식 감사 루트와 교차 재생, MCP 세션과 별칭을 다룬다. 배포 보조 시험은 엔드포인트 점검과 JSON 보고서, 로컬 스모크, 환경·기동 점검, Docker 복사·의존성 핀, 절차서 일치를 다룬다.

## 사용법과 로그 경계

기존 빌더 실행 환경에서 `BUILDER_REQUEST_LOG=1 python -m deploy.builder_app`로 요청 로그를 켠다. 변수를 생략하거나 `BUILDER_REQUEST_LOG=0`으로 설정하면 요청 로그가 꺼진다. 시작과 종료 줄은 두 설정 모두에서 출력된다.

HTTP 요청의 ASGI 처리 종료 시 `method`, `path`, `status`, `response_bytes`를 표준 출력에 JSON 한 줄로 기록한다. 등록된 경로와 표준 메서드만 그대로 출력하며 나머지는 `<unknown>`으로 표시한다. 쿼리, 헤더, 본문, 시각은 출력에서 제외한다. 응답 바이트 수는 ASGI가 넘긴 본문 청크 길이의 합이며 HEAD는 0이다. ASGI 응답 시작 메시지가 없으면 상태는 `null`이다. HTTP 파서 단계의 거부는 ASGI 경계 밖에서 처리된다. Uvicorn 기본 접근 로그는 비활성화했다.

SIGTERM과 SIGINT는 Uvicorn의 정상 종료를 시작한다. Uvicorn이 새 연결 접수를 닫고 진행 중인 요청과 lifespan 종료를 기다린 뒤 `builder-stop`을 출력한다. 진행 중인 스트리밍 연결의 수명에 따라 종료 대기 시간이 늘어날 수 있다.

## 실제 서버 검증

지정된 가상 환경에서 루프백의 임시 포트로 데모 표면을 세 번 띄웠다. 임시 토큰 표의 합성 값 네 개를 요청 헤더, 쿼리, 미등록 경로, 잘못된 JSON 본문에 넣었다. 각 실행에서 표준 출력과 표준 오류를 각 토큰 값으로 `rg -Fq` 검색했다.

| 요청 또는 동작 | 실제 응답 | 로그 활성 상태의 표준 출력 |
| --- | --- | --- |
| GET /healthz와 합성 쿼리·인증 헤더 | 200, 31바이트 | `{"method":"GET","path":"/healthz","status":200,"response_bytes":31}` |
| 미등록 경로 GET | 404, 21바이트 | `{"method":"GET","path":"<unknown>","status":404,"response_bytes":21}` |
| 잘못된 Host로 HEAD /healthz | 400, 0바이트 | `{"method":"HEAD","path":"/healthz","status":400,"response_bytes":0}` |
| 진행 중 요청 확인용 별도 GET /healthz | 200, 31바이트 | `{"method":"GET","path":"/healthz","status":200,"response_bytes":31}` |
| 신호 뒤 남은 잘못된 JSON을 보낸 POST /demo/run | 400, 29바이트, `{"error":"body must be JSON"}` | `{"method":"POST","path":"/demo/run","status":400,"response_bytes":29}` |

| 설정 | 시작한 PID와 종료 신호 | 실제 종료 결과 | 토큰 문자열 검색 |
| --- | --- | --- | --- |
| `1` | 3747482, SIGTERM | 진행 중 POST 완료, JSON 5줄 뒤 `builder-stop` 1줄, 코드 0 | 일치 0건 |
| 미설정 | 3747800, SIGINT | 진행 중 POST 완료, 준비 줄과 `builder-stop`만 출력, 코드 0 | 일치 0건 |
| `0` | 3747893, SIGTERM | 진행 중 POST 완료, 준비 줄과 `builder-stop`만 출력, 코드 0 | 일치 0건 |

각 실행은 POST 본문 1바이트를 전송한 뒤 별도 GET으로 서버 처리를 확인했다. 해당 빌더 PID에만 신호를 보내고 Uvicorn의 연결 종료 대기 메시지를 확인한 뒤 POST의 나머지 본문을 보냈다. 세 실행 모두 `builder-ready mode=demo port=<포트> endpoints=5` 형식을 그대로 출력했다.

## 회귀 검증

| 명령 | 실제 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 74개 통과, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 117개 통과, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | PASS, 1,610개 통과, 1개 건너뜀, 실패·오류 0개 |
| `git diff --check ab56568` | 종료 코드 0 |

LIVE-P551 시험은 `100 Continue`로 서버의 본문 수신 대기를 확인하고 신호를 보낸다. 실제 클라이언트가 받은 응답 바이트 수와 표준 출력 JSON을 대조한다. 기존 deploy 시험의 기대값, M1 18단계 감사 루트, 공식 S1~S3 핀을 수정하지 않았다.

변이 검사 필요 여부는 해당 없음이다. 제품 변경은 `deploy/builder_app.py`에 한정되고 `gateway/gateway` 변경은 없다. 변이 단계는 실행하지 않았다.

## 변경 커밋

| 변경 | SHA |
| --- | --- |
| 구조화 요청 로그 | `957ff3c1540208972590dfa9559ea08c198365a5` |
| 신호 종료 | `ca141604a391895e8d3664f973a61a7f49569d8a` |
| LIVE-P551과 시험 | `d8c5863e0c58b5f90e5219de4271f13974a4a96c` |
| 시험의 요청 수신 동기화 및 검증 대상 코드 최종 커밋 | `26609ec1160877c151954a1d44eaa7011899a1af` |
