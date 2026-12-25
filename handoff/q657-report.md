보안 감사 대상

- `handoff/proposal-numbers-check.md`: 현재형 29행과 기록 시점 46행. 감사자는 수집 1,627과 게이트 `1597 passed, 0 failed, 1 skipped, 0 errors`, 상세 `29 xfailed`를 본다. 기록 시점 불일치는 `proposal/02_impl_status.md` 77·78·82·88·139행의 괄호 표기이다.
- `proposal/00_toc.md` 5행, `proposal/01_problem.md` 5행, `proposal/02_impl_status.md` 4행·77행, `proposal/03_scenario_matrix.md` 4행. 감사자는 기준 커밋 `9994572`와 2026-12-04, pytest 수집 1,627·통과 1,597을 본다.
- `handoff/q657-report.md`: 측정 명령과 커밋 SHA.
- 제품 코드, 시험 기대값, 공식 S1~S3 핀, M1 18단계 감사 루트는 변경하지 않았다. `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다. 속성 ID 없음.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. `integration/r21`의 `wt-int21` HEAD도 같다. `f10a873`은 이 커밋의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q657`, 브랜치는 `q657-proposal-numbers-check`이다. 동결일은 2026-12-09이다. 측정 시각은 2026-12-04 08:39–08:49 KST이다. 측정 뒤에 `wt-r21`은 `1f60570a0a66358574c676266141682126a4c776`로 전진했다. 이 표의 숫자는 시작 커밋에서 셌다.

## 측정

시험 건수는 `cd gateway && DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest --collect-only -q -n 4`로 셌다. 파일별 건수의 합은 1,627이다. `-n` 없이 수집하면 `1627 tests collected in 2.10s`이다. `scripts/ci_gate.sh --only pytest`의 요약은 `1597 passed, 0 failed, 1 skipped, 0 errors`이고 상세는 `1597 passed, 1 skipped, 29 xfailed in 77.97s`이다. 1,597+1+29=1,627이다.

파일별 수집은 Cedar 15, MCP 11·10·1, SQLite 13, S1 26, S2 19, S3 28, `test_demo_run_limits.py` 8, mutation 18이다. `scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`이다. S1·S2·S3를 시드 42로 10회 실행하면 `unique_roots=1`이고 단계 수는 8·7·9이다. `scripts/ci_scenario_roots.py`는 확장 런 13개에서 `감사 루트 일치`이다. 본문 상한 1024, 동시 실행 2, 타임아웃 5, 공식 도구 13, S3 견적 30000 KRW는 코드와 같다. 기획서에 TCP 포트 숫자는 없다.

기록 시점 값 46행은 `scripts/proposal_marks.py`의 `(기록 시점 값, YYYY-MM-DD)`에 맞는지만 보았다. 77·78·82·88·139행은 그 표기와 어긋난다. 그 숫자는 고치지 않았다.

## 고친 줄

| 파일 | 줄 | 수정 후 |
| --- | --- | --- |
| `proposal/00_toc.md` | 5 | 현재 기준 `integration/r21 9994572` (2026-12-04 08:49:20 Asia/Seoul 확인) |
| `proposal/01_problem.md` | 5 | 현재 기준 `integration/r21 9994572` (2026-12-04 08:49:20 Asia/Seoul 확인) |
| `proposal/02_impl_status.md` | 4 | 현재 기준 `integration/r21 9994572` (2026-12-04), 재측정 기록은 q657 보고서 |
| `proposal/02_impl_status.md` | 77 | 수집 1,627. 통과 1,597, 실패 0, 건너뜀 1, 오류 0, 예상 실패 29 (기준 커밋 9994572, 2026-12-04 측정) |
| `proposal/03_scenario_matrix.md` | 4 | 기준 커밋 `integration/r21 9994572` (2026-12-04). 공식 S1~S3 루트는 q94 핀과 일치 |

숫자가 같은 `b2f8c56에서 측정` 인용은 유지했다.

## 검증

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_proposal_base_commit.py gateway/tests/test_proposal_marks.py gateway/tests/test_proposal_toc_links.py -q -n 4 -o addopts=`는 `8 passed in 1.41s`, 종료 코드 0이다. `pyproject.toml`의 `addopts`에 `-q`가 있어 요약 줄을 보려면 `-o addopts=`를 한 번 더 준다. `/home/box/gate-venv-t/bin/python scripts/proposal_marks.py`는 종료 코드 0이다. `proposal/02_impl_status.md`의 `(기록 시점 값, 날짜)` 집계는 55이다.

공식 S1~S3 핀은 `ROOTS 3/3 match`로 유지된다. M1 18단계 감사 루트와 기존 시험 기대값은 수정하지 않았다. 제품 코드 변경이 없어 변이 검사는 돌리지 않았다.

## 커밋

- 보고서 초안 `4d2f01fd97e91f9df38b45437d846cc4bdfa9902`
- 기획서 숫자 수정 `5a8b5537430bf6604f93fb19962adc66f9dc8f06`
- 대조표 `52dbda2953951d93ec18d632594d1289701dfe43`

측정 결과 보고서 커밋은 `f013533462eddbef5376d10cf90e40f53dd74170`이다.
