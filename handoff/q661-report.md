보안 감사 대상

- `gateway/tests/test_audit_request_sections.py`에서 요청서 필수 구성과 백틱 경로를 검사한다.
- `security/properties.md`에서 LIVE-P515 정의와 시험 노드를 확인한다.

작업 시작 시 `wt-r21`의 HEAD는 `6ad68ed236f487fe52c1823b9ea587c6e5afc7a7`이다.
작업 사본의 `integration/r21` 기준 커밋은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다.

구현 커밋은 `60798a1564a5e320072154fa8903e27b1a192dc8`와 `6c6cba61afc87de3aaa9e5d4ac31ba93d28aa8fb`이다.
작업 브랜치는 `q661-audit-request-sections-test`이다. 요청서 원본은 그대로 두었으며 발송하지 않았다. 브랜치를 푸시하지 않았다.

백틱 안에 있는 저장소 상대 경로와 명령의 파일 인자를 확인한다. `cd gateway`로 시작하는 명령의 상대 경로는 `gateway/` 기준으로 해석한다. `memory_map.js`는 `web/mesh/static/memory_map.js`로 연결한다. API 경로, URL, 절대 설치 경로, 파일 패턴과 시험 실행 중 생성하는 파일은 경로 검사에서 제외한다. 기존 초안 첫 줄의 ‘발송 전 사용자 확인 필요’를 발송 전 상태 표기로 인정한다.

| 확인 | 실행 | 결과 |
| --- | --- | --- |
| 작업 기준 | `git merge-base --is-ancestor f10a873 9994572` | 종료 코드 0이다. |
| LIVE-P515, 기존 감사 핀과 문서 속성 참조 | `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_audit_request_sections.py gateway/tests/test_audit_request_pins.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_nodes_exist.py -q -n 4 -o addopts=''` | 121건 통과했다. 기존 핀 시험에서 S1~S3를 같은 시드로 두 번 실행했다. |
| 구성 줄 누락 | 임시 요청서 사본에 `sed '/^actual=/d'`를 적용하고 `test_live_p515_audit_request_sections`를 `-q -n 4`로 실행했다. | 1건 실패하고 종료 코드 1을 반환했다. 오류에 ‘P23 actual 줄’ 누락이 표시됐다. |
| M1 루트 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4` | 1건 통과했다. |
| 전체 pytest | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | 1,599건 통과하고 1건 건너뛰었다. 실패와 오류는 0건이다. |
| P23 트리 비교 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only p23` | 트리 불일치로 실패했다. 워크플로 핀은 `475774c`로 유지되었고 새 시험 파일이 포함된 트리는 `b1daea7`이다. |
| 요청서와 고정 값 | 기준과 구현 커밋 사이에서 요청서, P23 워크플로, 시나리오 핀 파일과 제품 코드를 `git diff --exit-code`로 비교했다. | 종료 코드 0이다. 기존 시험의 기대값도 유지했다. |

`gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh` 변이 검사는 필요하지 않다.
