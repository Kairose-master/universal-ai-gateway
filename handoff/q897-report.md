보안 감사 대상

- `proposal/03_scenario_matrix.md`의 미연결 주장 세 행과 실행 근거
- `gateway/tests/test_scenario_matrix_refs.py`의 시험·스크립트 경로 검사
- `security/properties.md`의 LIVE-P742 정의와 `handoff/freeze-status-r22.md` 31행
- `handoff/q897-report.md`의 명령, 관측 결과, 변경 커밋

목표는 심사자가 시나리오 표의 각 주장을 실행 근거와 시험으로 확인할 수 있게 하는 것이다. 감사자는 분류표의 원래 주장, 실제 출력과 수정 문장, 시드 고정 재현성, 기존 감사 루트 및 공식 핀 유지 여부를 확인한다.

작업 시작 시 `wt-r21`의 HEAD는 `4588e52283df828e9211c301f78fbc6e98170954`이고, `integration/r21` 기준은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다.

초안 커밋은 `a349e81a51c35bf92f47fee5f9ad4cebb4a43a49`이다.

## 근거 없음 분류

원래 점검표 행 번호는 [q529 분류표](../docs/proposal-evidence-gaps.md#L390)의 번호다. 현행 [실행 점검표](proposal-run-check.md#L1065)의 같은 세 항목은 q518 수정 문구를 인용한다.

| 시나리오 표 행 | 원점검표 / 현행 점검표 | 원래 주장 | q529 분류 |
| --- | --- | --- | --- |
| 4 | 1052 / 1065 | 기준 커밋은 2026-12-02에 확인한 `c670abbee`다. | 과거 환경 |
| 11 | 1053 / 1066 | 단계 키를 직접 단언하는 시험은 `tests/test_demo_run.py` 하나다. | 서술만 |
| 76 | 1054 / 1067 | 범용 흐름은 S1~S3 표 밖의 제출 전 구현 예정 항목이고 공식 단계·해시·시험 ID에 영향이 없다. | 서술만 |

## 세 행의 실행 결과

저장소 루트에서 `export PY=/home/box/gate-venv-t/bin/python PYTHONPATH="$PWD/gateway:$PWD"`를 적용했다. 실행 자료와 pytest 작업 디렉터리는 q897 전용 임시 디렉터리에 뒀다.

| 표 행 | 실행 명령 | 관측과 문구 처리 |
| --- | --- | --- |
| 4 | `git show -s --format='%h %cs %s' c670abbee 9994572`, `"$PY" scripts/ci_audit_roots.py`, `"$PY" -m pytest gateway/tests/live/test_official_roots.py -q -n 2` | 기존 커밋 날짜는 각각 12월 2일과 4일이다. q897 기준 실행은 `ROOTS 3/3 match`를 출력했다. S1·S2·S3의 자동/대기 수는 각각 7/1·2/0·1/2다. 현행 기준 SHA와 실행 명령, 공식 핀 시험을 연결했다. |
| 11 | `"$PY" -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass gateway/tests/live/test_official_roots.py -q -n 2` | 공식 단계·판정·부가 필드 계약과 별도 시험의 판정 목록·단계 수·루트 비교가 통과했다. 두 시험의 검증 범위를 적었다. |
| 76 | `"$PY" -m pytest gateway/tests/live/test_live_review.py::test_live_p30_propose_installs_no_machine gateway/tests/live/test_live_owner_flow.py::test_p39_t2_wysiwys_and_non_owner_approval -q -n 2` | 제안 후 머신 미설치, 미서명 적재 거부, 자원 주인의 승인 후 모의 결제 1회를 확인했다. 로컬 범용 흐름에 시험을 연결하고 외부 제출 클라이언트 연결을 제출 범위 밖으로 표시했다. |

명령 표의 pytest 대상은 공식 응답 제한·공개 트레이스·격리 및 승인 화면 시험과 함께 -n 2로 실행했다. 15개가 통과했다. 73행의 S3 격리 시험도 이 실행에 포함했다.

## 시나리오 전수와 회귀 확인

- `"$PY" scripts/ci_scenario_roots.py`는 M3·M4·M5·M6·M7·M8·M9·M8-kakao·M9-2owner·B3·B3-x402·B3-x402-v1·B3-x402-sepolia 각각에 대해 `감사 루트 일치`를 출력했다. 각 런은 시드 42에서 두 결과와 핀을 대조했다. 표의 확장 런 13행에 같은 실행 명령과 행별 시험 경로를 연결했다.
- `"$PY" -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 2`는 1개 통과했다. 시드 42의 M1 18단계 감사 루트는 기존 핀과 일치했다.
- 확장 런 판정 시험은 `mesh/tests/test_scenario_m{3,4,5,6,7,8,9}.py`, `mesh/tests/test_scenario_m8_kakao.py`, `mesh/tests/test_scenario_m9_two_owners.py`, B3의 `test_p300_partial_release_is_unsigned_and_unpaid`·`test_p301_full_signature_pays_the_share_total_once`, x402의 `test_p906_v1_headers_after_all_lanes_and_t2`·`test_p908_sepolia_config_stays_on_loopback`을 실행했다. 실제 하네스 통합 시험과 로컬 도구 호출의 행위자별 멱등성 시험을 함께 -n 0으로 실행해 24개가 통과했다.
- `"$PY" -m pytest gateway/tests/test_scenario_matrix_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_x402_binding.py::test_p903_rejects_repayment_with_the_same_approval -q -n 2`는 119개가 통과했다. LIVE-P742는 경로가 빠지면 시나리오 표의 줄 번호와 경로를 출력한다. 새 실행 재현성 시험은 추가하지 않았다.

## 빌더 광장 통합

루프백 `127.0.0.1:19897`에서 `setsid bash deploy/run_local.sh plaza --port 19897`로 기동했다. 실행 스크립트에 전달한 `PYTHON`은 위의 `PY`와 같다. `"$PY" -m deploy.endpoint_check --base http://127.0.0.1:19897 --surface demo --extra --plaza`는 18개 모두 통과했다. 정적 HTML·JS·CSS의 HTTP 응답은 저장소 파일과 바이트까지 일치했다.

같은 서버에 `mesh/tests/test_harness_integration.py`의 `exercise_plaza`를 실제 HTTP 요청 함수로 호출했다. 요청 함수는 응답 200과 개인 원문 0건을 확인했다. 기존 SDK 연결·주인 확인을 거쳐 19단계가 끝났다. 다른 주인의 확인은 상태를 바꾸지 않았다. 단계 15는 `missing_owner_signature`, 17·18은 `no_write_down`, 19는 `not_owner`로 각각 403 판정을 기록했다. 감사 응답은 `ok=true`, 노드 루트 5개, 교차 연결 17개, 감사 55행이었다. 실행 후 `reset_plaza`로 초기 상태와 빈 감사 목록을 확인했다.

`"$PY" -m pytest mesh/tests/test_harness_integration.py::test_live_p590_harness_integration -q -n 0`은 실제 `handle`과 `RunStore`로 시드 42의 두 실행을 비교한다. 위 24개 시험 묶음에서 응답과 노드별 감사 루트가 일치했다.

데모 종료 후 `BUILDER_PORT=19897 BUILDER_SURFACE=mcp setsid bash deploy/run_local.sh`로 같은 포트에 MCP 표면을 기동했다. 광장 화면·정적 파일·상태·연결·진행·확인·감사·초기화의 아홉 HTTP 요청은 모두 404와 `not_found`였다. 두 빌더는 각각 해당 프로세스 그룹에 종료 신호를 보내고 기동 PID를 회수했다. 기존 시험과 스크립트의 내부 노드는 자체 루프백 포트 할당과 정리 절차를 사용했다. `ps -eo pid,ppid,args | grep mesh.node`에서 q897 임시 디렉터리에 속한 노드는 0개였고 q897 임시 디렉터리를 지웠다.

대상 실행에서 계약 모듈 결함은 관측되지 않았다. 전체 게이트는 통합 담당 범위다. 수정은 문서와 경로 검사 시험에 한정되어 변이 검사는 필요 없다.

## 변경 커밋

| SHA | 변경 |
| --- | --- |
| `a349e81a51c35bf92f47fee5f9ad4cebb4a43a49` | 보고서 초안 |
| `31694b0980bbf9f9e3a6ec703fa542734cf9a549` | 근거 없음 세 행 분류 |
| `8defad1b995c8a75bf2e77f74c6853a86a885f75` | 공식 시나리오와 로컬 범용 흐름 |
| `bd7b6196d2c39b691b804c70fd98129ef8e03c84` | 확장 런 13행의 실행과 시험 경로 |
| `48a05d41d3621f25dd443eb427a68959c767f300` | LIVE-P742 정의와 시험 |
| `cbf29a6d81c858a890947d99f996bcaa97f22a56` | 빌더 광장 및 x402 실행 근거 |
| `240e373dcb8decdd475dfc5acc9e8161cd59b28e` | 동결 점검표 31행 |
| `9c71412aea1016d16adf01ea4bfff2e159bc12ab` | 실행 결과 및 감사 확인 보고서 |
