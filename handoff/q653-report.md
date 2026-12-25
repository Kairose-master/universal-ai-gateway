보안 감사 대상

- `gateway/tests/test_handoff_links_exist.py`에서 문서 위치 기준 경로 해석, 누락 위치 출력, 검사 개수 하한 1,000개를 확인한다.
- `security/properties.md`에서 LIVE-P510 정의와 `test_live_p510_handoff_links_exist` 노드 연결을 확인한다.
- `handoff/proposal-run-check.md`와 `handoff/q602-report.md`에서 아래 세 링크의 경로 변경을 확인한다.
- `handoff/q653-report.md`에 기준 커밋, 수정 내역, 실행 결과를 기록한다.

## 기준

작업 시작 시 `integration/r21`은 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`였다. `f10a873`이 그 조상임을 확인했다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `999457278dabb89db96491c7f86f48b0e8b5410d`를 반환했다. 동결일은 2026-12-09다.

## 기존 누락

| 문서와 행 | 기존 대상 | 확인한 대상 |
| --- | --- | --- |
| `handoff/proposal-run-check.md:749` | `03_scenario_matrix.md` | `../proposal/03_scenario_matrix.md` |
| `handoff/proposal-run-check.md:750` | `03_scenario_matrix.md` | `../proposal/03_scenario_matrix.md` |
| `handoff/q602-report.md:15` | `../../docs/builder.md` | `../docs/builder.md` |

세 경로를 수정하고 `KNOWN_BROKEN`은 비워 뒀다. 검사 대상 마크다운은 242개다. 시험은 한 줄에 적힌 인라인 링크를 읽고 코드 블록과 인라인 코드 예시는 건너뛴다.

## 실행 결과

| 확인 | 결과 |
| --- | --- |
| 기준 링크 검사 | 상대 링크 1,114개 중 대상 파일이 없는 링크 3개를 확인했다. |
| 경로 수정 후 검사 | 상대 링크 1,114개를 확인했다. 누락은 0개였다. |
| 링크 시험과 속성 시험 | 지정 가상환경에서 `test_handoff_links_exist.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`를 `-q -n 4`로 실행했고 119개가 통과했다. |
| 상대 링크 한 건 임시 변경 | `handoff/proposal-run-check.md:749`의 대상을 `../proposal/q653-missing-scenario-matrix.md`로 바꿨다. 링크 시험은 문서와 줄 번호, 누락 대상을 출력하고 종료 코드 1로 실패했다. 원래 링크를 복원한 뒤 위 119개 시험을 다시 실행했다. |
| 감사 루트와 시험 기대값 | 기준 커밋과 변경 파일 목록을 대조했다. M1 18단계 감사 루트와 공식 S1~S3 핀(q94 루트), 기존 시험 기대값에 변경이 없다. |
| 제품 코드 변이 검사 | 기준과 `gateway/gateway`의 차이가 없다. 제품 코드 변이 검사 대상 변경이 없어 `mutlock2.sh` 실행은 생략했다. |
| 빈 검사 범위 | 빈 임시 handoff 디렉터리를 지정해 시험 함수를 실행했다. `상대 링크 검사 0건, 하한 1000건`으로 실패했다. |
| 전체 pytest 게이트 | 지정 가상환경을 `GATE_PYTHON`으로 지정해 `scripts/ci_gate.sh --only pytest`를 실행했다. 종료 코드 0과 `OVERALL: PASS`를 확인했다. 1,595개 통과, 1개 건너뜀, 29개 예상 실패였다. |
| 변경 파일과 공백 | `git diff --name-only`와 `git diff --check`로 기준 대비 변경 범위와 공백 오류가 없음을 확인했다. |

## 커밋

- `68a4f521e6a0bc8551102212a9bab6908117bcdb`에 보고서 초안을 기록했다.
- `99b410edbc136e7a270576908ede9bd0e5bb4e9f`에 상대 경로 수정 세 건을 기록했다.
- `a86b4a7e44c51a39a39dec025f06241c3ab7d523`에 링크 시험과 LIVE-P510 정의를 기록했다.

커밋은 `q653-handoff-links-test`에서 만들었다. 푸시는 하지 않았다.
