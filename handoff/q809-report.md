보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/builder_error_messages.py` | 코드별 공개 문구와 다음 행동, 금액과 수신자 표시 범위 |
| `deploy/tests/test_builder_error_messages.py` | 코드 누락, 문장 규칙, 키·경로·내부 식별자 노출 검사 |
| `security/properties.md` | LIVE-P656과 시험 노드 연결 |
| `handoff/q809-report.md` | 기준 커밋, 응답 경로, 로컬 실행 결과 |

작업 시작 시 `integration/r21`은 `711246797726f0bf910ad8354354ee2b4148900d`이며 `f10a873`을 포함한다. `wt-r21` HEAD는 `0fc23f7a3ca68a53e697d6a6f4378d7b7c92e092`이다.

| 응답 경로 | 현재 표시 및 코드 | 로컬 확인 |
| --- | --- | --- |
| 빌더 HTTP 래퍼 | `not_found`, `body_too_large`, `request_timeout`, `method_not_allowed` | 기존 빌더 시험에서 404, 413, 504를 확인했다. 인프로세스 호출에서 405와 `method_not_allowed`를 확인했다. |
| MCP 연결 인증 | HTTP 401, JSON-RPC `-32001`, `authentication_failed` | 헤더 없이 로컬 ASGI에 POST해 401과 `-32001`을 확인했다. 광장 MCP 기존 시험에서 누락·오류 토큰을 각각 거부했다. |
| 공식 도구 호출 | `invalid_tool_input`, 게이트웨이의 `deny`·`pending`과 사유 코드 | 로컬 ASGI에서 모르는 도구는 `isError=true`와 `invalid_tool_input`, 실행 전 단계는 `deny`와 `transition_not_enabled`를 반환했다. 모의 견적 뒤 공식 결제 요청은 `pending`과 `pending_owner_approval`을 반환했다. |
| 빌더 시연 도구 | 일부 사유는 기존 한국어 요약, 입력 오류는 `invalid_tool_input`과 상세 문장 | 로컬 ASGI에서 `plaza_pay`에 잘못된 금액 형식을 넣어 `invalid_tool_input`을 확인했다. 기존 시험에서 표시 문장에 주인 확인 안내가 포함됨을 확인했다. |
| 시연 도구 확인·일정·문서 요약 | 주인 확인·기밀 해제·시간 제출 대기, 공유 자료 없음 | 로컬 ASGI의 결제 요청은 `pending_owner_approval`과 30,000원 견적을 반환했다. `approval_link`는 `pending` 요약을 반환했다. 시연 도구 기존 시험에서 누락 문서 입력과 다른 주인의 차례를 점검했다. |
| 광장 MCP | `blocked`, `waiting_confirm`, `not_your_confirmation`, `not_your_attachment`, 입력 오류 | 광장 MCP 기존 시험에서 연결 전 진행, 다른 주인 연결, 다른 주인 확인을 각각 거부했다. 단계 진행과 확인 후 상태 변화도 점검했다. 로컬 광장 MCP에서 미등록 어댑터는 `isError=true`와 `invalid_tool_input`을, 연결을 마친 뒤 진행하면 `waiting_confirm`을 반환했다. |
| 광장 단계 판정 | `missing_owner_signature`, `no_write_down`, `not_owner` 등 | 광장 MCP 재현 시험에서 19단계 응답을 시나리오 판정표와 대조했다. 15단계는 서명 누락, 17·18단계는 등급 위반, 19단계는 주인 불일치였다. |
| 승인 한도 | `approval_pending_limit`, `approval_pending_expired`, `approval_rate_limit` | 기존 승인 묶음 시험에서 묶음 크기와 유효 기간 초과, 60초 안의 여섯 번째 승인 요청 거부를 확인했다. |

계획서, 가이드 요약, 외부 MCP 연결 가이드 원문과 빌더 오픈 안내의 흐름을 대조했다. 명시한 네 파일 범위에서 문구 카탈로그와 검증을 추가했다. 응답 생성기에 카탈로그를 연결하려면 범위에 호출부를 추가해야 한다.

금액 요약은 정수 금액과 세 자리 대문자 통화 코드를 표시한다. 수신처 요약은 내부 식별자와 임의 입력값의 노출을 막기 위해 입력 여부만 표시한다. 미등록 코드는 고정 안내를 반환한다.

승인 및 신원 판정 경로와 제품 게이트웨이 파일의 기준 대비 차이는 없다. 변이 검사는 필요하지 않다.

초안은 `ee4fb8e`, 문구 파일은 `3a03d58`, 새 시험은 `446e9e0`, 속성 정의는 `7b7c0b2`에 커밋했다. 코드 집합 정리는 `de3a6a0`, 기존 스크립트 시험이 요구하는 모듈 도움말은 `346079a`에 커밋했다.

| 최종 검사 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 146개 통과. 첫 실행에서 빌더 로그 대기 시험 두 건이 시간 초과했고 재실행에서 통과했다. |
| `scripts/ci_gate.sh --only pytest` | 1,787개 통과, 1개 건너뜀. 첫 실행의 도움말 누락을 고쳤다. 두 번째 실행에서 기존 LIVE-P19 서명자 종료가 30초를 넘겼으며 단독 실행과 마지막 전체 실행에서 통과했다. |
| 속성 ID 문서 참조 두 시험 | 117개 통과. |
| 승인 묶음, M1 감사 루트, 규칙 등록 시험 | 통과. M1은 시드 42로 두 번 실행해 기존 감사 루트 핀과 일치했다. |
| `scripts/ci_audit_roots.py` | 공식 S1~S3 감사 루트 3개가 q94 핀과 일치했다. |
| `git diff --check 7112467` | 통과. |

응답 경로별 관찰 기록은 `36af44d510fe4874bcb366691aed5aeaaeb70f19`에 커밋했다. 최종 시험 대상 코드의 HEAD는 `346079a40fa511b4955d40f2710e7d941eb1f4aa`다.
