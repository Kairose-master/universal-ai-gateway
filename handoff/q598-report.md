보안 감사 대상

- `proposal/02_impl_status.md`의 시험 수와 기준 커밋을 갱신했다. 2026-12-01 실행 이력의 시험 수는 기록 시점 값으로 남겼다. 감사자는 pytest 수집·통과·건너뜀·예상 실패 건수와 mutation 표식 통과 수를 아래 실행 결과에 대조한다.
- `proposal/03_scenario_matrix.md`의 기준 커밋과 확장 런 표를 갱신했다. 감사자는 확장 런 목록을 `scripts/ci_scenario_roots.py`의 `RUN_NAMES`와 대조한다.
- `handoff/q598-report.md`에 재측정 결과와 q554 행 번호를 기록했다.

## 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 출력은 `b2f8c56848b92e6e8226d9a2228573344ed2a7a4`였다. `integration/r21`과 작업 사본의 시작 HEAD도 같은 SHA였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse --short HEAD` 출력은 `b2f8c56`이었다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q598`이며 브랜치는 `q598-proposal-numbers-apply`다. 동결일은 2026-12-09다.
- 속성 ID 없음.

## q554 대조표 반영

파일 열의 `02`는 `proposal/02_impl_status.md`, `03`은 `proposal/03_scenario_matrix.md`다. 줄 번호는 변경 후 기준이다.

| q554 번호 | 파일 | 반영 줄 | 반영 내용 |
| --- | --- | --- | --- |
| 1 | 02 | 5, 77, 139 | 현재 게이트 결과를 77행에 기록했다. 5·25·60·139행의 319개는 기록 시점 값이다. |
| 2 | 02 | 77 | 현재 수집 1,537개와 pytest 요약을 기록했다. 당시 수집 319개는 기록 시점 값이다. |
| 3 | 02 | 78 | mutation 표식과 파일별 실행에서 각각 18개가 통과했다. 60행의 24개는 기록 시점 값이다. |
| 4 | 02 | 77–78 | 현재 게이트와 mutation 통과 수를 기록했다. 39·46·55행의 145·278·311개와 mutation 23·24개는 기록 시점 값이다. |
| 7 | 02 | 80, 150 | MCP stdio handshake 10개가 통과했다. |
| 9 | 02 | 80 | MCP 관련 세 파일에서 11·10·1개, 합계 22개가 통과했다. |
| 10 | 02 | 81, 143 | SQLite 메모리 속성 시험 13개가 통과했다. |
| 11 | 02 | 82 | S1 속성 시험 26개가 통과했다. |
| 12 | 02 | 82 | S2 속성 시험 19개가 통과했다. |
| 13 | 02 | 82 | S3 속성 시험 28개가 통과했다. |
| 21 | 02 | 89 | 데모 실행 제한 시험 8개가 통과했다. |
| 29 | 02, 03 | 02의 4, 03의 4·80 | 기준 커밋을 `b2f8c56`으로 갱신했다. |
| 30 | 03 | 80, 90–92, 94–96 | q554가 지목한 5개 런과 기준 트리에 추가된 `M9-2owner`를 반영했다. 총 13개 런에서 감사 루트가 일치했다. |

## 검증

- 전체 게이트는 저장소 루트에서 `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=<임시 디렉터리> scripts/ci_gate.sh --only pytest`로 실행했다. 첫 실행은 1,506개 통과, 1개 실패, 1개 건너뜀, 29개 예상 실패였다. 실패한 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`에서 주소 충돌(`Errno 98`)이 발생했다. 같은 명령을 단독으로 다시 실행한 결과는 PASS였다. 게이트 요약은 1,507개 통과, 0개 실패, 1개 건너뜀, 0개 오류이며 상세 로그는 `1507 passed, 1 skipped, 29 xfailed in 35.51s`였다.
- `gateway/`에서 `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest --collect-only -q -p no:cacheprovider -o addopts=`로 1,537개를 수집했다. 같은 환경에서 `-m mutation -q -n 4 -p no:cacheprovider -o addopts=`로 18개가 통과했다. 파일별 실행은 `-m mutation`을 해당 시험 파일 경로로 바꿔 같은 옵션으로 실행했다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4`는 종료 코드 0이었다. 감사 루트 시험은 M1을 같은 시드로 두 번 실행하고 노드별 루트와 레코드 수를 기존 픽스처의 핀에 대조했다.
- 절대 경로 `PYTHONPATH=$PWD/gateway:$PWD`로 `scripts/ci_audit_roots.py`와 `scripts/ci_scenario_roots.py`를 실행했다. 공식 S1~S3는 q94 핀과 3/3 일치했다. 확장 런 13개는 각각 시드 42의 두 실행 결과와 기존 핀이 일치했다.
- 변경은 기획서와 보고서에 한정했다. M1 18단계 감사 루트, 공식 S1~S3 핀과 기존 시험의 기대값을 유지했다. 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`로 실행하는 변이 검사는 필요 없다.

## 변경 커밋

기획서 두 파일과 보고서를 반영한 커밋은 `58e6b11cf1a69823ed82dd9cdc79ca36842b3886`이다. 이 SHA는 후속 보고서 커밋에 기록했다.
