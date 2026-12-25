보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/builder_mcp_smoke.py` | 루프백, 임시 합성 토큰, MCP 연결 인증과 출력 |
| `scripts/builder_run_mimic.py` | API 키 비교, 본문 상한, 고정 도구 선택과 인자 |
| `gateway/tests/test_builder_mcp_smoke.py` | LIVE-P620 및 재현성 |
| `security/properties.md` | LIVE-P620 시험 연결 |
| `handoff/builder-mcp-smoke.md` | 로컬 실행 절차 |
| `handoff/q773-report.md` | 실측 결과와 커밋 |

작업 시작 기준 integration/r21은 `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`이다. wt-r21의 HEAD는 `3ed28fa8bf4267492ec17bff4f5707869090e26d`이다.

## 호출 규격 조사

공급자 가이드 `provider-guide__testing__endpoints.txt`의 릴리즈 예시는 `POST /agent/v1/run`에 `x-api-key`와 `input_value`·`input_type`·`output_type`을 보낸다. 사용자 가이드 `user-guide__agent__external-call.txt`도 같은 경로와 응답의 `outputs[0].outputs[0].results.message.text`를 명시한다. 모사 범위는 텍스트 채팅 요청 한 건이다.

`deploy/builder_app.py`의 고정 데모 MCP 표면은 `/mcp`와 `/healthz`를 제공하고 별칭 스위치를 지원한다. `gateway/adapters/mcp_server.py`는 각 요청의 Bearer 토큰을 검증하고 토큰별 Streamable HTTP 세션 관리자에 전달한다. 설치된 MCP SDK의 `streamable_http_client`와 `ClientSession`으로 초기화, 초기화 알림, 목록, 호출 및 세션 종료를 처리한다. HTTP 응답 훅에서 실제 POST 상태를 읽는다. 기존 `deploy/smoke_local.py`는 보호된 임시 토큰 표, 고정 시나리오, 헬스 체크와 하위 프로세스 정리를 사용한다. 기존 MCP 점검은 인증 없는 요청과 본문 제한을 확인하며 이번 도구 스모크는 인증된 호출을 추가한다.

## 로컬 실측

| 모드 | 단계 | HTTP | 확인 값 |
| --- | --- | --- | --- |
| 기본 | initialize | 200 | protocol=2025-11-25 |
| 기본 | tools/list | 200 | 도구 13개, 점 이름 13개 |
| 기본 | tools/call | 200 | gw.calendar.read, allow, ok |
| 별칭 | initialize | 200 | protocol=2025-11-25 |
| 별칭 | tools/list | 200 | 도구 13개, 점 이름 0개 |
| 별칭 | tools/call | 200 | gw_calendar_read, allow, ok |

각 모드의 JSON 출력은 독립 실행 두 번에서 바이트가 같았다. 같은 시드 42의 S1 MCP에서 동일한 읽기 호출을 두 번 독립 실행한 감사 루트도 같았다. 첫 검증에서 기본 멱등 키가 프로세스마다 다른 런 ID를 포함해 감사 루트가 달랐다. 로컬 읽기의 멱등 키를 고정한 뒤 같은 검증을 통과했다.

기준 트리에 `scripts/builder_endpoint_call.py`가 없었다. 별칭을 켠 빌더 MCP와 모사 서버를 동시에 띄우고 Python 표준 라이브러리 `http.client`로 아래 요청을 전송했다.

| 입력 | HTTP | 응답 본문 | 두 번 응답 |
| --- | --- | --- | --- |
| 일정 확인 | 200 | `{"outputs":[{"outputs":[{"results":{"message":{"text":"gw.calendar.read 판정=allow, 사유=ok"}}}]}]}` | 동일 |
| 문서 확인 | 200 | `{"outputs":[{"outputs":[{"results":{"message":{"text":"gw.memory.read 판정=deny, 사유=transition_not_in_plan"}}}]}]}` | 동일 |
| 결제 확인 | 200 | `{"outputs":[{"outputs":[{"results":{"message":{"text":"gw.payment.quote 판정=deny, 사유=transition_not_in_plan"}}}]}]}` | 동일 |
| 발신 확인 | 200 | `{"outputs":[{"outputs":[{"results":{"message":{"text":"gw.message.send 판정=deny, 사유=transition_not_in_plan"}}}]}]}` | 동일 |
| 감사 확인 | 200 | `{"outputs":[{"outputs":[{"results":{"message":{"text":"gw.calendar.read 판정=allow, 사유=ok, 감사 도구=gw.calendar.read"}}}]}]}` | 동일 |

| 입력 조건 | HTTP | 응답 본문 |
| --- | --- | --- |
| 키 없음 | 401 | `{"error":"unauthorized"}` |
| 다른 키 | 401 | `{"error":"unauthorized"}` |
| 잘못된 JSON | 400 | `{"error":"invalid_json"}` |
| 크기 초과 | 413 | `{"error":"body_too_large"}` |
| 청크 본문 크기 초과 | 413 | `{"error":"body_too_large"}` |
| 다른 경로 | 404 | `{"error":"not_found"}` |
| MCP 토큰 불일치 | 500 | `{"error":"MCP 도구를 호출하지 못했다."}` |

응답은 게이트웨이 판정과 사유를 전달한다. 고정 S1 계획에는 문서·견적·발신 전이가 없다. 감사 전용 MCP 도구가 없는 기준 트리에서 감사 요청은 합성 일정 읽기의 감사 도구 식별자를 반환한다. 본문에 있는 신원 주장을 바꿔도 같은 결과였다. 실제 빌더와의 연동 검증 범위는 로컬 계약 모사까지다.

변이 검사는 필요 없다. 변경 범위는 로컬 스크립트, 시험, 속성 및 인계 문서다. 제품 코드와 감사 핀 및 기존 시험 파일의 변경은 0건이다.

구현·시험·안내서 커밋의 HEAD는 `f05b93c`다.

## 검증

사용자 가이드는 상품 호출의 잘못된 JSON에 422를 명시한다. 이 로컬 릴리즈 대역은 q773 요구대로 400을 반환한다. 파일, 대화 세션, 키 허용 범위 및 호출 빈도 제한은 대역의 대상 범위 밖이다.

- 스모크, 공통 도움말, 속성 정의 및 설계 문서 참조 검사를 함께 실행해 123개가 27.68초에 통과했다.
- `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`가 통과했다. M1 18단계 및 공식 S1~S3 핀과 기존 시험 기대값은 기준과 같다.
- `--mcp-url` 생략 기동에서도 표준 HTTP로 일정 요청을 보내 200을 받았다. 모사 서버에 종료 신호를 보낸 뒤 그 서버가 시작한 MCP 자식 프로세스가 종료된 것을 확인했다.
- 실행 코드의 최종 커밋은 `ae192d9aa8a7f83ad1f066707e46c9a4d35186d8`이다.
- 최종 코드에서 수용 기준 명령 `cd gateway && python -m pytest tests/test_builder_mcp_smoke.py tests/test_scripts_help.py -q`가 통과했다. Python은 `/home/box/gate-venv-t/bin/python`을 사용했다.
- 최종 코드에서 `scripts/ci_gate.sh --only pytest`가 103초에 통과했다. 통과 1662건, 건너뜀 1건, 예상 실패 30건이다.
- 전체 시험 결과를 붙이기 직전 보고서 커밋은 `6186be5`다.
