보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/m9-fallback-decision.md` | 판단 항목 11행이다. 각 행은 현재 값, 근거 파일, 확인 명령, 명령 출력 한 줄이다. 값은 순서표 축소 절, q500 보고서, 배치3 x402 진행, 배치5 남은 일에서 옮겼다. q565 보고서가 있어 주인 2명 핀과 포트를 뒤에 붙였다. 표는 값과 명령 출력을 담는다. |
| `handoff/q580-report.md` | 이 보고서다. |

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `a4ff42c906a9e6bad19b13581df8ade57e5b05e3`이다. 그때 `feat/r21-multihost`도 같은 커밋이고 `96d01be`의 자손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q580`, 브랜치는 `q580-m9-fallback-decision-sheet`이다. 이 브랜치의 부모는 그 커밋이다. push하지 않았다. 보고서를 쓰는 시점의 같은 명령은 `af599635fda9b998878286954d25dae2145f0624`를 반환했다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 0건이다. `security/properties.md`의 변경은 0건이다. 같은 시드로 두 번 돌려 감사 루트를 비교하는 시나리오 시험은 기존 `mesh/tests/test_scenario_m9.py`의 `test_live_p330_p334_m9_same_seed` 한 건이다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값의 변경은 0건이다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`의 종료 코드는 0이다. 수집은 속성 ID 정의 94건, 설계 문서 참조 23건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q580-ci2 scripts/ci_gate.sh --only pytest`는 OVERALL FAIL이다. pytest는 2 failed, 1501 passed, 1 skipped, 29 xfailed이다. 실패는 `test_live_p204_scenario_root_pins_cover_run_list`와 `test_live_p462_readme_run_list`이다. 핀 키에 `M9-2owner`가 더 있고, README 감사 루트 대조 행에 `M9-2owner`가 빠졌다. 판단 시트 커밋의 차이는 `handoff/m9-fallback-decision.md` 한 파일이다. README.md와 시험 기대값은 수정 범위 밖이다.
- 변이 검사는 필요 없다. `gateway/gateway` 변경이 0건이라 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

판단 시트 커밋은 `d1f027493e8e75009b9717fec9dc7762e9181698`이다. 이 SHA를 보고서에 적는 커밋은 그 다음이다.
