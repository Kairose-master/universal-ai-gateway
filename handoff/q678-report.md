보안 감사 대상

변경 파일:

- `handoff/proposal-style-pass.md`
- `proposal/00_toc.md`
- `proposal/01_problem.md`
- `proposal/02_impl_status.md`
- `proposal/03_scenario_matrix.md`
- `handoff/q678-report.md`

감사자가 볼 지점:

- `handoff/proposal-style-pass.md`의 줄 번호는 수정 전 번호다. `proposal/00_toc.md` 17행과 `proposal/02_impl_status.md` 72행은 도입 문장과 바로 아래 빈 줄을 지웠다. 그 파일에서 그 아래 줄 번호는 2씩 줄어든다. `proposal/01_problem.md`와 `proposal/03_scenario_matrix.md`는 줄 수가 같다.
- 숫자, 경로, 시험 이름, 속성 ID, 백틱 안 문자열은 그대로다. `(제출 시 외부 근거 필요)`, `(운영 환경에서 확인)`, `(기록 시점 값, 날짜)`, `[근거 필요]`의 건수도 그대로다.
- 제목과 앵커, 본문의 `integration/r21 9994572`, S1~S3 `audit_root`와 `steps_*` 표기는 그대로다.
- 제품 코드 `gateway/gateway`와 `security/properties.md`는 그대로다. 새 시험은 없다. 속성 ID는 (속성 ID 없음)이다.
- M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 핀 시험이 통과한 상태로 유지된다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `5b03e78718635c438800cd586cceb6ba482e3154`이다. 이 커밋이 `q678-proposal-style-pass`의 부모이고, 당시 `integration/r21`과 같다.
- 이 커밋은 `feat/r21-multihost` `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. `git merge-base --is-ancestor f10a873 HEAD`의 종료 코드는 0이다. 동결일은 2026-12-09다.
- 보고서 작성 시점에 같은 `wt-r21` 명령은 `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`를 돌려준다. 메시지는 `Repin the P23 tree after merging q662 to q672`이다. 작업 사본은 시작 시점 커밋에서 갈라져 있어 그 뒤의 통합 커밋을 포함하지 않는다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q678`이고 브랜치는 `q678-proposal-style-pass`다. push하지 않았다.

## 문체 수정

고친 줄은 23줄이다. 종류 합계는 대비 부정 1, 과장 형용사 0, 반복 요약 6, 빈 도입 2, 문체 혼용 14이다.

- `proposal/00_toc.md` 7줄. 빈 도입 1, 반복 요약 2, 문체 혼용 4.
- `proposal/01_problem.md` 5줄. 반복 요약 2, 문체 혼용 3.
- `proposal/02_impl_status.md` 10줄. 빈 도입 1, 반복 요약 2, 문체 혼용 7.
- `proposal/03_scenario_matrix.md` 1줄. 대비 부정 1. 공식 판정 값은 `replay`다. allow, pending, deny는 같은 표의 다른 판정 값으로 남아 있다.

원문과 고친 문장은 `handoff/proposal-style-pass.md`에 있다. 01의 37행 표 칸은 반복된 확인 명령을 줄여 적었다. 본문에는 `gateway/fixtures/cal/s1.json`과 `rg -n -B4 '"title": "병원 예약"' gateway/fixtures/cal/s1.json`이 한 번 남아 있다.

## 실행 결과

| 확인 | 결과 |
| --- | --- |
| `scripts/proposal_marks.py` | 종료 코드 0. `README.md` 0/0/0/0. `proposal/00_toc.md` 34/13/2/13. `proposal/01_problem.md` 34/1/0/33. `proposal/02_impl_status.md` 15/26/55/61. `proposal/03_scenario_matrix.md` 0/0/0/1. 열 순서는 (제출 시 외부 근거 필요), (운영 환경에서 확인), (기록 시점 값, 날짜), [근거 필요]이다. |
| proposal 시험, 속성 문서 시험, 핸드오프 링크, S3 재현 1건, 핀 1건을 `/home/box/gate-venv-t/bin/python -m pytest … -q -n 4`로 실행 | 수집 128개. 속성 정의 94, 설계 문서 참조 23, 목차 링크 5, 근거 표시 2, 기준 커밋 1, 핸드오프 링크 1, `test_demo_run_route_has_no_auth_and_isolates_sqlite` 1, `test_live_p339_m1_and_s_pins_unchanged` 1. 두 번 실행 모두 종료 코드 0. 진행 표시 128칸에 실패 문자가 없다. |
| `GATE_OUT=/tmp/q678-ci-gate GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | pytest PASS. 게이트 값 `1609 passed, 0 failed, 1 skipped, 0 errors`. pytest 로그 마지막 줄 `1609 passed, 1 skipped, 29 xfailed in 97.35s`. mutants, roots, gitleaks, p23, rerecord, diffcheck는 SKIP. OVERALL PASS. |
| `git diff --check` | 종료 코드 0 |

재현 시험은 `gateway/tests/test_demo_isolation.py`의 `test_demo_run_route_has_no_auth_and_isolates_sqlite`이다. S3 seed 42로 `POST /demo/run`을 두 번 하고 `audit_root`가 같은지 본다.

핀 시험은 `mesh/tests/test_scenario_m9.py`의 `test_live_p339_m1_and_s_pins_unchanged`이다. 기대 핀은 S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` auto 7 held 1, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` auto 2 held 0, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` auto 1 held 2이다. 시험이 통과했다. 기대값은 그대로다.

변이 검사는 실행하지 않았다. 제품 코드 `gateway/gateway`가 그대로이므로 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

- 보고서 초안 `bb22b1b407ae33a7ce9ee069bb1538f70e28fd0a`
- 문체 표 `bf826f2ab66ec6683e659a17b4e246c9c9e7fa36`
- 문장 수정 `90a7b4c44235d9a92f38d3dfa49bdc5a6e9343b7`
- 결과 기록 `e46bf73731dd1b58b70418887c7a54ec2cba520b`. 이 줄은 그 SHA를 남기는 후속 커밋에 있다.

push하지 않았다.
