보안 감사 대상

- `scripts/proposal_marks.py`는 루트의 README와 `proposal/` 바로 아래 마크다운 파일을 읽는다. 네 표시의 일치 범위와 표·JSON의 집계 및 종료 코드를 확인한다.
- `gateway/tests/test_proposal_marks.py`는 임시 파일의 반복 표시, 날짜, 집계 범위와 저장소 실행의 출력 및 종료 코드를 확인한다.
- `security/properties.md`는 두 시험을 LIVE-P495 한 행에 연결한다.
- `handoff/q584-report.md`는 기준 SHA, 실행 결과와 구현 커밋을 기록한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과와 `integration/r21`은 모두 `6b38ff3de43fb89989846e89a7013145f89cbcc4`였다. 동결일은 2026-12-09다. 작업 브랜치는 `q584-proposal-marks-count`다.

## 저장소 집계

`python3 scripts/proposal_marks.py`의 출력이다. 날짜 표시는 문서에 쓰인 `YYYY-MM-DD` 형식과 `날짜` 원문을 함께 센다. Markdown 인라인 코드에 적힌 표시도 집계한다.

| 파일 | (제출 시 외부 근거 필요) | (운영 환경에서 확인) | (기록 시점 값, 날짜) | [근거 필요] |
| --- | ---: | ---: | ---: | ---: |
| README.md | 0 | 0 | 0 | 0 |
| proposal/00_toc.md | 34 | 14 | 3 | 13 |
| proposal/01_problem.md | 34 | 1 | 0 | 33 |
| proposal/02_impl_status.md | 15 | 33 | 63 | 61 |
| proposal/03_scenario_matrix.md | 0 | 0 | 0 | 1 |

## 검증

- 지정 가상환경에서 `-q -n 4`로 새 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_table_format.py`를 실행했다. 120개가 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1,505개가 통과했고 1개가 건너뛰어졌다.
- M1 18단계 감사 루트와 S1~S3 핀을 대조하는 기존 시험 LIVE-P339가 통과했다. 기존 시험 기대값을 보존했다.
- 변경은 문서 집계와 검증에 한정되므로 변이 검사는 필요하지 않다.

## 구현 커밋

`a46feec07a92b5a355d4874927de36ea09cf1cfe`
