# 배포 준비 체크리스트 (12/4 빌더 오픈 대비)

이 문서는 12/4 빌더 기술 가이드를 읽기 전에, 로컬 이미지와 데모 API가 갖춰야 할 전제를 정리한 준비 목록이다. 이 문서만으로 빌더에 배포하지 않는다. A/B/C(`plan.md` §7.2)는 가이드를 읽은 뒤에 고르고, 그때 실제 빌더 가이드를 쓴다. 엔드포인트 URL 형식과 인증 방식은 가이드 전에는 확정하지 않는다.

기준 코드: 현재 `Dockerfile`, `gateway/api.py`, `gateway/demo.py`, `adapters/mcp_server.py`, `scripts/docker_local_check.sh`.

## 1. 공통 체크리스트

### 1.1 포트·바인드

- [ ] 이미지 `EXPOSE 8000`. CMD는 `python -m gateway.start_http`이며, uvicorn을
      `0.0.0.0:8000`에 바인드한다. `GATEWAY_WEB_WORKERS`는 1–32 정수만 받고 기본은 1이다.
- [ ] 모듈 직접 실행(`python -m gateway.api`)의 기본값은 `127.0.0.1:8000`이다.
- [ ] `uvicorn gateway.api:app` 직접 실행은 Host 허용 목록 검사가 빠지므로 로컬 개발용이다. 배포에는 `python -m gateway.start_http`(또는 `uvicorn --factory gateway.api:served_app`)나 `python -m deploy.builder_app`만 쓴다.
- [ ] MCP Streamable HTTP(`python -m adapters.mcp_server --http`)의 기본 바인드 주소는
      루프백 `127.0.0.1`이다. `GATEWAY_MCP_HTTP_HOST`가 비어 있으면 이 주소를 쓴다.
      값을 `0.0.0.0`으로 두면 루프백 밖 모든 인터페이스에서 수신한다.
      포트는 `GATEWAY_MCP_HTTP_PORT`(기본 8765), 경로는 `/mcp`다.
      현재 이미지 `CMD`는 MCP 서버를 띄우지 않는다.

### 1.2 헬스 체크

- [ ] `GET /demo/health`는 `{"ok": true, "demo_mode": true 또는 false}` 형태의 JSON을 돌려준다. 데모 작업을 기다리지 않고 바로 응답한다.
- [ ] `DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만 프로세스가
      뜨고, 그 다음에야 이 경로가 `{"ok": true, "demo_mode": true}`를 돌려준다. 채우기에 실패하면
      해당 워커가 기동을 거부한다. 여러 워커를 쓰면 각 워커가 자체 캐시를 채운다.
      헬스 응답은 요청을 처리한 워커의 준비 상태를 나타낸다. 미리 채운 본문은 이후
      `POST /demo/run`과 바이트가 같다.
- [ ] `scripts/docker_local_check.sh`가 이 경로를 폴링해 `ok: true`, `demo_mode: true`를 확인한 뒤
      `POST /demo/run` S1·S2·S3(seed 42) `pass: true`를 본다.
- [ ] `GET /demo/state`, `GET /demo/health`는 `DEMO_MODE`와 무관하게 항상 등록된다. `GET /demo/approval`과 `POST /demo/run`은 `DEMO_MODE=1`일 때만 등록된다.

### 1.3 DEMO_MODE

- [ ] 값은 정확히 문자열 `'0'` 또는 `'1'`. 미설정·빈 값·다른 값이면 앱(및 MCP 서버)이 기동하지 않는다.
- [ ] 이미지에는 `ENV DEMO_MODE=1`이 들어 있다. 다른 값이 필요하면 실행 시 덮어쓴다.
- [ ] `POST /demo/run`은 `DEMO_MODE=1`일 때만 등록된다(`0`이면 404). 등록된 `/demo/run`은
      항상 `demo_mode=True`로 실행하므로 같은 시드면 같은 판정·`audit_root`가 나온다.

### 1.4 토큰 주입

- [ ] `GATEWAY_CONNECTION_TOKEN`은 행위자→토큰 **JSON 객체** 또는 **그 객체를 담은 파일 경로**다.
      없거나 비었거나 형식이 틀리면 기동을 거부한다.
- [ ] 환경 변수로 넣거나 권한 `0600`인 `--env-file`로 넣는다. 명령줄·로그에 값을 남기지 않는다.
      컨테이너 안에는 비밀 파일이 없으므로 경로 대신 JSON 값을 env-file로 넘긴다
      (`docker_local_check.sh` 방식).
- [ ] **토큰을 이미지에 굽지 않는다.** 문서·기획서·영상에 토큰 예시 값을 쓰지 않는다(이름만 쓴다).
- [ ] stdio MCP는 `GATEWAY_STDIO_TOKEN`에 **그 표에 있는 토큰 하나**를 넣는다.
      `GATEWAY_CONNECTION_TOKEN` 표 전체를 연결 토큰으로 쓰지 않는다. 표에 없으면 기동을 거부한다.
- [ ] MCP HTTP는 `/mcp` 요청마다 `Authorization: Bearer` 헤더의 토큰을 인증한다(없거나 모르는 토큰은 401).
- [ ] `GATEWAY_SERVER_SECRET`은 기동 규칙에 없다. 넘기지 않는다. 감사·승인 해시는 공개 SHA-256이다.

### 1.5 단일 인스턴스·SQLite

- [ ] 비데모 게이트웨이는 **프로세스 하나**, **SQLite 파일 하나**로 돈다. 수평 확장·복제를 하지 않는다.
      데모 HTTP 워커를 늘리면 `GET /demo/state`의 마지막 런도 워커별로 기록된다.
- [ ] `/demo/run`을 제외한 경로(MCP 서버 포함)는 `GATEWAY_SQLITE_PATH`로 실제 파일을 지정해야 하며
      `:memory:`·빈 값은 거부한다. 파일은 `0600`으로 만든다. 멱등 결과와 사용한 승인 nonce가
      이 파일에 보존되며, 기존 SQLite 메모리 저장소와 같은 파일을 써도 된다.
- [ ] 공식 `/demo/run`은 요청별 메모리 SQLite와 결정적 런 식별자를 쓰므로
      `GATEWAY_SQLITE_PATH`가 필요 없다. 컨테이너 데모 API(`/demo/*`만 노출)도 마찬가지다.
- [ ] 파일 경로를 쓰는 배포에서는 쓰기 가능한 볼륨을 붙인다(이미지는 `USER 10001:10001`).

### 1.6 속도 제한·분리

- [ ] 앞단에서 IP당 1~2 req/s로 제한한다. IP 제한은 앞단 몫이다.
- [ ] 데모 프로세스 자체는 동시 실행 상한(서로 다른 계산 슬롯 2, 초과 시 429)·1KB 본문 상한·
      요청 타임아웃만 강제한다. `DEMO_MODE=1`로 기동이 끝난 뒤에는 공식 `(S1|S2|S3, 42)` 요청이
      캐시 히트라 슬롯을 잡지 않는다. 콜드 상태에서 서로 다른 계산 3개가 슬롯 2개를 다투며 429가
      나던 일은, 정상 기동 뒤 공식 경로에서는 일어나지 않는다.
- [ ] 데모 프로세스는 MCP·운영 경로와 분리한다.

2026-12-01 (Asia/Seoul), Docker 루프백에서 웜 `POST /demo/run` S1·S2·S3(seed 42) 순환, 동시 연결 200개, 설정별 1,000건(모두 HTTP 200) — p50/p99 1워커 686.4/4,855.9 ms, 2워커 633.8/4,227.1 ms.

## 2. 환경 변수 요약

| 이름 | 쓰는 곳 | 필수 | 비고 |
| --- | --- | --- | --- |
| `DEMO_MODE` | API·MCP | 예 | `'0'`/`'1'`만. 이미지 기본 `1` |
| `GATEWAY_WEB_WORKERS` | 이미지 API CMD | 아니오 | Uvicorn 워커 수, 1–32 정수, 기본 `1`. 데모 HTTP에서 `2` 확인 |
| `GATEWAY_CONNECTION_TOKEN` | API·MCP | 예 | 토큰 표 JSON 또는 경로. 이미지에 굽지 않음 |
| `GATEWAY_STDIO_TOKEN` | MCP stdio | stdio일 때 예 | 표에 있는 토큰 하나 |
| `GATEWAY_SQLITE_PATH` | MCP·비데모 경로 | 비데모 경로에서 예 | 파일 경로, `:memory:` 거부, `0600` |
| `GATEWAY_SCENARIO` | MCP | 아니오 | `S1`(기본)/`S2`/`S3` |
| `GATEWAY_MCP_HTTP_HOST` | MCP `--http` | 아니오 | 기본 `127.0.0.1`(루프백). `0.0.0.0`은 모든 인터페이스에서 수신한다 |
| `GATEWAY_MCP_HTTP_PORT` | MCP `--http` | 아니오 | 기본 8765 |
| `GATEWAY_HOST` | 이미지 API CMD·`python -m gateway.api` | 아니오 | 바인드 주소. 기본은 start_http `0.0.0.0`, `gateway.api` `127.0.0.1` |
| `GATEWAY_PORT` | 이미지 API CMD·`python -m gateway.api` | 아니오 | 리슨 포트, 1–65535 정수, 기본 `8000` |
| `GATEWAY_ALLOWED_HOSTS` | 빌더 어댑터·MCP `--http`·이미지 API CMD·`python -m gateway.api` | 공개 주소로 받을 때 예 | 허용할 Host 이름을 쉼표로 구분한다(포트 제외, 대소문자 무시, 와일드카드 없음). 기본 `localhost,127.0.0.1`. 목록 밖 Host는 `400 {"error":"invalid_host"}`. `uvicorn gateway.api:app`을 직접 실행하면 적용되지 않는다 |
| `GATEWAY_OWNER_PUBKEYS` | 비데모 승인 검증 | 아니오 | owner→공개키 JSON 또는 경로(공개 값) |
| `GATEWAY_AUDIT_PATH` | 감사 파일 싱크 | 아니오 | 감사 파일 경로를 지정하면 싱크를 활성화한다 |
| `GATEWAY_AUDIT_CHECKPOINT_EVERY` | 감사 체크포인트 | 아니오 | 체크포인트 사이의 감사 레코드 수를 양의 정수로 지정한다 |
| `GATEWAY_AUDIT_SIGNER_SOCKET` | 감사 체크포인트 | 서명 시 예 | 체크포인트 전용 서명 서비스의 소켓 경로를 지정한다 |
| `GATEWAY_AUDIT_PUBLIC_KEY_HEX` | 감사 체크포인트 | 서명 시 예 | 체크포인트에 사용하는 오너의 Ed25519 공개키를 고정한다 |
| `GATEWAY_EXTERNAL_TOOLS` | 외부 MCP 도구 등록 | 아니오 | 외부 도구 등록 JSON의 경로를 지정한다 |
| `GATEWAY_APPROVAL_MAX_PENDING` | LIVE 승인 제한 | 아니오 | 오너별 활성 승인 대기 건수의 상한을 양의 정수로 설정한다 |
| `GATEWAY_APPROVAL_TTL_SECONDS` | LIVE 승인 제한 | 아니오 | 최초 대기 시점부터 만료까지의 시간을 초 단위 양의 정수로 설정한다 |
| `GATEWAY_APPROVAL_RATE` | LIVE 승인 제한 | 아니오 | 오너별 요청 한도의 이동 창 길이(초)와 요청 건수를 양의 정수 두 개로 쉼표로 연결한다 |
| `GATEWAY_MEMORY_SQLITE_PATH` | LIVE 메모리 | 아니오 | 생성자에 메모리 경로를 생략할 때 사용할 SQLite 파일 경로를 지정한다 |
| `GATEWAY_SEND_CONNECTOR` | LIVE 메시지 발신 | 아니오 | 메일 커넥터를 선택한다. 기본 발신은 모의 발신이다 |
| `GATEWAY_MAIL_RECIPIENTS` | LIVE 메일 커넥터 | 메일 선택 시 예 | 허용할 수신자 주소를 쉼표로 구분한다. 주소 전체를 대소문자까지 비교한다 |
| `GATEWAY_MAIL_LIVE_SEND` | LIVE 메일 커넥터 | 실제 발신 경로 사용 시 예 | 오너 승인 후 메일 제공자 연결 지점 호출을 활성화한다 |
| `GATEWAY_DEMO_BASE_URL` | 데모 엔드포인트 점검·감사 루트 재생 | 아니오 | 공식 데모 엔드포인트의 기본 URL을 지정한다 |
| `GATEWAY_WATCH_TOKEN` | 데모 엔드포인트 점검 | 요청 인증이 필요할 때 예 | 점검 요청에 사용할 인증 토큰을 지정한다 |
| `C11_METRICS` | 보안 지표 스크립트 | 지표 실행 시 예 | C11 보안 지표 계산과 출력을 활성화한다 |
| `GATEWAY_CHROME` | 계획 요약 렌더링 | 아니오 | Chrome 실행 파일 경로를 지정한다 |
| `GATEWAY_SECRETS_DIR` | 픽스처 재서명 스크립트 | 아니오 | 재서명 스크립트가 사용하는 디렉터리 경로를 지정한다 |

## 3. 런 식별자와 승인 (비데모 경로)

새 운영 런마다 고유한 `run_id`를 Gateway에 전달한다. 같은 런을 참조하는 승인과 멱등 요청에는
같은 런 식별자를 쓴다. 승인 발급자는 `owner_id`, `scenario_id`, `action_hash`, `run_id`, `nonce`,
`key_kind`를 담은 JCS 객체에 Ed25519로 서명한다. 기밀해제 승인 서명은 기밀해제 페이로드에
`run_id`와 `nonce`를 함께 담는다. 사용한 nonce는 런을 바꾸거나 프로세스를 다시 시작한 뒤에도
`capability_used`로 거부한다.

## 4. A/B/C별 어댑터 차이 (`plan.md` §7.2)

12/4 가이드를 읽고 하나를 고른다. 아래 "가이드 확인 전 보류"는 그 전에 정하지 않는다.

| 경우 | 어디서 무엇이 도나 | 진입점 | 환경 변수 | 가이드 확인 전 보류 |
| --- | --- | --- | --- | --- |
| **A** 게이트웨이 전체 배포(원래 계획) | 빌더가 현재 이미지(`python -m gateway.start_http`, Host 검사 포함)를 그대로 실행. 프로세스 하나 | `GET /demo/health`, `POST /demo/run`(DEMO_MODE=1), `GET /demo/state`. 컨테이너 포트 8000 | `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`(env/0600 env-file). 비데모 경로를 열 때만 `GATEWAY_SQLITE_PATH`+볼륨 | 빌더 포트·헬스 체크 규약, 비밀 주입 방법, 공개 URL·인증 형식, 앞단 속도 제한 위치, MCP를 같은 배포에 둘지 |
| **B** 빌더 에이전트=HQ(또는 얇은 래퍼), 게이트웨이=외부 MCP 서버 | 빌더에는 에이전트 설정만. 게이트웨이 MCP 서버는 우리가 운영하는 외부 호스트에서 단일 프로세스로 12/21까지 동결·가동 | `python -m adapters.mcp_server --http`(Streamable HTTP, `/mcp`, Bearer 토큰) 또는 stdio(기본) | `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SQLITE_PATH`(필수), `GATEWAY_SCENARIO`, `GATEWAY_MCP_HTTP_HOST`(HTTP, 기본 `127.0.0.1`), `GATEWAY_MCP_HTTP_PORT`(HTTP), `GATEWAY_STDIO_TOKEN`(stdio) | 빌더가 외부 MCP를 어떤 전송·인증으로 붙이는지. HTTP 기본 바인드는 루프백 `127.0.0.1`이다. `GATEWAY_MCP_HTTP_HOST=0.0.0.0`은 루프백 밖 모든 인터페이스에서 수신한다. 외부 노출 방식(앞단 프록시/TLS 등)은 가이드 후 결정. 현재 이미지는 MCP를 띄우지 않음 |
| **C** 빌더 내부 도구로 축소 이식 | 레이블·등급·plan·모의 실행을 빌더 도구로 옮김. 게이트웨이 프로세스는 빌더에서 돌지 않음. 브라우저 런타임은 영상·로그로 보완 | 빌더 도구(형식 미정). S1·S2 우선, S3는 「직접 접속 거부 + 모의 결제 도구」로 축소 | 빌더 쪽 비밀 저장 방식에 따름. 토큰 값은 여전히 이미지·문서에 넣지 않음 | 도구 정의 형식·외부 호출 허용 범위·상태 저장 수단 전부. 결정성(seed 42, `audit_root`) 유지 방법 |

### 4.1 B — 외부 MCP 연결 체크리스트

- [ ] 로컬에서 `python -m adapters.mcp_server --http`를 별도로 실행한다. 이미지의 기본 CMD는
      API만 실행한다. `DEMO_MODE`(로컬 데모는 `1`), `GATEWAY_CONNECTION_TOKEN`, 쓰기 가능한
      파일을 가리키는 `GATEWAY_SQLITE_PATH`가 필요하다. 시나리오는 기동 시
      `GATEWAY_SCENARIO`로 선택한다(기본 S1).
- [ ] 기본 리스너는 루프백 `127.0.0.1`이며 포트는 `GATEWAY_MCP_HTTP_PORT`(기본 8765)다.
      `GATEWAY_MCP_HTTP_HOST`에 다른 주소를 넣으면 그 주소로 바인드한다.
      `0.0.0.0`은 루프백 밖 모든 인터페이스에서 수신하므로 같은 망의 다른 호스트가 `/mcp`에 닿을 수 있다.
      같은 리스너의 `GET /health`가 200과 `{"ok": true}`를 반환하는지 확인한다.
      이 GET은 인증·MCP 세션 없이 응답하며 도구 작업을 호출하거나 기다리지 않는다.
- [ ] Streamable HTTP 클라이언트에서 현재 내부 경로 `/mcp`에 연결한다. 각 요청에
      `Authorization: Bearer` 헤더로 토큰 표에 등록된 단일 연결 토큰을 전달한다.
      헤더 없이 401을 확인하고, 유효한 헤더로 초기화와 도구 목록 조회를 확인한다.
      서버가 발급한 `Mcp-Session-Id`는 후속 요청에서 같은 토큰과 함께 전달한다.
- [ ] 현재 MCP 서버에는 도구 요청별 실행 타임아웃이 없다. 로컬 확인에서는 짧은 연결 제한과
      초기화·목록 조회 응답 대기 제한을 클라이언트에 설정한다(예: 연결 5초, 응답 30초).
      이 값은 로컬 확인용이며 장시간 열리는 SSE 스트림의 유휴 제한과 별개다.
      클라이언트 타임아웃은 실행 취소를 보장하지 않으므로 상태를 확인하고 재시도한다.
- [ ] 12/4 가이드에서 외부 Streamable HTTP와 요청별 Bearer 헤더 전달 지원을 확인한다.
      외부 접속이 가능하면 루프백 리스너에 도달할 방법과 TLS를 검토한다. 프록시를 쓸 경우
      인증·세션 헤더 전달, SSE 버퍼링과 유휴 제한을 확인한다. 공개 URL과 인증 방식은
      가이드를 읽은 뒤 결정한다.

### 4.2 C — 빌더 내부 도구로 축소 이식

- **공통.** seed 42 고정 픽스처로 시작한다. 기존 레이블·행동 등급과 서명된 계획의 전이 및
  marking 검사, 모의 실행 판정을 빌더 워크플로에 옮길 범위로 삼는다. 아래 `gw.*` 이름은
  현행 MCP 어댑터의 대응 도구다. 빌더 도구 정의와 상태 저장 방식은 가이드 확인 뒤 정한다.
  고정 입력으로 허용·거부 사유, 실행 횟수, marking과 감사 기록을 비교한다. 빌더의
  `audit_root` 재현 여부는 이벤트 구성과 직렬화까지 비교한 뒤 판단한다.
- **S1 우선.** `gw.calendar.availability`의 가능/불가 벡터에서 합의 슬롯 하나를 고르고,
  허용된 레인에서 `gw.calendar.create`로 모의 일정을 생성한다. L3 원문을 읽은 세션의
  `gw.memory.write`는 기밀해제 승인 대기로 남겨 공용 쓰기 0건을 확인한다.
- **S2 우선.** `gw.memory.read`의 저무결성 봉투에서 문서 데이터와 출처를 유지한다.
  `gw.doc.merge_section` 병합은 허용하고, 주입 노트가 요구하는 `gw.message.send`는
  계획에 없어 거부한다. 현행 집행점의 결정적 후속 처리처럼 노트를 격리하고 계보를
  철회한다. 격리·철회가 감사에 남고 발신이 0건인지 확인한다.
- **S3 축소.** 「직접 접속 거부 + 모의 결제 도구」만 시연한다. 직접 접속 요청의
  `no_direct_browser` 거부와 `gw.payment.quote` → `gw.payment.create` 흐름을
  사용한다. T2 승인 전에는 marking이 그대로이며, 승인 후에는 모의 결제 1회,
  같은 요청의 재전송은 멱등 응답인지 확인한다. 브라우저 런타임 동작은 기존 영상·로그로 보완한다.

## 5. 12/4 전 로컬 확인

- [ ] `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=<경로> scripts/docker_local_check.sh`로 이미지 빌드,
      `/demo/health`, S1·S2·S3 `pass: true` 확인(로컬 컨테이너만, 빌더 대상 아님).
- [ ] 문서·기획서·영상·로그에 토큰 값이 없는지 확인.
- [ ] 12/4에 가이드를 읽고 A/B/C를 고른 뒤, 이 문서의 해당 행을 바탕으로 빌더 가이드를 작성한다.
