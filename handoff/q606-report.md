보안 감사 대상

- `proposal/02_impl_status.md`는 순서 2, 3, 4, 5, 9, 10, 11, 12, 13, 15만 고쳤다. 감사자는 문장 끝의 근거 경로·확인 명령과, 280행에서 지운 `(운영 환경에서 확인)` 한 곳, 남긴 표시의 사유를 본다.
- `handoff/q606-report.md`는 기준 SHA, 행별 처리, 집계 전후, 시험 결과를 적는다.

기준 SHA `18bf70bc26e07624a5915b2942e4fc91f40e3593`는 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21` HEAD다. 동결일은 2026-12-09다. 근거 표는 q600 `6b62689`의 `handoff/proposal-marks-priority.md`다. 이 브랜치에는 그 파일이 없다. 표의 줄 번호는 이 작업 사본과 같다.

제품 코드 `gateway/gateway`, 시험, `security/properties.md`, `proposal/00_toc.md`, `proposal/03_scenario_matrix.md`는 그대로다. 속성 ID는 추가하지 않았다 (속성 ID 없음). M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로다. `mesh/rules` 파일을 더하지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다.

## 집계

`python3 scripts/proposal_marks.py --json`이다. 바뀐 값은 `proposal/02_impl_status.md`의 `(운영 환경에서 확인)` 하나다.

| 파일 | 표시 | 전 | 후 |
| --- | --- | ---: | ---: |
| proposal/02_impl_status.md | (제출 시 외부 근거 필요) | 15 | 15 |
| proposal/02_impl_status.md | (운영 환경에서 확인) | 33 | 32 |
| proposal/02_impl_status.md | (기록 시점 값, 날짜) | 55 | 55 |
| proposal/02_impl_status.md | [근거 필요] | 61 | 61 |
| proposal/00_toc.md | 네 종류 | 34 / 14 / 3 / 13 | 34 / 14 / 3 / 13 |
| proposal/01_problem.md | 네 종류 | 34 / 1 / 0 / 33 | 34 / 1 / 0 / 33 |
| proposal/03_scenario_matrix.md | 네 종류 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 |
| README.md | 네 종류 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

## 행별 처리

| 순서 | 위치 | 처리 |
| ---: | --- | --- |
| 2 | 246 | 표시 유지와 사유. 앞 문장에 근거와 확인 명령을 적었다. |
| 3 | 29 | 표시 유지와 사유. 미리보기 문장에 근거와 확인 명령을 적었다. |
| 4 | 280 | `(운영 환경에서 확인)` 표시 제거. `[근거 필요]` 표시 유지와 사유. |
| 5 | 117 | 표시 유지와 사유. 기동 거부 문장에 근거와 확인 명령을 적었다. |
| 9 | 238 | 표시 유지와 사유. 미도입 칸에 근거와 확인 명령을 적었다. |
| 10 | 273 | 표시 유지와 사유. 미구현 문장에 근거와 확인 명령을 적었다. |
| 11 | 276 | 표시 유지와 사유. 성사 기록 문장에 근거와 확인 명령을 적었다. |
| 12 | 277 | 표시 유지와 사유. 철회 문장과 공용 읽기 문장에 근거와 확인 명령을 적었다. |
| 13 | 278 | 표시 유지와 사유. M6·M7 문장에 근거와 확인 명령을 적었다. |
| 15 | 300 | 표시 유지와 사유. 이 줄은 바꾸지 않았다. |

순서 2. `test_live_p30_propose_installs_no_machine`이 통과했다. 시험은 `gw.plan.propose` 뒤에 `ir`와 `machine`이 비어 있는지를 보고, 이어진 미서명 `gw.plan.load`의 `reason_code`가 `ok`가 아니며 머신이 설치되지 않는지를 본다. `[근거 필요]`는 최종 제출본의 비서 연결 범위에 붙어 있다. 이 시험 파일에 그 범위가 없다.

순서 3. `test_live_p83_demo_approval_without_bundle_is_unchanged`가 통과했다. 이 시험은 `render_approval()`에 `S3 승인 대기`가 있는지를 본다. 같은 파일의 `test_live_p83_demo_approval_route_has_no_bundle_section`이 `DEMO_MODE=1`에서 `GET /demo/approval`을 연다. `gateway/gateway/api.py`는 `DEMO_MODE`가 `1`일 때 그 경로를 등록한다. `[근거 필요]`는 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건에 붙어 있다. q600 표의 외부 근거 절도 29행을 그 조건이 필요한 줄로 적는다. 시험 파일에 그 조건이 없다.

순서 4. `gateway/tests/test_demo_run.py`의 `CONTRACT_VERDICTS`에 판정, `pending_owner_approval`, `idempotent_replay`, `connector: mock`이 있다. 같은 파일에 OAuth, 수신 거부, 결제 장애, 캘린더 권한 문자열이 없다. `test_sec_s16_p02_official_scenarios_pass`와 `test_ten_runs_identical`이 기존 v3 루트로 통과했다. 이 범위 문장에서 `(운영 환경에서 확인)`을 지우고 근거 경로와 확인 명령을 적었다. `[근거 필요]`는 외부 운영과 주장의 전체 범위에 붙어 있다. 두 시험은 모의 공식 시나리오의 판정과 같은 시드 재현을 본다.

순서 5. `create_app`은 `DEMO_MODE`가 `1`일 때 `/demo/run`을 등록한다. `test_sec_c1_p04_missing_connection_token_refuses_startup`이 통과했다. 연결 토큰이 없으면 `create_app`이 `GATEWAY_CONNECTION_TOKEN is required`로 기동을 거부한다. 두 `(운영 환경에서 확인)`은 배포 설정 예정과 빌더 배포 인스턴스의 기동 값에 붙어 있다. `api.py`와 이 시험에 배포 인스턴스의 설정 기록이 없다.

순서 9. `gateway/gateway/memory_sqlite.py`는 `sqlite3`를 쓴다. `rg -n sqlite`가 그 파일에서 맞았다. `gateway/docs/deployment.md` 1.5절은 프로세스 하나와 SQLite 파일 하나를 적는다. 두 파일에 `postgres`와 `pgvector`가 없다. `[근거 필요]`는 비고의 도입 범위 실행 기록에 붙어 있다. 두 파일은 소스와 배포 문서이고 도입 실행 기록이 아니다.

순서 10. `docs/proposal-evidence-gaps.md` 7행과 1018행은 키 분실 복구, 가입, 초대, 외부 행동과 분리 메모리를 함께 여는 진입점을 코드 검색에서 찾지 못했다고 적는다. `gateway/adapters/mcp_tools.py`는 게이트웨이 도구를 `Gateway`에 연결한다. `mesh/mcp_adapter.py`는 메시 메모리 도구를 stdio MCP로 연다. 두 파일은 클라우드 비서의 자체 도구 직접 호출이 이 데모의 통제 범위 밖이라는 문장을 적지 않는다. 같은 분류표 1019행은 비서 자체 도구의 차단 범위를 클라이언트 운영 설정에서 확인한다고 적는다. 세 파일의 `test -f`는 통과했다. `[근거 필요]`는 외부 운영과 주장의 전체 범위에 붙어 있어 남겼다.

순서 11. `handoff/q489-report.md`는 `meeting_outcome`이 슬롯 주인의 수락 문구와 `declassified_by`를 보고, 노드의 승인 검사가 제안에 적힌 `owner`의 승인 키를 본다고 적는다. 같은 보고서는 `checks.outcome`이 런에 남는다고 적는다. `mesh/tests/test_scenario_m3.py`는 `outcome`이 `성사`인지를 본다. 두 파일의 `test -f`는 통과했다. 성사 기록 문장에 근거와 확인 명령을 적었다. `지도 회의 띠는 M1의 응답 키를 사용한다`는 두 파일에 없다. q489 62행은 `memory_map.js`가 `meeting-proposal`과 `reply-tue-1500`을 본다고 적는다. 같은 줄의 M5 문장과 `[근거 필요]`의 전체 범위는 이 두 파일로 닫히지 않는다.

순서 12. `mesh/scenarios/a4_protect.py`의 철회는 `POST /v1/shared/commit`이다. `handoff/q476-report.md`는 게이트웨이 철회 경로를 추가하지 않았다고 적고, 6단계를 공용 읽기로 적는다. `mesh/scenarios/b1_handoff.py`는 철회 뒤 공용 읽기에서 인계 키가 빠지는지를 본다. `mesh/tests/test_scenario_m4.py`는 `read_omits_key`와 빈 `step6_shared_keys`를 본다. 네 파일의 `test -f`는 통과했다. 지도 픽스처가 철회 전 게시를 보존한다는 문장, 지도의 일반 안내 문구, `[근거 필요]`의 전체 범위는 이 네 파일로 닫히지 않는다.

순서 13. `test_live_p213_closed_offer_table_quota_and_proposal_hash`가 통과했다. 공용 문구는 `제시안 {금액}원 수락 가능`과 `제시안 {금액}원 거부`이고, 하한 580000은 `offer-60`을 받아들이고 `offer-55`를 거절한다. 문구 묶음에 하한 문자열이 없다. `test_live_p250_p254_closed_table_and_judge`가 통과했다. 화요일 busy 일정은 `visit-tue`를 거짓으로 만들고, 공용 문구는 `화요일 방문 가능`과 `화요일 방문 불가`다. 시험의 busy 본문은 `b4_care.HOSPITAL`이다. 같은 줄의 재기동 뒤 슬롯 판정 유지 문장과 `[근거 필요]`의 전체 범위는 이 두 시험이 닫지 않는다. `test_live_p213`은 프로세스 안의 `reset_quota`를 본다.

순서 15. `handoff/proposal-run-check.md` 1047행은 같은 문장에 대해 상태 분류와 제출 방침을 최종 제출 범위에서 확인해야 한다고 적는다. 그 파일은 0.1절 규칙을 확정한 문장을 이 줄의 근거로 두지 않는다. `test -f handoff/proposal-run-check.md`는 통과했다. 표시를 남기고 이 줄은 바꾸지 않았다.

## 시험

저장소 루트에서 다음을 실행했다. 종료 코드는 0이다.

- `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest`에 `-q -n 4`를 붙여 `test_live_p30_propose_installs_no_machine`, `test_live_p83_demo_approval_without_bundle_is_unchanged`, `test_sec_s16_p02_official_scenarios_pass`, `test_ten_runs_identical`, `test_sec_c1_p04_missing_connection_token_refuses_startup`을 실행했다. 9개가 통과했다.
- `DEMO_MODE=1 PYTHONPATH="$PWD/gateway:$PWD"`로 `test_live_p213_closed_offer_table_quota_and_proposal_hash`와 `test_live_p250_p254_closed_table_and_judge`를 실행했다. 2개가 통과했다.
- `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_doc_roots_are_pinned.py`를 `-q -n 4`로 실행했다. 118개가 통과했다.
- 새 시험은 두지 않았다. 공식 시나리오의 같은 시드 재현은 기존 `test_ten_runs_identical` 하나다.
- `scripts/ci_gate.sh --only pytest` 전체는 실행하지 않았다. 변경은 기획서 문장이고, 기획서의 해시와 속성 ID를 읽는 시험은 위에서 통과했다.

## 커밋

브랜치는 `q606-proposal-02-marks`다. push하지 않았다.

- `accf6e6` 보고서 초안
- `b72b5ec` 기획서 02의 근거 표시에 확인 명령을 붙인다
- 보고서 본문 커밋 SHA는 커밋 뒤 이 줄 아래에 적는다.
- 보고서 커밋: `1541b4e`
