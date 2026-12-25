# LIVE 생존 변이 14개 처리

- 작업 사본 `/tmp/r7`, 브랜치 `fix/mutants-r7`
- 기준 및 HEAD SHA `417f2ef46f7db13fc12f8975c5d271b937c9a9d9`
- 작업 트리 패치 SHA-256 (`git diff --binary`) `b57338dcea74c3009b4efa733a98da96992fd42fe32370bac7a4792bb76efbc4`
- 러너 사본 SHA-256 `1774505f1163c3f4bbff65f6c95ca7e80c2264dde2f64130b518b95ff0066559`
- 변경 파일 `gateway/tests/live/test_live_endorse.py`, `gateway/tests/live/test_live_review2.py`. 운영 코드 변경 0건. 작업 트리에 변경을 남겼으며 커밋과 push는 수행하지 않았다.

## 변이별 처리

테스트 이름은 `test_live_endorse.py` 기준이다. N-L61c는 `test_live_review2.py`에 있다. 코드 위치는 저장소 루트 기준이다.

| ID | 처리 | 검증 지점 또는 등가 근거 |
| --- | --- | --- |
| N-E1 | `test_p41_low_session_denied_with_valid_approval` | LOW 결제 세션은 승인 미제출과 유효한 승인 제출 모두 `low_integrity_t2`를 반환한다. 세션 검사를 빼면 승인 미제출 호출이 pending으로 바뀐다. 두 호출에 별도 멱등 키를 사용했다. |
| N-E2 | 등가 | `gateway/gateway/live.py:280–287`에서 호출자와 자원 오너가 같은 경우에만 `call.endorsement`를 채운다. 기본값은 `None`이다(`gateway/gateway/enforce.py:130`). 따라서 `gateway/gateway/live.py:325–329`의 조건에서 오너 비교 하나를 제거해도 `not call.endorsement`가 같은 호출을 걸러낸다. `gateway/gateway/enforce.py:478–480`의 레인 검사도 정책 평가 전에 적용된다. |
| N-E6 | `test_p10_changed_intent_requires_fresh_approval` | 이전 의도에 발급된 capability가 있어도 새 멱등 키의 호출은 새 승인 요청을 만든다. 사전 승인 실패 반환을 빼면 코어 정책이 전이 ID로 이전 capability를 찾아 `approval_action_hash_mismatch`를 반환한다. 기존 capability는 원래 의도에 사용할 수 있다. |
| N-E7a | `test_p10_changed_intent_requires_fresh_approval` | capability 조회에서 행동 해시 비교를 빼면, 현재 의도는 pending 대신 이전 승인 레코드에 대한 `approval_action_hash_mismatch`를 받는다. |
| N-E8c | 등가 | LIVE 외부 읽기는 `EXTERNAL_LOW`(`L1_TEAM`) 라벨을 사용한다(`gateway/gateway/live.py:49,260–263`, `gateway/gateway/enforce.py:831–836`). 결제의 변수는 앞선 외부 읽기에서 오고, 허용 인자 키는 `amount`, `currency`, `payee`다(`gateway/gateway/live_plan.py:47–56,75–79,174–184`). 실제 호출의 키도 동일해야 하므로(`gateway/gateway/live.py:246–250`) 참조 인자(`gateway/gateway/enforce.py:59–60,613–630`)가 라벨에 추가될 수 없다. 보증 적격 변수 검사(`gateway/gateway/live.py:296–303`)를 거친 인자 라벨의 기밀성은 `L1_TEAM`이므로 352행에 같은 값을 고정해도 결과가 같다. |
| N-E2r7 | `test_p40_other_lane_is_denied_before_quote_validation` | 타 레인은 `lane_mismatch`를 받고, 자원 오너는 범위 밖 견적에 `schema_violation`을 받는다. 두 오너 검사를 빼면 레인 검사 전에 타 레인에도 금액 오류가 반환된다. |
| N-L61c | `test_live_p34_recursive_call_arguments_are_structured` | 깊은 비 IR 인자의 재귀 오류를 MCP `ToolInputError`로 변환하고 형식 오류 감사 1건을 남긴다. `test_attacks10.py::test_l61_deep_non_ir_fields[browser.args]`에서 옮겼다. |
| N-L61g | `test_p34_owner_cli_rejects_ir_beyond_depth_limit` | `review_plan`이 `_local_plan`을 통해 깊이 65의 IR을 깊이 제한 오류로 거부한다. `test_attacks10.py::test_l61_owner_approve_entrypoints`의 로컬 적재 경계를 공개 함수 경로로 검증한다. |
| N-L71b | `test_p40_source_currency_mismatch_denied_before_pending[krw]` | 출처 `krw`는 결제 상수 `KRW`와 다르므로 승인 대기 전에 거부된다. `test_attacks11.py::test_l71_currency_variants`의 소문자 케이스를 옮겼다. |
| N-L71c | `test_p40_owner_cli_rejects_mismatched_source_currency` | 오너 검토는 출처 `USD`와 결제 `KRW`가 섞인 대기 블록을 거부한다. `test_attacks11.py::test_l71_cli_currency_forgery`에서 옮겼다. |
| N-L73b | `test_p40_audit_rejects_empty_endorsement_source` | 감사 로그는 출처 노드가 빈 보증 레코드를 거부하고 추가하지 않는다. `test_attacks11.py::test_l73_audit_append_rejects_bad_endorsement`의 빈 출처 케이스를 옮겼다. |
| N-L73d | `test_p40_owner_endorses_quote` | 보증 결제의 MCP 응답 감사에 `endorsed`, `origin`, `source_node`가 기록 값과 동일하게 표시된다. `test_attacks11.py::test_l73_audit_fields`의 응답 단언을 옮겼다. |
| N-M71c | `test_p40_invalid_quote_amount_denied_before_pending[10000001]` | 게이트웨이와 오너 검토는 허용 상한 바로 위의 금액을 거부한다. `test_attacks11.py`의 금액 경계 케이스를 옮겼다. |
| N-M71j | `test_p34_resolved_payment_precheck_validates_other_arguments` | 견적에 묶인 결제에서도 통화 값의 JCS 오류는 MCP 사전 검사에서 처리된다. 모든 인자를 생략하면 호출이 사전 검사를 지나 오류 반환 경로가 달라진다. |

## 검증

- pytest 전체 462개 통과. 기준 453개에서 9개 증가.
- `git diff --check` 통과.
- gitleaks 0건. 전체 참조 이력, 저장소 설정으로 스캔한 작업 디렉터리, 기본 설정으로 스캔한 작업 디렉터리를 확인했다.

| 실행 | 감사 루트 | 확인 |
| --- | --- | --- |
| 기본 e2e | `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` | 기준 일치 |
| 보증 e2e | `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` | 기준 일치 |
| S1 v3 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | 10/10 동일, `pass=true` |
| S2 v3 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 10/10 동일, `pass=true` |
| S3 v3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 10/10 동일, `pass=true` |

## 전체 변이 러너

공유 러너의 수정 없는 사본을 최종 작업 트리 스냅샷에 실행했다. 90개 ID를 중복 없이 8개 그룹으로 나눴다. 직전 결과와 대조해 기존 검출 76건이 모두 유지됐고, 이번 대상 중 12건을 추가 검출했다.

| 결과 | 개수 |
| --- | ---: |
| P0 검출 | 17 |
| LIVE 검출 | 70 |
| 전체 pytest에서 추가 검출 | 1 |
| 검출 합계 | **88** |
| 러너 원시 생존 | 2 |
| 등가 판정 | 2 |
| 등가 판정 반영 후 미검출 | 0 |
| 패턴 미적용 | 0 |

최종 집계 JSON과 그룹별 로그는 `/tmp/mutants-r7-verify.9CLB3F/final/`에 있다. 집계 파일은 `mutants-merged.json`이다. 전체 pytest 로그는 `/tmp/mutants-r7-verify.9CLB3F/pytest-final.log`에 있다.
