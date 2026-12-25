보안 감사 대상

- `web/mesh/static/memory_map.js`에 `meetup_multisign_only`의 한국어 설명을 등록했다. `mesh/meetup.py`의 고정 사유를 게이트웨이의 단일 주인 기밀 해제 거절과 공용 노드의 커밋 재검증 거절이 `reason_code`로 전달한다.
- `web/mesh/tests/test_meetup_reason.py`는 M9 픽스처를 메모리에 읽고 거절 단계에 해당 코드를 넣는다. Node의 `layout` 결과에서 “모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요”가 표시되고 “사유 확인 필요”가 표시되지 않음을 확인한다.
- `security/properties.md`의 메모리 지도 사유 표시 표에 새 시험의 속성 `LIVE-P461`을 정의했다.
- `handoff/q544-report.md`에 감사 범위와 검증 결과를 기록했다.

## 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. `feat/r21-multihost`의 시작 SHA도 같다.
- 작업 브랜치는 `q544-map-reason-meetup-multisign`이다.

## 검증

- 지도 사유 표 수정 전에는 새 시험이 “사유 확인 필요”를 받아 실패했다.
- `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.
- `/home/box/gate-venv-t/bin/python -m pytest web/mesh/tests gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins -q -n 4`가 통과했다. 기존 재현성 시험에서 시드 42로 M1과 M3~M9를 각각 두 번 실행해 감사 루트를 핀과 대조했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 통과했다. 1,481건 통과, 1건 건너뜀이다. 공식 S1~S3 감사 루트 핀 시험이 이 실행에 포함됐다.
- `git diff --check`가 통과했다.

## 변경 커밋

- 지도 사유 표, 새 시험, 속성 정의를 담은 커밋은 `c9d630e596adad0e028bbf91b3e55e6c4656804a`이다.
