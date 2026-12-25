보안 감사 대상

- `gateway/tests/test_properties_nodes_exist.py`는 속성 표의 시험 경로와 노드 정의를 검사한다. 예외 목록과 누락 진단을 확인한다.
- `security/properties.md`는 `LIVE-P502`와 해당 시험 참조를 추가한다. 속성 문장과 참조의 대응을 확인한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6f5673869daf7a0b9786d98f471bdb377bcbace1`이다.

## 최초 실행

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_properties_nodes_exist.py -q -n 4`를 속성 표 수정 전에 실행했다. 시험 1개가 통과했다. `테스트`와 `시험` 열의 130개 행에 있는 참조 133개를 검사했다. 이 중 27개는 노드 이름을 포함했다.

- 첫 실행 실패 행 목록은 비어 있다.
- 기존 행 정정은 0건이다. `LIVE-P502` 정의와 참조를 1행 추가했다.
- `KNOWN_NO_TEST` 전체 목록은 빈 딕셔너리다.

제품 코드 변경이 없어 변이 검사가 필요하지 않다.

## 최종 검증

- `LIVE-P502`를 포함한 131개 행의 참조 134개를 확인했다. 노드 이름을 포함한 참조는 28개다.
- 임시 표에서 매개변수 표기가 붙은 참조가 통과하고, 누락된 파일과 노드가 각각 진단되는 것을 확인했다.
- 새 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_audit_request_pins.py`, `test_pins_inventory.py`를 함께 실행해 120개가 통과했다.
- `scripts/ci_gate.sh --only pytest`에서 1514개가 통과하고 1개가 건너뛰었다.
- `rg -o '^\| (LIVE-P[0-9a-z-]+) \|' security/properties.md | sort | uniq -d`의 출력은 비어 있다.
- 기준 커밋과 변경 범위를 비교해 M1 감사 루트, S1~S3 핀, 기존 시험 기대값의 변경이 0건임을 확인했다.

`q634-properties-nodes-exist` 브랜치의 구현 커밋은 `ffa46861356f98829d2501c2dfb71289c671a580`이다.
