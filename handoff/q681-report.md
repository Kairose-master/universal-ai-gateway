보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/live.py` | 노드별 마지막 읽기 값과 연속 실패 횟수, 마지막 성공 단계 번호를 관리한다. 한 노드에서 여러 읽기가 실패해도 폴링당 한 번 센다. 상태와 실패 목록은 같이 게시한다. 목록 순서는 지도 노드 순서다. |
| `web/mesh/static/memory_map.js`, `web/mesh/static/memory_map.css` | `?live=1`에서 실패한 노드를 흐리게 표시하고 실패 횟수를 붙인다. 단계가 0개이면 실패한 노드와 횟수를 목록으로 보여 준다. |
| `web/mesh/tests/test_live_map.py` | 시드 42로 모의 공용 노드를 닫아 연속 두 번 읽고 다시 연다. 실패 중 마지막 단계와 기존 필드, 복구 시 빈 목록을 대조한다. 동일한 순서를 두 번 실행해 응답 본문과 본문에 포함된 감사 루트를 바이트 단위로 비교한다. |
| `security/properties.md` | LIVE-P529 정의에 재현 시험 노드를 연결했다. |
| `web/mesh/README.md` | 실패 목록 필드와 폴링 중 표시를 설명한다. |

작업 시작 시점 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 모두 `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`였다. `git merge-base --is-ancestor f10a873 HEAD`가 종료 코드 0을 반환했다. 작업 브랜치는 `q681-mesh-live-stale-nodes`다.

게이트웨이와 공용 상태를 각각 한 번 읽기 전에는 API가 503을 반환한다. 이후 읽기가 실패하면 해당 데이터의 마지막 읽기 값을 사용한다. 개인 노드는 로컬 감사 파일을 한 번 읽은 뒤 파일 누락을 집계한다. 성공 시점에 게시할 단계가 아직 없으면 `last_step`은 `null`이다.

| 확인 | 실행 결과 |
| --- | --- |
| 웹 전체, LIVE-P529, split·trio, 허용 Host | `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`에서 135개 통과. |
| 속성 정의·참조·시험 노드와 감사 루트 핀 | 같은 가상환경에서 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`, `test_pins_inventory.py`, `test_audit_request_pins.py`를 `-q -n 4`로 실행해 120개 통과. M1 픽스처와 공식 S1~S3 핀을 확인했다. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1,609개 통과, 1개 건너뜀. OVERALL PASS. |
| 브라우저 | Chrome DevTools Protocol로 `?live=1`, split·trio 실시간 화면에서 흐림과 `응답 실패 2회`를 확인했다. 기록 재생 split·trio에서는 표시가 없었다. |
| 정적 파일과 기존 핀 | 기준의 JS·CSS SHA-256과 시험의 고정값을 검색해 해시 핀이 없음을 확인했다. 기대값 갱신은 0건이다. 기준 대비 `index.html`, 지도 픽스처, `mesh`, `scripts/scenario_roots.json`의 diff가 비어 있었다. |
| 변경 범위 | `git diff --name-only 9ada1fb`에서 `web/mesh`, `security/properties.md`, 이 보고서만 확인했다. `git diff --check 9ada1fb`가 종료 코드 0을 반환했다. |
| 변이 검사 | pytest 게이트의 mutants 단계는 SKIP이었다. `gateway/gateway` 변경이 없어 변이 검사 대상이 없다. |

변경 커밋

- `94086569e8b093e375be48df11b882668364e3e9` 노드별 실패 집계
- `9071435505821f74cdcf95ebe566849121700fda` 실시간 지도 표시
- `2c30ba210c58587d595f9c32065df6fcf89acfeb` LIVE-P529, README, 재현 시험
- `1768b885814ef4f72951b9d3156c18152e9a80a9` 모의 노드 시험 정리
