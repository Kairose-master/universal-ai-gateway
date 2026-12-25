보안 감사 대상

- `gateway/tests/test_m9_ports_consistent.py`에서 M9 실행 기본값과 문서 포트의 일치 여부를 검사한다.
- `security/properties.md`에서 LIVE-P511 정의와 시험 노드 연결을 확인한다.
- `handoff/q654-report.md`에 역할별 대조와 시험 결과를 기록한다.

작업 시작 시 `integration/r21`은 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `999457278dabb89db96491c7f86f48b0e8b5410d`다. 동결일은 2026-12-09다.

## 포트 대조

| 역할 | `mesh/launch.py` | 전환 계획 | 광장 대본 | 최종 순서표 |
| --- | --- | --- | --- | --- |
| 게이트웨이 | 9100 | 9100 | 9100 | 9100 |
| 광장 공용 노드 | 9101 | 9101 | 9101 | 9101 |
| 주인 A | 9111 | 9111 | 9111 | 9111 |
| 주인 B | 9112 | 9112 | 9112 | 9112 |
| 주인 C | 9113 | 9113 | 9113 | 9113 |

세 문서에서 각 행의 값을 추출했다. 역할별 불일치는 0건이었다. 전환 계획과 최종 순서표의 2명 실행은 A·B만 사용하고, 3명 실행 또는 건강 검사 예시에는 C가 포함된다. 세 포트 문서는 수정할 줄이 없었다.

`mesh.m9_nodes`는 `mesh.launch.init`의 기본값을 사용한다. `mesh.scenarios.m9_plaza --default-ports`는 `DEFAULT_PORTS`와 3명 구성의 `OWNER_C_PORTS`를 사용한다. 세 문서와 실행 기본값에 19000번대 고정 대체 포트는 없었다. `--default-ports`를 생략한 시나리오는 `free_port()`에서 운영체제가 할당한 포트를 사용한다.

## 실행 결과

| 검사 | 결과 |
| --- | --- |
| 광장 대본 3행의 주인 A를 9111에서 19001로 임시 변경 | 1건 실패, 종료 코드 1. 파일과 줄 번호, 기본값 집합에 없는 19001을 표시했다. |
| 같은 줄의 주인 A를 9111에서 9112로 임시 변경 | 1건 실패, 종료 코드 1. 파일과 줄 번호, `private-A 9112, 기본값 9111`을 표시했다. |
| 원문 복원 뒤 포트 시험과 속성 ID·설계 문서 참조·시험 노드 검사 | `pytest -q -n 4`에서 119건 통과. |
| 기존 `test_live_p480_p481_m9_owner_roots` | 1건 통과. 시드 42로 두 번 실행한 2명 구성의 노드별 감사 루트가 기존 핀과 일치했다. |
| 기존 `test_live_p116_two_demo_runs_have_same_roots_and_steps` | 1건 통과. M1의 두 실행에서 노드별 감사 루트와 18단계 판정이 일치했다. |
| `scripts/ci_audit_roots.py` | `ROOTS 3/3 match`. 공식 S1~S3의 q94 고정값과 일치했다. |
| `scripts/ci_gate.sh --only pytest` | `OVERALL: PASS`, 종료 코드 0. 1595건 통과, 1건 건너뜀, 29건 예상 실패. |
| `git diff --check` 및 기준 대비 경로 대조 | 종료 코드 0. 제품 코드, 감사 루트 핀, 기존 시험 기대값의 변경은 0건이다. |

제품 코드 변경이 0건이므로 `handoff/hr/mutlock2.sh` 대상 변경은 없다.

## 커밋

- 보고서 초안 `e2d67f06374113b14b9e6679940d732b9ab9f4ff`
- 시험과 LIVE-P511 정의 `93c2b79fed55f99982886efc5580cc7fc06dbaab`
- 순서표 M9 행 전체 검사 `af80ef0cabb5caac6094f5bb88146346fbb67f9f`
- 포트 대조와 회귀 확인 결과 `8b976c12e946badf24da7643239a7b830818fc69`
