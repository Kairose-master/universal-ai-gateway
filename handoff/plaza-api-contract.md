# 광장 API 응답 계약

LIVE-P657의 대상은 실제 `RunStore`를 쓰는 `/plaza/api/*`다. 루프백 서버와 빌더의 데모 표면은 같은 `handle`을 사용한다. 재현 모드는 시드 42로 실행한다. 응답 본문은 키를 정렬한 공백 없는 UTF-8 JSON이며 콘텐츠 유형은 `application/json; charset=utf-8`이다. `presentation.decisions`의 키는 단계 번호의 정수 순서로 정렬한 뒤 JSON 문자열로 직렬화한다.

## 요청과 응답

경로는 모두 `/plaza/api/` 아래에 있다. 본문이 있으면 UTF-8 JSON 객체여야 하고 최대 크기는 4096바이트다. 표의 필수 필드가 없거나 타입이 다르면 400이다. `run`과 `reset`의 기본 주인 수는 3이고 허용 값은 정수 2와 3이다. `run`의 기본 모드는 `replay`다. `reset`은 재현 모드로 초기화하며 실제 AI로 다시 시작하려면 `run`을 사용한다. 쓰지 않는 추가 요청 키는 무시한다.

| 사례 | 메서드 | 경로 | 요청 키와 조건 | HTTP | 응답 객체 | 오류 또는 거부 사유 |
| --- | --- | --- | --- | --- | --- | --- |
| state | GET | state | 재현 모드 기본 조회 | 200 | State | |
| details | GET | state?mode=details | 재현 모드의 상세 조회 | 200 | ReplayState | |
| live-state | GET | state | 실제 AI 실행 상태 | 200 | LiveState | |
| live-state | GET | state?mode=details | 실제 AI 실행 상태 | 200 | LiveState | |
| run | POST | run | 선택 `assistant_mode` 문자열 `replay`, `owners` 정수 | 200 | ReplayState | |
| live-run | POST | run | `assistant_mode` 문자열 `live`, 선택 `owners` 정수 | 200 | LiveState | |
| attach | POST | attach | 필수 `owner`와 `adapter` 문자열. 어댑터는 `anthropic`, `gemini`, `mcp`, `openai` | 200 | Attachment | |
| unknown-owner | POST | attach | 두 주인 실행에서 미등록 주인 | 200 | Refused | unknown_owner |
| attach-invalid | POST | attach | 미등록 어댑터, 세 주인 실행에서 미등록 주인, 또는 실행 시작 뒤 연결 | 400 | Error | invalid_input |
| blocked | POST | advance | 본문 생략 가능. 연결 미완료 | 200 | Blocked | blocked |
| live-blocked | POST | advance | 실제 AI 실행에서 연결 미완료 | 200 | LiveBlocked | blocked |
| advance | POST | advance | 본문 생략 가능. 확인 대기 또는 완료 때 빈 결과 배열 가능 | 200 | Progress | |
| confirm | POST | confirm | 필수 `owner` 문자열. 대기 중인 주인의 확인 | 200 | Progress | |
| wrong-owner | POST | confirm | 확인 대기가 없거나 해당 주인의 차례가 아님 | 200 | Refused | not_your_confirmation |
| unknown-owner | POST | confirm | 두 주인 실행에서 미등록 주인 | 200 | Refused | unknown_owner |
| audit | GET | audit | 본문 생략 가능 | 200 | Audit | |
| verify | GET | verify | 본문 생략 가능 | 200 | Verify | |
| presentation | GET | presentation | 본문 생략 가능 | 200 | Presentation | |
| export | GET | export | 재현 실행. `Content-Disposition`의 파일명은 `harness-plaza-run.json` | 200 | Export | |
| live-export | GET | export | 실제 AI 실행. 다운로드 헤더는 재현 실행과 같다 | 200 | LiveExport | |
| reset | POST | reset | 선택 `owners` 정수 | 200 | State | |
| json-error | POST | attach | 잘못된 JSON 또는 필수 키 누락 | 400 | Error | invalid_json |
| json-error | POST | confirm | 필수 키의 타입 오류 | 400 | Error | invalid_json |
| invalid-input | POST | run | 모드 또는 주인 수의 허용 범위 위반 | 400 | Error | invalid_input |
| invalid-input | POST | reset | 주인 수의 허용 범위 위반 | 400 | Error | invalid_input |
| live-unavailable | POST | run | 실제 AI 설정 사용 불가. 기존 실행을 유지한다 | 409 | Error | live ai unavailable |
| not-found | GET | missing | 등록되지 않은 경로의 예 | 404 | Error | not_found |
| method-error | POST | state | 등록 경로에서 허용하지 않는 메서드의 예. `Allow: GET` | 405 | Error | method_not_allowed |
| body-error | POST | run | 본문 상한 초과의 예 | 413 | Error | body_too_large |

## 응답 키와 값 형식

`키:형식`은 필수 항목이다. `+객체`는 해당 객체의 키를 포함한다. `?`는 null을 허용하고 `[]`는 배열이다. `map(키형식,값형식)`의 키는 실행 데이터에 따라 달라진다. `필드@번호`는 지정한 단계에서만 포함한다.

| 응답 객체 | 키와 형식 |
| --- | --- |
| State | run_id:run-id seed:seed owners:owner[] attached:map(owner,Attachment) steps:StateStep[] next:uint? done:bool |
| ReplayState | +State assistant_mode:replay live_ai:LiveAI |
| LiveState | +State assistant_mode:live live_ai:LiveAI notice:notice |
| LiveAI | enabled:bool model:str? |
| StateStep | n:uint label:str kind:kind status:status confirm_by:owner? |
| LiveStateStep | +StateStep live_ai_attempts:LiveAIAttempts |
| Attachment | owner:owner adapter:adapter adapter_class:str attach_hash:hex64 |
| Progress | ok:true status:status steps:ResultStep[] state:State |
| LiveProgress | ok:true status:status steps:LiveResultStepOrRejection[] state:LiveState |
| Blocked | ok:false status:blocked reason:blocked steps:ResultStep[] state:State |
| LiveBlocked | ok:false status:blocked reason:blocked steps:ResultStep[] state:LiveState |
| Refused | ok:false reason:str |
| ResultStep | n:uint label:Label summary_ko:str op:str kind:kind decision:decision reason_code:str http:http[] node_record_hash:sha256? taint_after:map(owner,Label) declassified_by@3,6,9:owner texts_seen@10,11,12,14:str[] signed_by@13:owner[] approvals@13,15,18:owner[] shared_unchanged@15,17,18,19:bool |
| LiveResultStep | +ResultStep live_ai_attempts:LiveAIAttempts |
| LiveProposalRejection | n:uint op:str decision:decision reason_code:str http:http[] live_ai_attempts:LiveAIAttempts |
| LiveAIAttempts | count:uint errors:str[] |
| Label | conf:conf integ:integ |
| Audit | rows:AuditRow[] summary:AuditSummary |
| AuditRow | n:uint node:node seq:uint actor:str? op:str decision:decision reason:str hash8:hex8 peer8:hex8? |
| AuditSummary | ok:bool nodes:map(node,root) links:uint rows:uint |
| Verify | chains:map(node,Chain) links:uint ok:bool pin:Pin |
| Chain | records:uint root:chain-root ok:bool |
| Pin | owners:owner-count matches:bool? |
| Presentation | decisions:map(step-id,Decision) audit_steps:map(audit-id,uint) audit_order:map(audit-id,uint) public_memory:str[] |
| Decision | decision:decision reason:str |
| LiveDecision | +Decision live_ai_attempts:LiveAIAttempts |
| Export | seed:seed state:State audit:Audit |
| LiveExport | seed:seed state:LiveState audit:Audit |
| Error | error:str |

| 형식 | 값 |
| --- | --- |
| `LiveResultStepOrRejection` | 제공자 제안 검증에서 거부된 단계는 `LiveProposalRejection`, 게이트웨이에서 실행한 단계는 `LiveResultStep`이다. |
| str, bool, true, false, uint | 문자열, 불리언, 참, 거짓, 0 이상의 JSON 정수 |
| seed, owner-count, run-id | 각각 `42`, `2` 또는 `3`, `m9` 또는 `m9-2owner` |
| owner, node | 주인 ID `owner-A`부터 `owner-C`, 노드 ID `gateway`, `shared`, `private-A`부터 `private-C` |
| step-id, audit-id | JSON 객체의 문자열 키. 단계 번호 또는 노드 ID와 순번을 콜론으로 연결한 값 |
| hex8, hex64, sha256 | 소문자 16진수 8자, 소문자 16진수 64자, `sha256:`와 소문자 16진수 64자 |
| root, chain-root | 감사 루트 문자열의 앞 16자(`sha256:`와 소문자 16진수 9자). `chain-root`에는 체인 정보가 없을 때 빈 문자열을 허용한다. |
| kind, status | `read`, `write`, `declassify`, `revoke`. 단계와 실행 상태는 `blocked`, `ready`, `waiting_confirm`, `done`이다. |
| decision, conf, integ | 판정 `allow`, `deny`, `pending`. 현재 시나리오의 등급은 `L1_TEAM` 또는 `L3_PRIVATE`와 `HIGH`다. |
| adapter, http | 등록된 어댑터 이름과 HTTP 상태 정수 |
| replay, live, blocked, notice | 앞 세 형식은 표에 적힌 문자열 그대로이며 `notice`는 `실제 AI: 재현 보장 없음`이다. |

`LiveAI.enabled`는 설정 사용 가능 여부이며 `model`은 사용 가능할 때 모델 식별자, 그 외에는 null이다. 현재 실행 모드는 `assistant_mode`가 나타낸다. `Pin.matches`는 완료된 재현 실행에서 비교 결과를 담고 비교하지 않은 상태에서는 null이다. 실제 AI의 연결과 확인 거부는 같은 응답 객체를 쓴다.

LIVE-P684의 실제 AI 모드에서 성공한 `advance`와 `confirm` 응답은 `LiveProgress`를 쓴다. `LiveState.steps`의 완료 단계와 `Presentation.decisions`의 해당 항목은 시도 기록이 있을 때 각각 `LiveStateStep`과 `LiveDecision`을 쓴다. 세 위치의 `live_ai_attempts`는 같은 요약을 담는다. `count`는 전체 시도 횟수다. `errors`는 발생 순서대로 정렬한 오류 코드 배열이며 제안 불일치는 `invalid_ai_proposal`로 표시한다. 최종 판정 사유는 기존 단계 결과의 `reason_code`와 연출 판정의 `reason`으로 공개한다. 시도 기록을 갖지 않은 단계와 재현 모드에서는 이 필드를 생략한다. 제공자 호출이 필요한 단계의 계약은 [실제 AI 실행 문서](plaza-live-ai.md)에 있다.

## 응답에서 제외하는 값

| 범위 | 공개 범위와 검사 |
| --- | --- |
| 모든 경로 | 개인 메모 원문, 자격 증명, 실제 승인 서명 문자열, 저장소 항목 키와 슬롯을 응답에서 제외한다. 시험은 실제 시나리오의 키·슬롯·개인 원문과 시험용 자격 증명을 JSON 본문에서 검사한다. |
| 상태·진행·감사·검증 | 주인 ID, 판정, 해시와 체인 루트 요약을 공개한다. `approvals`와 `signed_by`는 주인 ID 배열이다. |
| 진행·발표·내보내기 | 공개 프로필과 모임 문구를 공개할 수 있다. 감사 행은 본문 대신 공개 메타데이터를 담는다. |
| 실제 AI 상태 | 모델 식별자와 사용 가능 여부를 공개한다. 제공자 주소, 인증 키, 모델 프롬프트, 제공자 응답 본문을 제외한다. |

기준 구현에서 확인한 차이는 2·5·8단계의 `steps[].label`(중첩 상태 포함)과 `steps[].summary_ko`에 공용 프로필 키가 포함되는 것이다. 이 위치의 키 비노출 단언은 엄격한 예상 실패로 표시한다. 재현 명령은 [q810 보고서](q810-report.md)에 있다.
