# 빌더 엔드포인트 실행 대조 (q650)

동결(2026-12-09) 전에 `handoff/builder-endpoint-final-0912.md`와 빌더 HTTP 문서의 엔드포인트를 루프백에서 호출한 기록이다. (속성 ID 없음)

- 기준: `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `a40357668cd85292c306d88dce1e2ea9ef6c84d9`. 작업 시작 때 `integration/r21`은 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`이다. `f10a873`은 두 커밋의 조상이다.
- 실행일: 2026-12-04. 파이썬: `/home/box/gate-venv-t/bin/python`.
- `web/` 아래에 빌더 문서는 없다. `web/chat/README.md`의 `/demo/run` 문장은 화면 표시 설명이라 이번 호출 대상에서 뺐다. 경로·상태·필드는 `docs/builder.md`, `docs/builder-endpoint-runbook.md`, `deploy/BUILDER.md`, 그리고 0912 기록의 점검 JSON을 기준으로 했다.
- 서버는 `127.0.0.1`만 사용했다. 외부 네트워크는 쓰지 않았다. 토큰 표는 `deploy/local_support.py`의 `write_token_table`로 `/tmp`에 만든 합성 표(권한 `0600`)이다. 시크릿 파일은 읽지 않았다.
- 프로세스는 작업 사본의 `deploy.builder_app`과 `gateway`·`adapters`를 읽도록 경로를 고정했다. 편집 가능 설치가 가리키는 다른 작업 사본은 임포트하지 않았다.
- 기동: `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `GATEWAY_ALLOWED_HOSTS` 미설정(기본 `localhost,127.0.0.1`).

| 역할 | 주소 | PID |
| --- | --- | --- |
| mcp | `http://127.0.0.1:19065` | 2462130 |
| demo 필드 호출 | `http://127.0.0.1:19066` | 2462133 |
| demo 점검만 | `http://127.0.0.1:19067` | 2487255 |

종료는 위 세 PID에 `kill -TERM`만 보냈다. 세 프로세스 모두 멈췄고 19065·19066·19067은 접속이 거부된다. pkill은 쓰지 않았다.

판정 기호: 일치 = 문서 기대와 실제 응답이 같다. 환경 = 이 환경에서 문서가 말하는 분기에 도달하지 못한다.

## 1. mcp (`19065`)

| # | 메서드 | 경로 | 문서의 기대 | 실제 응답 | 판정 |
| --- | --- | --- | --- | --- | --- |
| 1 | GET | `/healthz` | 200, `{"ok":true,"mode":"demo-fixed"}`, `Content-Length`가 본문 길이와 같다 | 200, `application/json`, 본문 31바이트 `{"ok":true,"mode":"demo-fixed"}`, `Content-Length: 31` | 일치 |
| 2 | HEAD | `/healthz` | 200, 본문 없음, `Content-Type`과 `Content-Length`가 앞선 GET과 같다 | 200, 본문 0바이트. 헤더 집합이 같은 시각의 GET과 같다(`content-type: application/json`, `content-length: 31`) | 일치 |
| 3 | GET | `/health` | 200, JSON `ok`가 참 | 200, `application/json`, 11바이트 `{"ok":true}` | 일치 |
| 4 | POST | `/mcp` | 인증 없는 빈 객체. 401, `WWW-Authenticate`가 `Bearer`, 본문 `{"jsonrpc":"2.0","id":null,"error":{"code":-32001,"message":"authentication_failed"}}` | 401, `WWW-Authenticate: Bearer`, 85바이트, 기대 JSON과 같다 | 일치 |
| 5 | GET | `/mcp` | Bearer 없는 `/mcp`는 401과 `WWW-Authenticate: Bearer` | 401, `WWW-Authenticate: Bearer`, 4행과 같은 85바이트 JSON | 일치 |
| 6 | DELETE | `/mcp` | `GET, POST, DELETE /mcp`에 Bearer. 없으면 401 | 401, 4행과 같은 헤더와 85바이트 JSON | 일치 |
| 7 | POST | `/demo/run` | 404, `{"error":"not_found"}` | 404, `application/json`, 21바이트 `{"error":"not_found"}`. 본문 `{}`도 같은 응답 | 일치 |
| 8 | GET | `/demo/state` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 9 | GET | `/demo/health` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 10 | GET | `/demo/approval` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 11 | GET | `/admin` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 12 | GET | `/docs` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 13 | GET | `/unknown` | 미등록 경로 404 | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 14 | GET | `/healthz` | Host `builder-endpoint-check.invalid`이면 400, `{"error":"invalid_host"}`, `application/json` | 400, `application/json`, 24바이트 `{"error":"invalid_host"}` | 일치 |
| 15 | GET | `/healthz` | 기본 허용 목록의 `localhost` | 200, 1행과 같은 31바이트 | 일치 |
| 16 | POST | `/mcp` | 65537바이트면 413 `{"error":"body_too_large"}` | 413, `application/json`, 26바이트 `{"error":"body_too_large"}` | 일치 |
| 17 | PUT | `/mcp` | 위임 POST·PUT·PATCH·DELETE의 본문이 상한을 넘으면 413 `{"error":"body_too_large"}` | 65537바이트, 413, 16행과 같은 본문 | 일치 |
| 18 | PATCH | `/mcp` | 17행과 같다 | 65537바이트, 413, 16행과 같은 본문 | 일치 |
| 19 | DELETE | `/mcp` | 17행과 같다 | 65537바이트, 413, 16행과 같은 본문 | 일치 |
| 20 | POST | `/mcp` | 상한 65536을 넘을 때 413 | 65536바이트는 401, 4행과 같은 인증 거부 | 일치 |
| 21 | POST | `/mcp` | 선언 길이가 상한을 넘으면 413 | `Content-Length: 65537`과 짧은 본문. 413, 16행과 같은 본문 | 일치 |

`deploy/endpoint_check.py --base http://127.0.0.1:19065 --surface mcp` 종료 코드 `0`.

```json
{"ok":true,"surface":"mcp","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"GET","path":"/health","expected_status":200,"status":200,"length":11,"ok":true},{"method":"POST","path":"/mcp","expected_status":401,"status":401,"length":85,"ok":true},{"method":"POST","path":"/demo/run","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/state","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

0912 기록의 mcp 점검 JSON과 상태·길이가 같다.

## 2. demo

필드 호출은 19066, 깨끗한 점검 JSON은 19067이다. 19067은 기동 뒤 `endpoint_check.py --surface demo`만 실행했다.

| # | 메서드 | 경로 | 문서의 기대 | 실제 응답 | 판정 |
| --- | --- | --- | --- | --- | --- |
| 22 | GET | `/healthz` | 200, `{"ok":true,"mode":"demo-fixed"}`, `Content-Length`가 본문 길이와 같다 | 200, 31바이트, `Content-Length: 31` | 일치 |
| 23 | HEAD | `/healthz` | 200, 본문 없음, GET과 같은 `Content-Type`·`Content-Length` | 200, 본문 0바이트, 헤더 집합이 GET과 같다 | 일치 |
| 24 | POST | `/demo/run` | `X-Demo-Read-Only: 1`과 `{"scenario":"S1","seed":42}`. 200. `scenario` S1, `pass` 참, `audit_root`는 `sha256:`와 소문자 16진수 64자리, `state`는 객체 | 200, `application/json`, 11213바이트. `scenario` S1, `pass` true, `audit_root` `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, `state` 객체. 본문 SHA-256 `b6a6df07e8fdb677270f90c350f85ce41490b09e4bbb71d87e5daffd337a59f5` | 일치 |
| 25 | POST | `/demo/run` | 같은 시드 두 번은 같은 감사 루트. 공식 S1 핀 | 같은 헤더와 본문으로 두 번째 호출. 바이트가 24행과 같고 감사 루트가 같다 | 일치 |
| 26 | POST | `/demo/run` | S2·S3, seed 42의 공식 감사 루트 | S2 200, 6099바이트, `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, 본문 SHA-256 `88bac9d0e62f4cc75c17c241fc9edacf602b73f3fa5d8685bbfc05738c9821f2`. S3 200, 8600바이트, `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`, 본문 SHA-256 `e4fa59f5d11922ed401e08f9dd23929f329ef5e378024c25b5309392fa096390`. 그 뒤 S1은 24행과 바이트가 같다 | 일치 |
| 27 | GET | `/demo/state` | 200. `scenario`는 `null` 또는 S1·S2·S3, `seed` 42, `ended`는 불리언, `memory`와 `counters`는 객체 | 읽기 전용 S1 직후 200, 223바이트. `scenario` null, `seed` 42, `ended` false, `memory`·`counters` 객체. 깨끗한 19067 점검의 길이도 223 | 일치 |
| 28 | GET | `/demo/state` | 마지막 런의 스냅샷. 다음 `/demo/run` 바이트에는 영향을 주지 않는다 | 헤더 없는 S1 직후 200, 227바이트, 직전 응답의 `state`와 같다. 헤더 없는 S2 직후 200, 957바이트, 직전 `state`와 같다. 그 뒤 S1 본문은 24행과 같다 | 일치 |
| 29 | GET | `/demo/health` | 200. `ok`와 `demo_mode`가 참 | 200, 28바이트 `{"ok":true,"demo_mode":true}` | 일치 |
| 30 | GET | `/demo/approval` | 200, `text/html`, 대소문자 구분 없이 `<!doctype html>`로 시작, `<title>S3 승인 대기</title>` | 200, `text/html; charset=utf-8`, 2343바이트, doctype로 시작, 제목이 있다 | 일치 |
| 31 | GET | `/health` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 32 | POST | `/mcp` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 33 | GET | `/mcp` | demo 표면의 `/mcp`는 404 | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 34 | DELETE | `/mcp` | demo 표면의 `/mcp`는 404 | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 35 | GET | `/admin` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 36 | GET | `/docs` | 404, `{"error":"not_found"}` | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 37 | GET | `/unknown` | 미등록 경로 404 | 404, 21바이트 `{"error":"not_found"}` | 일치 |
| 38 | GET | `/healthz` | 목록 밖 Host는 400 `{"error":"invalid_host"}` | Host `builder-endpoint-check.invalid`, 400, 24바이트 `{"error":"invalid_host"}` | 일치 |
| 39 | GET | `/healthz` | 기본 허용 목록의 `localhost` | 200, 22행과 같은 31바이트 | 일치 |
| 40 | POST | `/demo/run` | 본문 상한 1024바이트를 넘으면 413. 어댑터의 `body_too_large`는 `/demo/run` 앞의 위임 본문에 적용 | 1025바이트 413, 35바이트 `{"error":"body exceeds 1024 bytes"}`. 1024바이트의 비JSON은 400, 29바이트 `{"error":"body must be JSON"}` | 일치 |
| 41 | POST | `/mcp` | demo에서 `/mcp`는 본문 검사 전에 404 | `Content-Length: 65537`과 짧은 본문. 404, 21바이트 `{"error":"not_found"}` | 일치 |

`deploy/endpoint_check.py --base http://127.0.0.1:19067 --surface demo` 종료 코드 `0`.

```json
{"ok":true,"surface":"demo","checks":[{"method":"GET","path":"/healthz","expected_status":200,"status":200,"length":31,"ok":true},{"method":"HEAD","path":"/healthz","expected_status":200,"status":200,"length":0,"ok":true},{"method":"POST","path":"/demo/run","expected_status":200,"status":200,"length":11213,"ok":true},{"method":"GET","path":"/demo/state","expected_status":200,"status":200,"length":223,"ok":true},{"method":"GET","path":"/demo/health","expected_status":200,"status":200,"length":28,"ok":true},{"method":"GET","path":"/demo/approval","expected_status":200,"status":200,"length":2343,"ok":true},{"method":"GET","path":"/health","expected_status":404,"status":404,"length":21,"ok":true},{"method":"POST","path":"/mcp","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/admin","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/docs","expected_status":404,"status":404,"length":21,"ok":true},{"method":"GET","path":"/healthz","expected_status":400,"status":400,"length":24,"ok":true}]}
```

0912 기록의 demo 점검 JSON과 상태·길이가 같다. 감사 루트 세 값은 `gateway/scripts/endpoint_watch.py`의 `EXPECTED_V3`와 같다. 핀은 바꾸지 않았다.

## 3. 문서가 상태 코드를 따로 적지 않은 호출

| # | 표면 | 메서드 | 경로 | 문서의 문장 | 실제 응답 | 판정 |
| --- | --- | --- | --- | --- | --- | --- |
| 42 | mcp | GET | `/mcp` | 경계가 웹소켓을 거절한다 | `Upgrade: websocket` 요청이 HTTP 401로 돌아왔다. 본문은 4행과 같다. 로그: `No supported WebSocket library detected` | 환경 |
| 43 | demo | GET | `/mcp` | 42행과 같다 | HTTP 404, 21바이트 `{"error":"not_found"}`. 같은 경고 로그 | 환경 |

이 환경의 uvicorn에는 `websockets`와 `wsproto`가 없다. 업그레이드가 HTTP로 처리되어 `deploy/builder_app.py`의 websocket 분기(닫기 코드 1008)까지 도달하지 않는다. 문서 문장은 그 분기를 말한다. 이번 호출 결과로 그 문장을 고치지 않는다.

Host 헤더를 뺀 `GET /healthz`는 두 표면 모두 uvicorn이 400 `text/plain` `Invalid HTTP request received.`(본문 30바이트)를 냈다. 빌더 문서의 400 `{"error":"invalid_host"}`는 목록 밖 Host에 대한 문장이다. 문서 줄은 유지한다.

`504 {"error":"request_timeout"}`는 기본 30초 안에 끝난 요청에서는 나오지 않아 행을 만들지 않았다.

## 4. 시험 건수

| 대상 | 파일 | 건수 | 결과 |
| --- | --- | --- | --- |
| `web/` 아래 파일 이름에 `builder`가 있는 시험 | 0 | 0 | 실행할 파일이 없다. `web/`의 `test_*.py`는 25개이고 이름에 `builder`가 없다 |
| `gateway/tests/test_builder_docs_ports.py` | 1 | 1 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_builder_docs_ports.py -q -n 4` 종료 코드 0 |

문서 줄은 고치지 않았다. 호출 결과와 문서의 상태 코드·응답 필드가 같다.
