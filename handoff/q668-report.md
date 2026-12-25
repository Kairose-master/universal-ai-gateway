보안 감사 대상

- `gateway/tests/test_docs_whitespace.py`의 추적 파일 범위, 검사 하한, 기존 강제 줄바꿈 예외를 확인한다.
- `security/properties.md`의 LIVE-P519 정의와 pytest 노드 연결을 확인한다.
- `security/live-threat-model.md`의 110행 끝 공백 제거를 확인한다.
- `handoff/q668-report.md`에 검사 결과와 구현 커밋을 기록한다.

## 작업 기준

- 작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`이며 `f10a873`을 포함한다.
- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `dca18b1b47f6fb3371cf4b1e44eff404504c8265`다.
- 작업 브랜치는 `q668-docs-whitespace-test`다.

## 기준의 위반 목록

| 문서 | 위치 | 처리 |
| --- | --- | --- |
| `gateway/docs/reviews/codex-review-1.md` | 3행 끝 공백 두 칸 | 작성일 다음의 강제 줄바꿈을 KNOWN에 등록한다. |
| `security/live-threat-model.md` | 110행 끝 공백 한 칸 | 해당 공백을 제거한다. |

기준의 추적 마크다운 367개에서 탭과 공백을 섞은 들여쓰기 및 파일 끝 개행 누락은 0건이다.

## 실행 결과

| 확인 | 결과 |
| --- | --- |
| `git ls-files -z -- '*.md'`에서 `handoff/queue/` 제외 후 집계 | 기준 367개, 보고서 포함 368개, 하한 350개 |
| `test_docs_whitespace.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정 가상 환경의 pytest로 `-q -n 4` 실행 | 118개 통과 |
| `README.md` 1행 끝에 공백 한 칸을 추가하고 새 시험을 `-q -n 4`로 실행 | 종료 코드 1, `README.md:1: 줄 끝 공백` 출력. 원본 복원 후 해당 파일의 `git diff --exit-code` 종료 코드 0 |
| `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`를 `-q -n 4`로 실행 | M1 18단계 감사 루트 핀과 공식 S1~S3 핀 확인 시험 1개 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1,601개 통과, 1개 건너뜀, 실패 및 오류 0개 |
| 작업 기준부터 구현 커밋까지 `git diff --check` 실행 | 종료 코드 0 |

제품 코드 변경이 없어 변이 검사는 필요하지 않다.

## 구현 커밋

`b53b2e381d6866a7848ea5dc56c8fe7daea3689a`에 새 시험, 속성 정의, 끝 공백 제거를 커밋했다.
