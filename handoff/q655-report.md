보안 감사 대상

- `gateway/tests/test_final4_slow_list.py`에서 두 스크립트의 시험 참조와 pytest 수집 결과를 대조한다.
- `security/properties.md`에 LIVE-P512를 정의하고 시험 노드를 연결한다.
- `handoff/q655-report.md`에 기준과 실행 결과를 기록한다.

작업 시작 시 `integration/r21`은 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`였다.
`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `999457278dabb89db96491c7f86f48b0e8b5410d`였다.
`f10a873`이 시작 기준의 조상임을 확인했다. 작업 브랜치는 `q655-final4-slow-list-test`이고 동결일은 2026-12-09다.

## 감사 확인 지점

- `test_live_p512_gate_test_references`는 `final4.sh`의 단계 디렉터리 여섯 개와 `ci_gate.sh`의 C4 세션 분리 파일을 확인한다. 명시한 파일을 중복 제거해 `pytest --collect-only -q`에 한 번 전달한다. 노드 ID와 역선택 대상은 수집 결과와 대조하고 `-k`의 이름은 각각 확인한다.
- 기준의 `final4.sh`는 pytest 시간 로그에서 느린 목록을 만든다. 두 스크립트의 명시 경로에서 어긋난 이름은 발견되지 않았다. CI 게이트의 조건부 `test_attacks_c4.py` 패턴과 같은 이름의 원본은 `security/live-regression/attacks/`에 있고, C4 세션 분리 파일이 현재 작업 사본에 있어 해당 패턴을 적용하는 분기는 실행되지 않는다.
- 작업 브랜치의 변경 파일은 위 목록 세 개다. M1 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값을 유지했다. 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh` 실행은 필요하지 않다.

## 실행 결과

| 검사 | 결과 |
| --- | --- |
| 새 시험, 문서 속성 ID 시험 두 개, 속성 표 노드 시험을 `-q -n 4`로 실행 | 119개 통과 |
| 실제 pytest 시간 로그 두 개로 `final4.sh`의 목록 생성 블록 실행 | 시간 행 6개의 노드가 수집 목록에 있었다. 두 모드에서 가장 오래 걸린 노드는 `tests/live/test_c4_session_split.py::test_p61_read_taint_stays_in_read_session`이었다. |
| 정상 노드 ID, 등호형 역선택, 복합 키워드를 임시 사본에 추가 | 종료 코드 0 |
| `final4.sh` 시험 파일명 오타 주입 | 종료 코드 1, 시험 파일 누락 |
| `final4.sh` 노드 ID 오타 주입 | 종료 코드 1, 수집된 노드 누락 |
| `final4.sh`의 `--deselect=` 대상 오타 주입 | 종료 코드 1, 수집된 노드 누락 |
| `final4.sh`의 `-k` OR 식에 오타 주입 | 종료 코드 1, 키워드 대상 누락 |
| `ci_gate.sh` 시험 경로 오타 주입 | 종료 코드 1, 시험 파일 누락 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` | 종료 코드 0, OVERALL PASS. 1595개 통과, 1개 건너뜀, 29개 예상 실패. pytest 외 단계는 SKIP. |
| 시작 기준부터 구현 커밋까지 `git diff --check` | 종료 코드 0 |

느린 목록 검사는 C4 시험 한 개에서 생성한 실제 시간 로그를 사용했다. 오타 검사는 커밋을 내보낸 임시 사본에서 새 시험을 실제 실행해 확인했다.

## 커밋

- 보고서 초안 `509a5a8cbaed2e5e1e482edbcfcb9077b74f2115`
- 시험과 속성 연결 `8fd0e2838a6a41716699ce05148709caaa94bf78`
- 역선택과 키워드 범위 검사 보완 `62ba85860cb3c75b35b9f6f5a5dd517cb270e2c7`
