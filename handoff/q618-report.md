보안 감사 대상

## 변경 파일

- `proposal/01_problem.md` (커밋 `e3f20ed`)
- `handoff/proposal-01-marks.md` (커밋 `e3f20ed`)
- `handoff/q618-report.md` (초안 `459d467`, 이 보고서 커밋)

## 감사자가 볼 지점

- `proposal/01_problem.md` 37행. 「병원 예약」 문장과 `L3_PRIVATE` 문장 끝에 `gateway/fixtures/cal/s1.json`과 확인 명령 `rg -n -B4 '"title": "병원 예약"' gateway/fixtures/cal/s1.json`을 붙였다. 명령 출력은 `owner_id` `owner-A`, `conf` `L3_PRIVATE`, `title` 「병원 예약」이다. 픽스처에 「오후」는 없다. `(제출 시 외부 근거 필요)` 4개와 `[근거 필요]` 1개는 그대로다.
- 같은 파일 49행. 재전송 문장 끝에 `gateway/tests/test_demo_run.py`, `qa/repro-report-2026-12-01.md`와 확인 명령 `test_sec_s16_p02_official_scenarios_pass`를 붙였다. 이 시험의 S3 판정 `s3.idempotent_replay`는 `counters.payment` 1, `counters.message` 1이다. 이용 상황의 `(제출 시 외부 근거 필요)` 2개와 사용자 조사 `[근거 필요]`는 그대로다.
- `handoff/proposal-01-marks.md`는 표시 줄 29행이고 모든 행에 판정이 있다. 판정은 `외부 유지` 26행, `부분 근거, 표시 유지` 2행, `용어 언급, 표시 유지` 1행이다.
- 제품 코드, 시험, `security/properties.md`, `proposal/01_problem.md` 외 기획서 파일은 바꾸지 않았다. 속성 ID는 추가하지 않았다 (속성 ID 없음). M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `787101640f838e22980512fb78e5495552ef1650`. 작업 시작 때 `integration/r21`도 같은 SHA다. `7871016`은 `feat/r21-multihost` 기준과 같다. 동결일은 2026-12-09다.
- 작업 사본은 `q618-proposal-01-marks`다. push하지 않았다.
- q600 `handoff/proposal-marks-priority.md`의 `proposal/01_problem.md` 개수는 `(제출 시 외부 근거 필요)` 34, `[근거 필요]` 33이다. 이 작업 사본의 시작 값과 같다. q600 25행이 적은 `gateway/fixtures/ir/s1-meeting.json`에는 「병원」이 없다. 제목은 `gateway/fixtures/cal/s1.json`의 `l3_store`에 있다.

## 집계 전후

`python3 scripts/proposal_marks.py --json` 결과다. 전후가 같다.

| 파일 | 표시 | 전 | 후 |
| --- | --- | ---: | ---: |
| proposal/01_problem.md | (제출 시 외부 근거 필요) | 34 | 34 |
| proposal/01_problem.md | (운영 환경에서 확인) | 1 | 1 |
| proposal/01_problem.md | (기록 시점 값, 날짜) | 0 | 0 |
| proposal/01_problem.md | [근거 필요] | 33 | 33 |
| proposal/00_toc.md | 네 종류 | 34 / 14 / 2 / 13 | 34 / 14 / 2 / 13 |
| proposal/02_impl_status.md | 네 종류 | 15 / 33 / 55 / 61 | 15 / 33 / 55 / 61 |
| proposal/03_scenario_matrix.md | 네 종류 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 |
| README.md | 네 종류 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

`[근거 필요]` 33개는 사용자 조사, 인용 원문, 공식 양식, 운영 실태, 또는 표시 이름의 용어다. 시험·시나리오 픽스처·규칙 파일·보고서가 그 문장을 직접 뒷받침하지 않아 지우지 않았다. 37행과 49행은 같은 줄의 다른 문장만 고쳤다.

## 시험

저장소 루트에서 실행했다. 종료 코드는 0이다.

- `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_run.py::test_sec_s16_p02_official_scenarios_pass -q -n 4`: 통과. S1·S2·S3 각 1개다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4`: 118개 통과. 수집 수는 23, 94, 1이다. `test_doc_roots_are_pinned.py`는 M1을 시드 42로 두 번 돌려 기존 감사 루트와 같다.
- 새 시험은 두지 않았다. 같은 시드 재현은 기존 `test_ten_runs_identical` 하나이고, 이번 변경의 확인 명령에는 넣지 않았다.
- 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다.
- `scripts/ci_gate.sh --only pytest` 전체는 실행하지 않았다. 변경은 기획서 문장과 표시 표이고, 기획서의 해시와 속성 ID를 읽는 시험은 위에서 통과했다.

## 커밋

브랜치는 `q618-proposal-01-marks`다. push하지 않았다.

- `459d467` 보고서 초안
- `e3f20ed` 기획서 01의 근거 표시에 확인 명령을 붙인다
- 보고서 커밋: `a94fc34`
