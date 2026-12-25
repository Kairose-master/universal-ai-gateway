보안 감사 대상

- `web/mesh/tests/test_reason_table.py`에서 `memory_map.js`의 `reasons` 배열을 읽어 `known` 집합을 만든다. 표에 든 모든 코드의 한국어 표시와 원본 코드 보존을 확인한다.
- 같은 시험에서 표에 `future_reason`이 없음을 확인한다. 각 기존 픽스처의 첫 단계 복사본에 이 코드를 넣어 ‘사유 확인 필요’ 표시와 원본 코드 보존을 확인한다.
- `handoff/q525-report.md`에 기준과 검증 결과를 기록한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 결과는 `89f96625ed17a62b45cbcc46801ebb287640a0d1`이다. 이 커밋은 `38fd1df`를 포함한다. 작업 브랜치는 `q525-reason-table-known-derive`다.

속성 ID는 (속성 ID 없음)이다. 기존 시험 표시 기대값과 M1 18단계 감사 루트, 공식 S1~S3 핀을 유지했다. 변경 범위는 시험과 보고서이며 제품 코드 변이 검사는 필요하지 않다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest web/mesh/tests -q` → 13 passed in 3.93s.
- `/home/box/gate-venv-t/bin/python -m pytest web/mesh/tests gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -o addopts= -q -n 4` → 127 passed in 7.00s.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` → 전체 통과. 1476개 통과, 1개 건너뜀, 실패와 오류 각각 0개. 로그는 `/tmp/tmp.3w2QorzaNQ`에 있다.

## 커밋

시험 변경과 검증 결과를 기록한 커밋은 `8c021e903e88766eae32d7fd3f8a259647996645`이다.
