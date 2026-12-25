보안 감사 대상

- `gateway/tests/test_scripts_syntax.py`에서 최상위 파일만 찾는 네 가지 패턴과 패턴별 하한을 확인한다. 바이트코드 저장 경로는 pytest의 임시 디렉터리 아래다.
- `security/properties.md`에서 `LIVE-P509` 정의와 `gateway/tests/test_scripts_syntax.py::test_live_p509_scripts_syntax` 연결을 확인한다.
- `handoff/q651-report.md`에서 문법 오류 주입과 원본 복원 결과를 확인한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 모두 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 작업 브랜치는 `q651-scripts-syntax-test`이며 동결일은 2026-12-09다.

## 검사 대상

| 패턴 | 기준 파일 수 | 하한 | 검사 결과 |
| --- | ---: | ---: | --- |
| `scripts/*.sh` | 2 | 2 | `bash -n`, shebang, `set` 검사 통과 |
| `gateway/scripts/*.sh` | 3 | 3 | `bash -n`, shebang, `set` 검사 통과 |
| `scripts/*.py` | 8 | 8 | `py_compile` 통과 |
| `gateway/scripts/*.py` | 23 | 23 | `py_compile` 통과 |

하한은 작업 시작 시 파일 수로 정했다. `EXEMPT`는 비어 있다. 기준 스크립트 36개에서 문법 오류는 0건이었다.

## 실행 결과

| 검증 | 결과 |
| --- | --- |
| 새 문법 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py` | 지정된 가상환경에서 `pytest -q -n 4`로 실행해 119건 통과 |
| 문법 오류 검출 | `gateway/scripts/smoke_container.sh`의 끝에 닫히지 않은 `if true; then`을 추가했다. 새 시험 1건이 실패했고 pytest는 코드 1로 종료했다. `bash -n`은 코드 2와 43행의 `unexpected end of file`을 출력했다. |
| 원본 복원 | 복원 후 해당 스크립트의 `git diff --exit-code`가 코드 0으로 종료했다. 복원한 상태에서 후속 pytest 실행이 통과했다. |
| `mesh/tests/test_rules_registry.py` | 지정된 가상환경에서 `pytest -q -n 4`로 실행해 4건 통과 |
| `scripts/ci_gate.sh --only pytest` | `GATE_PYTHON=/home/box/gate-venv-t/bin/python`, `GATE_JOBS=4`로 실행해 1,525건 통과, 1건 건너뜀, 실패·오류 0건 |
| 기준 대비 변경 범위 | `git diff --name-status f10a873`에 위 세 파일만 표시됐으며 `git diff --check f10a873`가 통과했다. |

전체 pytest 로그는 `/tmp/q651-verification.HdXm6S/gate/pytest.log`에 있다. 문법 오류 검출 로그는 `/tmp/q651-verification.HdXm6S/negative.log`에 있다.

변이 검사 필요 여부는 해당 없음이다. 변경은 시험과 문서에 한정된다.

시험 및 속성 정의 커밋은 `eabde6694a3acbf0de5f10b3596512abe00eff0a`다.
