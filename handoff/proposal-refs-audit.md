# 기획서 참조 점검

기준 HEAD `6f5673869daf7a0b9786d98f471bdb377bcbace1`.
경로는 저장소 루트에서 `test -e`로 확인했다. 절대 경로는 그 경로에서 확인했다.
시험 이름은 pytest `--collect-only -q` 수집 목록에서 찾았다.
속성 ID는 `security/properties.md`의 정의 행에서 찾았다.
확인 명령은 `timeout 120`으로 실행하고 종료 코드를 적었다.

| 파일 | 줄 | 참조 | 종류 | 결과 | 종료코드 | 비고 |
| --- | ---: | --- | --- | --- | --- | --- |
| proposal/00_toc.md | 5 | `integration/r21` | 경로 | 없음 | 1 | 브랜치 이름이며 작업 트리 경로가 아니다. 뒤의 커밋 표기를 유지한다. |
| proposal/00_toc.md | 8 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 8 | `docs/README.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 8 | `docs/glossary.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 8 | `gateway/docs/judge-runbook.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 25 | `/ko/competitions/9323/files` | 경로 | 없음 | 1 | 대회 사이트 경로이며 이 저장소 파일이 아니다. 404라는 문장을 유지한다. |
| proposal/00_toc.md | 39 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 39 | `01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 41 | `gateway/tests/test_s16_properties.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 41 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 41 | `../gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 41 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 41 | `SEC-S16-P01` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 42 | `../gateway/tests/test_demo_bundle_approval_view.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 42 | `../gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 42 | `LIVE-P83` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 42 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 43 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 43 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 43 | `../gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 43 | `03_scenario_matrix.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 43 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 44 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 45 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 46 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 48 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 48 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 51 | `rg -n "def test_live_p02_owner_views_follow_flow" gateway/tests/live/test_live_owner_flow.py` | 확인명령 | 있음 | 0 |  |
| proposal/00_toc.md | 51 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 51 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 51 | `proposal/02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 53 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 53 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 54 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 54 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 55 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 55 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 56 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 56 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 57 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 57 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 58 | `02_impl_status.md#7-구현-한계` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 62 | `03_scenario_matrix.md#확장-시나리오-런` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 65 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 68 | `../gateway/tests/test_mcp_stdio_handshake.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 68 | `../gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 68 | `../handoff/proposal-run-check.md#q518-실행-근거` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 68 | `SEC-N2-P01` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 68 | `SEC-MCP-AUTH-P01` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 72 | `gateway/tests/test_s16_properties.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 72 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 72 | `qa/video-storyboard.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 72 | `../gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 72 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 72 | `SEC-S16-P01` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 73 | `rg -n "GATEWAY_SQLITE_PATH" gateway/docs/deployment.md` | 확인명령 | 있음 | 0 |  |
| proposal/00_toc.md | 73 | `test -f gateway/docs/evidence/docker-check.log` | 확인명령 | 있음 | 0 |  |
| proposal/00_toc.md | 73 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 73 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 73 | `gateway/docs/evidence/docker-check.log` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 75 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 79 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 79 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 79 | `gateway/gateway/memory_sqlite.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 79 | `../gateway/tests/test_demo_bundle_approval_view.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 79 | `LIVE-P83` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 81 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 81 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 83 | `../gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 83 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 87 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 89 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 89 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 91 | `gateway/fixtures/ir/` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 91 | `03_scenario_matrix.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 96 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 99 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 103 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 105 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 105 | `gateway/adapters/vape.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 111 | `docs/README.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 111 | `docs/glossary.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 111 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 115 | `proposal/02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 115 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 121 | `test -f gateway/docs/evidence/docker-check.log` | 확인명령 | 있음 | 0 |  |
| proposal/00_toc.md | 121 | `gateway/docs/evidence/docker-check.log` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 121 | `proposal/02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 128 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 128 | `media/intro/script.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 129 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 131 | `qa/preview/approval.png` | 경로 | 없음 | 1 | 기록 시점의 로컬 미리보기 경로이며 현재 작업 트리에 없다. 제출 커밋에 없다는 주장을 유지한다. |
| proposal/00_toc.md | 133 | `test -f gateway/adapters/mcp_tools.py && test -f gateway/tests/live/test_live_owner_flow.py` | 확인명령 | 있음 | 0 |  |
| proposal/00_toc.md | 133 | `docs/README.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 133 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 133 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 143 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 143 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 149 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 150 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/00_toc.md | 157 | `proposal/02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 157 | `02_impl_status.md` | 경로 | 있음 | 0 |  |
| proposal/00_toc.md | 157 | `proposal/03_scenario_matrix.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 5 | `integration/r21` | 경로 | 없음 | 1 | 브랜치 이름이며 작업 트리 경로가 아니다. 뒤의 커밋 표기를 유지한다. |
| proposal/01_problem.md | 6 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 7 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 15 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 21 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 25 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 27 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 37 | `rg -n -B4 '"title": "병원 예약"' gateway/fixtures/cal/s1.json` | 확인명령 | 있음 | 0 |  |
| proposal/01_problem.md | 37 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 37 | `gateway/fixtures/cal/s1.json` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 43 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 45 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 45 | `gateway/tests/test_s16_properties.py` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 45 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/01_problem.md | 45 | `SEC-S16-P01` | 속성 | 있음 |  |  |
| proposal/01_problem.md | 49 | `rg -n "def test_sec_s16_p02_official_scenarios_pass" gateway/tests/test_demo_run.py` | 확인명령 | 있음 | 0 |  |
| proposal/01_problem.md | 49 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 49 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 49 | `qa/repro-report-2026-12-01.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 61 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 65 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 67 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 67 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 69 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 77 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 83 | `03_scenario_matrix.md#확장-시나리오-런` | 경로 | 있음 | 0 |  |
| proposal/01_problem.md | 83 | `02_impl_status.md#7-구현-한계` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 4 | `integration/r21` | 경로 | 없음 | 1 | 브랜치 이름이며 작업 트리 경로가 아니다. 뒤의 커밋 표기를 유지한다. |
| proposal/02_impl_status.md | 4 | `../handoff/q598-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 6 | `proposal/00_toc.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 7 | `handoff/proposal-run-check.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 13 | `../mesh/DESIGN.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 13 | `../handoff/q470-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 13 | `../handoff/q476-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 14 | `../handoff/q470-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 14 | `../handoff/q476-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 15 | `../mesh/README.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 15 | `../handoff/q471-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 15 | `../handoff/q473-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 15 | `../handoff/q474-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 16 | `03_scenario_matrix.md#확장-시나리오-런` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 17 | `../handoff/q482-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 25 | `gateway/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 25 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 25 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 25 | `gateway/docs/evidence/docker-check.log` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 27 | `gateway` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 27 | `/tmp/gw-65ce075` | 경로 | 없음 | 1 | 2026-12-01 클론 경로이며 현재 없다. |
| proposal/02_impl_status.md | 29 | `rg -n "def test_live_p83_demo_approval_without_bundle_is_unchanged" gateway/tests/test_demo_bundle_approval_view.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 29 | `gateway/tests/test_demo_bundle_approval_view.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 29 | `LIVE-P83` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 35 | `gateway` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 35 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 39 | `.venv/bin/pytest` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 40 | `.venv/bin/pytest` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_s1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_s2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_s3_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_cedar_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_memory_sqlite_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_contract_fixtures.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_c1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_h1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_demo_mode.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_commit_rollback.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_h2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_h4_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 40 | `gateway/tests/test_h5_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 43 | `/var/run/docker.sock` | 경로 | 없음 | 1 | 기록 시점의 도커 소켓 경로이며 저장소 파일이 아니다. |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_mcp_properties.py::test_mcp_http_missing_token_rejected` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_c1_properties.py::test_sec_c1_p04_missing_connection_token_refuses_startup` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_c1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 44 | `gateway/tests/test_demo_mode.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 45 | `Kairose-master/kakao-ai-gateway` | 경로 | 없음 | 1 | GitHub 저장소 이름이며 작업 트리 경로가 아니다. |
| proposal/02_impl_status.md | 45 | `gateway/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 45 | `gateway/scripts/docker_local_check.sh` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 46 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 47 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 49 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 49 | `gateway/scripts/mcp_http_smoke.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 50 | `gateway/adapters/mcp_server.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 50 | `gateway/scripts/mcp_http_smoke.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 50 | `gateway/scripts/repro_10x.sh` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 50 | `gateway/tests/test_mcp_prepare_registry.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 51 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 53 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 53 | `gateway/scripts/mcp_http_smoke.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 54 | `gateway/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 54 | `gateway/scripts/docker_local_check.sh` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 54 | `gateway/scripts/repro_10x.sh` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 55 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 56 | `.venv/bin/python` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 58 | `gateway/docs/evidence/docker-check.log` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 59 | `gateway/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 59 | `/tmp/gw-65ce075` | 경로 | 없음 | 1 | 2026-12-01 클론 경로이며 현재 없다. |
| proposal/02_impl_status.md | 60 | `/tmp/gw-65ce075/gateway` | 경로 | 없음 | 1 | 2026-12-01 클론 경로이며 현재 없다. |
| proposal/02_impl_status.md | 62 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 62 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 62 | `qa/preview/approval.png` | 경로 | 없음 | 1 | 기록 시점의 로컬 미리보기 경로이며 현재 작업 트리에 없다. 제출 커밋에 없다는 주장을 유지한다. |
| proposal/02_impl_status.md | 70 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 70 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 70 | `qa/preview/approval.png` | 경로 | 없음 | 1 | 기록 시점의 로컬 미리보기 경로이며 현재 작업 트리에 없다. 제출 커밋에 없다는 주장을 유지한다. |
| proposal/02_impl_status.md | 76 | `gateway` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 76 | `/tmp/gw-65ce075` | 경로 | 없음 | 1 | 2026-12-01 클론 경로이며 현재 없다. |
| proposal/02_impl_status.md | 78 | `gateway/tests/test_mutations.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 79 | `gateway/tests/test_cedar_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 80 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 80 | `gateway/tests/test_mcp_stdio_handshake.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 80 | `gateway/tests/test_mcp_prepare_registry.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 81 | `gateway/tests/test_memory_sqlite_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 82 | `gateway/tests/test_s1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 82 | `gateway/tests/test_s2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 82 | `gateway/tests/test_s3_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 82 | `security/properties.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 87 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 87 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 87 | `test_am1_p02_cached_demo_run_bytes_match_first_response` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 87 | `test_sec_am1_p03_single_flight_and_distinct_computations_share_two_slots` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 89 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 89 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 90 | `gateway/docs/evidence/docker-check.log` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 91 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 91 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 91 | `media/intro/script.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 92 | `qa/preview/approval.png` | 경로 | 없음 | 1 | 기록 시점의 로컬 미리보기 경로이며 현재 작업 트리에 없다. 제출 커밋에 없다는 주장을 유지한다. |
| proposal/02_impl_status.md | 99 | `gateway/gateway/audit.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 99 | `gateway/gateway/kakao_mock/server.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 103 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 103 | `gateway/tests/test_h2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 103 | `test_sec_h2_p01_declassify_does_not_search_other_owner_private_store` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 104 | `gateway/gateway/approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 104 | `gateway/gateway/persist.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 104 | `gateway/tests/test_h1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 104 | `test_h1_p01_result_belongs_to_authenticated_actor` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 104 | `test_h1_p02_default_key_uses_public_hash` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 105 | `gateway/gateway/approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 105 | `gateway/gateway/persist.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 105 | `gateway/tests/test_h5_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 105 | `test_h5_sqlite_nonce_blocks_reuse_across_gateways` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 106 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 106 | `gateway/tests/test_h4_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 106 | `test_h4_p01_rejected_reload_preserves_payment_replay` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 106 | `test_h4_only_signing_owner_or_orchestrator_can_load` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 106 | `gateway/tests/test_h1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 106 | `test_h1_p03_reload_rejection_preserves_replay` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 107 | `gateway/gateway/approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 107 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 107 | `gateway/tests/test_s14_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 107 | `test_sec_s14_p01_l3_values_have_opaque_handles` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 107 | `gateway/tests/test_demo_trace.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 107 | `test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 107 | `test_sec_demo_trace_p02_l3_references_use_handles` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 108 | `gateway/gateway/approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 108 | `gateway/gateway/policy.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 108 | `gateway/tests/test_s14_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 108 | `test_official_demo_roots_without_server_secret` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 108 | `gateway/tests/test_h1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 108 | `test_h1_p02_default_key_uses_public_hash` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 109 | `gateway/gateway/crypto.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 109 | `gateway/scripts/resign_fixtures.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 109 | `gateway/tests/test_c1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 109 | `test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 110 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 110 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 111 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 111 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 111 | `test_demo_run_route_has_no_auth_and_isolates_sqlite` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 111 | `gateway/tests/test_demo_mode.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 111 | `test_demo_mode_0_demo_run_is_404` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 112 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 112 | `gateway/gateway/connectors.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 112 | `test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 113 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 113 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 113 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 113 | `test_mcp_http_missing_token_rejected` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 114 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 114 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 114 | `test_sec_am1_p01_body_cap_precedes_json_parsing` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 114 | `test_sec_am1_p04_limit_keeps_timed_out_worker_in_its_slot` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 115 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 115 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 115 | `test_am1_p02_cached_demo_run_bytes_match_first_response` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 115 | `test_sec_am1_p03_single_flight_and_distinct_computations_share_two_slots` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 115 | `test_sec_am1_p05_failed_run_is_not_cached` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 116 | `gateway/adapters/mcp_server.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 116 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 116 | `gateway/scripts/mcp_http_smoke.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 117 | `rg -n "def test_sec_c1_p04_missing_connection_token_refuses_startup" gateway/tests/test_c1_properties.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 117 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 117 | `gateway/tests/test_c1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 117 | `test_sec_c1_p04_missing_connection_token_refuses_startup` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 123 | `handoff/proposal-run-check.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 127 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 128 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 131 | `gateway/tests/live/test_live_review.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 131 | `LIVE-P30` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 139 | `gateway/gateway/labels.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 139 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 139 | `gateway/tests/test_s1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 139 | `gateway/tests/test_s2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 139 | `gateway/tests/test_s3_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 140 | `gateway/gateway/plan_ir.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 140 | `gateway/gateway/machine.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 140 | `gateway/gateway/crypto.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 141 | `gateway/fixtures/ir/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 141 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 141 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 142 | `gateway/gateway/memory.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 142 | `gateway/tests/test_s2_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 143 | `gateway/gateway/memory_sqlite.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 143 | `gateway/gateway/persist.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 143 | `gateway/tests/test_memory_sqlite_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 143 | `gateway/tests/test_h5_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 143 | `test_h5_sqlite_nonce_blocks_reuse_across_gateways` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 143 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `gateway/gateway/policy.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `gateway/policies/gateway.cedar` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `gateway/policies/schema.cedarschema` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `gateway/scripts/eval_cedar.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `gateway/tests/test_cedar_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 144 | `.venv` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 145 | `gateway/gateway/connectors.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 146 | `gateway/gateway/approval.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 146 | `gateway/gateway/persist.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 146 | `test_h5_sqlite_nonce_blocks_reuse_across_gateways` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 147 | `gateway/tests/test_demo_bundle_approval_view.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 147 | `LIVE-P83` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 148 | `gateway/gateway/enforce.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 148 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 148 | `gateway/tests/test_s3_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 148 | `test_s3_p02_direct_browser_denied` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 148 | `test_s3_p14_low_integrity_amount_blocks_t2` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 150 | `gateway/adapters/mcp_server.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 150 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 150 | `gateway/adapters/openai_tools.json` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 150 | `gateway/tests/test_mcp_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 150 | `gateway/tests/test_mcp_stdio_handshake.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 150 | `test_mcp_http_missing_token_rejected` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 150 | `gateway/scripts/mcp_http_smoke.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/gateway/api.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 152 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 153 | `gateway/gateway/audit.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 154 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 154 | `gateway/fixtures/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 156 | `gateway/gateway/crypto.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 156 | `gateway/tests/test_c1_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 156 | `test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign` | 시험 | 있음 |  |  |
| proposal/02_impl_status.md | 157 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 157 | `gateway/adapters/mcp_server.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 157 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 157 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 157 | `gateway/docs/connection-info-draft.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 158 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 158 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 161 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 163 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 163 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 165 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 165 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 173 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 173 | `tools/devnode` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 173 | `packages/runtime/src/local.ts` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 174 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 174 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 174 | `BlockFlow-readonly/apps/modeler` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 175 | `scripts/ci_audit_roots.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 175 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 177 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 177 | `handoff/proposal-run-check.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 181 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 183 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 185 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 185 | `gateway/tests/live/test_live_owner_flow.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 189 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 190 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 190 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 191 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 192 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 193 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 194 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 195 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 196 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 197 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 198 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 199 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 200 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 201 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 204 | `RootRegistry.sol` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 204 | `vape-demo-readonly/vape/ledger/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 204 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 212 | `media/intro/intro.mp4` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 213 | `media/intro/script.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 214 | `media/ir/kairose-ir-deck.pptx` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 216 | `qa/preview/approval.png` | 경로 | 없음 | 1 | 기록 시점의 로컬 미리보기 경로이며 현재 작업 트리에 없다. 제출 커밋에 없다는 주장을 유지한다. |
| proposal/02_impl_status.md | 226 | `BlockFlow-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 226 | `LICENSE` | 경로 | 없음 | 1 | 참고 클론의 라이선스 파일이며 이 저장소 루트에 없다. |
| proposal/02_impl_status.md | 226 | `package.json` | 경로 | 없음 | 1 | 참고 클론의 패키지 파일이며 이 저장소 루트에 없다. |
| proposal/02_impl_status.md | 227 | `Baton-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 227 | `LICENSE` | 경로 | 없음 | 1 | 참고 클론의 라이선스 파일이며 이 저장소 루트에 없다. |
| proposal/02_impl_status.md | 227 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 228 | `vape-demo-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 228 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 228 | `gateway/adapters/vape.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 229 | `.venv` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 229 | `gateway/tests/test_cedar_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 229 | `gateway/scripts/eval_cedar.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 229 | `.venv/lib/python3.13/site-packages/cedarpy-4.12.2.dist-info/licenses/LICENSE` | 경로 | 없음 | 1 | 2026-12-01 기록의 가상환경 경로이며 현재 작업 트리에 없다. |
| proposal/02_impl_status.md | 237 | `gateway/policies/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 238 | `rg -n "sqlite" gateway/gateway/memory_sqlite.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 238 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 238 | `gateway/gateway/memory_sqlite.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 238 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 239 | `gateway/gateway/memory_sqlite.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 239 | `gateway/gateway/persist.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 239 | `gateway/tests/test_memory_sqlite_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 239 | `gateway/tests/test_h5_properties.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 239 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 246 | `rg -n "def test_live_p30_propose_installs_no_machine" gateway/tests/live/test_live_review.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 246 | `gateway/tests/live/test_live_review.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 246 | `LIVE-P30` | 속성 | 있음 |  |  |
| proposal/02_impl_status.md | 250 | `vape-demo-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 250 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 251 | `BlockFlow-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 252 | `Baton-readonly/` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 253 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 254 | `gateway/` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 257 | `gateway/docs/deployment.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 259 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 264 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 273 | `test -f docs/proposal-evidence-gaps.md && test -f gateway/adapters/mcp_tools.py && test -f mesh/mcp_adapter.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 273 | `docs/proposal-evidence-gaps.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 273 | `gateway/adapters/mcp_tools.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 273 | `mesh/mcp_adapter.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 274 | `../handoff/q482-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 274 | `../handoff/q492-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 275 | `../handoff/q471-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 275 | `../handoff/q474-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 276 | `test -f handoff/q489-report.md && test -f mesh/tests/test_scenario_m3.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 276 | `handoff/q489-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 276 | `mesh/tests/test_scenario_m3.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 276 | `../handoff/q489-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 276 | `../handoff/q490-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `test -f mesh/scenarios/a4_protect.py && test -f handoff/q476-report.md` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `test -f mesh/scenarios/a4_protect.py && test -f mesh/scenarios/b1_handoff.py && test -f handoff/q476-report.md && test -f mesh/tests/test_scenario_m4.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `mesh/scenarios/a4_protect.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `handoff/q476-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `handoff/q490-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `mesh/scenarios/b1_handoff.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `mesh/tests/test_scenario_m4.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `handoff/q479-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `handoff/q492-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `../handoff/q476-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `../handoff/q479-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `../handoff/q490-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 277 | `../handoff/q492-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `rg -n "def test_live_p213_closed_offer_table_quota_and_proposal_hash" mesh/tests/test_scenario_m6.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `rg -n "def test_live_p250_p254_closed_table_and_judge" mesh/tests/test_scenario_m7.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `mesh/rules/deal_offer.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `mesh/tests/test_scenario_m6.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `mesh/rules/care_status.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `mesh/tests/test_scenario_m7.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `../handoff/q479-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `../handoff/q494-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 278 | `../handoff/q491-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 279 | `../handoff/q492-report.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 280 | `rg -n "def test_sec_s16_p02_official_scenarios_pass" gateway/tests/test_demo_run.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 280 | `rg -n "def test_ten_runs_identical" gateway/tests/test_demo_run.py` | 확인명령 | 있음 | 0 |  |
| proposal/02_impl_status.md | 280 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 282 | `qa/video-storyboard.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 284 | `qa/video-storyboard.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 284 | `proposal/03_scenario_matrix.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 294 | `../handoff/proposal-run-check.md#q518-실행-근거` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 300 | `handoff/proposal-run-check.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 301 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 301 | `RootRegistry.sol` | 경로 | 없음 | 1 | 참고 클론 경로이며 이 저장소에 없다. |
| proposal/02_impl_status.md | 302 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 303 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 306 | `plan.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 307 | `gateway/docs/contract.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 310 | `proposal/01_problem.md` | 경로 | 있음 | 0 |  |
| proposal/02_impl_status.md | 310 | `01_problem.md#6-출처와-근거-필요-목록` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 4 | `integration/r21` | 경로 | 없음 | 1 | 브랜치 이름이며 작업 트리 경로가 아니다. 뒤의 커밋 표기를 유지한다. |
| proposal/03_scenario_matrix.md | 4 | `scripts/ci_audit_roots.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `gateway/gateway/demo.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `security/properties.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 5 | `gateway/tests/test_demo_trace.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 11 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 11 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 11 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 15 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 15 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 15 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 16 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 16 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 16 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 17 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 17 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 17 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 18 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 18 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 18 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 19 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 19 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 19 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 20 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 20 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 20 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 21 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 21 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 21 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 22 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 22 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 22 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 23 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 23 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 23 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 24 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 24 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 24 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 25 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 25 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 25 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 26 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 26 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 26 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 27 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 27 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 27 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 28 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 28 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 28 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 29 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 29 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 29 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 30 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 30 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 30 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 31 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 31 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 31 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 32 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 32 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 32 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 33 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 33 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 33 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 34 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 34 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 34 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 35 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 35 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 35 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 36 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 36 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 36 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 37 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 37 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 37 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 38 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 38 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 38 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `gateway/tests/test_demo_trace.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 69 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `SEC-AM1-P08` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 69 | `SEC-DEMO-TRACE-P01` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `gateway/tests/test_demo_trace.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 70 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `SEC-AM1-P08` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 70 | `SEC-DEMO-TRACE-P01` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_run.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_run_limits.py::test_sec_am1_p08_startup_warmup_concurrent_official_bytes_match` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_run_limits.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_trace.py::test_sec_demo_trace_p01_no_l3_plaintext_or_secrets` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_trace.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_isolation.py::test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 71 | `SEC-S16-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `SEC-AM1-P08` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `SEC-DEMO-TRACE-P01` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 71 | `SEC-ISO-P01` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 73 | `gateway/tests/test_demo_isolation.py::test_demo_run_route_has_no_auth_and_isolates_sqlite` | 시험 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 73 | `gateway/tests/test_demo_isolation.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 73 | `SEC-ISO-P02` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 76 | `rg -n "def test_live_p30_propose_installs_no_machine" gateway/tests/live/test_live_review.py` | 확인명령 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 76 | `gateway/tests/live/test_live_review.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 76 | `LIVE-P30` | 속성 | 있음 |  |  |
| proposal/03_scenario_matrix.md | 80 | `scripts/ci_scenario_roots.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 84 | `../mesh/scenarios/a2_decision.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 84 | `../handoff/q477-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 84 | `../handoff/q489-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 85 | `../mesh/scenarios/a4_protect.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 85 | `../handoff/q476-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 86 | `../mesh/scenarios/b1_handoff.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 86 | `../handoff/q478-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 86 | `../handoff/q490-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 87 | `../mesh/scenarios/b2_deal.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 87 | `../handoff/q479-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 88 | `../mesh/scenarios/b4_care.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 88 | `../handoff/q480-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 88 | `../handoff/q491-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 89 | `../mesh/scenarios/b5_notice.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 89 | `../gateway/scripts/scenario_b5_team_notice.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 89 | `../handoff/q481-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 89 | `../handoff/q492-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 90 | `../mesh/scenarios/m9_plaza.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 91 | `../mesh/scenarios/b5_notice.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 92 | `../mesh/scenarios/m9_plaza.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 93 | `../gateway/scripts/scenario_b3_copurchase.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 93 | `../handoff/q475-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 93 | `../handoff/q482-report.md` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 94 | `../gateway/scripts/scenario_b3_copurchase.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 95 | `../gateway/scripts/scenario_b3_copurchase.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 96 | `../gateway/scripts/scenario_b3_copurchase.py` | 경로 | 있음 | 0 |  |
| proposal/03_scenario_matrix.md | 98 | `02_impl_status.md#7-구현-한계` | 경로 | 있음 | 0 |  |
