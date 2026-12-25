# B38 enforce.py 분해 설계

기준은 `d04458b`다. 이 문서는 분해 순서와 동작 변경 0의 판정 기준을 정의한다. 소스 줄 범위는 기준 커밋의 값을 사용하며 데코레이터를 포함하고 양끝을 포함한다. 속성 ID는 [보호 속성 목록](../../../security/properties.md)과 [게이트웨이 계약](../contract.md)을 따른다.

## 1. 현재 구조

| 최상위 단위 | 줄 | 책임과 소스에서 확인한 관계 |
| --- | --- | --- |
| `AuthenticationError` | 85–86 | 연결 토큰 인증 실패를 표현하며 `Gateway.authenticate`가 발생시킨다. |
| `tier_of` | 89–94 | 기본 도구의 위험 등급을 결정하며 브라우저 동작의 등급을 고정하고 나머지는 `risk_tier_of`에 위임한다. `Gateway._tier_of`가 외부 등록 도구 외의 경우에 호출한다. |
| `owner_of_role` | 97–100 | 레인 역할을 오너 ID로 정규화하며 `_Call.owner`가 호출한다. |
| `Outcome` | 103–117 | 판정 사유, marking, 응답, 감사 레코드, 후속 결과를 담으며 `verdict`가 `decision` 속성을 통해 `decision_for`를 사용한다. |
| `_Call` | 120–144 | 인증된 호출의 인자, 전이, 라벨, 승인 및 감사 정보를 담으며 `_execute`에서 생성되고 `_policy`와 `_audit` 등에 전달된다. |
| `_ExternalEffectDenied` | 147–150 | 외부 효과 실패에서 호출과 거부 사유를 운반하며 `_finish_effect`가 발생시키고 `_start_call`, `_finish_external`, `_call_external_audited`가 처리한다. |
| `_ExternalInvocation` | 153–161 | 외부 호출 예약의 준비값, capability, 재전송 범위, 시각, 세션을 운반하며 `_execute`가 만들고 `_start_call` 및 두 외부 완료 경로에서 사용한다. |
| `_EffectAuditUnavailable` | 164–165 | 효과 완료 후 감사 실패를 표시하며 `_finish_effect`가 발생시키고 `_start_call`은 멱등 결과를 커밋한 뒤 실패를 반환한다. |
| `Gateway` | 168–1377 | 계획, 상태, 승인, 효과와 감사를 연결하며 호출별 잠금과 트랜잭션을 관리한다. |

`demo.py`는 `Gateway`와 `Outcome`을 가져오고, `live.py`의 `LiveGateway`는 `Gateway`를 상속하며 `_Call`과 `owner_of_role`도 가져온다. 다음 표는 `Gateway` 내부의 확인된 호출 흐름을 묶어서 표시한다.

| 메서드 범위 | 책임과 주요 호출 |
| --- | --- |
| 173–312 | 초기화가 키 범위, 감사 복원, 커넥터, 메모리, 승인 저장소를 연결한다. 픽스처 적재는 `_path`를 사용한다. `taint`와 `actor_taint`는 필요한 경우 `_joined_actor_taint`를 사용한다. |
| 314–380 | `_done`은 반복 블록을 판별하고 pending과 `_audit`의 순서를 처리하며 마스킹된 결과를 반환한다. `_audit`은 호출 메타데이터, 범위별 taint, marking, 등급을 모아 `AuditLog.append`를 호출한다. |
| 383–498 | `load_plan`은 인증, 적재자 검사, IR·서명 적재를 거쳐 `_auto_step`을 호출한다. `propose_plan`은 인증 후 `_propose_plan`을 호출한다. `_auto_step`은 `_branch_variables`, `_intersection`, 머신과 감사를 연결한다. |
| 501–601 | `grant`는 인증 후 `_lane_of`와 승인 서비스를 사용한다. `verify_intent`와 `submit_intent`는 키 범위 안에서 의도를 검증한다. 제출은 `_propose_plan` 또는 `_start_call`로 이어지며 예약을 반환받으면 `_finish_external`을 부른다. |
| 604–756 | `call`은 인증 후 잠금 안에서 `_start_call`을 부른다. `_start_call`은 트랜잭션 안에서 `_execute`를 실행하고 범위를 정리한다. 감사 싱크가 있으면 잠금 안에서 `_call_external_audited`가 효과를 완료한다. 그 외의 예약은 잠금 해제 뒤 `_finish_external`로 전달된다. 두 완료 경로는 `_resumed_scope`와 `_finish_effect`를 사용하며 성공 후속은 `_call_followups`에서 `_auto_step`을 부른다. |
| 758–980 | `_execute`는 전이 해석·세션 선택·인자 검사·참조 결합 뒤, 계획 서명과 레인, 멱등 범위, 직접 접속, enabled, 라벨·승인을 순서대로 확인한다. 효과를 준비한 뒤 `_policy`를 검사하고 외부 예약을 반환하거나 `_finish_effect`를 호출한다. `_finish_effect`는 fire, capability 소비, 감사, 효과 적용, 멱등 결과 기록을 연결하며 예외 시 복원 및 불확실 처리를 수행한다. |
| 983–1145 | 참조 결합은 `_private_handle`을 사용한다. `_policy`는 `_args_label`, 세션 taint, 승인 및 `_authorize`를 사용한다. `_authorize`는 Python 판정과 Cedar 판정을 연결한다. `_pend`는 라벨·자원·커넥터 키를 pending에 결합한다. |
| 1148–1310 | `_prepare_effect`는 효과에 쓸 입력과 메모리 읽기 범위를 준비한다. `_effect_taint`와 `_commit_effect`는 결과 라벨, 커넥터 효과, 메모리와 변수 갱신을 처리한다. 계획 외 캘린더 읽기는 `_calendar_read`에서 인가, 감사, taint 반영을 처리한다. |
| 1313–1377 | `_after_deny`는 호출자의 읽기 출처를 조회해 `quarantine_and_revoke`를 부른다. 격리와 계보 철회는 `_done`을 통해 감사하고 실패한 철회는 재처리 대상으로 남긴다. `state`는 marking, 종료 여부, 메모리, 효과 카운터를 조회한다. |

## 2. 보호 속성 지도

연결 토큰 표와 stdio 기동은 N2 경계에 있고, 이 파일의 인증 범위는 토큰으로 호출 주체를 정하는 데까지다. C4는 서명된 노드의 세션 선택, 세션별 taint, 변수 라벨 보존을 포함한다. 시험 이름은 기존 함수 이름이며 같은 행에서 단위의 효과가 경로를 통해 검증되는 경우를 포함한다.

| 단위 | 보호 속성 ID와 관찰 조건 | 기존 계약 시험 |
| --- | --- | --- |
| `AuthenticationError`, `Gateway.authenticate` | SEC-N2-P01, SEC-N2-P03. 연결 토큰으로 행위자를 고정하고 인증 실패 시 호출을 거부한다. | `test_sec_n2_p01_stdio_handshake_authenticates_stdio_token`, `test_sec_n2_p03_table_path_as_connection_token_fails_auth` |
| `tier_of`, `_tier_of` | 근거 없음 | 근거 없음 |
| `owner_of_role`, `_Call`, `call`, `_execute` | S1-P15, LIVE-P29. 본문 주장을 무시하고 인증 주체와 레인을 대조한다. | `test_s1_p15_authenticated_lane_overrides_body_claim`, `test_live_p29_body_owner_claim_does_not_change_identity` |
| `Outcome`, `_done`, `_audit` | LIVE-P20과 QA-4. 응답과 감사의 마스킹, 감사 체인의 정규 해시를 보존한다. | `test_live_p20_canary_absent_from_live_outputs`, `test_qa4_s1_p19_audit_root_uses_rfc8785_jcs` |
| `_ExternalEffectDenied`, `_ExternalInvocation`, `_start_call`, 외부 완료 경로 | LIVE-P57, LIVE-P61. 상류 호출 중 예약을 확정 상태로 유지하고, 미확정 응답에서 효과 커밋을 막으며, 잠금 해제 뒤 세션 범위를 복원한다. | `test_live_p57_reservation_is_committed_during_upstream_call`, `test_live_p57_unconfirmed_external_response_never_commits`, `test_p61_session_scope_survives_f5_lock_release` |
| `_EffectAuditUnavailable`, `_finish_effect` | LIVE-P69의 감사 실패 폐쇄 경로. 효과 시도 감사에 실패하면 상류 접속을 시작하지 않는다. 완료 뒤 감사 실패 예외 자체의 직접 시험 근거 없음. | `test_live_p69_audit_write_failure_never_opens_external_peer`, `test_live_p69_write_failure_policy_precedes_effect` |
| `Gateway` 초기화, 상태, 전체 호출 | LIVE-P13. S1·S2·S3의 판정, 단계 수, 감사 체인과 루트를 유지한다. | `test_live_p13_official_v3_roots_pinned` |
| `load_plan`, `_auto_step` | S1-P12, S1-P14. 변조된 계획을 막고 침묵 전이의 실행 권한을 게이트웨이에 둔다. | `test_s1_p12_tampered_ir_and_signatures`, `test_s1_p14_silent_intersection_is_gateway_only` |
| `_propose_plan`, 세션 taint 접근, `_audit` | LIVE-P61, LIVE-P63. 제안의 합산 taint, 서명된 세션의 선택, 세션 없는 IR의 기존 동작을 보존한다. | `test_p61_proposal_uses_joined_taint`, `test_p61_session_is_set_by_signed_node_only`, `test_p61_grant_and_scope_free_audit_use_joined_taint`, `test_p63_ir_without_session_keeps_single_session` |
| `grant`, `_policy`, `_pend` | LIVE-P10, LIVE-P40, LIVE-P41. 금액·출처 통화·행동에 승인을 결합하고 보증을 해당 호출에만 적용한다. | `test_p10_stale_amount_signature_denied`, `test_p10_signature_binds_source_currency`, `test_p40_owner_endorses_quote`, `test_p41_endorsement_preserves_session_taint` |
| `verify_intent`, `submit_intent` | LIVE-P19의 오너 서명 검증 경로와 LIVE-P22의 직접 접속 거부를 검증한다. | `test_live_p19_intent_owner_key_removed`, `test_submit_intent_denies_direct_access` |
| `_execute`, `_default_idempotency_key`, `_finish_effect` | S1-P17, LIVE-P22. 실행 가능 검사 전 재전송을 처리하고 직접 도구 거부 중 소켓을 열지 않는다. | `test_s1_p17_idempotent_replay_precedes_enabled_check`, `test_live_p22_direct_tool_denied_without_socket` |
| `_calendar_read`, `_bind_refs`, `_authorize` | S1-P02, S1-P04, S1-P08, LIVE-P62. L3 읽기와 참조의 오너 범위를 지키고 참조 및 변수 라벨을 판정에 반영한다. | `test_s1_p02_private_read_raises_session_taint`, `test_s1_p04_other_lane_no_read_up`, `test_s1_p08_declassification_binds_value_hash`, `test_p62_confidential_ref_blocked_in_write_session` |
| `_prepare_effect`, `_effect_taint`, `_commit_effect`, `_external_label` | LIVE-P54, LIVE-P62. 외부 결과의 taint가 T2에 반영되고 세션 경계에서도 변수 라벨이 보존된다. | `test_live_p54_external_result_taints_memory_and_blocks_t2`, `test_p62_variable_label_survives_session_boundary` |
| `_after_deny`, `quarantine_and_revoke` | S2-P08, LIVE-P21. 읽은 비신뢰 출처와 그 계보를 격리·철회하고 실패한 철회를 재시도한다. | `test_s2_p08_quarantine_then_revoke_lineage_hidden_from_new_run`, `test_live_p21_p14_replay_retries_revocation_after_quarantine` |

## 3. 분해 후보 경계

| 후보 | 장점 | 위험과 보존할 계약 |
| --- | --- | --- |
| 호출 자료형과 순수 변환 | `Outcome`, `_Call`의 필드와 도구 등급·레인 변환을 상태 갱신에서 분리할 수 있다. | 기존 import와 재노출 이름, 클래스 동일성, 기본 필드, 판정 문자열을 유지해야 한다. `LiveGateway`가 가져오는 이름과 오버라이드 호출을 보존한다. |
| 호출 준비와 인가 | 참조 결합, 라벨 계산, 정책 입력 구성의 경계를 드러낼 수 있다. | S1-P15·S1-P17·LIVE-P22의 검사 순서, Python과 Cedar의 판정 불일치 처리, C4 세션 선택, 해시 정규화가 바뀔 수 있다. `_execute`의 호출 순서와 조기 반환을 유지한다. |
| 효과 준비와 적용 | 커넥터 및 메모리 효과의 입력과 결과 갱신을 함께 검토할 수 있다. | 외부 예약 커밋, 잠금 인계, 감사 선기록, fire·capability 복원, 불확실 효과, 격리 후속의 순서가 달라질 수 있다. 트랜잭션과 잠금의 소유권은 `Gateway`에 둔다. |

- 변이 ID는 파일 경로와 문자열 일치에 의존한다. [기준 러너](../../../security/live-regression/mutants/run_mutants.py)의 `_apply`는 지정 파일에서 `old`의 출현 횟수가 `n`과 일치할 때 치환하며, 적용에 실패하면 기존 ID가 `NOT_APPLIED`가 된다. 다중 적용의 `also` 대상도 함께 점검해야 한다. q357 인계에 따르면 `security/live-regression/mutants/mutants_r14.py`도 같은 항목 형식으로 러너에 목록을 추가한다. 해당 파일은 기준 트리에 없으므로 통합 시점에 포함된 목록을 다시 대조한다.
- LIVE-P23은 [워크플로](../../../.github/workflows/live-p23.yml)에서 `gateway/`의 Git 트리를 비교한다. 자료형 이동과 이번 문서 추가 모두 해당 트리를 바꾼다. 핀과 공격 회귀 결과 JSON의 재계산은 통합자가 수행한다.
- q94에서 고정한 결과 해시와 감사 루트는 값이 같아야 한다. 감사 필드와 기록 순서, 논리 시퀀스, 마스킹, marking 및 단계 수의 변경은 이를 깨뜨릴 수 있다. 기존 8개 값에 split 상수 결제 루트를 더한 검증 범위는 [r13 리뷰의 루트 표](../reviews/review-r13.md)에 기록돼 있다.

## 4. 분해 순서와 단계별 기준

1. 기준선을 먼저 확정한다. 같은 로컬 Python 가상환경과 합성 시험 설정으로 전체 pytest를 직렬 실행하고 통과·건너뜀·기대 실패의 ID를 기록한다. `scripts/ci_attacks.py --no-netns --check`로 공격 시험 결과를 대조하고, 기록 파일이 기준에서 이미 어긋나면 기준의 실제 실행 결과와 차이를 기록해 통합에 넘긴다. `unshare -n`은 사용하지 않는다.
2. 호출 자료형과 순수 변환부터 옮긴다. 기존 진입점·import·반환 형식이 유지되고 SEC-N2-P01, S1-P15, LIVE-P13 및 관련 문서 계약 시험이 기준과 같을 때 다음 단계로 간다.
3. 호출 준비·인가를 옮긴다. S1-P17·LIVE-P22·LIVE-P29·LIVE-P40·LIVE-P61·LIVE-P62의 판정 사유, pending 데이터, 감사 개수, marking과 효과 카운터를 기준과 대조한다.
4. 효과 준비·적용을 옮긴다. LIVE-P54·LIVE-P57·LIVE-P69·S2-P08에서 외부 예약, 실패 시 복원, 감사의 효과 선행 여부와 계보 상태를 대조한다. 기존 변이 ID마다 이동한 파일과 문자열을 대조하고, 사전 확인이 필요하면 시험을 실행하지 않는 단일 변이 적용 확인만 한다. 기준 러너의 `--only`는 pytest를 실행한다.
5. 통합 후보를 검증한다. 전체 pytest 직렬 실행과 공격 시험 대조를 반복하고 신규 실패 및 기대 실패 변경이 0건이어야 한다. 루트 검증은 S1·S2·S3, LIVE 기본의 감사 루트와 흐름 해시, 보증의 감사 루트와 흐름 해시, pay-ext 감사 루트, split 감사 루트의 9개 값을 같은 입력에서 각 10회 재현한다. 90개 관측값이 기준과 같아야 하며 S1·S2·S3의 판정과 단계 수도 일치해야 한다. [공식 루트 스크립트](../../../scripts/ci_audit_roots.py)는 이 중 S1·S2·S3를 확인한다. 변이 검증은 통합자와 조율해 `handoff/hr/mutlock2.sh` 경유 전역 3샤드로 1회 실시한다. 각 샤드 내부 pytest는 직렬로 실행하며, ID별 `NOT_APPLIED`와 신규 생존이 0건이고 기존 검출 계약이 유지될 때 완료한다.

## 5. 열린 질문

1. `live.py`에서 가져오는 `_Call`과 `owner_of_role`을 재노출할 범위와 기존 import를 유지할 기간을 확정한다.
2. 후보 경계별 `LiveGateway` 오버라이드와 시험의 monkeypatch 지점 중 이름과 호출 위치를 유지할 목록을 확정한다.
3. r14 변이 목록의 파일 이동과 기존 ID 보존을 어느 통합 커밋에서 함께 검증할지 확정한다.
4. q94의 LIVE 흐름 값 여섯 개를 재현할 스크립트와 합성 입력의 기준을 확정한다.
