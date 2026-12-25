# 심사용 테스트 계정 및 연결 정보 초안

[계획서 §7.2](../../plan.md)의 12/10 내부 마감 항목인 심사용 연결 정보 초안이다. 로컬 재현 절차와 A/B/C 경우별 심사위원 연결 방법을 함께 적는다. A/B/C 선택은 12/4 빌더 가이드를 읽은 뒤에 정한다. 그 전까지 URL, 토큰, 배포 형식 칸은 비워 두거나 자리표시자로 둔다. 환경 변수 규칙의 기준은 [deployment.md](deployment.md) §1.4와 §2다.

URL, 토큰, 경로는 자리표시자로만 적는다. 실제 값은 제출 양식에만 기입하고 저장소에 두지 않는다.

| 자리표시자 | 뜻 |
| --- | --- |
| `/path/to/tokens.json` | 행위자→토큰 JSON 객체를 담은 파일(토큰 표) |
| `/path/to/gateway.sqlite` | MCP 서버가 쓰는 SQLite 파일 |
| `<STDIO_TOKEN>` | stdio 연결에 고정할 토큰 하나. 토큰 표에 있는 값 |
| `<CONNECTION_TOKEN>` | 심사용 연결 토큰 하나. 토큰 표에 있는 값 |
| `<BUILDER_ENDPOINT_URL>` | 빌더가 발급한 데모 API 베이스 URL |
| `<PUBLIC_MCP_URL>` | 외부 MCP 공개 주소(경우 B) |

## 토큰 모델

| 이름 | 쓰는 곳 | 내용 |
| --- | --- | --- |
| `GATEWAY_CONNECTION_TOKEN` | API·MCP 서버 기동 | 행위자→토큰 JSON 객체 또는 그 객체를 담은 파일 경로. 토큰 표다. 없거나 비었거나 형식이 틀리면 기동을 거부한다. |
| `GATEWAY_STDIO_TOKEN` | MCP stdio | 토큰 표에 있는 토큰 하나. 없거나 표에 없으면 기동을 거부한다. 표 경로나 표 전체를 넣지 않는다. |
| `Authorization: Bearer <CONNECTION_TOKEN>` | MCP Streamable HTTP | `/mcp` 요청마다 인증한다. 헤더가 없거나 모르는 토큰이면 401이다. |
| `initialize`의 `_meta.connection_token` | 같은 프로세스 클라이언트 | 연결이 열릴 때 한 번 고정한다. |

심사위원이나 stdio 클라이언트 하나에는 토큰 표에 있는 토큰 하나만 준다. 토큰 표는 서버 쪽에만 둔다. 저장소에 토큰 상수를 두지 않는다.

## 로컬 재현 API

기동에는 `DEMO_MODE=1`과 토큰 표(`GATEWAY_CONNECTION_TOKEN`)가 필요하다. 둘 중 하나라도 없으면 앱이 기동하지 않는다. 모듈 기본 바인드는 `http://127.0.0.1:8000`이다. [빠른 시작](../../docs/README.md#빠른-시작)과 실행 안내서가 쓰는 단건 API 예시는 `http://127.0.0.1:18000`이다.

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json \
    uvicorn gateway.api:app --host 127.0.0.1 --port 8000
```

`DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만 프로세스가 뜨고, 그때 `GET /demo/health`가 `{"ok": true, "demo_mode": true}`를 돌려준다.

| 요청 | 사용 방법 |
| --- | --- |
| `GET /demo/health` | 캐시 준비까지 끝난 가동 상태를 확인한다. `ok`가 true이면 공식 응답이 캐시에 있다. |
| `POST /demo/run` | JSON 본문에 `scenario`와 `seed`를 넣는다. 예시 본문은 `{"scenario":"S1","seed":42}`이다. 정상 기동 뒤 공식 시나리오의 첫 요청도 캐시에서 나간다. |
| `GET /demo/approval` | `DEMO_MODE=1` 전용 S3 승인 대기 화면이다. |
| `GET /demo/state` | 현재 데모 상태를 확인한다. |

`/demo/health`와 `/demo/run`, `/demo/approval`은 현재 요청 Bearer 토큰을 요구하지 않는다. `/demo/run`은 공식 시나리오 `S1`, `S2`, `S3`만 허용하며, 시드는 `42`로 고정한다. `S2b`는 pytest 전용 픽스처다.

이미 켜 둔 서버에 같은 요청을 반복하려면 아래를 쓴다. 이 명령은 HTTP 캐시를 탈 수 있다. 포트는 서버를 연 값과 같게 맞춘다.

```bash
GATEWAY_DEMO_BASE_URL=http://127.0.0.1:8000 .venv/bin/python scripts/replay_audit_root.py
```

공식 10회 재현은 HTTP를 쓰지 않고, 패키지 루트에서 아래를 실행한다. 자세한 순서는 [심사위원 실행 안내서](judge-runbook.md)를 본다.

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json bash scripts/repro_10x.sh
```

## 로컬 MCP 연결

[어댑터](../adapters/mcp_server.py)는 stdio(기본)와 Streamable HTTP(`--http`)로 실행한다. 두 방식 모두 `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`이 필요하다. `GATEWAY_SQLITE_PATH`에는 실제 SQLite 파일을 지정한다. `:memory:`와 빈 값은 거부하며, `DEMO_MODE=1`이어도 같다. `GATEWAY_SCENARIO`는 `S1`(기본), `S2`, `S3`, 또는 범용 경로의 `LIVE`다. `LIVE`이면 `DEMO_MODE=0`으로 `prepare_unbound_gateway`가 공식 픽스처 없이 연다.

stdio:

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json GATEWAY_STDIO_TOKEN=<STDIO_TOKEN> \
    GATEWAY_SQLITE_PATH=/path/to/gateway.sqlite GATEWAY_SCENARIO=S3 python -m adapters.mcp_server
```

Streamable HTTP:

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json \
    GATEWAY_SQLITE_PATH=/path/to/gateway.sqlite GATEWAY_SCENARIO=S3 GATEWAY_MCP_HTTP_PORT=8765 \
    python -m adapters.mcp_server --http
```

HTTP 서버는 `127.0.0.1`에만 바인드하고 포트는 `GATEWAY_MCP_HTTP_PORT`(기본 8765)를 쓴다. MCP 경로는 `/mcp`이고, 요청마다 `Authorization: Bearer <CONNECTION_TOKEN>`을 보낸다. 도구 호출 없이 프로세스 상태를 보려면 `GET /health`를 쓴다.

## 로컬 컨테이너 확인

`DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json bash scripts/docker_local_check.sh`를 실행한다. 스크립트는 호스트 `127.0.0.1:18000`에서 컨테이너의 데모 API를 확인한다.

## 경우 A: 컨테이너·임의 서버 배포

게이트웨이 전체를 빌더에 배포한다. 심사위원은 빌더 엔드포인트에 아래 요청을 보낸다.

| 요청 | 사용 방법 |
| --- | --- |
| `GET <BUILDER_ENDPOINT_URL>/demo/health` | `{"ok": true, ...}`이면 가동 중이다. |
| `POST <BUILDER_ENDPOINT_URL>/demo/run` | 본문 `{"scenario":"S1","seed":42}`. `S2`, `S3`도 같은 형식이다. |

`/demo/run`은 `S1`, `S2`, `S3`와 시드 `42`만 받는다. 응답의 `pass`가 `true`이고 `audit_root`가 [엔드포인트 확인](#엔드포인트-확인)의 v3 값과 같으면 통과다.

| 항목 | 연결 정보 |
| --- | --- |
| 빌더 엔드포인트 URL 형식 | (12/4 가이드 확인 후 기입) |
| 요청 토큰 필요 여부 | (12/4 가이드 확인 후 기입) |

## 경우 B: 빌더 에이전트 + 외부 MCP·API

빌더 쪽 에이전트를 HQ(또는 얇은 래퍼)로 두고, 게이트웨이는 외부 MCP 서버로 붙인다. 외부 게이트웨이는 12/21까지 동결·가동한다.

심사위원의 MCP 클라이언트는 Streamable HTTP로 `<PUBLIC_MCP_URL>/mcp`에 연결하고, 요청마다 `Authorization: Bearer <CONNECTION_TOKEN>` 헤더를 보낸다. 토큰 전달 규칙은 [토큰 모델](#토큰-모델)과 같다.

```json
{
  "mcpServers": {
    "kakao-gateway": {
      "url": "<PUBLIC_MCP_URL>/mcp",
      "headers": { "Authorization": "Bearer <CONNECTION_TOKEN>" }
    }
  }
}
```

데모 API를 함께 공개하면 경우 A의 `/demo/health`, `/demo/run` 확인도 그대로 쓴다.

| 항목 | 연결 정보 |
| --- | --- |
| 외부 MCP 공개 주소 | (12/4 가이드 확인 후 기입) |
| 빌더 에이전트에 MCP를 등록하는 방법 | (12/4 가이드 확인 후 기입) |
| 데모 API 베이스 URL | (12/4 가이드 확인 후 기입) |

## 경우 C: 빌더 내부 도구만, 외부 호출 제한

레이블·taint, 위험 등급(T0/T1/T2), 계획(plan) 검증, 모의 실행, 감사 로그 추가를 빌더 도구로 축소 이식할 계획이다. 도구의 JSON 형식은 [case-c-port.md](case-c-port.md)에 있다. 이 도구들은 아직 빌더에 등록되어 있지 않다. 브라우저 런타임은 영상과 로그로 보완한다.

시나리오는 S1·S2를 우선한다. S3는 「직접 접속 거부 + 모의 결제 도구」로 축소한다.

| 항목 | 연결 정보 |
| --- | --- |
| 빌더 내부 도구 목록 | (12/4 가이드 확인 후 기입) |
| 빌더 엔드포인트 URL(발급되는 경우) | `<BUILDER_ENDPOINT_URL>` |
| 연결 토큰(필요한 경우) | `<CONNECTION_TOKEN>` |

## 엔드포인트 확인

제출 기간과 심사 기간에 아래 명령으로 가동 상태와 공식 S1–S3 결과를 한 줄로 확인한다. 엔드포인트가 요청 토큰을 요구하면 `GATEWAY_WATCH_TOKEN`에 넣는다(선택).

```bash
GATEWAY_DEMO_BASE_URL=<BUILDER_ENDPOINT_URL> python scripts/endpoint_watch.py
```

통과하면 `PASS health=ok S1=v3 S2=v3 S3=v3`을 출력한다. 비교하는 v3 `audit_root`는 다음과 같다.

| 시나리오 | `audit_root` |
| --- | --- |
| S1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S2 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |

## 12/4 빌더 가이드 확인 후 기입

| 항목 | 연결 정보 |
| --- | --- |
| A/B/C 선택 | |
| 빌더 엔드포인트 URL | |
| 외부 MCP 공개 주소 | |
| 심사 계정 | |
| 연결 토큰 전달 방법 | |
