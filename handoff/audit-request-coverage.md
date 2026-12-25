# 716bcf8 이후 감사 요청서 표 대조

요청서 `handoff/security-audit-r22-request.md`는 고치지 않았다. 이 대조는 외부로 보내지 않는다.

대조 명령은 `git diff --name-only 716bcf8..HEAD`이다. `716bcf8`은 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. HEAD는 `4fd436b698fed5f049c034497a77e7f49537c9ca`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`도 이 값이다. 동결은 2026-12-09이다. `716bcf8..HEAD`에 q560~q568 커밋은 없다.

요청서 본문은 기준 커밋을 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`로 적고, 표에 더한 차이를 `716bcf8..45f2ddf`의 `gateway/gateway`, `mesh`, `web`, `deploy`, `scripts`로 적는다. 이번 대조의 끝은 `4fd436b`이고 경로 뿌리에 `.github`와 `cloud`를 포함한다.

범위는 그 차이가 `gateway/gateway/`, `mesh/`, `web/`, `deploy/`, `scripts/`, `.github/`, `cloud/`로 시작하는 파일이다. 경로 성분에 `tests`가 있거나 파일 이름이 `test_`로 시작하면 시험에서 뺀다. `cloud/` 아래 변경은 0건이다. 모은 파일은 49개이다.

요청서 표의 파일 열은 `|`로 나눈 두 번째 칸의 백틱 경로이다. 49개 중 45개는 그 열에 있다. 없는 파일은 4개이다.

변경 요지는 `git log -p 716bcf8..HEAD -- <파일>`로 확인했다. 속성 ID는 기존 정의와 (속성 ID 없음)만 적는다. `security/properties.md`는 고치지 않았다.

## 누락 목록

| 파일 | 커밋 | 변경 요지 | 속성 ID | 시험 파일 |
| --- | --- | --- | --- | --- |
| `.github/workflows/live-p23.yml` | `cf74eaa`, `782ceda`, `836d72a`, `9b32a43`, `ad92f5a`, `a7c24fa`, `872902b`, `09068e3`, `45f2ddf`, `969ac2f` | `expected_tree` 한 줄을 `2783a535403cf9a62d8fc2c1efd7a1d7a60989f1`에서 `9099738853ecf514800854c5ce651bdd1b120076`로 갱신했다. 10개 커밋이 그 줄만 바꿨고 마지막은 `969ac2f`이다. 현재 `git rev-parse HEAD:gateway`와 같다. 요청서 재현 절의 expected와 actual은 `45f2ddf`의 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`이다. | LIVE-P23 | `.github/workflows/live-p23.yml`. 실행 확인은 `scripts/ci_gate.sh`의 p23 단계와 `scripts/final4.sh`이다. |
| `deploy/Dockerfile` | `808b448` | `COPY` 원본에 `deploy/endpoint_check.py`를 넣어 이미지의 `deploy/`로 복사한다. | (속성 ID 없음) | `deploy/tests/test_builder_dockerfile.py`의 `test_builder_copies_endpoint_check` |
| `deploy/Dockerfile.dockerignore` | `808b448` | 빌드 컨텍스트 허용 목록에 `!deploy/endpoint_check.py`를 추가한다. | (속성 ID 없음) | `deploy/tests/test_builder_dockerfile.py`의 `test_builder_copies_endpoint_check` |
| `deploy/smoke_local.py` | `4a4a2bd` | `check_demo`가 시나리오 반복 전에 `endpoint_check.check_endpoints(client, surface="demo")`를 호출한다. 실패 항목이 있으면 메서드, 경로, 예상 상태, 실제 상태, 응답 길이로 `RuntimeError`를 낸다. | LIVE-P472 | `deploy/tests/test_smoke_local.py`의 `test_live_p472_smoke_uses_demo_endpoint_result` |

## 표에 있던 파일

`deploy/BUILDER.md`, `deploy/endpoint_check.py`, `gateway/gateway/enforce.py`, `gateway/gateway/x402_binding.py`, `mesh/DESIGN.md`, `mesh/README.md`, `mesh/assistant.py`, `mesh/gateway_node.py`, `mesh/launch.py`, `mesh/m9_nodes.py`, `mesh/mcp_adapter.py`, `mesh/meetup.py`, `mesh/owner_cli.py`, `mesh/private_node.py`, `mesh/rules/care_status.py`, `mesh/rules/deal_offer.py`, `mesh/rules/meeting_decision.py`, `mesh/rules/meetup_propose.py`, `mesh/rules/plaza_profile.py`, `mesh/rules/team_status.py`, `mesh/rules/work_handoff.py`, `mesh/scenarios/a2_decision.py`, `mesh/scenarios/b1_handoff.py`, `mesh/scenarios/b4_care.py`, `mesh/scenarios/b5_notice.py`, `mesh/scenarios/m9_plaza.py`, `mesh/shared_node.py`, `scripts/ci_gate.sh`, `scripts/ci_scenario_roots.py`, `scripts/final4.sh`, `scripts/rerecord_scan.py`, `scripts/scenario_roots.json`, `web/chat/server.py`, `web/mesh/README.md`, `web/mesh/fixtures/m3-state.json`, `web/mesh/fixtures/m5-state.json`, `web/mesh/fixtures/m7-state.json`, `web/mesh/fixtures/m8-state.json`, `web/mesh/fixtures/m9-state.json`, `web/mesh/live.py`, `web/mesh/server.py`, `web/mesh/static/memory_map.js`, `web/x402view/README.md`, `web/x402view/index.html`, `web/x402view/server.py`.

이 45개이다.
