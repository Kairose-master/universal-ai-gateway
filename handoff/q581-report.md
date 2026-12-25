보안 감사 대상

변경 파일: `handoff/security-audit-r22-request.md`

감사자가 봐야 할 지점:

1. 첫 줄은 `초안, 발송 전 사용자 확인 필요`이다. 이 초안은 보내지 않았다.
2. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6b38ff3de43fb89989846e89a7013145f89cbcc4`이다. 그 시점의 `integration/r21`과 `feat/r21-multihost`도 이 커밋이다. 동결은 2026-12-09이다. 작업 사본은 `/workspace/kakao-gateway/wt-q581`이고 브랜치는 `q581-audit-request-add-missing`이다.
3. 표에 q572 누락 4개와 q565·q568·q569 파일을 더했다. 커밋은 `git log -1 -- 파일`이다.

| 영역 | 파일 | 바뀐 커밋 | 속성 ID |
| --- | --- | --- | --- |
| P23 게이트웨이 트리 | `.github/workflows/live-p23.yml` | `6b38ff3` | LIVE-P23 |
| 빌더 배포 점검 | `deploy/Dockerfile` | `808b448` | (속성 ID 없음) |
| 빌더 배포 점검 | `deploy/Dockerfile.dockerignore` | `808b448` | (속성 ID 없음) |
| 빌더 배포 점검 | `deploy/smoke_local.py` | `4a4a2bd` | LIVE-P472 |
| M9 주인 2명 | `mesh/scenarios/m9_plaza.py` | `0065097` | LIVE-P480, LIVE-P481 |
| M9 주인 2명 | `scripts/ci_scenario_roots.py` | `0065097` | LIVE-P480 |
| M9 주인 2명 | `scripts/scenario_roots.json` | `0065097` | LIVE-P480, LIVE-P481 |
| x402 변형과 녹화 화면 | `web/x402view/server.py` | `a35ecbf` | LIVE-P452 |
| 빌더 배포 점검 | `.github/workflows/deploy-smoke.yml` | `07fe9b1` | LIVE-P490 |

4. `live-p23.yml`의 `expected_tree`는 `c36dba3dbf4624916ea6a52268e42060ab67a864`이다. 요청서 재현 절의 `expected`와 `actual`도 이 값이다. `git rev-parse HEAD:gateway`와 같다.
5. `mesh/scenarios/m9_plaza.py`의 `--owners 2`는 주인 A·B와 런 ID `m9-2owner`이다. 같은 시드 두 번의 네 노드 감사 루트는 `M9-2owner` 핀과 같다. `--owners` 기본값 3의 결과 JSON은 `web/mesh/fixtures/m9-state.json`과 바이트가 같다. 시험은 `test_live_p480_p481_m9_owner_roots` 한 건이다.
6. `web/x402view/server.py`는 소켓을 열기 전에 `x402.network`를 본다. 허용 값은 `mock:test`와 `eip155:84532`이다. 그 밖 값은 종료 코드 2와 표준 오류 안내 한 줄이다. 필드가 없으면 `mock:test`로 처리한다. `67f0f2e` 행의 LIVE-P452 문장은 그 커밋의 예상 실패를 가리키고, 종료 코드 2 확인은 `a35ecbf` 행에 있다.
7. `deploy-smoke.yml`의 데모 점검 단계는 `--network none` 빌더 컨테이너 안에서 `docker exec`로 `deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`를 실행한다.
8. `deploy/Dockerfile`과 `deploy/Dockerfile.dockerignore`는 `deploy/endpoint_check.py`를 이미지 `deploy/`와 빌드 컨텍스트 허용 목록에 넣는다. `deploy/smoke_local.py`의 `check_demo`는 시나리오 반복 앞에 데모 표면 점검을 호출한다.
9. 속성 ID는 기존 정의이다. `security/properties.md`는 고치지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 기존 값이다.

## 기준

부모는 `6b38ff3de43fb89989846e89a7013145f89cbcc4`이다. q560~q572 병합이 이 커밋에 들어 있다. push하지 않았다.

수정한 수용 파일은 `handoff/security-audit-r22-request.md`이다. 보고서는 `handoff/q581-report.md`이다.

## 시험

제품 코드와 시험을 수정하지 않았다. 시나리오 시험을 새로 두지 않았다. `gateway/gateway` 제품 코드 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

- `cd gateway && env -u PYTHONPATH /home/box/gate-venv-t/bin/python -m pytest tests/test_audit_request_pins.py tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py tests/test_deploy_smoke_workflow.py -q -n 4`는 통과했다. P23 `expected`·`actual`과 S1~S3 접두사가 요청서와 같다.
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_dockerfile.py deploy/tests/test_smoke_local.py mesh/tests/test_scenario_m9_two_owners.py web/x402view/tests/test_host_network.py -q -n 4`는 통과했다. M9 주인 2명 시험 한 건이 같은 시드 두 번과 기본 실행 픽스처 바이트를 본다.
- `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9-2owner`는 `M9-2owner 감사 루트 일치`이고 종료 코드 0이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q581-p23 scripts/ci_gate.sh --only p23`는 PASS이고 값은 `c36dba3dbf4624916ea6a52268e42060ab67a864`이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_DIFF_BASE=716bcf8 GATE_OUT=/tmp/q581-pytest scripts/ci_gate.sh --only pytest`는 OVERALL PASS이다. pytest 로그는 1503 passed, 1 skipped, 29 xfailed이다.

## 커밋

요청서와 보고서 본문 커밋은 `df14f01459a22e7726193aa88bd5d7c73da6bbe6`이다. 이 SHA 기록은 그 다음 커밋이다. push하지 않았다.
