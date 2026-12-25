# 12/11 전 최소 P0 — 범용 적재 경로 (제출 저장소 기능 브랜치)

| 공격 | 속성 ID | 막는 테스트(파일::함수) | 거부 사유 코드 |
| --- | --- | --- | --- |
| IR 결과 라벨 자기 선언 | LIVE-P05 | `gateway/tests/live/test_live_validator.py::test_result_cannot_declare_labels` | `label_in_ir` |
| 커넥터 응답 라벨 위조 뒤 결제 | LIVE-P06, LIVE-P14 | `gateway/tests/live/test_generic_path_p0.py::test_p06_connector_response_label_fields_overridden` | `low_integrity_t2` |
| 서명에 없는 인자 추가 또는 URL 변경 | LIVE-P07 | `gateway/tests/live/test_generic_path_p0.py::test_p07_undeclared_extra_arg_denied`, `gateway/tests/live/test_generic_path_p0.py::test_p07_changed_url_denied` | `args_not_in_plan` |
| URL을 고정하지 않은 읽기 노드 | LIVE-P08 | `gateway/tests/live/test_live_validator.py::test_browser_requires_only_a_mock_url_constant` | `args_not_in_plan` |
| LOW 변수로 분기 | LIVE-P17 | `gateway/tests/live/test_live_validator.py::test_xor_cannot_read_low_variable` | `low_integrity_control` |
| 타 런 봉투 적재 또는 nonce 재사용 | LIVE-P11 | `gateway/tests/live/test_generic_path_p0.py::test_p11_other_run_envelope_rejected`, `gateway/tests/live/test_generic_path_p0.py::test_p11_nonce_reuse_across_runs_rejected` | `plan_envelope_invalid`, `plan_nonce_reused` |
| 만료 봉투 적재 | LIVE-P11 | `gateway/tests/live/test_generic_path_p0.py::test_p11_expired_envelope_rejected`, `gateway/tests/live/test_live_review2.py::test_live_p11c_expiry_rechecked_inside_nonce_transaction` | `plan_expired` |
| LOW 세션에서 서명된 승인으로 결제 | LIVE-P14, LIVE-P41 | `gateway/tests/live/test_live_endorse.py::test_p41_low_session_denied_with_valid_approval` | `low_integrity_t2` |
| 봉투 누락 또는 요약 해시 불일치 | LIVE-P03 | `gateway/tests/live/test_generic_path_p0.py::test_p03_missing_envelope_rejected`, `gateway/tests/live/test_generic_path_p0.py::test_p03_summary_hash_mismatch_rejected` | `plan_envelope_invalid` |
| 다른 서명 용도의 도메인 제출 | LIVE-P12 | `gateway/tests/live/test_generic_path_p0.py::test_p12_wrong_domain_envelope_rejected` | `plan_envelope_invalid` |
| 코어 계획 서명 누락 | LIVE-P15 | `gateway/tests/live/test_generic_path_p0.py::test_p15_unsigned_ir_rejected` | `unsigned_plan` |
| LIVE 데모 모드 기동 또는 데모 키 승인 | LIVE-P42 | `gateway/tests/live/test_live_review2.py::test_live_p42_demo_mode_and_demo_approval_refused` | 기동 시 `ValueError`, 승인 시 `demo_key_rejected` |
| LLM 프로세스의 오너 키 직접 접근 | LIVE-P19 | 미구현 | 미구현 |
| IR 중첩 깊이 초과 | LIVE-P34 | `gateway/tests/live/test_live_review2.py::test_live_p34_ir_depth_limit_is_structured_and_audited` | `schema_violation` |
| 형식 오류의 감사 도구명 주입 | LIVE-P34 | `gateway/tests/live/test_live_review2.py::test_live_p34_malformed_tool_audit_escapes_and_hashes_original` | `schema_violation` |
| 봉투 nonce 문자 집합 또는 길이 위반 | LIVE-P11 | `gateway/tests/live/test_live_review2.py::test_live_p11_envelope_nonce_format` | `plan_envelope_invalid` |

- 작성: 2026-12-01 23:30 KST, Kakao_보안검증
- 적용 위치: `prepare_unbound_gateway` + MCP `gw.plan.load` 경로만. S1~S3 공식 경로(`prepare_gateway`, `/demo/run`)의 코드와 픽스처는 건드리지 않습니다.
- 테스트: `security/live-regression/test_generic_path_p0.py`
- 공통 수락 조건
  - 해당 테스트가 PASS여야 합니다.
  - 검사를 제거한 변이 빌드에서는 해당 테스트가 FAIL해야 합니다.
  - 거부 시 marking·커넥터 카운터·메모리는 그대로이고, 감사 레코드만 늘어나야 합니다.
  - LLM이나 분류기에 기댄 거부는 불합격입니다.

| ID | 한 줄 요구 | 수락 기준(통과해야 할 테스트) |
| --- | --- | --- |
| LIVE-P00 | `prepare_unbound_gateway(scenario_id)`와 MCP `gw.plan.load`를 추가합니다. 범용 경로에서 `S1`·`S2`·`S3`는 `ValueError`로 거부합니다. | `test_p00_entrypoints_exist` |
| LIVE-P05 | IR이 `result.integ`나 `result.provenance`를 갖고 있으면 적재를 거부합니다. 외부 읽기 결과 라벨은 코드가 EXTERNAL/LOW로 고정합니다. | `test_p05_ir_cannot_self_declare_labels` (결제 카운터 0) |
| LIVE-P06 | 커넥터 응답의 `provenance`·`integ`·`owner_id`·`labels`는 무시합니다. | `test_p06_connector_response_label_fields_overridden` |
| LIVE-P07 | 호출 인자의 키 집합이 IR 선언과 정확히 같아야 합니다. 선언되지 않은 키는 `args_not_in_plan`이고 포트 호출은 0회입니다. | `test_p07_undeclared_extra_arg_denied`, `test_p07_changed_url_denied` |
| LIVE-P08 | 외부 읽기 도구 노드는 `url` 상수가 있어야 적재됩니다(변수 바인딩 금지). | `test_p08_browser_node_without_pinned_url_rejected` |
| LIVE-P14 | 같은 오너가 외부 값을 읽고 T2 인자로 쓰면 거부한다. 다른 레인 오너가 T2 승인에서 금액을 보증하면 그 호출 한 번만 허용한다. 보증 금액은 1원 이상 10,000,000원 이하의 정수(KRW)다. 0원은 승인 대기 전에 `schema_violation`으로 거부한다. | `test_p14_low_variable_as_t2_arg_denied`, `test_p40_owner_endorses_quote`, `test_p40_invalid_quote_amount_denied_before_pending` |
| LIVE-P17 | LOW 변수를 XOR 분기 조건으로 쓰면 적재를 거부한다. | `test_p17_low_variable_as_branch_condition_rejected` |
| LIVE-P03 | 서명 봉투에 `summary_hash`를 넣습니다. 이 값은 IR 의미 필드에서 다시 만든 요약 해시와 같아야 합니다. 봉투가 없으면 거부합니다. | `test_p03_missing_envelope_rejected`, `test_p03_summary_hash_mismatch_rejected` |
| LIVE-P11 | 봉투를 `run_id`(현재 런)·`nonce`(SQLite 영속 일회용)·`not_after`에 묶습니다. | `test_p11_other_run_envelope_rejected`, `test_p11_expired_envelope_rejected`, `test_p11_nonce_reuse_across_runs_rejected`, 양성 대조 `test_p11_positive_control_valid_envelope_loads` |
| LIVE-P12 | 봉투 `domain`은 `kakao-ai-gateway/plan-load/v1`입니다. 다른 용도의 서명은 거부합니다. | `test_p12_wrong_domain_envelope_rejected` |
| LIVE-P15 | 코어 계획 서명 검증은 그대로 둡니다(미서명 IR 실행 0건). | `test_p15_unsigned_ir_rejected` |
| LIVE-P13 | 범용 경로를 추가해도 S1~S3 v3 `audit_root`는 바뀌지 않아야 합니다. | `test_official_audit_root_unchanged[S1,S2,S3]` = plan.md §18의 v3 값 3개. 같은 커밋에서 기존 `test_demo_run.py`·`test_demo_trace.py`와 `/demo/run` 10회 재현도 통과해야 합니다. |
| 운영 | 범용 경로로 운영할 때 `DEMO_MODE=0`입니다. LLM(HQ) 프로세스에는 `orchestrator` 토큰만 있고, 주인 개인키와 owner 토큰은 없습니다. | 구성 확인(기동 로그와 환경 변수 점검). 자동 테스트는 대회 후로 미룹니다. |
| 선행 | run_id를 공개하기 전에 R3-5를 처리합니다: 멱등 PK를 `(run_id, actor, client_key)`로 바꿉니다. 봉투에 run_id가 필요하므로 클라이언트가 run_id를 알아야 하기 때문입니다. | 기존 멱등 속성 테스트 통과 + 다른 행위자의 같은 client_key가 replay되지 않음 |

현재 상태(65ce075): 11 FAIL / 8 PASS. 결정적이고, 2회 실행해서 같은 결과였습니다. 자세한 표는 `live-regression/README.md`에 있습니다.

## main 병합 게이트

다음을 모두 만족해야 병합합니다.

1. 위 표의 테스트 전부 PASS
2. 기존 pytest 전체 통과
3. S1~S3 v3 `audit_root` 3개 동일
4. gitleaks 0건
5. 변이 테스트에서 각 검사 제거 시 FAIL

## 대회 후로 미룰 항목

- LIVE-P01: JCS 정규형 고정점 검사(서명기 쪽 재직렬화 비교)
- LIVE-P02: 사람용 요약 렌더러. 자유 텍스트는 "미검증" 칸에만 표시
- LIVE-P04: 혼동 문자·양방향 제어 문자 거부
- LIVE-P09: 신규 수신자·결제처 허용 목록과 경고 배지
- LIVE-P10: 견적형 금액을 승인 화면에 해석된 값으로 표시. `action_hash` 재승인은 코어에 이미 있음
- LIVE-P18: NI-ID 차분 속성 테스트(LLM 스텁 N개 × 같은 서명 IR → 같은 결정 트레이스)
- LIVE-P19: LLM 프로세스 OS 사용자 분리, 키·토큰 접근 불가 자동 테스트, signer peer-UID 검사
- LIVE-P20: 카나리 자격증명이 로그·LLM 문맥에 노출 0건인지 실제 커넥터로 확인
- LIVE-P21: 실제 메모리 커넥터에 출처 라벨 격리 적용
- LIVE-P22: 실제 브라우저·HTTP 커넥터의 직접 접근 차단 재검증
- LIVE-P23: LIVE `core/` 서브모듈 SHA·URL CI 단언, 실행 시 `core_commit` 봉투 필드
- 정적 검사(래퍼 타입·`mypy --strict`·import 계약·소스→싱크 0건), 레드팀 RT1–RT12 자동화, 서명 빈도·플랜 크기 상한
