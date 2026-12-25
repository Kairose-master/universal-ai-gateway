# 기획서 근거 표시 정리 우선순위

작업 시작 시 `integration/r21` HEAD는 `58ea131cbb3d9dc979042f99842c1c06ccfb85b8`이다. `feat/r21-multihost`도 같은 SHA이고, `07ce750`은 그 조상이다. 동결일은 2026-12-09다. 집계는 이 작업 사본에서 `python3 scripts/proposal_marks.py`와 `python3 scripts/proposal_marks.py --json`으로 했다. `proposal/*.md`와 `README.md`는 수정하지 않았다.

## 파일별 개수

| 파일 | (제출 시 외부 근거 필요) | (운영 환경에서 확인) | (기록 시점 값, 날짜) | [근거 필요] |
| --- | ---: | ---: | ---: | ---: |
| README.md | 0 | 0 | 0 | 0 |
| proposal/00_toc.md | 34 | 14 | 3 | 13 |
| proposal/01_problem.md | 34 | 1 | 0 | 33 |
| proposal/02_impl_status.md | 15 | 33 | 55 | 61 |
| proposal/03_scenario_matrix.md | 0 | 0 | 0 | 1 |
| 합계 | 83 | 48 | 58 | 108 |

`--json` 출력이다.

```json
{
  "README.md": {
    "(제출 시 외부 근거 필요)": 0,
    "(운영 환경에서 확인)": 0,
    "(기록 시점 값, 날짜)": 0,
    "[근거 필요]": 0
  },
  "proposal/00_toc.md": {
    "(제출 시 외부 근거 필요)": 34,
    "(운영 환경에서 확인)": 14,
    "(기록 시점 값, 날짜)": 3,
    "[근거 필요]": 13
  },
  "proposal/01_problem.md": {
    "(제출 시 외부 근거 필요)": 34,
    "(운영 환경에서 확인)": 1,
    "(기록 시점 값, 날짜)": 0,
    "[근거 필요]": 33
  },
  "proposal/02_impl_status.md": {
    "(제출 시 외부 근거 필요)": 15,
    "(운영 환경에서 확인)": 33,
    "(기록 시점 값, 날짜)": 55,
    "[근거 필요]": 61
  },
  "proposal/03_scenario_matrix.md": {
    "(제출 시 외부 근거 필요)": 0,
    "(운영 환경에서 확인)": 0,
    "(기록 시점 값, 날짜)": 0,
    "[근거 필요]": 1
  }
}
```

## 정리 순서

동결 전에 근거를 붙이는 순서는 아래 표의 순서 열이다.

1. 저장소 시험이 문장의 판정, 승인, 기동 거부를 검사하는 문장.
2. 시나리오 소스, 규칙 파일, 작업 보고서가 문장의 동작 범위를 가리키는 문장.
3. 증거 로그, 미디어, 스모크 스크립트, 기록 파일이 문장과 같은 경로에 있는 문장.

공식 시나리오의 같은 시드 재현 확인 명령은 `gateway/tests/test_demo_run.py::test_ten_runs_identical` 하나다. 표의 4행 명령에 그 시험이 들어 있다.

확인 명령의 현재 디렉터리는 저장소 루트다. 2026-12-04에 이 작업 사본에서 표의 근거 경로를 `test -e`로 확인했다. 경로는 모두 있었다.

## 로컬 근거 후보

| 순서 | 위치 | 표시 | 문장 | 붙일 근거 경로 | 확인 명령 |
| ---: | --- | --- | --- | --- | --- |
| 1 | proposal/03_scenario_matrix.md:76 | [근거 필요] | `gateway/tests/live/test_live_review.py`(LIVE-P30)는 `gw.plan.propose`가 머신을 설치하지 않고 미서명 적재를 거부하는지 검증한다. [근거 필요] 최종 제출본의 범용 흐름은 빌더 환경에서 연결 범위를 확인해야 한다. | `gateway/tests/live/test_live_review.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/live/test_live_review.py::test_live_p30_propose_installs_no_machine -q -n 4` |
| 2 | proposal/02_impl_status.md:246 | [근거 필요] | `gateway/tests/live/test_live_review.py`(LIVE-P30)는 `gw.plan.propose`가 머신을 설치하지 않고 미서명 적재를 거부하는지 검증한다. [근거 필요] 최종 제출본에 포함할 비서 연결 범위를 확인해야 한다. | `gateway/tests/live/test_live_review.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/live/test_live_review.py::test_live_p30_propose_installs_no_machine -q -n 4` |
| 3 | proposal/02_impl_status.md:29 | [근거 필요] | `DEMO_MODE=1`에서 `GET /demo/approval`은 S3 승인 대기 미리보기를 제공한다(`gateway/tests/test_demo_bundle_approval_view.py`, LIVE-P83). [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다. | `gateway/tests/test_demo_bundle_approval_view.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_bundle_approval_view.py::test_live_p83_demo_approval_without_bundle_is_unchanged -q -n 4` |
| 4 | proposal/02_impl_status.md:280 | (운영 환경에서 확인), [근거 필요] | 공식 시나리오의 모의 커넥터 검증 범위는 판정, 승인, 멱등 재전송이다 (`gateway/tests/test_demo_run.py`). 실제 결제 장애, 수신 거부, OAuth 만료, 캘린더 권한은 검증 범위 밖이다 (운영 환경에서 확인). | `gateway/tests/test_demo_run.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass gateway/tests/test_demo_run.py::test_ten_runs_identical -q -n 4` |
| 5 | proposal/02_impl_status.md:117 | (운영 환경에서 확인) | 배포 설정 예정 (운영 환경에서 확인). 코드는 `DEMO_MODE=1`일 때 경로를 연다 (`gateway/gateway/api.py`). 기동 거부 근거: `tests/test_c1_properties.py`의 `test_sec_c1_p04_missing_connection_token_refuses_startup` | `gateway/gateway/api.py`<br>`gateway/tests/test_c1_properties.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_c1_properties.py::test_sec_c1_p04_missing_connection_token_refuses_startup -q -n 4` |
| 6 | proposal/00_toc.md:51 | [근거 필요], (운영 환경에서 확인) | 실사용 가치·기획-실행 일치 절의 범용 흐름 본문은 구현 확인 뒤에 채운다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`). [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인). | `gateway/adapters/mcp_tools.py`<br>`gateway/tests/live/test_live_owner_flow.py` | `test -f gateway/adapters/mcp_tools.py && DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/live/test_live_owner_flow.py::test_live_p02_owner_views_follow_flow -q -n 4` |
| 7 | proposal/00_toc.md:133 | (운영 환경에서 확인) | Kairose-LIVE는 대회 이후 실제 외부 서비스에 연결하기 위한 계획이며, 별도 비공개 저장소에서 다룬다 (운영 환경에서 확인). 제출본의 범용 흐름(계획이 제안되고 주인이 승인·서명한 뒤 게이트웨이가 실행하는 경로)과 범위를 나눈다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`). | `gateway/adapters/mcp_tools.py`<br>`gateway/tests/live/test_live_owner_flow.py` | `test -f gateway/adapters/mcp_tools.py && test -f gateway/tests/live/test_live_owner_flow.py` |
| 8 | proposal/00_toc.md:73 | (운영 환경에서 확인), [근거 필요] | 배포 전제는 게이트웨이 인스턴스 1개와 SQLite 파일 1개다(`plan.md` 18절, `gateway/docs/deployment.md`). 빌더 배포 인스턴스에서 심사용 경로를 켜 두는 것은 배포 설정 예정이다 (운영 환경에서 확인). 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다. | `plan.md`<br>`gateway/docs/deployment.md`<br>`gateway/docs/evidence/docker-check.log` | `test -f plan.md && test -f gateway/docs/deployment.md && test -f gateway/docs/evidence/docker-check.log && rg -n "GATEWAY_SQLITE_PATH" gateway/docs/deployment.md` |
| 9 | proposal/02_impl_status.md:238 | [근거 필요] | 미도입 (`gateway/gateway/memory_sqlite.py`, `gateway/docs/deployment.md`). [근거 필요] 배포·운영 또는 설계 항목의 실제 도입 범위를 입증할 실행 기록이 필요하다. | `gateway/gateway/memory_sqlite.py`<br>`gateway/docs/deployment.md` | `test -f gateway/gateway/memory_sqlite.py && test -f gateway/docs/deployment.md && rg -n "sqlite" gateway/gateway/memory_sqlite.py` |
| 10 | proposal/02_impl_status.md:273 | [근거 필요] | 키 분실 복구, 가입, 초대, 외부 행동과 분리 메모리의 출입구 통합(C1)은 미구현이다 (`docs/proposal-evidence-gaps.md`). 클라우드 비서가 자체 도구로 직접 호출하는 경로는 이 데모의 통제 범위 밖이다 (`gateway/adapters/mcp_tools.py`, `mesh/mcp_adapter.py`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다. | `docs/proposal-evidence-gaps.md`<br>`gateway/adapters/mcp_tools.py`<br>`mesh/mcp_adapter.py` | `test -f docs/proposal-evidence-gaps.md && test -f gateway/adapters/mcp_tools.py && test -f mesh/mcp_adapter.py` |
| 11 | proposal/02_impl_status.md:276 | [근거 필요] | M3의 슬롯별 주인 검사는 시나리오의 성사 계산에 적용된다. 노드의 승인 검사는 제안에 기록된 주인의 서명을 확인한다. M3의 성사 여부는 런 결과에 기록하며, 지도 회의 띠는 M1의 응답 키를 사용한다 (`handoff/q489-report.md`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다. | `handoff/q489-report.md`<br>`mesh/tests/test_scenario_m3.py` | `test -f handoff/q489-report.md && test -f mesh/tests/test_scenario_m3.py` |
| 12 | proposal/02_impl_status.md:277 | [근거 필요] | M4의 철회는 공용 커밋으로 시연하며 전용 게이트웨이 철회 경로는 없다 (`mesh/scenarios/a4_protect.py`, `handoff/q476-report.md`). 철회 후 조회 상태는 런의 공용 읽기 결과로 확인한다 (`mesh/scenarios/a4_protect.py`, `mesh/scenarios/b1_handoff.py`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다. | `mesh/scenarios/a4_protect.py`<br>`mesh/scenarios/b1_handoff.py`<br>`handoff/q476-report.md`<br>`mesh/tests/test_scenario_m4.py` | `test -f mesh/scenarios/a4_protect.py && test -f mesh/scenarios/b1_handoff.py && test -f handoff/q476-report.md && test -f mesh/tests/test_scenario_m4.py` |
| 13 | proposal/02_impl_status.md:278 | [근거 필요] | M6에서 공용 수락·거절 문구를 조합하면 개인 가격 하한의 범위를 좁힐 수 있다 (`mesh/rules/deal_offer.py`). M7의 방문 가능 요일 공개는 건강 정보를 간접적으로 드러낼 수 있다 (`mesh/rules/care_status.py`). [근거 필요] 현 기준의 시험으로 외부 운영 또는 주장의 전체 범위를 확인하지 못했다. | `mesh/rules/deal_offer.py`<br>`mesh/rules/care_status.py` | `DEMO_MODE=1 PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m6.py::test_live_p213_closed_offer_table_quota_and_proposal_hash mesh/tests/test_scenario_m7.py::test_live_p250_p254_closed_table_and_judge -q -n 4` |
| 14 | proposal/02_impl_status.md:284 | (기록 시점 값, 2026-12-04), [근거 필요] | 대조 기준: 기획서 시나리오 표의 id S1/S2/S3와 `steps_auto`/`steps_held`, 주요 사유 코드 (`qa/video-storyboard.md`, `proposal/03_scenario_matrix.md`). 스토리보드 파일은 이 작업에서 수정하지 않았다 (기록 시점 값, 2026-12-04). | `qa/video-storyboard.md`<br>`proposal/03_scenario_matrix.md` | `test -f qa/video-storyboard.md && test -f proposal/03_scenario_matrix.md && rg -n "steps_auto" qa/video-storyboard.md proposal/03_scenario_matrix.md` |
| 15 | proposal/02_impl_status.md:300 | [근거 필요] | ‘구현 확인’은 0.1절의 이번 실행 근거가 있는 항목에만 붙인다 (`handoff/proposal-run-check.md`). [근거 필요] 문서의 상태 분류 또는 제출 방침은 최종 제출 범위에서 확인해야 한다. | `handoff/proposal-run-check.md` | `test -f handoff/proposal-run-check.md` |
| 16 | proposal/02_impl_status.md:7 | (기록 시점 값, 2026-12-01) | 확장 기능의 판정은 작업 보고서와 기준 트리에 있는 실행 파일을 근거로 삼는다 (`handoff/proposal-run-check.md`). 아래 이력에는 당시 실행 결과를 보존한다 (기록 시점 값, 2026-12-01). | `handoff/proposal-run-check.md` | `test -f handoff/proposal-run-check.md` |
| 17 | proposal/02_impl_status.md:79 | (기록 시점 값, 2026-12-01) | `tests/test_cedar_properties.py` 15개 통과. 파일 수는 이번 수집값 (기록 시점 값, 2026-12-01). | `gateway/tests/test_cedar_properties.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_cedar_properties.py -q -n 4` |
| 18 | proposal/02_impl_status.md:229 | (기록 시점 값, 2026-12-01), [근거 필요] | `tests/test_cedar_properties.py`·`scripts/eval_cedar.py`가 사용. [근거 필요] 참고 저장소의 원본, 라이선스 또는 실제 코드 이식 범위를 확인해야 한다. | `gateway/tests/test_cedar_properties.py`<br>`gateway/scripts/eval_cedar.py` | `test -f gateway/tests/test_cedar_properties.py && test -f gateway/scripts/eval_cedar.py` |
| 19 | proposal/02_impl_status.md:44 | (기록 시점 값, 2026-12-01) | `pytest tests/test_demo_isolation.py tests/test_demo_mode.py tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected tests/test_demo_run.py::test_official_scenarios_pass tests/test_c1_properties.py::test_sec_c1_p04_missing_connection_token_refuses_startup`. 10 passed. (기록 시점 값, 2026-12-01) | `gateway/tests/test_demo_isolation.py`<br>`gateway/tests/test_demo_mode.py`<br>`gateway/tests/test_mcp_properties.py`<br>`gateway/tests/test_c1_properties.py`<br>`gateway/tests/test_demo_run.py` | `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_isolation.py gateway/tests/test_demo_mode.py gateway/tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass gateway/tests/test_c1_properties.py::test_sec_c1_p04_missing_connection_token_refuses_startup -q -n 4` |
| 20 | proposal/02_impl_status.md:49 | (기록 시점 값, 2026-12-01) | 종료 코드 0. 로컬 Streamable HTTP 스모크 통과(S1·S2·S3 관측 가능 판정이 공식 기대와 같음). 도구 목록 13개. 토큰 값은 기록하지 않음 (기록 시점 값, 2026-12-01) | `gateway/scripts/mcp_http_smoke.py` | `test -f gateway/scripts/mcp_http_smoke.py` |
| 21 | proposal/02_impl_status.md:58 | (기록 시점 값, 2026-12-01) | `gateway/docs/evidence/docker-check.log` 열람(값 인용 없음). S1·S2·S3 seed 42가 v3 해시와 `steps_*`로 `pass: true`. (기록 시점 값, 2026-12-01) | `gateway/docs/evidence/docker-check.log` | `rg -n "POST /demo/run S1 seed=42" gateway/docs/evidence/docker-check.log` |
| 22 | proposal/00_toc.md:121 | (기록 시점 값, 2026-12-01) | 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다 (기록 시점 값, 2026-12-01). | `gateway/docs/evidence/docker-check.log` | `test -f gateway/docs/evidence/docker-check.log` |
| 23 | proposal/02_impl_status.md:62 | (기록 시점 값, 2026-12-01) | 제출 저장소 트리에서 `media/intro/intro.mp4`, `media/ir/kairose-ir-deck.pptx` 존재 확인. 영상·IR 덱은 기준 커밋에 있음. (기록 시점 값, 2026-12-01) | `media/intro/intro.mp4`<br>`media/ir/kairose-ir-deck.pptx` | `test -f media/intro/intro.mp4 && test -f media/ir/kairose-ir-deck.pptx` |
| 24 | proposal/02_impl_status.md:70 | (기록 시점 값, 2026-12-01) | 영상 `media/intro/intro.mp4`, IR 덱 `media/ir/kairose-ir-deck.pptx`가 저장소에 있음 (기록 시점 값, 2026-12-01). | `media/intro/intro.mp4`<br>`media/ir/kairose-ir-deck.pptx` | `test -f media/intro/intro.mp4 && test -f media/ir/kairose-ir-deck.pptx` |
| 25 | proposal/01_problem.md:37 | (제출 시 외부 근거 필요) | A의 캘린더에는 오후에 「병원 예약」이 있다 (`gateway/docs/contract.md`의 S1 픽스처). 이 일정의 원문은 기밀 등급 `L3_PRIVATE`(L3, 개인 기밀)이다 (`gateway/docs/contract.md`의 S1 픽스처). | `gateway/docs/contract.md`<br>`gateway/fixtures/ir/s1-meeting.json` | `test -f gateway/fixtures/ir/s1-meeting.json && rg -n "병원 예약" gateway/docs/contract.md` |
| 26 | proposal/01_problem.md:49 | (제출 시 외부 근거 필요) | 같은 요청이 네트워크에서 한 번 더 전달되면 결제가 반복될 수도 있다 (`gateway/docs/contract.md`의 S3 멱등 계약). | `gateway/docs/contract.md` | `rg -n "idempotent_replay" gateway/docs/contract.md` |
| 27 | proposal/00_toc.md:91 | (제출 시 외부 근거 필요) | 공식 `/demo/run`은 `gateway/fixtures/ir/`의 고정 IR을 사용한다. [근거 필요] HQ AI가 이 픽스처를 제안했다는 생성 기록이 필요하다 (제출 시 외부 근거 필요). | `gateway/fixtures/ir/s1-meeting.json`<br>`gateway/fixtures/ir/s2-document.json`<br>`gateway/fixtures/ir/s3-payment.json`<br>`gateway/gateway/demo.py` | `test -f gateway/fixtures/ir/s1-meeting.json && test -f gateway/fixtures/ir/s2-document.json && test -f gateway/fixtures/ir/s3-payment.json && rg -n "ir/s1-meeting.json" gateway/gateway/demo.py` |
| 28 | proposal/02_impl_status.md:174 | (제출 시 외부 근거 필요) | `/demo/run`은 사전 검증된 IR JSON만 사용 (`gateway/gateway/demo.py`). 선택 · 미착수 (제출 시 외부 근거 필요). | `gateway/gateway/demo.py` | `rg -n "s1-meeting.json" gateway/gateway/demo.py` |

표는 28행이다.

`proposal/02_impl_status.md` 44행의 `test_official_scenarios_pass`는 현재 트리에 없다. 현재 대응 시험은 `gateway/tests/test_demo_run.py`의 `test_sec_s16_p02_official_scenarios_pass`다. 19행 확인 명령은 그 시험 이름을 쓴다.

`gateway/docs/evidence/docker-check.log`에는 S1·S2·S3 seed 42의 `pass=True`와 `audit_root`가 있다. 58행과 90행에 적힌 커밋 `800139d1fa766af2283d5049430f0a1c37a7e066`과 시각 19:00:16은 이 파일에 없다. 파일 첫 기록은 `2026-12-01T11:07:23Z`, 커밋 `bb5a42f16a734ec1c9b1605c0458058000d8513d`다.

`qa/preview/approval.png`는 62행·70행에 있으나 이 작업 사본에는 없다. 그 행의 로컬 근거는 `media/intro/intro.mp4`와 `media/ir/kairose-ir-deck.pptx`다.

이 작업 사본에 없는 경로는 `vape-demo-readonly/`, `Baton-readonly/`, `BlockFlow-readonly/`, 저장소 루트 `.venv`다. `proposal/02_impl_status.md` 204행·227행·250행·251행·252행이 그 클론 경로를 가리킨다. 229행의 cedarpy 라이선스 경로는 저장소 `.venv`를 가리키며 이 작업 사본에 그 디렉터리가 없다. 18행 근거는 저장소 안의 시험과 `gateway/scripts/eval_cedar.py`다.

25행부터 28행은 `(제출 시 외부 근거 필요)`와 저장소 경로가 같은 줄에 있다. 외부 자료는 다음 절에 있다. 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건이 필요한 줄은 `proposal/00_toc.md:51`, `proposal/02_impl_status.md:29`, `proposal/02_impl_status.md:306`이다.

## 제출 시 외부 근거

`(제출 시 외부 근거 필요)`는 57행, 83회다. 필요한 외부 자료는 종류마다 한 줄이다.

| 종류 | 필요한 외부 자료 |
| --- | --- |
| 공식 양식 | 로그인 후 공모전 전용 페이지 공지의 기획서 PDF 양식, 절 순서, 분량, 표 형식. |
| 공식 페이지 원문 | arena 전용 페이지와 대회 소개·규칙 페이지에 있는 양식 안내 문장. |
| 공식 배점 | 심사 배점 합계 100, 항목별 점수, 동점 처리 순서가 적힌 공고 원문. |
| 공식 일정 | 12/9 초고, 12/10 최종, 12/4 빌더 배포 뒤 최종 고정이라는 공고 일정. |
| 비밀정보 제외와 연결 정보 칸 | 요강의 비밀정보 제외와, 심사용 접근 정보를 제출란 「연결 정보」에만 적는 위치. |
| 공고 필수 항목 | 「사용한 에이전트·MCP, 모델·도구」를 요구하는 공고 문장. |
| 사용자 조사 | 팀·모임의 비서 이용, 일정·결제 상황, 승인 행동을 모집단과 측정 방법이 적힌 조사. |
| 인용 원문 | OWASP LLM06:2025, Simon Willison의 lethal trifecta(2025-06-16), Anthropic의 Claude Code 샌드박스 글과 멀티에이전트 연구 글, CaMeL arXiv:2503.18813, AgentPoison arXiv:2407.12784, MINJA arXiv:2503.03704. |
| 픽스처 생성 기록 | 공식 IR을 HQ AI가 제안한 시각, 도구, 입력의 생성 기록. |
| 제출 상태 용어 | 진행 중, 예정, 범위 밖, 참고 저장소 표기를 허용하는 제출 안내. |
| 제출 범위 | 범용 흐름, 로컬 devnode, BPMN 보조 장면을 제출본에 넣을지 정한 범위. |
| 라이선스 전문 | 참고 저장소 LICENSE 전문 또는 SPDX 고지. |
| 코드 이식 범위 | 출품본에 넣은 참고 코드의 범위와 기존 작품·개선 작품의 구분 기준. |

행별 종류다. 횟수는 그 행의 표시 개수다.

| 위치 | 횟수 | 자료 종류 |
| --- | ---: | --- |
| proposal/00_toc.md:3 | 2 | 공식 양식 |
| proposal/00_toc.md:9 | 2 | 공식 일정과 양식 |
| proposal/00_toc.md:15 | 1 | 공식 양식 |
| proposal/00_toc.md:21 | 1 | 공식 페이지 원문 |
| proposal/00_toc.md:22 | 1 | 공식 페이지 원문 |
| proposal/00_toc.md:23 | 1 | 공식 페이지 원문 |
| proposal/00_toc.md:24 | 1 | 공식 페이지 원문 |
| proposal/00_toc.md:25 | 1 | 공식 페이지 원문 |
| proposal/00_toc.md:26 | 1 | 공식 양식 |
| proposal/00_toc.md:28 | 2 | 공식 양식과 비밀정보 제외 |
| proposal/00_toc.md:39 | 1 | 공식 배점 |
| proposal/00_toc.md:40 | 1 | 공식 배점 |
| proposal/00_toc.md:41 | 1 | 공식 배점 |
| proposal/00_toc.md:42 | 1 | 공식 배점 |
| proposal/00_toc.md:43 | 2 | 픽스처 생성 기록과 공식 배점 |
| proposal/00_toc.md:47 | 2 | 비밀정보 제외와 연결 정보 칸 |
| proposal/00_toc.md:65 | 1 | 공고 필수 항목 |
| proposal/00_toc.md:79 | 2 | 공식 배점 |
| proposal/00_toc.md:91 | 1 | 픽스처 생성 기록 |
| proposal/00_toc.md:122 | 1 | 공식 일정 |
| proposal/00_toc.md:141 | 2 | 공식 배점 |
| proposal/00_toc.md:145 | 1 | 공식 배점 |
| proposal/00_toc.md:147 | 1 | 공식 배점 |
| proposal/00_toc.md:149 | 1 | 공식 배점 |
| proposal/00_toc.md:150 | 1 | 공식 배점 |
| proposal/00_toc.md:151 | 1 | 공식 배점 |
| proposal/00_toc.md:159 | 1 | 공식 양식 |
| proposal/01_problem.md:3 | 1 | 공식 배점 |
| proposal/01_problem.md:6 | 1 | 사용자 조사 |
| proposal/01_problem.md:9 | 1 | 공식 양식 |
| proposal/01_problem.md:21 | 4 | 사용자 조사 |
| proposal/01_problem.md:37 | 4 | 사용자 조사 |
| proposal/01_problem.md:43 | 3 | 사용자 조사 |
| proposal/01_problem.md:49 | 2 | 사용자 조사 |
| proposal/01_problem.md:59 | 3 | 인용 원문 |
| proposal/01_problem.md:61 | 1 | 인용 원문 |
| proposal/01_problem.md:63 | 3 | 인용 원문 |
| proposal/01_problem.md:65 | 1 | 사용자 조사 |
| proposal/01_problem.md:67 | 3 | 인용 원문 |
| proposal/01_problem.md:92 | 1 | 인용 원문 |
| proposal/01_problem.md:93 | 1 | 인용 원문 |
| proposal/01_problem.md:94 | 1 | 인용 원문 |
| proposal/01_problem.md:95 | 1 | 인용 원문 |
| proposal/01_problem.md:96 | 1 | 인용 원문 |
| proposal/01_problem.md:105 | 2 | 인용 원문 |
| proposal/02_impl_status.md:6 | 1 | 공식 배점 |
| proposal/02_impl_status.md:124 | 1 | 제출 상태 용어 |
| proposal/02_impl_status.md:125 | 1 | 제출 상태 용어 |
| proposal/02_impl_status.md:126 | 1 | 제출 상태 용어 |
| proposal/02_impl_status.md:129 | 1 | 제출 상태 용어 |
| proposal/02_impl_status.md:158 | 2 | 제출 범위 |
| proposal/02_impl_status.md:173 | 1 | 제출 범위 |
| proposal/02_impl_status.md:174 | 1 | 제출 범위 |
| proposal/02_impl_status.md:222 | 1 | 라이선스 전문 |
| proposal/02_impl_status.md:257 | 2 | 코드 이식 범위 |
| proposal/02_impl_status.md:304 | 2 | 공식 양식 |
| proposal/02_impl_status.md:308 | 1 | 코드 이식 범위 |

행 수 57, 표시 합 83.
