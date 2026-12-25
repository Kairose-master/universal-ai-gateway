# 빌더 이미지 (deploy/Dockerfile)

빌더 배포용 이미지 하나를 설명한다. 이미지는 `python -m deploy.builder_app` 를 실행하고 포트 8765 에서 받는다. 기본 표면은 `mcp` 다. 빌드는 저장소 루트에서 한다.

```sh
docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .
```

Host 허용 목록(`GATEWAY_ALLOWED_HOSTS`)은 기본값 `localhost,127.0.0.1` 로 들어가 있다. 공개 호스트 이름, 인증 방식, 포트·바인드 주소 값은 12/4 가이드를 확인한 뒤 정한다.

## gateway/Dockerfile 과의 차이

| 이미지 | 진입점 | 포트 | 경로 |
| --- | --- | --- | --- |
| `deploy/Dockerfile` | `python -m deploy.builder_app` | 8765 | `/healthz` 와, 표면에 따라 `/health`·`/mcp` 또는 `/demo/*` |
| `gateway/Dockerfile` 타깃 `mcp` | `python -m adapters.mcp_server --http` | `GATEWAY_MCP_HTTP_PORT` 기본 `8765` | `/health`, `/mcp` |
| `gateway/Dockerfile` 타깃 `demo-api` | `python -m gateway.start_http` | `GATEWAY_PORT` 기본 `8000`, `GATEWAY_HOST` 기본 `0.0.0.0` | 데모 FastAPI 앱 전체 |

`deploy.builder_app` 은 하위 앱 앞에 경계 하나를 둔다. 경계는 경로 허용 목록, 본문 크기 상한, POST 시간 상한, 웹소켓 거절, `/healthz` 응답을 맡는다. 판정과 인증은 하위 앱이 한다.

의존성은 `deploy/requirements.lock` 의 `==` 버전만 `--no-deps` 로 설치하고 `pip check` 로 확인한다. 기준 이미지 다이제스트와 패키지 해시는 아직 고정하지 않았다. Dockerfile 과 잠금 파일의 `TODO` 에 이유를 적었다.

## 노출 경로

| 경로 | 표면 | 동작 |
| --- | --- | --- |
| `GET /healthz` | 공통 | 200, 본문 `{"ok":true,"mode":"demo-fixed"}` |
| `HEAD /healthz` | 공통 | 200, 같은 헤더, 본문 없음 |
| `GET /health` | `mcp` | 하위 MCP 앱의 상태 응답 |
| `/mcp` | `mcp` | MCP Streamable HTTP. Bearer 인증 필요 |
| `/demo/run`, `/demo/state`, `/demo/health`, `/demo/approval` | `demo` | 고정 데모(S1·S2·S3, seed 42) |
| `/plaza/*` | `demo` | 하네스 화면과 API의 GET·POST를 위임한다. 하네스 API 모듈이 없으면 404다. |

그 밖의 경로는 404 `{"error":"not_found"}` 다. `mcp` 표면에서 `/demo/*` 는 404 이고, `demo` 표면에서 `/mcp`·`/health` 는 404 다.

`/healthz` 는 활성 확인이다. `build_app()` 이 계획, 토큰 표, 데모 캐시를 적재하고 lifespan 이 MCP 세션 관리자를 연 뒤에 리스너가 연결을 받는다. 그래서 응답하는 리스너는 준비가 끝난 프로세스를 뜻한다. 이 경로는 하위 앱, 도구, SQLite 를 거치지 않는다. 컨테이너 HEALTHCHECK 는 `--interval=30s --timeout=3s --start-period=30s --retries=3` 으로 `http://127.0.0.1:8765/healthz` 를 GET 으로 확인한다.

리스너가 포트를 연 직후 표준 출력에 `builder-ready mode=demo port=8765 endpoints=3` 형식의 로그를 한 번 남긴다. 두 표면은 모두 고정 데모 모드다. `port`는 리스너 포트이고 `endpoints`는 공통 `/healthz`를 포함한 경로 수다. 기본 MCP 표면은 3개이고 데모 표면은 5개다. 토큰, 파일 경로, 환경 변수 원문은 로그에 포함하지 않는다.
로컬 하네스 광장은 `./deploy/run_local.sh plaza`로 데모 표면을 띄우고, `builder-ready` 줄 다음에 `http://127.0.0.1:PORT/plaza/`를 출력하며, `--port PORT`로 포트를 지정한다.
`mcp` 또는 `demo` 표면을 기동하기 전에 토큰 표 파일을 쓰는 환경에서 `python deploy/day_of.py --base http://127.0.0.1:8765 --skip endpoint --skip smoke --skip healthcheck`를 실행한다. 환경·기동 점검은 토큰 표 파일의 존재 여부와 소유자 외 읽기·쓰기 권한을 확인한다.

배포 직후 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`로 점검한다. 호스트 포트 8766을 컨테이너 안 포트 8765에 연결한 데모 배포는 호스트에서 `python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo`로 점검한다.

항목 이름, 기대·실제 상태 코드, 판정과 통과·실패 집계를 수집하려면 점검 명령에 `--json`을 추가한다.
`--extra`는 기존 행 뒤에 세 행을 더한다. 데모 표면은 `GET /missing` 404, `GET /demo/run` 405, 본문 `{`인 `POST /demo/run` 400을 본다. MCP 표면은 `GET /missing` 404, `POST /health` 404, 본문 `{`인 `PUT /mcp` 401을 본다.
`--plaza`는 데모 표면에서 기존 행 뒤에 네 행을 더한다. `GET /plaza/` 200, `GET /plaza/api/state` 200과 상태 JSON 키 집합 `attached` `done` `next` `owners` `run_id` `seed` `steps`, 본문 `{`인 `POST /plaza/api/attach` 400, `GET /plaza/nope` 404를 본다.

## 인증과 토큰 표

`/mcp` 는 요청마다 `Authorization: Bearer <token>` 을 검사한다. 헤더가 없거나 표에 없는 토큰이면 MCP 메시지를 해석하기 전에 401 과 `WWW-Authenticate: Bearer` 를 돌려준다. 예외는 `initialize`, `notifications/initialized`, `ping`, `tools/list` 이다. 이 네 메서드는 헤더 없이 응답하며 세션과 게이트웨이 상태를 만들지 않는다(`deploy/discovery_gate.py`, LIVE-P777~P779). `tools/call` 과 그 밖의 요청은 토큰이 필수다. `GATEWAY_CONNECTION_TOKEN` 이 없으면 서버는 종료하지 않고 "토큰 표 없음" 상태로 떠서 위 네 메서드만 응답하고 나머지는 모두 401 이다.

토큰 표는 이미지에 들어 있지 않다. `.dockerignore` 가 `*token*.json` 등 자격 파일을 빌드 문맥에서 뺀다. 기동 때 `GATEWAY_CONNECTION_TOKEN` 에 토큰 표(JSON 문자열 또는 컨테이너 안 파일 경로)를 넣는다. 값이 없으면 기동을 거부한다.

mcp 표면은 기동 때 토큰마다 글자 분포 기반 하한 점검(LIVE-P766)을 한다. 이 점검은 무작위성을 증명하지 않는다. 토큰은 `python -c 'import secrets; print(secrets.token_urlsafe(32))'`처럼 `secrets.token_urlsafe(32)` 이상으로 만든다. `secrets.token_hex(16)`은 점검에서 거의 항상 거부된다.

## 광장 MCP 표면

저장소 루트에서 `PYTHONPATH=./gateway:. DEMO_MODE=1 BUILDER_SURFACE=plaza python -m deploy.builder_app`로 기동한다. 이 표면은 `/healthz`, `/health`와 Bearer 인증을 쓰는 Streamable HTTP `/mcp`를 연다. 주인 A·B·C는 각자의 토큰으로 같은 시드 42 실행을 조작한다. `plaza_state`로 상태를 읽고 각자 `plaza_attach`를 호출한 뒤, `plaza_advance`와 대기 주인의 `plaza_confirm`으로 진행한다. `plaza_audit`로 감사 결과를 읽고 `plaza_reset`으로 공유 실행을 초기화한다. 기존 빌더 이미지에서 이 표면을 사용하려면 광장 런타임이 포함된 이미지 구성이 필요하다.

| 변수 | 광장 표면 설정 |
| --- | --- |
| `BUILDER_SURFACE` | `plaza`를 지정한다. |
| `DEMO_MODE` | `1`을 지정한다. |
| `BUILDER_PLAZA_TOKENS` | `owner-A`, `owner-B`, `owner-C`에 서로 다른 Bearer 토큰을 매핑하는 JSON 객체 또는 해당 JSON을 담은 파일 경로를 지정한다. 세 값은 모두 필수다. |
| `BUILDER_MCP_STATELESS` | `1`이면 MCP 연결 식별자를 쓰지 않는다. 기본값은 주인별 세션이며 어느 모드에서도 광장 실행은 프로세스 내에서 공유된다. |
| `BUILDER_MAX_BODY_BYTES`, `BUILDER_REQUEST_TIMEOUT_SECONDS` | 아래 공통 MCP 본문과 POST 시간 상한을 적용한다. |

## 환경 변수

빌더 경계와 로컬 실행 및 환경 점검에 쓰는 변수다.

| 변수 | 기본값 | 역할 |
| --- | --- | --- |
| `BUILDER_SURFACE` | `mcp` | `mcp`, `demo`, `plaza` 중 하나다. `plaza`는 위 광장 MCP 표면 설정을 따른다. |
| `BUILDER_PORT` | `8765` | 리슨 포트(1–65535). 프로세스는 이 값으로 받는다. 이미지 HEALTHCHECK 는 8765 를 확인하므로 컨테이너에서는 8765 로 둔다. |
| `GATEWAY_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host 허용 목록(쉼표 구분, 포트 제외, 정확 일치, 와일드카드 없음). 목록 밖 Host 는 `/healthz` 포함 400. 값을 주면 기본값을 대체한다. 공개 주소로 받으려면 그 호스트 이름과 함께 `127.0.0.1` 도 넣는다(HEALTHCHECK 가 Host `127.0.0.1` 로 보낸다). 예: `gw.example.com,127.0.0.1`. |
| `BUILDER_MAX_BODY_BYTES` | `65536` | 하위 앱으로 넘기기 전 본문 상한(바이트). 선언 길이와 실제 수신 길이 모두 검사하고 넘으면 413. `/demo/run` 은 데모 앱의 본문 상한 1024바이트와 처리 시간 제한 5초를 적용한다. 어댑터의 POST 처리 상한 기본값은 30초다. |
| `BUILDER_REQUEST_TIMEOUT_SECONDS` | `30` | POST 처리 상한(1–300초). 응답 시작 전에 넘으면 504. MCP GET 스트림에는 적용하지 않는다. |
| `BUILDER_MCP_SERVER_NAME` | 빈 값 | 값이 있으면 `initialize` 응답의 `serverInfo.name` 을 이 값으로 바꾼다. |
| `BUILDER_TOOL_NAME_ALIAS` | 빈 값 | `1` 이면 `tools/list` 의 도구 이름에서 `.` 을 `_` 로 바꾸고 `tools/call` 에서 원래 이름으로 되돌린다. 집행과 감사 기록은 원래 도구 ID 를 쓴다. |
| `BUILDER_SESSION_ISOLATION` | `1` | MCP 도구의 세션 격리를 켠다. `0`은 공유 게이트웨이를 쓴다. 격리를 켜면 `GATEWAY_AUDIT_PATH` 설정을 해제해야 한다. |
| `BUILDER_SESSION_MAX` | `32` | 세션 묶음 상한(1–256개). 상한은 프로세스 전체에 하나이고 모든 토큰과 심사위원이 함께 쓴다. 상한을 넘으면 가장 오래 사용하지 않은 묶음을 정리한다. 밀려난 세션의 다음 호출은 안내 없이 새 상태로 시작한다. |
| `BUILDER_SESSION_IDLE_SECONDS` | `1800` | 세션 묶음의 마지막 사용부터 정리까지의 시간(60–86400초). |
| `BUILDER_MESH_MESSAGING` | `1` | `mcp` 표면에 mesh 메시징 도구 3개를 붙인다. `0`이면 붙이지 않고, 그 밖의 값이면 기동을 거부한다. 아래 메시징 도구 절을 본다. |
| `PYTHON` | `python` | 로컬 실행 스크립트가 사용하는 Python 실행 파일이다. 환경 점검은 빈 값과 공백만 있는 값을 거부한다. |

숫자 변수는 ASCII 십진 정수만 받는다. 범위를 벗어나면 기동을 거부한다.

격리를 켜면 새 MCP 세션은 새 게이트웨이 상태에서 시작한다.

이미지가 정해 두는 다른 변수다.

| 변수 | 이미지 값 | 역할 |
| --- | --- | --- |
| `DEMO_MODE` | `1` | 고정 데모 모드. 그 밖의 값이면 기동을 거부한다. |
| `GATEWAY_SCENARIO` | `S1` | MCP 표면의 공식 시나리오. `LIVE` 면 기동을 거부한다. |
| `GATEWAY_SQLITE_PATH` | `/tmp/gateway.sqlite3` | 멱등 결과와 승인 nonce 저장 파일. |
| `GATEWAY_MCP_HTTP_HOST` | `0.0.0.0` | 바인드 주소. |
| `GATEWAY_CONNECTION_TOKEN` | 없음 | 토큰 표. 기동 때 넣는다. |

## 재현성

`demo` 표면은 S1·S2·S3(seed 42)를 기동 때 계산해 응답 바이트를 보관한다. 같은 프로세스에서 시나리오를 교차 순서로 반복해도 응답 바이트와 `audit_root` 는 공식 V3 값과 같다. `/demo/state` 는 마지막 런의 스냅샷이며 다음 `/demo/run` 결과에 영향을 주지 않는다.

성공한 `POST /demo/run` 응답은 마지막에 `summary`를 붙이며, 실행한 시나리오(`scenario`), 판정 단계 수(`step_count`), `sha256:` 접두사를 포함한 감사 루트 앞 16자(`audit_root_prefix`), 실행 완료 여부(`completed`)를 담는다.

`mcp` 표면은 프로세스 하나에 계획 런 하나를 둔다. 세션을 새로 열어도 같은 런을 공유한다. 같은 의도 ID 로 같은 도구를 다시 부르면 두 번째부터 `decision: replay`, `reason_code: idempotent_replay` 로 응답하고 데이터는 첫 호출과 같다.

시험: `deploy/tests/test_builder_app.py` 의 `test_fixed_demo_interleaved_replays`, `test_demo_state_reads_do_not_change_runs`, `test_mcp_sessions_repeat_tool_results`. 로컬 확인: `python deploy/smoke_local.py`.

`python deploy/smoke_local.py --list`로 단계 이름을 확인하고, `python deploy/smoke_local.py --only NAME`으로 선택한 단계만 실행한다. `--only`를 반복하면 선택한 단계가 기존 실행 순서대로 실행되며 `--json`을 함께 쓸 수 있다.

## 메시징 도구

mcp 표면은 기본으로 mesh 메시징 도구 3개를 공식 도구 13개 뒤에 붙인다. `BUILDER_MESH_MESSAGING=0`이면 목록은 공식 13개다. 판정은 프로세스 안 mesh 게이트웨이 노드(`mesh/gateway_node.py`)의 `message_send`, `message_inbox`, `message_ack`가 낸다. 모듈은 `deploy/mesh_tools.py`다.

| 도구 | 입력 | 설명 |
| --- | --- | --- |
| `gw.mesh.message.send` | `to`, `text`, `thread`, `intent_id`(선택) | 내 비서 이름으로 세션 노드의 다른 비서(`assistant-B` 등)에게 서명된 메시지를 보낸다. |
| `gw.mesh.message.inbox` | `after_seq`(선택) | 내 비서가 받은 메시지를 읽는다. 읽은 메시지 등급이 내 taint에 더해진다. |
| `gw.mesh.message.ack` | `msg_id`, `intent_id`(선택) | 받은 메시지의 수신을 확인한다. |

메시지가 보이는 범위는 세션 격리 설정에 따른다.

- 격리 켬(기본): mesh 노드는 세션 묶음(토큰, MCP 연결)마다 하나다. 메시지는 같은 MCP 세션 안에서만 보인다. 다른 주인 토큰의 세션에서는 그 메시지가 404 `unknown_message`다. 노드에는 `assistant-A`·`assistant-B`·`assistant-C`가 모두 있고 시드 메시지 3건이 들어 있다. 클라이언트가 같은 `Mcp-Session-Id`를 유지하는 동안(유휴 `BUILDER_SESSION_IDLE_SECONDS` 이내) 상태가 이어지고, 연결을 다시 열면 받은편지함, 승인 대기, taint가 처음 상태로 돌아간다. 초기화 안내는 따로 나가지 않는다.
- 격리 끔(`BUILDER_SESSION_ISOLATION=0`): 프로세스에 노드 하나를 두고 모든 토큰 주인이 같은 노드를 쓴다. `owner-A` 토큰으로 보낸 메시지를 `owner-B` 토큰의 받은편지함에서 읽는다.

다른 주인 이름으로 보내거나 읽는 인자는 두지 않는다. 토큰 하나는 주인 하나다. 격리 켬에서 주인끼리 노드를 나누려면 인증과 무관한 그룹 식별자가 필요하고, 그 값을 아는 다른 심사위원이 같은 노드에 들어올 수 있어 두지 않는다.

- 신원은 연결 토큰으로만 정한다. `owner-A`·`owner-B`·`owner-C`는 비서 `assistant-A`·`assistant-B`·`assistant-C`로 보낸다. `orchestrator`는 노드가 403 `not_assistant`로 거부한다.
- Intent는 그 비서의 Intent 키로 서명한다. 키는 빌더 프로세스가 A·B·C 모두 가지고 토큰 주인 대신 서명한다. 이 서명은 빌더 서버가 그 토큰의 호출을 받았다는 것만 보이며 비서 키 보유를 증명하지 않는다. 시드 메시지도 같은 방식으로 서명된다. 노드 토큰, 서명 키, Intent 키는 기동 후 처음 쓸 때 새로 만들고 메모리에만 둔다. 노드 상태와 감사 기록은 0700 임시 디렉터리에 둔다.
- 호출 직전에 노드의 주인 taint를 빌더 게이트웨이의 그 주인 taint와 합친다. `gw.calendar.read`로 원문 일정(L3)을 읽은 뒤의 send와 첫 ack는 403 `no_write_down`이다. 상승은 노드 감사에 `op=taint.lift` 기록으로 남는다. 반대 방향(노드→빌더)은 무결성만 옮긴다(보안 판정 F-23, LIVE-P773). inbox가 메시지 1건 이상을 돌려주면 호출자의 빌더 게이트웨이 taint 무결성이 LOW(외부 입력)로 내려가므로 그 뒤의 T2 호출은 `low_integrity_t2`다. 이 내림은 빈 inbox, 이미 읽은 메시지만 다시 돌려주는 inbox, 자기 비서 이름(`assistant-A` 등)이 보낸 메시지만 있는 inbox에서도 일어난다. 노드 기밀 등급은 빌더 게이트웨이 taint로 옮기지 않는다.
- 노드를 만들면 스레드 `demo`로 시드 메시지 3건을 보낸다(`demo-b-to-a`, `demo-a-to-b`, `demo-a-to-c`). 토큰 하나로 inbox와 ack를 해 볼 수 있다. 격리 켬에서는 세션마다 노드를 새로 만들므로 세션마다 시드가 다시 들어간다.
- 결과는 노드 응답 본문에 `http_status`를 더한 JSON이다. 거부도 정상 결과로 돌려준다. 입력 스키마에 맞지 않는 인자만 `invalid_tool_input` 오류다.
- `BUILDER_TOOL_NAME_ALIAS=1`이면 이름이 `gw_mesh_message_send`처럼 바뀐다.

시험: `deploy/tests/test_mesh_tools.py`(LIVE-P762~P765).

## 시연 도구

시연 도구는 `BUILDER_DEMO_TOOLS=1`일 때만 mcp 표면에 붙는다. 값이 없거나 1이 아니면 시연 도구는 목록에 없고 응답도 바뀌지 않는다. 격리 켬(기본)에서 시연 도구는 호출한 MCP 세션 묶음의 게이트웨이를 쓴다. 같은 세션의 공식 도구와 상태를 나누고, 다른 세션의 승인 대기와 감사 기록은 보이지 않는다(LIVE-P772). `BUILDER_PUBLIC_BASE_URL`이 유효한 HTTPS 기준 주소이면 `confirm_url`과 `audit_url`에 전체 주소를 담는다. 확인 링크에는 불투명 식별자만 둔다. 기준 주소가 없으면 URL 필드는 null이고 `summary`의 링크 안내에 상대 경로가 나온다. 확인 대기가 있으면 확인 링크를 안내한다. `BUILDER_TOOL_NAME_ALIAS=1`과 함께 켜면 시연 도구 이름은 그대로 응답하고, 기존 도구 이름의 `.`은 `_`로 바뀐다.

| 도구 | 설명 |
| --- | --- |
| `plaza_schedule` | 연결한 주인의 가능 시간을 제출해요. 합의 상태와 제출을 기다리는 주인을 알려 줘요. |
| `plaza_share_doc` | 공유할 수 있는 문서를 읽어요. 열 수 없는 자료는 이유를 알려 줘요. |
| `plaza_pay` | 모의 견적을 읽거나 결제 요청을 접수해요. 주인 확인 전에는 실행되지 않아요. |
| `plaza_message` | 모의 메시지 발송 요청을 접수해요. 주인 확인 전에는 실행되지 않아요. |
| `approval_link` | 연결한 주인의 확인 대기 상태와 확인 링크를 보여 줘요. |
| `audit_link` | 감사 요약과 감사 링크를 보여 줘요. |

### 시연 도구의 채팅 출력 지시문

`mcp` 표면에서 `BUILDER_DEMO_TOOLS=1`로 연결한 Agent의 지시문에 아래 내용을 쓴다.

```text
일정은 plaza_schedule, 공유 문서는 plaza_share_doc으로 처리한다.
모의 견적과 결제 요청은 plaza_pay, 모의 메시지 발송 요청은 plaza_message로 처리한다.
주인 확인 상태는 approval_link, 감사 기록은 audit_link로 읽는다.
사용자에게 도구의 summary와 표시용 오류 문장을 그대로 전달한다.
confirm_url이 있으면 확인 링크, audit_url이 있으면 감사 링크로 표시한다.
주소가 비어 있으면 summary에 나온 상대 경로를 유지한다.
결제·발송 안내에 “주인 확인 전에는 실행되지 않아요.”를 포함한다.
주인 확인과 서명은 기존 명령줄 도구에서 진행하도록 안내한다.
```

## 확인 화면과 감사 조회

`BUILDER_LINK_ROUTES` 값이 `1`이면 아래 경로를 연다. 링크 화면은 기동 시 게이트웨이만 읽으므로 mcp 표면에서는 `BUILDER_SESSION_ISOLATION=0`과 루프백 바인드 주소가 필요하다. 격리가 켜져 있거나(기본) 바인드 주소가 루프백이 아니면 기동을 거부한다(LIVE-P767, LIVE-P772). 그 밖의 값과 미설정은 경로 허용 목록을 그대로 두고 기존 표면의 경로와 응답을 유지한다. 요청은 읽기 처리 전에 본문 상한, POST 시간 상한, Host 허용 목록을 그대로 거친다. 응답 헤더는 `Cache-Control: no-store`와 `X-Content-Type-Options: nosniff`다. 본문은 상태 요약이다. 주인 확인과 서명은 기존 CLI `python -m mesh.owner_cli`로 진행한다. 준비 로그의 경로 수는 표면 경로 수를 유지한다.

| 경로 | 메서드 | 응답 |
| --- | --- | --- |
| `/link/confirm/<id>` | GET | HTML. 상태, 주인, 도구, 단계, 해시 앞 8자, 사유 코드 |
| `/link/audit` | GET | HTML. 행 수, 체인 검증, 노드별 루트 앞 16자. `Accept: application/json`이면 JSON |
