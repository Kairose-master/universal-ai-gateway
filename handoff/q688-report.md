보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/static/memory_map.js` | `?view=trio&live=1`의 첫 응답부터 공통 열 배정과 카드 렌더링을 적용한다. 감사 단계가 0개이면 카드와 응답 실패 상태를 표시하며, URL에서 지정한 단계는 첫 감사 단계가 생길 때까지 유지한다. |
| `web/mesh/tests/test_trio_live_view.py` | 고정 관측값을 새 누산기에 두 번 반영한다. `apply_observation`이 만든 0단계와 1단계 상태 JSON을 운영 스크립트의 `drawItems`에 전달해, 노드별 단일 배정과 응답 실패 횟수 및 열 목록 바이트 일치를 확인한다. |
| `security/properties.md` | LIVE-P534를 정의하고 시험 노드를 연결한다. |
| `web/mesh/README.md` | 실시간 trio의 열 배정과 응답 실패 표시를 한 문단으로 설명한다. |
| `handoff/q688-report.md` | 기준 커밋, 실제 노드 확인 결과, 종료한 PID 및 시험 결과를 기록한다. |

작업 시작 기준은 `integration/r21`의 `8eff37242152a8c18ff04a24dedb82d073753cd0`이다. `f10a873`이 기준 커밋의 조상임을 확인했다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `368ea2e2e16758c0e2a66762a0d75551454ba1f4`를 반환했다. 작업 브랜치는 `q688-mesh-trio-live-columns`이고 동결일은 2026-12-09다.

## 실제 노드 확인

시드 42와 실행 ID `q688-live`로 `mesh.launch init`을 실행했다. 루프백에서 `mesh.node`로 네 노드를 띄우고, 생성한 묶음을 `MESH_BUNDLE`로 전달해 지도 서버를 19688에 띄웠다. 헤드리스 Chrome에서 `/?view=trio&live=1`을 열고 폴링으로 다시 그려진 세 열의 DOM과 카드 불투명도를 읽었다. 같은 시점의 `GET /api/live-state` 응답과 카드의 노드 ID를 대조했다. 이 실시간 응답은 A·B 구성이고, C가 있는 정적 상태의 오른쪽 배정은 기존 LIVE-P520 시험이 확인한다.

| 실행 상태 | HTTP | 단계 수 | 왼쪽 | 가운데 | 오른쪽 | `stale_nodes`와 화면 |
| --- | --- | ---: | --- | --- | --- | --- |
| 첫 정상 응답 | 200 | 0 | `private-A` | `gateway`, `shared` | `private-B` | 빈 목록. 모든 카드 불투명도 1. |
| 공용 PID 종료 | 200 | 0 | `private-A` | `gateway`, `shared` | `private-B` | `shared` 실패 1회, `last_step=0`. 공용 카드 불투명도 0.55, 응답 실패 1회 표시. |
| 같은 포트에서 공용 재기동 | 200 | 0 | `private-A` | `gateway`, `shared` | `private-B` | 빈 목록. 공용 카드 불투명도 1로 복귀. |
| `mesh.launch run --role a --step 1`로 개인 A 쓰기 | 200 | 2 | `private-A` | `gateway`, `shared` | `private-B` | 빈 목록. 개인 A 카드 강조, 제목은 ‘단계 2/2 · 개인 메모리 쓰기 허용’. |
| 기록 추가 뒤 공용 PID 종료 | 200 | 2 | `private-A` | `gateway`, `shared` | `private-B` | `shared` 실패 1회, `last_step=2`. 공용 카드 불투명도 0.55, 응답 실패 1회 표시. |

| 프로세스 | 포트 | 실행 및 종료를 확인한 PID |
| --- | ---: | --- |
| 게이트웨이 | 19689 | 3430522 |
| 공용 | 19690 | 3430525, 재기동 3431134 |
| 개인 A | 19691 | 3430527 |
| 개인 B | 19692 | 3430529 |
| 지도 서버 | 19688 | 3430583 |
| Chrome 디버깅 | 19694 | 3430606 |

위 검증에서 띄운 PID에만 종료 신호를 보냈다. 종료 후 표의 모든 포트에서 리스너가 사라졌다.

## 시험 및 해시

- `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`에서 141개가 통과했다.
- `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`와 기존 M1·S1~S3 핀 시험 두 개를 함께 실행해 119개가 통과했다. M1의 18단계 감사 루트와 공식 S1~S3 핀을 유지했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`에서 1609개 통과, 1개 건너뜀을 확인했다.
- `memory_map.js`의 기존 SHA-256 `1af277cbe9b43d8f3c1bb3045bf68b22e656508810f9e7aea4a0d87b3f9e108c`을 고정한 시험은 없었다. 새 SHA-256은 `52d2656d239dfebef2a612aa277906ad5753239ecd0f211009bc68d7eab7903f`이다. 기존 시험 기대값을 유지했다.
- `gateway/gateway` 제품 코드 변경이 없어 변이 검사 대상에 해당하지 않는다. 변이 단계는 실행에서 제외했다.

## 변경 커밋

- `e29b7d6f64048165397b4c51f3437e6e587f500a`에 실시간 trio 렌더링과 사용 문단을 담았다.
- `fd33cc75a3034ebd93d67d47069b091628a0e3ea`에 LIVE-P534 정의와 시험을 담았다.
- `81c321f19f0cc097e3ce193c91f104ee1748e281`에 단계가 생기기 전의 지정 단계 유지를 담았다.
