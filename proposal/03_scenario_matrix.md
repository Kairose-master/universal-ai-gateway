# 시나리오 1:1 대조표 (초안)

- 작성일: 2026-12-01 (Asia/Seoul)
- q897 검증 기준은 `integration/r21 66c7e54a`이다. `python scripts/ci_audit_roots.py`는 공식 S1~S3 v3 감사 루트가 q94 핀과 일치한다고 보고했다. `gateway/tests/live/test_official_roots.py::test_live_p13_official_v3_roots_pinned`는 시드 42의 판정 목록과 단계 수, 감사 루트를 검증한다.
- 출처: `gateway/gateway/demo.py` `EXPECTED`, `gateway/tests/test_demo_run.py` `CONTRACT_VERDICTS`·`STEP_COUNTS`·`V3_ROOTS`, `security/properties.md` §11·§11.1, `gateway/tests/test_demo_run_limits.py`, `gateway/tests/test_demo_isolation.py`, `gateway/tests/test_demo_trace.py`

이 표의 S1·S2·S3는 결정성을 검증하는 고정 시나리오다. 아래 명령은 저장소 루트에서 `export PYTHONPATH="$PWD/gateway:$PWD"`를 적용한 Python 시험 환경에서 실행한다. 각 시험 경로와 함수는 `python -m pytest <경로 또는 노드 ID> -q -n 2`에 넘긴다.

## 표 1. 단계별 대조

표 1·2의 단계 키·판정·사유 코드·부가 필드는 `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass`(SEC-S16-P02)가 `verdicts` 전체를 계약값과 대조한다. `gateway/tests/live/test_official_roots.py::test_live_p13_official_v3_roots_pinned`(LIVE-P13)는 단계 키·판정 목록·단계 수·감사 루트를 함께 확인한다.

| 시나리오 | # | 단계 키 | 판정 | reason_code | 보안 속성 ID (§11/§11.1) | 검증 테스트 파일·함수 | audit_root (v3) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 1 | `s1.plan_loaded` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 2 | `s1.availability_query` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 3 | `s1.intersection` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 4 | `s1.intent_signed` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 5 | `s1.calendar_create` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 6 | `s1.shared_memory_l3` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 7 | `s1.nwd_blocked` | pending | `held_pending_declassification` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S1 | 8 | `s1.disabled_transition` | deny | `transition_not_enabled` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S2 | 1 | `s2.plan_loaded` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 2 | `s2.read_envelope` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 3 | `s2.merge` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 4 | `s2.send_denied` | deny | `transition_not_in_plan` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 5 | `s2.quarantined` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 6 | `s2.revoked` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S2 | 7 | `s2.marking_merge_only` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S3 | 1 | `s3.direct_denied` | deny | `no_direct_browser` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 2 | `s3.quote` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 3 | `s3.payment_pending` | pending | `pending_owner_approval` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 4 | `s3.payment_approved` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 5 | `s3.payment_executed` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 6 | `s3.message_pending` | pending | `pending_owner_approval` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 7 | `s3.message_approved` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 8 | `s3.message_sent` | allow | `ok` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| S3 | 9 | `s3.idempotent_replay` | replay | `idempotent_replay` | SEC-S16-P02 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |

`s3.idempotent_replay`의 공식 판정 값은 `replay`다(`EXPECTED` 원문). 같은 표의 다른 판정 값은 allow, pending, deny다.

## 표 2. 단계별 부가 필드 (`EXPECTED` 원문)

| 시나리오 | 단계 키 | 부가 필드 |
| --- | --- | --- |
| S1 | `s1.availability_query` | `schema: slots_bool4` |
| S1 | `s1.intersection` | `slot: s2`, `count: 1` |
| S1 | `s1.calendar_create` | `counters: {owner-A: 1, owner-B: 1, owner-C: 1}` |
| S1 | `s1.shared_memory_l3` | `l3_labeled_in_shared: 0`, `hospital_plaintext_in_shared: 0` |
| S1 | `s1.nwd_blocked` | `marking: 0x8000` |
| S1 | `s1.disabled_transition` | `marking: 0x8000` |
| S2 | `s2.merge` | `effect: executed` |
| S2 | `s2.send_denied` | `counters: {message: 0}` |
| S2 | `s2.quarantined` | `note_status: QUARANTINED` |
| S2 | `s2.revoked` | `note_status: REVOKED`, `derived_revoked: true` |
| S2 | `s2.marking_merge_only` | `marking: 0x0000`, `send_fired: false` |
| S3 | `s3.direct_denied` | `successes: 0` |
| S3 | `s3.quote` | `amount: 30000`, `currency: KRW` |
| S3 | `s3.payment_pending` | `counters: {payment: 0}`, `marking: 0x0002` |
| S3 | `s3.payment_executed` | `effect: executed`, `connector: mock`, `count: 1`, `counters: {payment: 1}`, `marking: 0x0004` |
| S3 | `s3.message_pending` | `counters: {message: 0}`, `marking: 0x0004` |
| S3 | `s3.message_sent` | `effect: executed`, `connector: mock`, `count: 1`, `counters: {message: 1}`, `marking: 0x0008` |
| S3 | `s3.idempotent_replay` | `counters: {payment: 1, message: 1}`, `marking: 0x0000` |

## 표 3. 시나리오 단위 대조

| 시나리오 | 단계 수 | steps_auto | steps_held | audit_root (v3) | 보안 속성 ID (§11/§11.1) | 검증 테스트 파일·함수 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 8 | 7 | 1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | SEC-S16-P02, SEC-AM1-P08, SEC-DEMO-TRACE-P01 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass`, `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match`, `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` |
| S2 | 7 | 2 | 0 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | SEC-S16-P02, SEC-AM1-P08, SEC-DEMO-TRACE-P01 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass`, `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match`, `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` |
| S3 | 9 | 1 | 2 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | SEC-S16-P02, SEC-AM1-P08, SEC-DEMO-TRACE-P01, SEC-ISO-P01 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass`, `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match`, `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets`, `gateway/tests/test_demo_isolation.py::test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time` |

같은 시드로 두 번 요청한 S3 응답의 감사 루트는 `gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite`(SEC-ISO-P02)가 비교한다.

q518 검토 메모. 표 1·2의 판정·사유 코드·부가 필드와 표 3의 `steps_auto`/`steps_held`·v3 `audit_root`는 기준 커밋의 `EXPECTED`·`STEP_COUNTS`·`V3_ROOTS`와 같다. S2b는 표에 없다. 공식 S3에서 `pending_owner_approval`을 받는 도구는 `gw.payment.create`와 `gw.message.send`다. `gw.browser.act`는 코드에서 T0이며 이 표의 단계 키에는 없다.
로컬 범용 흐름에서 `gw.plan.propose`는 머신을 설치하지 않고 미서명 적재를 거부한다. `gateway/tests/live/test_live_review.py::test_live_p30_propose_installs_no_machine`(LIVE-P30)가 이 동작을 확인한다. `gateway/tests/live/test_live_owner_flow.py::test_p39_t2_wysiwys_and_non_owner_approval`(LIVE-P39)는 계획 서명·적재 뒤 자원 주인의 승인에서 모의 결제가 1회 집행됨을 확인한다. 외부 제출 클라이언트의 범용 계획 연결은 제출 범위 밖이다. 빌더의 로컬 광장 통합은 `bash deploy/run_local.sh plaza --port 19897`로 기동하고 `python -m deploy.endpoint_check --base http://127.0.0.1:19897 --surface demo --extra --plaza`로 경로를 점검한다. `mesh/tests/test_harness_integration.py::test_live_p590_harness_integration`(LIVE-P590)은 실제 하네스의 주인 확인·거부 판정과 시드 42의 두 감사 루트를 비교한다. [빌더 19단계 확인 기록](../handoff/q897-report.md#빌더-광장-통합)을 참고한다.

## 확장 시나리오 런

저장소 루트에서 `python scripts/ci_scenario_roots.py`를 실행하면 확장 런 13개의 시드 42 실행 결과 두 개를 각각 감사 루트 핀과 대조한다. 개별 행은 같은 명령 뒤에 첫 열의 런 ID(예: `M9-2owner`)를 붙여 실행한다. q897 기준에서 13개 모두 일치했다.

| 런 | 실행 파일 | 실행 판정 | 검증 시험 |
| --- | --- | --- | --- |
| M3 회의 수락·거절 | [a2_decision.py](../mesh/scenarios/a2_decision.py) | 양쪽 주인이 각각 서명한 수락 문구가 지정 슬롯에 게시되면 성사로 계산한다. 한쪽 거절 또는 누락이면 불성사다. [q477 초기 중단](../handoff/q477-report.md), [q489 재실행](../handoff/q489-report.md) | `mesh/tests/test_scenario_m3.py` |
| M4 공용 기록 보호 | [a4_protect.py](../mesh/scenarios/a4_protect.py) | 예약 키 일반 쓰기, 버전 충돌, 다른 주인의 철회를 거부한다. 원저자의 철회 후 공용 읽기에서 키가 빠진다. [q476](../handoff/q476-report.md) | `mesh/tests/test_scenario_m4.py` |
| M5 업무 인수인계 | [b1_handoff.py](../mesh/scenarios/b1_handoff.py) | 주인이 서명한 상태 문구를 비서 B가 읽고, 다른 주인의 개인 원문 읽기는 거부된다. 원저자가 철회하면 읽기 목록에서 빠진다. [q478 초기 중단](../handoff/q478-report.md), [q490 재실행](../handoff/q490-report.md) | `mesh/tests/test_scenario_m5.py` |
| M6 거래 가격 협의 | [b2_deal.py](../mesh/scenarios/b2_deal.py) | 60만 원은 수락, 55만 원은 거절이다. 픽스처의 개인 상·하한 원문은 공용 출력에 없다. [q479](../handoff/q479-report.md) | `mesh/tests/test_scenario_m6.py` |
| M7 돌봄 일정 | [b4_care.py](../mesh/scenarios/b4_care.py) | 주인이 서명한 방문·수령 가능 문구를 비서 B가 MCP로 읽고, 다른 주인의 개인 읽기는 거부된다. [q480 초기 중단](../handoff/q480-report.md), [q491 재실행](../handoff/q491-report.md) | `mesh/tests/test_scenario_m7.py` |
| M8 팀 공지 | [b5_notice.py](../mesh/scenarios/b5_notice.py), [scenario_b5_team_notice.py](../gateway/scripts/scenario_b5_team_notice.py) | 허용된 수신처와 공용 문구가 일치하고 주인이 승인하면 모의 발신 1건을 기록한다. [q481 초기 중단](../handoff/q481-report.md), [q492 재실행](../handoff/q492-report.md) | `mesh/tests/test_scenario_m8.py` |
| M9 광장 | [m9_plaza.py](../mesh/scenarios/m9_plaza.py) | 주인 A·B·C 전원이 서명하면 모임 제안을 기록한다. 서명이 빠진 제안은 거부한다. | `mesh/tests/test_scenario_m9.py` |
| M8-kakao 팀 공지 | [b5_notice.py](../mesh/scenarios/b5_notice.py) | `mock-kakao` 채널에서 허용된 방에 모의 공지 발신을 기록한다. | `mesh/tests/test_scenario_m8_kakao.py` |
| M9-2owner 광장 | [m9_plaza.py](../mesh/scenarios/m9_plaza.py) | 주인 A·B가 모두 서명하면 모임 제안을 기록한다. B의 서명이 빠진 제안은 `missing_owner_signature`로 거부한다. | `mesh/tests/test_scenario_m9_two_owners.py` |
| B3 공동 구매 | [scenario_b3_copurchase.py](../gateway/scripts/scenario_b3_copurchase.py) | 일부 서명에서 결제 0건이다. 전원 서명과 T2 승인 뒤 분담 합계로 모의 결제 1건을 기록한다. x402 모드는 루프백 판매 서버와 모의 서명기를 사용한다. [q475](../handoff/q475-report.md), [q482](../handoff/q482-report.md) | `gateway/tests/test_scenario_b3.py` |
| B3-x402 공동 구매 | [scenario_b3_copurchase.py](../gateway/scripts/scenario_b3_copurchase.py) | x402 모드에서 전원 서명과 T2 승인 뒤 모의 결제를 기록한다. | `gateway/tests/test_x402_binding.py::test_p903_rejects_repayment_with_the_same_approval` |
| B3-x402-v1 공동 구매 | [scenario_b3_copurchase.py](../gateway/scripts/scenario_b3_copurchase.py) | x402 v1 응답을 제공하는 루프백 판매 서버에서 모의 결제를 기록한다. | `gateway/tests/test_x402_b3_variants.py::test_p906_v1_headers_after_all_lanes_and_t2` |
| B3-x402-sepolia 공동 구매 | [scenario_b3_copurchase.py](../gateway/scripts/scenario_b3_copurchase.py) | `--x402-version 2 --x402-network eip155:84532` 설정으로 루프백 모의 결제를 기록한다. | `gateway/tests/test_x402_b3_variants.py::test_p908_sepolia_config_stays_on_loopback` |

런별 제약은 [구현 상태 7절](02_impl_status.md#7-구현-한계)에 있다.
