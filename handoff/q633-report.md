보안 감사 대상

변경 파일:
- `proposal/00_toc.md`
- `proposal/01_problem.md`
- `proposal/02_impl_status.md`
- `proposal/03_scenario_matrix.md`
- `handoff/proposal-refs-audit.md`
- `handoff/q633-report.md`

감사자가 볼 지점:
- `handoff/proposal-refs-audit.md`의 643행은 기획서 네 파일의 백틱 경로, `::` 시험 이름, `LIVE-P`·`P`·`SEC-` 속성 ID, 확인 명령을 실행 결과와 함께 적는다. 속성 표기 `X402-P`는 네 파일에 없다.
- 고친 문장은 경로, 시험 이름, 확인 명령의 대상만 바꾼다. 통과 수, 시각, 감사 루트, `integration/r21` 커밋 표기는 그대로다.
- 없음 44행은 작업 트리에 대응 파일이 없어 문장을 유지했다. 사유는 표의 비고에 있다.
- 제품 코드 `gateway/gateway`는 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 실행하지 않았다.
- M1 18단계 감사 루트와 공식 S1~S3 핀(q94 루트)은 diff에 없다.

기준 HEAD: `6f5673869daf7a0b9786d98f471bdb377bcbace1` (`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`)
작업 브랜치: `q633-proposal-refs-audit`
작업 사본: `/workspace/kakao-gateway/wt-q633`
동결일: 2026-12-09
기획서 수정 커밋: `f2289e55429ea8ce5abad0983637f292408f826f`

고친 줄:
- `proposal/00_toc.md`: 41, 42, 43, 51, 68, 72, 83
- `proposal/01_problem.md`: 49
- `proposal/02_impl_status.md`: 29, 40, 44, 45, 49, 50, 53, 54, 78, 79, 80, 81, 82, 87, 89, 103, 104, 105, 106, 107, 108, 109, 111, 112, 113, 114, 115, 116, 117, 139, 140, 142, 143, 144, 145, 146, 148, 150, 152, 153, 154, 156, 228, 229, 237, 239, 246, 278, 280
- `proposal/03_scenario_matrix.md`: 76

0.1절에 작업 디렉터리 `gateway`로 적혀 있던 상대 경로를 저장소 루트 경로로 바꿨다. 2026-12-01 17:38:03 명령의 시험 이름을 `test_sec_s16_p02_official_scenarios_pass`로 바꿨다. 결과 `10 passed`와 시각은 그대로다. 같은 줄의 `test_official_run_helper_uses_a_fresh_gateway_each_time`, `test_a_m1_body_cap_precedes_json_parsing`, `test_a_m1_limit_keeps_timed_out_worker_in_its_slot`도 현재 시험 이름으로 바꿨다. 셸에서 종료 127이던 확인 명령은 `rg -n "def …" <시험 파일>`로 바꿨다.

확인 방법:
- 경로: 저장소 루트에서 `test -e`. 마크다운 링크는 소스 파일 기준으로 해석한 뒤 그 경로를 확인했다. 절대 경로는 그 경로에서 확인했다.
- 시험: pytest `--collect-only -q`. gateway 1543, mesh 99, web/chat 101, web/mesh 24, sdk 75, deploy 53. 노드 1895.
- 속성: `security/properties.md` 정의 행.
- 확인 명령: `timeout 120`. 20개 모두 종료 코드 0.

표 집계: 643행. 있음 599, 없음 44, 실패 0. 종류별 있음/없음은 경로 451/44, 시험 70/0, 속성 58/0, 확인명령 20/0.

`scripts/proposal_marks.py` 수정 전:

| 파일 | (제출 시 외부 근거 필요) | (운영 환경에서 확인) | (기록 시점 값, 날짜) | [근거 필요] |
| --- | ---: | ---: | ---: | ---: |
| README.md | 0 | 0 | 0 | 0 |
| proposal/00_toc.md | 34 | 14 | 2 | 13 |
| proposal/01_problem.md | 34 | 1 | 0 | 33 |
| proposal/02_impl_status.md | 15 | 32 | 55 | 61 |
| proposal/03_scenario_matrix.md | 0 | 0 | 0 | 1 |

`scripts/proposal_marks.py` 수정 후:

| 파일 | (제출 시 외부 근거 필요) | (운영 환경에서 확인) | (기록 시점 값, 날짜) | [근거 필요] |
| --- | ---: | ---: | ---: | ---: |
| README.md | 0 | 0 | 0 | 0 |
| proposal/00_toc.md | 34 | 14 | 2 | 13 |
| proposal/01_problem.md | 34 | 1 | 0 | 33 |
| proposal/02_impl_status.md | 15 | 32 | 55 | 61 |
| proposal/03_scenario_matrix.md | 0 | 0 | 0 | 1 |

pytest 종료 코드 0, 119 passed. 명령: `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_proposal_base_commit.py -q -n 4`. `DEMO_MODE=1`, `GATEWAY_SQLITE_PATH`와 `GATEWAY_SERVER_SECRET`는 비웠다.

감사표·보고서 커밋: `1d37236f3675d60023c584aa34d04e4e171f254d`
