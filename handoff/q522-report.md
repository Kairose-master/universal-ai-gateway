보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/memory-split/recording-order-r22-final.md` | q485 순서에 M9 장면 0~8과 x402 녹화 화면을 넣었다. 판정과 편집 초는 q485 순서표·보고서, q500 보고서·장면 대본, q505 보고서·리허설에 있는 값이다. q513 재녹화 대상은 M1 지도 행(장면 09·10)과 감사 루트 행(장면 11)에 표시했다. 옛 접두 `91cb169e`, `8ac8b937`, `0c749ace`는 q513이 적은 기존 화면 값이다. 숫자로 적힌 예상 초의 합은 q485의 355초이고, 본편 300초·부록 55초 안을 유지한다. M9의 편집 초는 세 기록에 없어 부록에 두었고 초를 새로 배정하지 않았다. 포트 8768은 `web/x402view/README.md`의 기본값이다. 2026-12-07 24:00 KST 주인 2명 축소 때 바꿀 장면을 따로 적었다. 축소 뒤의 새 루트는 q500에 없어 채우지 않았다. |
| `handoff/q522-report.md` | 이 보고서다. |

기준은 작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` = `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q522`, 브랜치는 `q522-recording-order-final`이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 두 번 실행의 감사 루트 기록은 q500의 M9, q485의 B3 x402, q505의 M3·M5·M7·M8에 있다. 시나리오 시험을 새로 두지 않았다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 기준 커밋 그대로다. 순서표의 M1 전체 루트는 `mesh/fixtures/m1-state.sample.json`과 같고, M9 루트는 `web/mesh/fixtures/m9-state.json` 및 `scripts/scenario_roots.json`의 M9와 같고, B3 루트는 그 파일의 B3·B3-x402와 같다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이다. 수집 수는 속성 ID 정의 91건, 설계 문서 참조 23건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q522-ci scripts/ci_gate.sh --only pytest`는 1476 passed, 1 skipped, 29 xfailed, 43.06초, 게이트 요약 44초, OVERALL PASS다. 로그는 `/tmp/q522-ci`다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

순서표 커밋은 `1a4eb7640525c36618c2f1d6b98e63a52a32246f`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
