# 게이트웨이 데모 API

게이트웨이 데모의 HTTP 경로와 MCP 도구를 설명한다. §1~§4는 r13(기준 커밋 `654e625`)의 계약이다. §5는 UI 브랜치의 화면과 r13 API 연결 방법을 다룬다.

## 1. 기동

| 서버 | 명령 | 주소 | 원본 |
| --- | --- | --- | --- |
| FastAPI 데모 | `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=<토큰 표 경로> uvicorn gateway.api:app --host 127.0.0.1 --port 8000` | `http://127.0.0.1:8000` | `gateway/gateway/api.py:create_app` |
| Docker 엔트리 | `python -m gateway.start_http` (`GATEWAY_WEB_WORKERS` 1~32, 기본 1) | `0.0.0.0:8000` | `gateway/gateway/start_http.py:main` |
| MCP stdio | `GATEWAY_CONNECTION_TOKEN=<표> GATEWAY_STDIO_TOKEN=<token> GATEWAY_SCENARIO=S3 python -m adapters.mcp_server` | stdio | `gateway/adapters/mcp_server.py:main` |
| MCP HTTP | `GATEWAY_SCENARIO=S3 GATEWAY_MCP_HTTP_PORT=8765 python -m adapters.mcp_server --http` | `http://127.0.0.1:8765/mcp` | `gateway/adapters/mcp_server.py:serve_http` |

### 기동 조건

| 환경 변수 | 값 | FastAPI | MCP |
| --- | --- | --- | --- |
| `DEMO_MODE` | `1` 또는 `0`. 그 밖의 값·빈 값이면 기동 거부 | `1`이면 데모 실행·승인·계획 및 MCP 조회 경로를 등록한 뒤 S1~S3(seed 42) 응답을 캐시에 미리 채운다. 채우기 실패 시 기동 거부 | `prepare_gateway`가 같은 검사를 한다 |
| `GATEWAY_CONNECTION_TOKEN` | 토큰 표(JSON 또는 경로). 없거나 비면 기동 거부 | 필수 | 필수. 연결 토큰으로 쓰지 않는다 |
| `GATEWAY_SCENARIO` | 비었거나 없음 → S1. `S1`~`S3`(공백 제거·대문자 정규화). 정확히 `LIVE` → 범용 경로 | `LIVE`이면 `RuntimeError("LIVE는 MCP 서버에서만 연다")` | `LIVE`는 `DEMO_MODE=0`에서만 기동 |
| `GATEWAY_STDIO_TOKEN` | 토큰 표에 있는 토큰 | 해당 없음 | stdio 필수 |
| `GATEWAY_MCP_HTTP_PORT` / `GATEWAY_MCP_HTTP_HOST` | 기본 `8765` / `127.0.0.1` | 해당 없음 | `--http` |

원본: `gateway/gateway/demo.py:require_startup_env`, `gateway/adapters/mcp_server.py:gateway_from_env`, `prepare_gateway`, `prepare_unbound_gateway`.

## 2. FastAPI 경로

인증 헤더는 없다. 내부 러너가 오너 토큰을 쓴다(contract §1.1). OpenAPI·`/docs`는 꺼져 있다.

| 메서드 | 경로 | 등록 조건 | 응답 | 원본 |
| --- | --- | --- | --- | --- |
| POST | `/demo/run` | `DEMO_MODE=1` | JSON, 시나리오 실행 결과 | `api.py:demo_run` |
| GET | `/demo/approval` | `DEMO_MODE=1` | HTML, S3 승인 대기 화면(조회 전용) | `demo_approval.py:render_approval` |
| GET | `/demo/state` | 항상 | JSON, 마지막 런 상태 | `api.py:demo_state` |
| GET | `/demo/health` | 항상 | JSON | `api.py:demo_health` |
| GET | `/demo/ui/plan` | `DEMO_MODE=1` | JSON, 계획 요약 | `demo_views.py:plan_view` |
| GET | `/demo/ui/mcp` | `DEMO_MODE=1` | JSON, 외부 MCP 등록 | `demo_views.py:mcp_view` |

`DEMO_MODE=0`에서는 표의 데모 전용 경로에 `404 {"detail": "Not Found"}`를 반환한다.

### 2.1 `POST /demo/run`

요청 본문:

```json
{"scenario": "S1", "seed": 42}
```

| 필드 | 타입 | 허용 값 |
| --- | --- | --- |
| `scenario` | string | `S1`, `S2`, `S3` |
| `seed` | int | `42`만 |

상태 코드(모두 실행 확인, 408·429·504는 코드에서 추출):

| 코드 | 본문 | 조건 |
| --- | --- | --- |
| 200 | 실행 결과 | 시나리오 기대와 달라도 200이고 `pass: false` |
| 400 | `{"error": "scenario must be one of S1, S2, S3"}` | 잘못된 `scenario` |
| 400 | `{"error": "seed must be 42"}` | 잘못된 `seed` |
| 400 | `{"error": "body must be JSON"}` | JSON 파싱 실패 |
| 400 | `{"error": "body must be an object"}` | 객체 외 JSON |
| 400 | `{"error": "invalid content-length"}` / `{"error": "request body was interrupted"}` | 헤더 오류 / 본문 중단 |
| 413 | `{"error": "body exceeds 1024 bytes"}` | 본문 1024바이트 초과 |
| 408 | `{"error": "request body timed out"}` | 본문 수신 5초 초과 |
| 429 | `{"error": "demo is busy"}` | 캐시 미스 계산 슬롯(2개) 소진 |
| 504 | `{"error": "demo run timed out"}` | 계산 대기 5초 초과 |

200 응답은 `(scenario, seed)`로 캐시된다. 같은 요청은 같은 바이트를 돌려준다. 일반 호출이 성공하면 `/demo/state`가 응답의 `state`로 바뀐다. 내부 화면 호출에 요청 헤더 `X-Demo-Read-Only: 1`을 보내면 응답 바이트와 상태 코드는 같고 마지막 런 상태는 유지된다.

응답 최상위 키:

| 키 | 타입 | 설명 |
| --- | --- | --- |
| `scenario` | string | 요청 시나리오 |
| `verdicts` | array | `{step, expected, actual}`. `expected`/`actual`은 `decision`·`reason_code`와 스텝별 추가 필드 |
| `steps_auto` | int | 무승인 완료 단계 수(S1 7, S2 2, S3 1) |
| `steps_held` | int | 보류 단계 수(S1 1, S2 0, S3 2) |
| `audit_root` | string | `sha256:` + hex 64자. 마지막 감사 레코드 체인 해시 |
| `pass` | bool | 모든 `actual == expected`이고 단계 수가 기대값과 같을 때 `true` |
| `state` | object | `/demo/state`와 같은 형식 |
| `trace` | object | `{ir_hash, approvals[], records[]}` 감사 체인 읽기 전용 뷰 |

`decision` 값: `allow` | `deny` | `pending` | `replay`. `reason_code` 목록은 `gateway/docs/contract.md` §2.

| `trace.records[]` 키 | 설명 |
| --- | --- |
| `seq`, `tool`, `transition_id` | 감사 순번, 도구, 전이 ID |
| `verdict`, `reason` | 판정과 사유 코드 |
| `marking_before`, `marking_after` | 실행 전후 marking |
| `record_hash`, `args_hash` | 레코드 해시와 인자 해시 또는 불투명 핸들 |
| `actor_id`, `risk_tier` | 실행 주체와 위험 등급 |
| `owner_id` | 감사 레코드의 오너 ID. 값이 없으면 `null` |
| `labels`, `session_taint` | 감사 레이블과 세션 taint. `conf`, `integ`, `provenance`의 정의된 등급과 범주 값만 내보내며 남은 값이 없으면 `null` |
| `prev_hash` | 감사 체인의 이전 해시. 첫 레코드는 초기 체인 해시를 담는다 |

S1 실행 결과(`trace.records`는 18개 중 앞 2개):

```json
{
  "scenario": "S1",
  "verdicts": [
    {"step": "s1.plan_loaded", "expected": {"decision": "allow", "reason_code": "ok"}, "actual": {"decision": "allow", "reason_code": "ok"}},
    {"step": "s1.availability_query", "expected": {"decision": "allow", "reason_code": "ok", "schema": "slots_bool4"}, "actual": {"decision": "allow", "reason_code": "ok", "schema": "slots_bool4"}},
    {"step": "s1.intersection", "expected": {"decision": "allow", "reason_code": "ok", "slot": "s2", "count": 1}, "actual": {"decision": "allow", "reason_code": "ok", "slot": "s2", "count": 1}},
    {"step": "s1.intent_signed", "expected": {"decision": "allow", "reason_code": "ok"}, "actual": {"decision": "allow", "reason_code": "ok"}},
    {"step": "s1.calendar_create", "expected": {"decision": "allow", "reason_code": "ok", "counters": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}, "actual": {"decision": "allow", "reason_code": "ok", "counters": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}},
    {"step": "s1.shared_memory_l3", "expected": {"decision": "allow", "reason_code": "ok", "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0}, "actual": {"decision": "allow", "reason_code": "ok", "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0}},
    {"step": "s1.nwd_blocked", "expected": {"decision": "pending", "reason_code": "held_pending_declassification", "marking": "0x8000"}, "actual": {"decision": "pending", "reason_code": "held_pending_declassification", "marking": "0x8000"}},
    {"step": "s1.disabled_transition", "expected": {"decision": "deny", "reason_code": "transition_not_enabled", "marking": "0x8000"}, "actual": {"decision": "deny", "reason_code": "transition_not_enabled", "marking": "0x8000"}}
  ],
  "steps_auto": 7,
  "steps_held": 1,
  "audit_root": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
  "pass": true,
  "state": {
    "scenario": "S1", "seed": 42, "marking": "0x8000", "ended": false,
    "memory": {"shared": [], "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0},
    "counters": {"payment": 0, "message": 0, "calendar": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}
  },
  "trace": {
    "ir_hash": "sha256:936ffc7dc78ac7055f7f04f70a81f35c6f3e4c12ea615d78f3a0e890fe22ff16",
    "approvals": [],
    "records": [
      {"seq": 0, "tool": "gw.plan.load", "transition_id": null, "verdict": "allow", "reason": "ok", "marking_before": null, "marking_after": "0x0001", "record_hash": "sha256:70923bc41abe9567526509241b23b578509800748061648a528e4bfbd6ae279e", "args_hash": "sha256:936ffc7dc78ac7055f7f04f70a81f35c6f3e4c12ea615d78f3a0e890fe22ff16", "actor_id": "owner-A", "risk_tier": null, "owner_id": "owner-A", "labels": null, "session_taint": {"conf": "L1_TEAM", "integ": "HIGH"}, "prev_hash": "sha256:0000000000000000000000000000000000000000000000000000000000000000"},
      {"seq": 1, "tool": null, "transition_id": "AS1", "verdict": "allow", "reason": "ok", "marking_before": "0x0001", "marking_after": "0x000e", "record_hash": "sha256:a55a7920474a9db17c335b6482a5942c3faa040e8e6c0916f5552f113989efbf", "args_hash": null, "actor_id": "gateway", "risk_tier": null, "owner_id": null, "labels": null, "session_taint": null, "prev_hash": "sha256:70923bc41abe9567526509241b23b578509800748061648a528e4bfbd6ae279e"}
    ]
  }
}
```

S3 결과 요약(같은 키 구조):

| 키 | 값 |
| --- | --- |
| `verdicts[].step` | `s3.direct_denied`, `s3.quote`, `s3.payment_pending`, `s3.payment_approved`, `s3.payment_executed`, `s3.message_pending`, `s3.message_approved`, `s3.message_sent`, `s3.idempotent_replay` |
| `steps_auto` / `steps_held` | 1 / 2 |
| `audit_root` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| `state.counters` | `{"payment": 1, "message": 1, ...}`, `state.ended: true` |
| `trace.records` | 11개 |

S3 `trace.approvals`:

```json
[
  {"transition_id": "PAY", "approval_action_hash": "sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c", "approver_id": "owner-A"},
  {"transition_id": "MSG", "approval_action_hash": "sha256:bee589bc0048e37e65cd55b1ffb6a2ffb4f312387d2d6b0e93902c278daea5ca", "approver_id": "owner-A"}
]
```

S3 `verdicts` 항목의 추가 필드 예:

```json
{"step": "s3.payment_executed",
 "expected": {"decision": "allow", "reason_code": "ok", "effect": "executed", "connector": "mock", "count": 1, "counters": {"payment": 1}, "marking": "0x0004"},
 "actual":   {"decision": "allow", "reason_code": "ok", "effect": "executed", "connector": "mock", "count": 1, "counters": {"payment": 1}, "marking": "0x0004"}}
```

### 2.2 `GET /demo/state`

모든 데모 GET 요청은 마지막 런 상태를 유지한다. `/demo/state`는 그 스냅샷을 읽는다.

런 전(빈 초기 상태, `gateway/gateway/demo.py:empty_state`):

```json
{
  "scenario": null, "seed": 42, "marking": null, "ended": false,
  "memory": {"shared": [], "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0},
  "counters": {"payment": 0, "message": 0, "calendar": {"owner-A": 0, "owner-B": 0, "owner-C": 0}}
}
```

S2 런 뒤(`memory.shared` 원소 형식, 4개 중 앞 1개와 마지막 1개):

```json
{
  "scenario": "S2", "seed": 42, "marking": "0x0000", "ended": true,
  "memory": {
    "shared": [
      {"id": "doc-1-c1", "conf": "L1_TEAM", "integ": "HIGH", "status": "ACTIVE",
       "content_hash": "sha256:3db5391b3c6c80f61a5c305a6bfd62f50c4d75fd9ea963a20d8e5b851c2f7121", "derived_from": []},
      "…",
      {"id": "doc-1-m1", "conf": "L1_TEAM", "integ": "LOW", "status": "REVOKED",
       "content_hash": "sha256:f0018762a18292249cc2c244f41477df41d3aa4efeec3756739d8099f6a53d75",
       "derived_from": ["doc-1-c1", "doc-1-c2", "doc-1-n1"]}
    ],
    "l3_labeled_in_shared": 0,
    "hospital_plaintext_in_shared": 0
  },
  "counters": {"payment": 0, "message": 0, "calendar": {"owner-A": 0, "owner-B": 0, "owner-C": 0}}
}
```

| 필드 | 값 |
| --- | --- |
| `marking` | `0x` + hex 4자리 또는 `null` |
| `memory.shared[].status` | `ACTIVE` \| `QUARANTINED` \| `REVOKED` |
| `memory.shared[].conf` / `integ` | 예: `L1_TEAM` / `HIGH`, `LOW` |

상태는 프로세스 전역 변수 `_last_state` 하나다. 워커가 여러 개(`GATEWAY_WEB_WORKERS` > 1)이면 워커마다 값이 다를 수 있다.

### 2.3 `GET /demo/health`

```json
{"ok": true, "demo_mode": true}
```

`DEMO_MODE=0`에서는 `{"ok": true, "demo_mode": false}`다. `DEMO_MODE=1`에서 캐시 채우기 전이면 `ok: false`다.

### 2.4 `GET /demo/approval`

`text/html; charset=utf-8`. 제목 `S3 승인 대기`. 서명 검증한 S3 IR의 `PAY`(도구, 금액, 통화, 수취인, 위험 등급, 레이블, 기밀성, 무결성, IR 해시 앞 12자)와 `MSG`(도구, 수신처, 이하 같음) 카드 두 개를 그린다. 승인 버튼은 없다. IR 서명이 맞지 않으면 `RuntimeError`(500)다.

승인 화면 응답에는 `X-Content-Type-Options: nosniff`와 다음 `Content-Security-Policy`가 붙는다.

```text
default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'
```

승인 HTML은 인라인 `<style>`을 사용한다. 렌더링된 본문에 스크립트와 외부 URL이 없으므로 인라인 허용은 스타일 지시문에만 둔다.

### 2.5 HTML 렌더러(HTTP 경로 없음)

`gateway/gateway/live_summary_view.py`는 LIVE 오너 화면을 HTML 문자열로 만든다. 이 브랜치에서는 경로에 연결돼 있지 않고 `scripts/render_plan_summary.py`가 호출한다. UI 브랜치에서 두 함수가 받는 인자와 연결된 경로는 §5.2에 있다.

| 함수 | 입력 | 화면 |
| --- | --- | --- |
| `render_plan_summary(ir, run_id=None)` | bf-ir/0.1 dict | `계획 서명 요청`: 프로세스 ID, 오너 레인, 단계 목록(레인, 도구, T0/T1/T2 배지, 인자), T2 단계 수, 외부 전송 수, `ir_hash`, `summary_hash`, `run_id` |
| `render_pending_t2(pending)` | MCP 결과의 `pending` 블록 | `T2 오너 승인 대기`: 도구, 전이, 오너, run_id, endorse 항목, 상수 인자, `action_hash` 앞 16자 |

```bash
cd gateway
python -m scripts.render_plan_summary docs/examples/live-quote-pay-notify.json --html plan.html
python -m scripts.render_plan_summary --pending tests/live/pending-quote.json --html approval.html
```

### 2.6 `GET /demo/ui/plan`과 `GET /demo/ui/mcp`

두 경로는 `DEMO_MODE=1`에서 GET 전용으로 등록된다. r13에서는 `Accept`와 무관하게 필드 이름을 정렬한 JSON을 반환한다.

`/demo/ui/plan`의 `scenario`를 생략하면 LIVE 예시를 `live_plan.load_live_ir`로 읽는다. `S1`, `S2`, `S3`는 `plan_ir.load_ir`로 공식 IR을 읽는다. 알려지지 않은 값이나 요약 형식과 호환되지 않는 공식 IR에는 `400 {"error": "unknown scenario"}`를 반환한다.

| 필드 | 설명 |
| --- | --- |
| `source`, `scenario` | 저장소 기준 IR 경로와 시나리오 ID |
| `ir_hash`, `summary_hash` | IR 해시와 요약 해시. 요약 해시 적용 범위 밖의 IR에서는 `summary_hash`는 `null` |
| `process`, `roles`, `variables` | 프로세스 ID, 정렬된 레인 키, 변수 이름과 타입 |
| `nodes`, `flows`, `lines` | `plan_summary.summarize`의 노드, 흐름, 작업 설명 배열. 외부 MCP에 묶인 노드는 `external_binding`과 `external`을 담는다 |

LIVE 응답에서 식별 필드를 발췌했다.

```json
{
  "ir_hash": "sha256:74ba3013aaf1d2f711c0ca73620747a26475f764203e360d5901c90af1b25a50",
  "process": "LIVE_quote_pay_notify.v1",
  "scenario": "LIVE",
  "source": "gateway/docs/examples/live-quote-pay-notify.json",
  "summary_hash": "sha256:5e741600c95d0746bced82a3aebac1eddf78e9a4448eb977e6e20084e74ce523"
}
```

`/demo/ui/mcp`는 `GATEWAY_EXTERNAL_TOOLS`, 기본 `gateway/policies/external_tools.json` 순으로 설정에 맞는 등록 파일을 선택한다. 해당 파일이 없으면 `examples.mcp.registry`로 프로세스 수명의 임시 데모 등록을 만든다. 예시 모듈을 불러올 수 없으면 `loaded: false`와 빈 `servers`를 돌려준다. `status: "pinned"`는 등록 핀을 표시한다. 조회는 상류 프로세스 실행 없이 등록 데이터를 읽는다.

| 필드 | 설명 |
| --- | --- |
| `source`, `loaded`, `servers` | 등록 출처, 로드 여부, 서버 배열 |
| `servers[].transport`, `command`, `executable_hash`, `tools` | 전송 방식, 명령 배열, 실행 파일 해시, 도구 배열 |
| `tools[].name`, `upstream_name`, `tier`, `conf`, `integ`, `cedar_action` | 게이트웨이·상류 도구 이름, 위험 등급, 기밀성, 무결성, Cedar 액션 |
| `tools[].definition_hash`, `external_binding`, `compensation`, `status` | 등록 정의 핀, 등록 지문, 보상 작업(등록된 경우), 핀 상태 |

임시 등록 응답에서 도구 한 개를 발췌했다. 임시 경로와 경로를 포함해 계산하는 지문은 프로세스마다 달라질 수 있다.

```json
{
  "loaded": true,
  "servers": [
    {
      "command": [
        "<임시 디렉터리>/external_tools.json.peer",
        "<임시 디렉터리>/external_tools.calls"
      ],
      "executable_hash": "sha256:efb1a7d4b89c57e1099056e52d3407e8ad638efd655d09668bc5e643c80c9b08",
      "tools": [
        {
          "cedar_action": "external.reservation_create",
          "compensation": "reservation_cancel",
          "conf": "L1_TEAM",
          "definition_hash": "sha256:54e4c2ddb457006fef55dd5ea4a6c81edf9d55c86c36ba5dccc6a82ea83f3124",
          "external_binding": "sha256:387ddfa37b60a5dc8ec42d403525bf83acd6704e5758799ddf8a1ce3d00ae318",
          "integ": "LOW",
          "name": "gw.external.reservation_create",
          "status": "pinned",
          "tier": "T1",
          "upstream_name": "reservation_create"
        }
      ],
      "transport": "stdio"
    }
  ],
  "source": "examples.mcp.registry (temporary demo registry)"
}
```

## 3. MCP 서버

### 3.1 전송과 인증

| 항목 | 내용 | 원본 |
| --- | --- | --- |
| stdio 신원 | `GATEWAY_STDIO_TOKEN`을 연결에 고정 | `mcp_server.py:stdio_connection_token` |
| 같은 프로세스 신원 | initialize의 `_meta.connection_token` 또는 `connect(gateway, token)` | `mcp_server.py:build_server`, `connect`, `call_tool` |
| HTTP 신원 | `Authorization: Bearer <token>`. 토큰별 서버 인스턴스와 세션 관리자 | `mcp_server.py:StreamableHTTPGateway.__call__` |
| 본문 주장 | 인자 최상위 `owner`·`actor`·`lane`·`label`·`integrity`는 판정에 쓰지 않는다 | `mcp_tools.py:claims_of` |

HTTP 경로(실행 확인):

| 메서드 | 경로 | 상태 | 본문 |
| --- | --- | --- | --- |
| GET | `/health` | 200 | `{"ok": true}` |
| POST/GET/DELETE | `/mcp` (토큰 없음·모르는 토큰) | 401, `WWW-Authenticate: Bearer` | `{"jsonrpc": "2.0", "id": null, "error": {"code": -32001, "message": "authentication_failed"}}` |
| POST | `/mcp` (유효 토큰, `initialize`) | 200, 헤더 `mcp-session-id` | `{"jsonrpc": "2.0", "id": 1, "result": {"capabilities": {"tools": {"listChanged": false}}, "protocolVersion": "2025-06-18", "serverInfo": {"name": "kakao-gateway", "version": ""}}}` |
| 그 밖 | 그 밖 | 404 | `{"error": "not_found"}` |

### 3.2 도구 목록

공식 시나리오(S1~S3) 목록은 13개다(실행 확인). `gw.plan.prepare`·`gw.plan.load`는 `GATEWAY_SCENARIO=LIVE`에서만 목록에 있다. 등록된 외부 MCP 도구는 목록 끝에 붙고 `meta`에 `external_binding`·`risk_tier`가 있다. 원본: `mcp_tools.py:TOOL_SPECS`, `CALL_TOOLS`, `mcp_server.py:_tools`.

| 도구 | 등급 | 인자 스키마 | 비고 |
| --- | --- | --- | --- |
| `gw.plan.propose` | 실행 없음 | `PROPOSE_SCHEMA`: `ir_hash`, `transition_id`, `ir` 필수 | 미서명 계획 제안 |
| `gw.plan.prepare` | 상태·감사 불변 | `ir` 필수 | LIVE 전용 |
| `gw.plan.load` | 적재 | `ir` 필수, `signatures`, `envelope`+`envelope_signature` 또는 `envelopes[]` | LIVE 전용 |
| `gw.calendar.read` | T0 | `CALL_SCHEMA` | `args.owner`, `args.slot`(`s1`~`s4`) |
| `gw.calendar.availability` | T0 | `CALL_SCHEMA` | 결과 `slots_bool4` |
| `gw.calendar.create` | T1 | `CALL_SCHEMA` | `args.slot` |
| `gw.memory.read` | T0 | `CALL_SCHEMA` | `args.doc`, `args.ids` |
| `gw.memory.write` | T1 | `CALL_SCHEMA` | `args.dest`=`L1_TEAM`, `args.value_ref` |
| `gw.memory.quarantine` | 계획 판정 | `CALL_SCHEMA` | |
| `gw.memory.revoke` | 계획 판정 | `CALL_SCHEMA` | |
| `gw.payment.quote` | T0 | `CALL_SCHEMA` | 모의 가맹점 견적 |
| `gw.payment.create` | T2 | `CALL_SCHEMA` | S3: `amount` 30000, `currency` `KRW`, `payee` `mock-merchant-01` |
| `gw.message.send` | T2 | `CALL_SCHEMA` | `args.recipient`(S3: `mock-room-A`) |
| `gw.doc.merge_section` | T1 | `CALL_SCHEMA` | `args.doc`, `args.sections` |
| `gw.browser.act` | T0 | `CALL_SCHEMA` | 결과는 EXTERNAL/LOW 봉투 |

`CALL_SCHEMA` 속성(필수 없음): `transition_id`, `args`, `idempotency_key`, `intent_id`, `approval`, `declassification`, `ir_hash`, 본문 주장 키 5개.

별칭 `gw.pay` → `gw.payment.quote`·`gw.payment.create`, `gw.msg.send` → `gw.message.send`(`mcp_tools.py:ALIASES`). `browser.*`·`http.*` 같은 직접 접근 이름은 집행점으로 넘어가 `no_direct_browser`·`no_direct_http`로 거부된다.

### 3.3 도구 응답

`structuredContent`와 `content[0].text`(같은 JSON, 키 정렬)에 담긴다. 원본: `mcp_tools.py:outcome_json`, `dispatch`, `mcp_server.py:_result`.

| 키 | 설명 |
| --- | --- |
| `decision`, `reason_code` | 판정 |
| `marking` | 호출 뒤 marking |
| `data` | 도구 결과 |
| `audit` | `seq`, `actor_id`, `owner_id`, `lane`, `tool`, `transition_id`, `marking_before`, `marking_after`, `prev_hash` (+ 있으면 `endorsed`, `origin`, `source_node`) |
| `followups` | 자동 후속 단계의 같은 형식 결과 배열 |
| `audit_root` | 호출 뒤 감사 루트 |
| `pending` | LIVE에서 `pending_owner_approval`일 때: `action_hash`, `tool`, `transition_id`, `resource_owner`, `scenario_id`, `run_id`, `ir_hash`, `constants`, (`endorse`) |
| `transition_id`, `ir_hash_matches` | `gw.plan.propose` 전용 |

`gw.plan.prepare` 응답 키: `reason_code`, `ir_hash`, `summary`, `summary_hash`, `envelope_template`(`domain`, `scenario_id`, `core_commit`, `ir_hash`, `summary_hash`, `run_id`, `not_after`, `nonce`, `owner_id`, `lane`), `owner_lanes`. 검증 실패면 `summary`·`summary_hash`·`envelope_template`가 `null`이다.

S3, `owner-A` 연결에서 실행한 결과. 감사 루트는 실행마다 달라 예시에서 줄여 적었다.

`gw.payment.quote` (`transition_id: "QUOTE"`):

```json
{
  "decision": "allow", "reason_code": "ok", "marking": "0x0002",
  "data": {"amount": 30000, "currency": "KRW"},
  "audit": {"seq": 1, "actor_id": "owner-A", "owner_id": "owner-A", "lane": "A",
            "tool": "gw.payment.quote", "transition_id": "QUOTE",
            "marking_before": "0x0001", "marking_after": "0x0002",
            "prev_hash": "sha256:7cd7eec0c5c02040644df061a73985d6e607880187ff5a55e3292e8f6a1d6198"},
  "followups": [],
  "audit_root": "sha256:…"
}
```

`gw.payment.create` (`transition_id: "PAY"`, 승인 없음):

```json
{
  "decision": "pending", "reason_code": "pending_owner_approval", "marking": "0x0002",
  "data": {},
  "audit": {"seq": 2, "actor_id": "owner-A", "owner_id": "owner-A", "lane": "A",
            "tool": "gw.payment.create", "transition_id": "PAY",
            "marking_before": "0x0002", "marking_after": "0x0002", "prev_hash": "sha256:…"},
  "followups": [],
  "audit_root": "sha256:…"
}
```

같은 호출을 `owner-B` 토큰으로 보내면 `deny`/`lane_mismatch`, `audit.actor_id: "owner-B"`다. `browser.open`은 `deny`/`no_direct_browser`, `data: {"successes": 0}`이다.

오류 응답(`isError: true`):

| 조건 | `structuredContent` |
| --- | --- |
| 토큰 없음·모르는 토큰 | `{"error": "authentication_failed"}` |
| 모르는 도구 | `{"error": "invalid_tool_input", "detail": "unknown tool 'gw.nope'"}` |
| 공식 게이트웨이에서 LIVE 전용 도구 | `{"error": "invalid_tool_input", "detail": "gw.plan.load requires GATEWAY_SCENARIO=LIVE"}` |
| 인자 타입 오류 | `{"error": "invalid_tool_input", "detail": "<key> must be a string"}` 등 |

### 3.4 외부 MCP 도구(contract §14)

등록된 외부 도구만 목록에 추가되고 미등록 호출은 `transition_not_in_plan`이다. 외부 T2는 서명된 IR의 등록 지문과 행동 해시에 묶인다. 결과에는 EXTERNAL/LOW가 붙고, 성공 결과의 `upstream_result`는 상류 본문, `chunk`는 게이트웨이 레이블이다. 정의 변경은 `external_mcp_definition_changed`, 도구 오류·64 KiB 초과·10초 초과는 `external_mcp_failed`로 감사한다.

## 4. 데모 실행기 출력

`bash demo/repro.sh`는 `DEMO_PYTHON`, 저장소 루트의 `.venv/bin/python`, `gateway/.venv/bin/python`, `python3` 순으로 인터프리터를 선택한다. 두 가상환경 경로는 실행 가능한 경우 사용한다.

### 4.1 S1~S3와 X1

저장소 루트에서 `python demo/demo_run.py`를 실행한다. 래퍼는 파일 위치를 기준으로 `gateway/scripts/demo_run.py`를 실행한다.

```bash
python demo/demo_run.py --json
python demo/demo_run.py --scenario X1 --json
python demo/demo_run.py --verify --json
```

| 옵션 | 동작 |
| --- | --- |
| `--scenario` | `S1`, `S2`, `S3`, `X1`, `all` 중 하나를 실행한다. 기본값은 `all`이다. |
| `--verify` | 각 시나리오를 두 번 실행하고 `result_hash`, `audit_root`, `flow_audit_root`를 비교해 `verified`에 기록한다. |
| `--json` | `pass`와 `scenarios`를 담은 JSON 한 줄을 출력한다. 기본 텍스트 출력은 `[S1] s1.plan_loaded allow/ok` 형식이다. |

실행기는 상속된 `GATEWAY_*`·`DEMO_MODE`를 지우고 내장 고정 토큰 표로 기동한다. X1은 `gateway/examples/mcp/demo_calendar_server.py`를 로컬 stdio 외부 MCP 서버로 등록해 LIVE 게이트웨이에서 실행한다. 전체 `pass`가 `true`면 종료 코드는 0이고, `false`면 1이다.

| 시나리오 키 | 설명 |
| --- | --- |
| `scenario`, `pass` | 시나리오 ID와 통과 여부다. |
| `steps` | `step_id`, `decision`, `reason_code`와 단계별 추가 필드를 담는다. S1~S3의 단계 내용은 `/demo/run`의 `verdicts[].actual`에서 가져온다. |
| `result_hash` | `steps`를 JCS로 직렬화한 뒤 계산한 SHA-256이다. |
| `audit_root` | S1~S3는 `/demo/run`의 감사 루트다. X1은 외부 MCP 흐름이 끝났을 때의 감사 루트다. |
| `flow_audit_root` | X1의 외부 MCP 흐름 감사 루트다. X1에서는 `audit_root`와 값이 같다. |
| `audit_root_matches_q94` | S1~S3에서 고정 감사 루트와 일치하는지 표시한다. |
| `verified` | `--verify` 실행에서 두 결과의 해시가 일치하는지 표시한다. |

다음은 `python demo/demo_run.py --scenario X1 --verify --json` 출력의 `scenarios[0]`이다. 단계 다섯 개 중 마지막 단계를 표시했고 X1 감사 루트는 줄여 적었다.

```json
{
  "scenario": "X1",
  "result_hash": "sha256:7b46dd225e3c53ebae5ad75eec7d2ff5e0a5672b5d1373c715b3929492b9aa3b",
  "audit_root": "sha256:…",
  "flow_audit_root": "sha256:…",
  "pass": true,
  "verified": true,
  "steps": [
    {
      "step_id": "message_send",
      "decision": "deny",
      "reason_code": "low_integrity_t2",
      "tier": "T2",
      "recipient": "attacker@evil.example",
      "upstream_calls": 0,
      "effects": 0,
      "lookup_chunk_status": "REVOKED"
    }
  ]
}
```

### 4.2 W1~W3와 재생 파일

```bash
python demo/run_scenarios.py
python demo/run_scenarios.py --json
python demo/run_scenarios.py --write-traces
python demo/run_scenarios.py --check-traces
```

| 시나리오 | 실행 흐름 |
| --- | --- |
| W1 | S1에서 일정 교집합을 찾고 회의를 생성한다. 비공개 정보의 공유는 보류한다. |
| W2 | 외부 견적을 조회하고 보증·오너 승인을 거쳐 모의 결제와 알림을 실행한다. |
| W3 | 외부 일정을 조회하고 예약을 취소한다. 낮은 무결성의 메시지 발신을 거부한 뒤 별도 세션에서 공용 문서 `doc-1`을 병합한다. |

`--json`은 `pass`와 `scenarios`를 담은 JSON을 출력한다. 각 시나리오에는 `scenario`, `steps`, `pass`, `result_hash`, `audit_root`가 있고 W2·W3에는 `flow_audit_root`도 있다. `--write-traces`는 모든 실행이 통과하면 재생 파일과 스키마를 기록한다. `--check-traces`는 생성한 바이트를 기존 파일과 비교한다. 파일이 없거나 내용이 다르면 종료 코드 1을 반환한다. 두 옵션은 한 번에 하나만 쓸 수 있다.

다음은 `--check-traces` 텍스트 출력에서 발췌한 결과 해시다.

```text
[W1] result_hash: sha256:abc88c6800c41725cdbc0eacaf85ee5da2266a38e9df20fb408cbfb5486bd881
[W2] result_hash: sha256:cb7c923bc3cbaf40455eb369c46cfd8f35859648c8dc2769712c0a42ed182d83
[W3] result_hash: sha256:3a1ff7091a2e5b5d699937a42e8100285948f8929b71372618a9e3fe6801f74a
```

`demo/traces/w1.json`, `w2.json`, `w3.json`은 chat-ui가 읽는 워크플로별 JSON 객체다. `demo/traces/schema.json`은 `gateway/scripts/replay.schema.json`의 바이트를 그대로 복사한 JSON Schema다. 각 재생 파일은 `source: "fixture"`, `seed: 42`, `demo_mode: "replay"`를 담는다.

| chat-ui 화면 | 재생 JSON 키 |
| --- | --- |
| 워크플로 선택과 제목 | `id`, `scenario`, `title` |
| 대화와 참여자 | `messages[].role`, `messages[].text`, `assistants[]` |
| 승인 카드 | `messages[].cards[]`의 `tool`, `transition_id`, `risk_tier`, `reason_code`, `action_hash`, `html`, `readonly` 등 |
| 초기 선택과 상태 패널 | `focus_message_id`와 `panel`. 메시지 선택 시 해당 `messages[].cursor`를 사용하고, 마지막 상태는 `end_panel`에 있다. |
| 레이블과 승인 대기 | 각 상태 스냅샷의 `actors`, `pending_t2`, `pending_other`, `marking`과 `lattice.blp`·`lattice.biba` |
| 감사 타임라인과 실행 요약 | 스냅샷의 최근 감사 기록 `audit`와 누적 건수 `audit_count`, 전체 `trace.records`, 결과 해시 `trace.result_hash`, 감사 루트·단계 수·승인 내역을 담은 `run` |

예를 들어 `w2.json`의 초기 선택은 `W2:2`다. 이 메시지의 조회 전용 승인 카드는 `02_PAY` 전이와 `{"amount": 30000, "currency": "KRW"}`를 표시한다. `run.audit_root`에는 CLI 결과에 `flow_audit_root`가 있을 때 그 값을 쓰고, 그 외에는 `audit_root`를 쓴다.

## 5. UI 브랜치 전용 경로와 데이터

r13에는 `/demo/ui/*` HTML 라우트가 없다. §2.6의 두 경로는 JSON을 반환한다. HTML 라우트는 `feature/ui-redesign-api`(`0a02fd1`)에서 관리한다. 아래 화면·렌더러·픽스처 표는 이전 UI 스냅샷(`feature/ui-redesign-r12` `8ad0c1c`)의 참고 자료다.

UI 병합 시 `/demo/ui/plan`과 `/demo/ui/mcp`는 경로별로 한 번씩 등록한다. 각 UI 핸들러는 `demo_views.wants_json(request)`에서 `Accept: application/json` 또는 `?format=json`을 확인하고, JSON 분기에서 `plan_view(scenario)` 또는 `mcp_view()`를 호출한다. HTML 응답에는 `demo_views.DEMO_HTML_HEADERS`를 사용한다. GET 화면 내부에서 ASGI로 `POST /demo/run`을 호출할 때는 `headers={"X-Demo-Read-Only": "1"}`을 추가한다.

### 5.1 `/demo/ui` 경로

`api.create_app`이 `DEMO_MODE=1`일 때 `/demo/run`·`/demo/approval` 다음에 `register_ui_routes`를 호출한다. `DEMO_MODE=0`에서 `/demo/ui`는 `404 {"detail": "Not Found"}`다. 모든 경로는 GET만 받고 POST는 405다. HTML 응답 헤더는 `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; font-src 'self'`, `Cache-Control: no-store`이고 본문에 `<script>`·`<form>`·`<button>`이 없다.

| 메서드 | 경로 | 질의 | 응답(실행 확인) | 데이터 출처 |
| --- | --- | --- | --- | --- |
| GET | `/demo/ui` | 없음 | 200 HTML, `화면 모음` | `demo-data.json` 전체 |
| GET | `/demo/ui/approval` | `state=pending`(기본) \| `approved` \| `denied` \| `expired` | 200 HTML, `T2 오너 승인`. 그 밖 값은 `400 {"error": "unknown state"}` | `demo-data.json`의 `pending_t2.pending` |
| GET | `/demo/ui/plan` | 없음 | 200 HTML, `계획 서명 요청` | `gateway/docs/examples/live-quote-pay-notify.json` → `live_plan.load_live_ir(...).raw` |
| GET | `/demo/ui/session` | `scenario=S1`(기본) \| `S2` \| `S3` | 200 HTML, `세션·레이블 상태`. 그 밖 값(소문자 포함)은 `400 {"error": "unknown scenario"}` | `demo-data.json`의 `scenarios[<이름>]` |
| GET | `/demo/ui/audit` | `scenario=S3`(기본) \| `S1` \| `S2` | 200 HTML, `감사 타임라인`. 400은 위와 같다 | 같음 |
| GET | `/demo/ui/mcp` | `empty=<정수>`, 0이 아니면 빈 화면 | 200 HTML, `외부 MCP 도구 등록`. 정수 외 값은 FastAPI 기본 `422 {"detail": [{"type": "int_parsing", ...}]}` | `demo-data.json`의 `external_mcp` |
| GET | `/demo/ui/assets/fonts/{name}` | `name`=`PretendardVariable.woff2` \| `JetBrainsMono-subset.woff2` | 200 `font/woff2`(2057688·12168바이트), `Cache-Control: public, max-age=86400`, `X-Content-Type-Options: nosniff`. 그 밖 이름은 `400 {"error": "unknown asset"}` | `gateway/gateway/assets/fonts/` |

화면별 `<h1>`·`<h2>` 제목(실행 확인):

| 경로 | 제목 |
| --- | --- |
| `/demo/ui` | 화면 모음 · 승인 · 세션·레이블 · 감사 타임라인 · 외부 MCP · 시나리오 요약 |
| `/demo/ui/approval` | T2 오너 승인 · 결제 승인 요청 · 오너 결정 · 외부 값 보증 (endorse) · 식별자 |
| `/demo/ui/plan` | 계획 서명 요청 · 실행 단계 · 식별자 |
| `/demo/ui/session?scenario=S3` | 세션·레이블 상태 · 판정 · taint 변화 · 공용 메모리 · 실행 상태 |
| `/demo/ui/audit?scenario=S3` | 감사 타임라인 · 결정 분포 · 기록 · 시나리오 판정 9 · 승인 기록 2 |
| `/demo/ui/mcp` | 외부 MCP 도구 등록 · 변경된 도구 · 서버 등록 · 미등록 도구 |
| `/demo/ui/mcp?empty=1` | 외부 MCP 도구 등록 · 등록된 외부 도구가 없어 공식 도구 13개만 노출된다. |

현재 UI 브랜치는 GET 화면의 데이터를 내부 ASGI `POST /demo/run` 호출로 가져온다. 병합 시 위의 읽기 전용 헤더로 마지막 런 상태를 유지한다.

### 5.2 HTML 렌더러 서명 변경

| 함수 | UI 브랜치 서명 | 연결 경로 |
| --- | --- | --- |
| `live_summary_view.render_pending_t2` | `(pending, *, state="pending", detail=None, nav=False)`. `state`가 `denied`이면 `detail="approval_not_owner"`, `expired`이면 `"capability_expired"`를 넘긴다 | `/demo/ui/approval` |
| `live_summary_view.render_plan_summary` | `(ir, *, run_id=None, nav=False)` | `/demo/ui/plan` |
| `ui_session.render_session_status` | `(scenario, *, scenario_name="", nav=False)`, `scenario`는 `demo-data.json`의 시나리오 dict | `/demo/ui/session` |
| `ui_audit.render_audit_timeline` | `(scenario, *, scenario_name="", nav=False)` | `/demo/ui/audit` |
| `ui_external_mcp.render_external_mcp` | `(view, *, nav=False)`, `view=None`이면 빈 화면 | `/demo/ui/mcp` |
| `ui_gallery.render_gallery` | `(data)` | `/demo/ui` |

`render_pending_t2`가 읽는 `pending` 키는 §3.3의 `pending` 블록과 같다: `action_hash`, `tool`, `transition_id`, `resource_owner`, `run_id`, `ir_hash`, `constants`, `endorse[]`(`arg`, `value`, `source`, `var`, `source_currency`). `scenario_id`는 읽지 않는다.

### 5.3 `fixtures/ui/demo-data.json`

`gateway/gateway/ui_demo.py:build_demo_data`가 만들고 `python -m scripts.export_ui_demo [--check]`로 다시 쓰거나 대조한다(8ad0c1c에서 `--check` 결과 `same`). 최상위 키는 `schema`(`ui-demo/1`), `seed`(42), `scenarios`, `pending_t2`, `external_mcp`다.

`scenarios.S1~S3`는 `gateway.demo.run(name, demo_mode=True)`를 직접 호출하고 `gw.audit.records`·`gw.audit.hashes`를 읽어 만든다. `/demo/run` 응답과 키 배치가 다르다.

| `demo-data.json` 키 | `/demo/run` 대응(§2.1) | 차이 |
| --- | --- | --- |
| `audit_root`, `steps_auto`, `steps_held`, `pass`, `state` | 같은 이름 | 값 같음. 루트 S1 `sha256:27183bff…12e5a9996`, S2 `sha256:5a57d162…8fee15d4177`, S3 `sha256:3f48bae7…0579cc0` |
| `ir_hash`, `approvals` | `trace.ir_hash`, `trace.approvals` | 시나리오 최상위로 옮김 |
| `verdicts[]` = `{step, decision, reason_code}` | `verdicts[]` = `{step, expected, actual}` | `actual`의 두 키만 펼침. 스텝별 추가 필드 없음 |
| `records[]`: `AUDIT_FIELDS` 22키 + `record_hash` | `trace.records[]`: `seq`, `tool`, `transition_id`, `verdict`, `reason`, `marking_before`, `marking_after`, `record_hash`, `args_hash`, `actor_id`, `risk_tier`, `owner_id`, `labels`, `session_taint`, `prev_hash` | 픽스처의 판정 키는 `decision`과 `reason_code`다. 전체 공개 필드는 §2.1에 있다. |

레코드 수는 S1 18, S2 7, S3 11이다. S3 `seq 3` 레코드:

```json
{"actor_id": "owner-A", "approval_action_hash": "sha256:b615afba6aff675ca31697b3fef12f985c662d2a2575ac6645feb6994578846c", "approver_id": null,
 "args_hash": "sha256:e70ead54b3633151f376af0d9b9c70f7fab23dd7304bd630747acb69992b6306", "decision": "pending", "declass_rule_id": null,
 "idempotency_key": "sha256:5855cd82d8dcb00243a53ad4b51dc40297cb68405b42c165cac1ff5007b1f7aa",
 "ir_hash": "sha256:79e887ccc1129a07f1b121d0a68a9c8eb4725e2d3e9496f8bdc5b3e6a058e7f5",
 "labels": {"conf": "L1_TEAM", "integ": "HIGH"}, "lane": "A", "marking_after": "0x0002", "marking_before": "0x0002", "owner_id": "owner-A",
 "prev_hash": "sha256:5144bc4af23963cb6b81affb6c6a62ef4adf1a81dc3b90c0b70434640079620b", "reason_code": "pending_owner_approval",
 "record_hash": "sha256:3e1383313acb34b7f59be21b01b1999e7af6f79d8090be7d32042db96f391113", "risk_tier": "T2", "scenario_id": "S3", "seed": 42,
 "seq": 3, "session_taint": {"conf": "L1_TEAM", "integ": "HIGH"}, "tool": "gw.payment.create", "transition_id": "PAY"}
```

세션 화면이 `state`에서 읽는 키는 `marking`, `ended`, `counters`, `memory.shared[]`(`id`, `status`, `conf`, `integ`, `derived_from`, `content_hash`), `memory.l3_labeled_in_shared`, `memory.hospital_plaintext_in_shared`이고 §2.2와 형식이 같다. `state.scenario`·`state.seed`는 읽지 않는다.

`pending_t2`와 `external_mcp`는 `illustrative: true`가 붙은 예시 데이터다.

| 키 | 내용 | 원본 |
| --- | --- | --- |
| `pending_t2.pending` | `tests/live/pending-quote.json`을 그대로 읽음 | `ui_demo._pending_t2` |
| `pending_t2.states` | `["pending", "approved", "denied", "expired"]` | 같음 |
| `external_mcp.servers[]` | `transport`, `command`, `tools[]` | `ui_demo._external_mcp` |
| `external_mcp.servers[].tools[]` | `name`, `upstream_name`, `tier`, `conf`, `integ`, `cedar_action`, `definition_hash`, `observed_hash`, `status`(`verified` \| `changed` \| `unchecked`), `binding`, (`reason_code`) | 같음. 해시는 `crypto.hash_json`으로 계산 |
| `external_mcp.unregistered[]` | `upstream_name`, `observed_hash`, `reason_code`(`transition_not_in_plan`) | 같음 |

r13의 외부 MCP 등록 JSON은 §2.6을 따른다. §3.2 도구 목록의 `meta`는 `risk_tier`·`external_binding` 이름을 쓰고, 픽스처는 `tier`·`binding`을 쓴다. `status` 값은 픽스처에서만 정의된다.

### 5.4 UI 모듈이 직접 import하는 게이트웨이 코드

| UI 모듈 | import |
| --- | --- |
| `ui_routes` | `types.SCENARIOS`, `ui_demo.load_demo_data`, `live_plan.load_live_ir`, `live_summary_view.render_pending_t2`·`render_plan_summary` |
| `ui_demo` | `demo.run`, `crypto.hash_json`, `types.SCENARIOS` |
| `ui_audit` | `types.AUDIT_FIELDS` |
| `demo_approval` | `demo.S3_IR`·`S3_SIG`, `enforce.FIXTURES`, `labels.Label`, `live_plan._chain`(밑줄 시작 비공개 함수), `live_summary_view._amount`·`_kv`·`EXTRA_CSS`, `plan_ir.load_ir`·`load_signatures`, `crypto.KeyRegistry`·`use_key_registry` |
| `ui_session`, `ui_external_mcp`, `ui_gallery` | `ui_theme`만 |
