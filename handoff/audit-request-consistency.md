# 감사 요청서 대조

요청서는 `handoff/security-audit-r22-request.md`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 같은 값이 이 브랜치의 부모이다. 동결은 2026-12-09이다. 이 대조는 외부로 보내지 않는다.

P23 `expected`와 `actual`은 `git rev-parse HEAD:gateway`의 `87a29e895210e392d9d7d8aeffad2114ebfec639`와 `.github/workflows/live-p23.yml`의 expected_tree와 같다. 요청서의 그 두 줄은 고치지 않았다.

표는 1137행이다. 일치 1126행, 불일치 11행이다.

## 불일치

- 5행 커밋 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`: 45f2ddf63d07 조상 예 부모 1 작업 시작 HEAD f10a87364a1d
- 104행 개수 `본문 런 목록`: 본문 12, 현재 13, 본문에 없는 런 M9-2owner
- 105행 개수 `런 12개`: scenario_roots.json 13키, --help 13개 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia
- 107행 개수 `네 가지`: 감사 루트 핀의 런 이름은 메시 시나리오 기본 런 일곱 가지(M3~M9), M8 모의 카카오 런, M9 주인 2명 런, B3 결제 런 네 가지를 합한 13개 런의 집합과 같다.
- 152행 속성 ID `LIVE-P360`: 정의 행 없음
- 155행 속성 ID `LIVE-P360`: 정의 행 없음
- 156행 속성 ID `LIVE-P360`: 정의 행 없음
- 193행 핀 `c36dba3dbf46`: 6b38ff3:gateway와 같음
- 272행 개수 `재현 출력 12줄`: 문서 M3 M4 M5 M6 M7 M8 M9 M8-kakao B3 B3-x402 B3-x402-v1 B3-x402-sepolia; 실행 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia; 문서에 없는 런 M9-2owner
- 293행 핀 `7a42755f8d7c`: 45f2ddf:gateway와 같음
- 304행 핀 `7a42755f8d7c`: 45f2ddf:gateway와 같음

| 줄 | 항목 | 확인 명령 | 실제 | 판정 |
| --- | --- | --- | --- | --- |
| 5 | 경로 deploy | `test -d deploy` | 디렉터리 | 일치 |
| 5 | 경로 gateway/gateway | `git cat-file -e HEAD:gateway/gateway` | gateway/gateway | 일치 |
| 5 | 경로 handoff/r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 5 | 경로 handoff/r22-batch4-report.md | `git cat-file -e HEAD:handoff/r22-batch4-report.md` | handoff/r22-batch4-report.md | 일치 |
| 5 | 경로 mesh | `test -d mesh` | 디렉터리 | 일치 |
| 5 | 경로 scripts | `test -d scripts` | 디렉터리 | 일치 |
| 5 | 경로 web | `test -d web` | 디렉터리 | 일치 |
| 5 | 커밋 45f2ddf63d0795aac709c1e7bd68d2612aa4a70e | `git rev-parse --verify 45f2ddf63d0795aac709c1e7bd68d2612aa4a70e^{commit}` | 45f2ddf63d07 조상 예 부모 1 작업 시작 HEAD f10a87364a1d | 불일치 |
| 5 | 커밋 716bcf8 | `git rev-parse --verify 716bcf8^{commit}` | 716bcf87af87 조상 예 부모 1 | 일치 |
| 5 | 개수 누락 4개 | `git cat-file -e HEAD:deploy/Dockerfile` | 요청서와 작업 사본 4/4 | 일치 |
| 13 | 경로 gateway/gateway/host_check.py | `git cat-file -e HEAD:gateway/gateway/host_check.py` | gateway/gateway/host_check.py | 일치 |
| 13 | 경로 q487-report.md | `git cat-file -e HEAD:handoff/q487-report.md` | handoff/q487-report.md | 일치 |
| 13 | 경로 tests/test_host_check.py | `git cat-file -e HEAD:gateway/tests/test_host_check.py` | gateway/tests/test_host_check.py | 일치 |
| 13 | 커밋 3f3ec9f | `git rev-parse --verify 3f3ec9f^{commit}` | 3f3ec9fd4792 조상 예 부모 1 gateway/gateway/host_check.py 변경 | 일치 |
| 14 | 속성 ID LIVE-P370 | `rg -n --fixed-strings '/ LIVE-P370 /' security/properties.md gateway/docs/contract.md` | security/properties.md:579 | 일치 |
| 14 | 경로 gateway.host_check.INVALID_HOST_BODY | `git cat-file -e HEAD:gateway/gateway/host_check.py` | gateway/gateway/host_check.py INVALID_HOST_BODY | 일치 |
| 14 | 경로 q509-report.md | `git cat-file -e HEAD:handoff/q509-report.md` | handoff/q509-report.md | 일치 |
| 14 | 경로 web/chat/server.py | `git cat-file -e HEAD:web/chat/server.py` | web/chat/server.py | 일치 |
| 14 | 경로 web/chat/tests/test_host_body_same.py | `git cat-file -e HEAD:web/chat/tests/test_host_body_same.py` | web/chat/tests/test_host_body_same.py | 일치 |
| 14 | 커밋 bf910aa | `git rev-parse --verify bf910aa^{commit}` | bf910aa38d93 조상 예 부모 1 web/chat/server.py 변경 | 일치 |
| 14 | 개수 상태 코드 400 | `rg -n '"status": 400' gateway/gateway/host_check.py` | status 400 있음 | 일치 |
| 15 | 시험 노드 web/mesh/tests/test_host_check.py::test_listed_host_returns_200_and_unlisted_host_returns_400 | `rg -n '^def test_listed_host_returns_200_and_unlisted_host_returns_400\b' web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py:46 | 일치 |
| 15 | 경로 gateway.host_check | `git cat-file -e HEAD:gateway/gateway/host_check.py` | gateway/gateway/host_check.py | 일치 |
| 15 | 경로 q487-report.md | `git cat-file -e HEAD:handoff/q487-report.md` | handoff/q487-report.md | 일치 |
| 15 | 경로 q495-report.md | `git cat-file -e HEAD:handoff/q495-report.md` | handoff/q495-report.md | 일치 |
| 15 | 경로 web/mesh/server.py | `git cat-file -e HEAD:web/mesh/server.py` | web/mesh/server.py | 일치 |
| 15 | 경로 web/mesh/tests/test_host_check.py | `git cat-file -e HEAD:web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py | 일치 |
| 15 | 커밋 cb171e1 | `git rev-parse --verify cb171e1^{commit}` | cb171e148891 조상 예 부모 1 web/mesh/server.py 변경 | 일치 |
| 16 | 시험 노드 web/mesh/tests/test_host_check.py::test_ipv6_loopback_host_and_explicit_allow_list | `rg -n '^def test_ipv6_loopback_host_and_explicit_allow_list\b' web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py:80 | 일치 |
| 16 | 경로 q495-report.md | `git cat-file -e HEAD:handoff/q495-report.md` | handoff/q495-report.md | 일치 |
| 16 | 경로 web/mesh/server.py | `git cat-file -e HEAD:web/mesh/server.py` | web/mesh/server.py | 일치 |
| 16 | 경로 web/mesh/tests/test_host_check.py | `git cat-file -e HEAD:web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py | 일치 |
| 16 | 커밋 4a3431c | `git rev-parse --verify 4a3431c^{commit}` | 4a3431c61f3f 조상 예 부모 1 web/mesh/server.py 변경 | 일치 |
| 22 | 속성 ID LIVE-P131 | `rg -n --fixed-strings '/ LIVE-P131 /' security/properties.md gateway/docs/contract.md` | security/properties.md:362 | 일치 |
| 22 | 속성 ID LIVE-P132 | `rg -n --fixed-strings '/ LIVE-P132 /' security/properties.md gateway/docs/contract.md` | security/properties.md:363 | 일치 |
| 22 | 속성 ID LIVE-P133 | `rg -n --fixed-strings '/ LIVE-P133 /' security/properties.md gateway/docs/contract.md` | security/properties.md:364 | 일치 |
| 22 | 경로 mesh/shared_node.py | `git cat-file -e HEAD:mesh/shared_node.py` | mesh/shared_node.py | 일치 |
| 22 | 경로 mesh/tests/test_shared_write_rules.py | `git cat-file -e HEAD:mesh/tests/test_shared_write_rules.py` | mesh/tests/test_shared_write_rules.py | 일치 |
| 22 | 경로 q470-report.md | `git cat-file -e HEAD:handoff/q470-report.md` | handoff/q470-report.md | 일치 |
| 22 | 커밋 7a83d32 | `git rev-parse --verify 7a83d32^{commit}` | 7a83d32b8f86 조상 예 부모 1 mesh/shared_node.py 변경 | 일치 |
| 23 | 속성 ID LIVE-P203 | `rg -n --fixed-strings '/ LIVE-P203 /' security/properties.md gateway/docs/contract.md` | security/properties.md:390 | 일치 |
| 23 | 시험 노드 mesh/tests/test_rules_registry.py::test_live_p203_added_rule_prefix_rejects_general_write | `rg -n '^def test_live_p203_added_rule_prefix_rejects_general_write\b' mesh/tests/test_rules_registry.py` | mesh/tests/test_rules_registry.py:158 | 일치 |
| 23 | 경로 mesh.common.RULES | `git cat-file -e HEAD:mesh/common.py` | mesh/common.py RULES | 일치 |
| 23 | 경로 mesh/shared_node.py | `git cat-file -e HEAD:mesh/shared_node.py` | mesh/shared_node.py | 일치 |
| 23 | 경로 mesh/tests/test_rules_registry.py | `git cat-file -e HEAD:mesh/tests/test_rules_registry.py` | mesh/tests/test_rules_registry.py | 일치 |
| 23 | 경로 q486-report.md | `git cat-file -e HEAD:handoff/q486-report.md` | handoff/q486-report.md | 일치 |
| 23 | 커밋 2c6878d | `git rev-parse --verify 2c6878d^{commit}` | 2c6878dac147 조상 예 부모 1 mesh/shared_node.py 변경 | 일치 |
| 24 | 속성 ID LIVE-P410 | `rg -n --fixed-strings '/ LIVE-P410 /' security/properties.md gateway/docs/contract.md` | security/properties.md:637 | 일치 |
| 24 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected | `rg -n '^def test_live_p410_single_owner_meetup_declassify_is_rejected\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:78 | 일치 |
| 24 | 경로 mesh/shared_node.py | `git cat-file -e HEAD:mesh/shared_node.py` | mesh/shared_node.py | 일치 |
| 24 | 경로 mesh/tests/test_meetup_multisign_only.py | `git cat-file -e HEAD:mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py | 일치 |
| 24 | 경로 q517-report.md | `git cat-file -e HEAD:handoff/q517-report.md` | handoff/q517-report.md | 일치 |
| 24 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 mesh/shared_node.py 변경 | 일치 |
| 25 | 속성 ID LIVE-P220 | `rg -n --fixed-strings '/ LIVE-P220 /' security/properties.md gateway/docs/contract.md` | security/properties.md:381 | 일치 |
| 25 | 시험 노드 mesh/tests/test_scenario_m4.py::test_live_p200_m4_judgments_and_same_seed_roots | `rg -n '^def test_live_p200_m4_judgments_and_same_seed_roots\b' mesh/tests/test_scenario_m4.py` | mesh/tests/test_scenario_m4.py:65 | 일치 |
| 25 | 경로 mesh/scenarios/a4_protect.py | `git cat-file -e HEAD:mesh/scenarios/a4_protect.py` | mesh/scenarios/a4_protect.py | 일치 |
| 25 | 경로 mesh/tests/test_scenario_m4.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m4.py` | mesh/tests/test_scenario_m4.py | 일치 |
| 25 | 경로 r22-batch2-report.md | `git cat-file -e HEAD:handoff/r22-batch2-report.md` | handoff/r22-batch2-report.md | 일치 |
| 25 | 커밋 c38392b | `git rev-parse --verify c38392b^{commit}` | c38392b71d7d 조상 예 부모 1 mesh/scenarios/a4_protect.py 변경 | 일치 |
| 31 | 속성 ID LIVE-P200 | `rg -n --fixed-strings '/ LIVE-P200 /' security/properties.md gateway/docs/contract.md` | security/properties.md:378 | 일치 |
| 31 | 속성 ID LIVE-P201 | `rg -n --fixed-strings '/ LIVE-P201 /' security/properties.md gateway/docs/contract.md` | security/properties.md:379 | 일치 |
| 31 | 속성 ID LIVE-P202 | `rg -n --fixed-strings '/ LIVE-P202 /' security/properties.md gateway/docs/contract.md` | security/properties.md:380 | 일치 |
| 31 | 경로 mesh/rules/__init__.py | `git cat-file -e HEAD:mesh/rules/__init__.py` | mesh/rules/__init__.py | 일치 |
| 31 | 경로 mesh/tests/test_rules_registry.py | `git cat-file -e HEAD:mesh/tests/test_rules_registry.py` | mesh/tests/test_rules_registry.py | 일치 |
| 31 | 경로 q472b-report.md | `git cat-file -e HEAD:handoff/q472b-report.md` | handoff/q472b-report.md | 일치 |
| 31 | 커밋 abd98be | `git rev-parse --verify abd98be^{commit}` | abd98bedba11 조상 예 부모 1 mesh/rules/__init__.py 변경 | 일치 |
| 32 | 속성 ID LIVE-P200 | `rg -n --fixed-strings '/ LIVE-P200 /' security/properties.md gateway/docs/contract.md` | security/properties.md:378 | 일치 |
| 32 | 속성 ID LIVE-P202 | `rg -n --fixed-strings '/ LIVE-P202 /' security/properties.md gateway/docs/contract.md` | security/properties.md:380 | 일치 |
| 32 | 시험 노드 mesh/tests/test_rules_registry.py::test_live_p202_rules_table_rejects_runtime_writes | `rg -n '^def test_live_p202_rules_table_rejects_runtime_writes\b' mesh/tests/test_rules_registry.py` | mesh/tests/test_rules_registry.py:124 | 일치 |
| 32 | 경로 mesh.common.RULES | `git cat-file -e HEAD:mesh/common.py` | mesh/common.py RULES | 일치 |
| 32 | 경로 mesh/common.py | `git cat-file -e HEAD:mesh/common.py` | mesh/common.py | 일치 |
| 32 | 경로 mesh/tests/test_rules_registry.py | `git cat-file -e HEAD:mesh/tests/test_rules_registry.py` | mesh/tests/test_rules_registry.py | 일치 |
| 32 | 경로 q472b-report.md | `git cat-file -e HEAD:handoff/q472b-report.md` | handoff/q472b-report.md | 일치 |
| 32 | 커밋 abd98be | `git rev-parse --verify abd98be^{commit}` | abd98bedba11 조상 예 부모 1 mesh/common.py 변경 | 일치 |
| 33 | 속성 ID LIVE-P213 | `rg -n --fixed-strings '/ LIVE-P213 /' security/properties.md gateway/docs/contract.md` | security/properties.md:382 | 일치 |
| 33 | 속성 ID LIVE-P214 | `rg -n --fixed-strings '/ LIVE-P214 /' security/properties.md gateway/docs/contract.md` | security/properties.md:383 | 일치 |
| 33 | 속성 ID LIVE-P215 | `rg -n --fixed-strings '/ LIVE-P215 /' security/properties.md gateway/docs/contract.md` | security/properties.md:384 | 일치 |
| 33 | 속성 ID LIVE-P216 | `rg -n --fixed-strings '/ LIVE-P216 /' security/properties.md gateway/docs/contract.md` | security/properties.md:385 | 일치 |
| 33 | 경로 mesh/rules/deal_offer.py | `git cat-file -e HEAD:mesh/rules/deal_offer.py` | mesh/rules/deal_offer.py | 일치 |
| 33 | 경로 mesh/tests/test_scenario_m6.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m6.py` | mesh/tests/test_scenario_m6.py | 일치 |
| 33 | 경로 q479-report.md | `git cat-file -e HEAD:handoff/q479-report.md` | handoff/q479-report.md | 일치 |
| 33 | 커밋 6f19bdb | `git rev-parse --verify 6f19bdb^{commit}` | 6f19bdbc3faa 조상 예 부모 1 mesh/rules/deal_offer.py 변경 | 일치 |
| 34 | 속성 ID LIVE-P214 | `rg -n --fixed-strings '/ LIVE-P214 /' security/properties.md gateway/docs/contract.md` | security/properties.md:383 | 일치 |
| 34 | 속성 ID LIVE-P216 | `rg -n --fixed-strings '/ LIVE-P216 /' security/properties.md gateway/docs/contract.md` | security/properties.md:385 | 일치 |
| 34 | 시험 노드 mesh/tests/test_scenario_m6.py::test_live_p214_p215_p216_same_seed_hides_bounds | `rg -n '^def test_live_p214_p215_p216_same_seed_hides_bounds\b' mesh/tests/test_scenario_m6.py` | mesh/tests/test_scenario_m6.py:93 | 일치 |
| 34 | 경로 mesh-run-m6.json | `rg -l --fixed-strings mesh-run-m6.json` | 추적 파일 아님, 소스 참조 mesh/tests/test_scenario_m6.py | 일치 |
| 34 | 경로 mesh/scenarios/b2_deal.py | `git cat-file -e HEAD:mesh/scenarios/b2_deal.py` | mesh/scenarios/b2_deal.py | 일치 |
| 34 | 경로 mesh/tests/test_scenario_m6.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m6.py` | mesh/tests/test_scenario_m6.py | 일치 |
| 34 | 경로 q479-report.md | `git cat-file -e HEAD:handoff/q479-report.md` | handoff/q479-report.md | 일치 |
| 34 | 커밋 6f19bdb | `git rev-parse --verify 6f19bdb^{commit}` | 6f19bdbc3faa 조상 예 부모 1 mesh/scenarios/b2_deal.py 변경 | 일치 |
| 34 | 개수 0건 | `rg -n '== 0/not in' mesh/scenarios/b2_deal.py` | mesh/scenarios/b2_deal.py 비교 있음 | 일치 |
| 35 | 속성 ID LIVE-P290 | `rg -n --fixed-strings '/ LIVE-P290 /' security/properties.md gateway/docs/contract.md` | security/properties.md:386 | 일치 |
| 35 | 속성 ID LIVE-P291 | `rg -n --fixed-strings '/ LIVE-P291 /' security/properties.md gateway/docs/contract.md` | security/properties.md:387 | 일치 |
| 35 | 속성 ID LIVE-P292 | `rg -n --fixed-strings '/ LIVE-P292 /' security/properties.md gateway/docs/contract.md` | security/properties.md:388 | 일치 |
| 35 | 경로 mesh/rules/deal_offer.py | `git cat-file -e HEAD:mesh/rules/deal_offer.py` | mesh/rules/deal_offer.py | 일치 |
| 35 | 경로 mesh/tests/test_deal_quota_persist.py | `git cat-file -e HEAD:mesh/tests/test_deal_quota_persist.py` | mesh/tests/test_deal_quota_persist.py | 일치 |
| 35 | 경로 q494-report.md | `git cat-file -e HEAD:handoff/q494-report.md` | handoff/q494-report.md | 일치 |
| 35 | 커밋 da8b952 | `git rev-parse --verify da8b952^{commit}` | da8b95218da7 조상 예 부모 1 mesh/rules/deal_offer.py 변경 | 일치 |
| 36 | 속성 ID LIVE-P290 | `rg -n --fixed-strings '/ LIVE-P290 /' security/properties.md gateway/docs/contract.md` | security/properties.md:386 | 일치 |
| 36 | 속성 ID LIVE-P292 | `rg -n --fixed-strings '/ LIVE-P292 /' security/properties.md gateway/docs/contract.md` | security/properties.md:388 | 일치 |
| 36 | 시험 노드 mesh/tests/test_deal_quota_persist.py::test_live_p292_m6_same_seed_matches_fixture | `rg -n '^def test_live_p292_m6_same_seed_matches_fixture\b' mesh/tests/test_deal_quota_persist.py` | mesh/tests/test_deal_quota_persist.py:192 | 일치 |
| 36 | 경로 mesh/private_node.py | `git cat-file -e HEAD:mesh/private_node.py` | mesh/private_node.py | 일치 |
| 36 | 경로 mesh/tests/test_deal_quota_persist.py | `git cat-file -e HEAD:mesh/tests/test_deal_quota_persist.py` | mesh/tests/test_deal_quota_persist.py | 일치 |
| 36 | 경로 q494-report.md | `git cat-file -e HEAD:handoff/q494-report.md` | handoff/q494-report.md | 일치 |
| 36 | 커밋 da8b952 | `git rev-parse --verify da8b952^{commit}` | da8b95218da7 조상 예 부모 1 mesh/private_node.py 변경 | 일치 |
| 37 | 속성 ID LIVE-P230 | `rg -n --fixed-strings '/ LIVE-P230 /' security/properties.md gateway/docs/contract.md` | security/properties.md:395 | 일치 |
| 37 | 속성 ID LIVE-P231 | `rg -n --fixed-strings '/ LIVE-P231 /' security/properties.md gateway/docs/contract.md` | security/properties.md:396 | 일치 |
| 37 | 속성 ID LIVE-P232 | `rg -n --fixed-strings '/ LIVE-P232 /' security/properties.md gateway/docs/contract.md` | security/properties.md:397 | 일치 |
| 37 | 속성 ID LIVE-P233 | `rg -n --fixed-strings '/ LIVE-P233 /' security/properties.md gateway/docs/contract.md` | security/properties.md:398 | 일치 |
| 37 | 시험 노드 mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text | `rg -n '^def test_live_p232_p233_same_seed_roots_and_private_text\b' mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py:38 | 일치 |
| 37 | 경로 mesh/rules/meeting_decision.py | `git cat-file -e HEAD:mesh/rules/meeting_decision.py` | mesh/rules/meeting_decision.py | 일치 |
| 37 | 경로 mesh/tests/test_rule_meeting_decision.py | `git cat-file -e HEAD:mesh/tests/test_rule_meeting_decision.py` | mesh/tests/test_rule_meeting_decision.py | 일치 |
| 37 | 경로 mesh/tests/test_scenario_m3.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py | 일치 |
| 37 | 경로 q489-report.md | `git cat-file -e HEAD:handoff/q489-report.md` | handoff/q489-report.md | 일치 |
| 37 | 커밋 db25e0c | `git rev-parse --verify db25e0c^{commit}` | db25e0ccf3a1 조상 예 부모 1 mesh/rules/meeting_decision.py 변경 | 일치 |
| 38 | 속성 ID LIVE-P240 | `rg -n --fixed-strings '/ LIVE-P240 /' security/properties.md gateway/docs/contract.md` | security/properties.md:399 | 일치 |
| 38 | 속성 ID LIVE-P241 | `rg -n --fixed-strings '/ LIVE-P241 /' security/properties.md gateway/docs/contract.md` | security/properties.md:400 | 일치 |
| 38 | 속성 ID LIVE-P242 | `rg -n --fixed-strings '/ LIVE-P242 /' security/properties.md gateway/docs/contract.md` | security/properties.md:401 | 일치 |
| 38 | 속성 ID LIVE-P243 | `rg -n --fixed-strings '/ LIVE-P243 /' security/properties.md gateway/docs/contract.md` | security/properties.md:402 | 일치 |
| 38 | 속성 ID LIVE-P244 | `rg -n --fixed-strings '/ LIVE-P244 /' security/properties.md gateway/docs/contract.md` | security/properties.md:403 | 일치 |
| 38 | 속성 ID LIVE-P245 | `rg -n --fixed-strings '/ LIVE-P245 /' security/properties.md gateway/docs/contract.md` | security/properties.md:404 | 일치 |
| 38 | 속성 ID LIVE-P246 | `rg -n --fixed-strings '/ LIVE-P246 /' security/properties.md gateway/docs/contract.md` | security/properties.md:405 | 일치 |
| 38 | 속성 ID LIVE-P247 | `rg -n --fixed-strings '/ LIVE-P247 /' security/properties.md gateway/docs/contract.md` | security/properties.md:406 | 일치 |
| 38 | 속성 ID LIVE-P248 | `rg -n --fixed-strings '/ LIVE-P248 /' security/properties.md gateway/docs/contract.md` | security/properties.md:407 | 일치 |
| 38 | 속성 ID LIVE-P249 | `rg -n --fixed-strings '/ LIVE-P249 /' security/properties.md gateway/docs/contract.md` | security/properties.md:408 | 일치 |
| 38 | 시험 노드 mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff | `rg -n '^def test_live_p240_m5_same_seed_handoff\b' mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py:55 | 일치 |
| 38 | 경로 mesh/rules/work_handoff.py | `git cat-file -e HEAD:mesh/rules/work_handoff.py` | mesh/rules/work_handoff.py | 일치 |
| 38 | 경로 mesh/tests/test_scenario_m5.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py | 일치 |
| 38 | 경로 q490-report.md | `git cat-file -e HEAD:handoff/q490-report.md` | handoff/q490-report.md | 일치 |
| 38 | 커밋 3daa491 | `git rev-parse --verify 3daa491^{commit}` | 3daa4912c830 조상 예 부모 1 mesh/rules/work_handoff.py 변경 | 일치 |
| 39 | 속성 ID LIVE-P250 | `rg -n --fixed-strings '/ LIVE-P250 /' security/properties.md gateway/docs/contract.md` | security/properties.md:409 | 일치 |
| 39 | 속성 ID LIVE-P251 | `rg -n --fixed-strings '/ LIVE-P251 /' security/properties.md gateway/docs/contract.md` | security/properties.md:410 | 일치 |
| 39 | 속성 ID LIVE-P252 | `rg -n --fixed-strings '/ LIVE-P252 /' security/properties.md gateway/docs/contract.md` | security/properties.md:411 | 일치 |
| 39 | 속성 ID LIVE-P253 | `rg -n --fixed-strings '/ LIVE-P253 /' security/properties.md gateway/docs/contract.md` | security/properties.md:412 | 일치 |
| 39 | 속성 ID LIVE-P254 | `rg -n --fixed-strings '/ LIVE-P254 /' security/properties.md gateway/docs/contract.md` | security/properties.md:413 | 일치 |
| 39 | 속성 ID LIVE-P255 | `rg -n --fixed-strings '/ LIVE-P255 /' security/properties.md gateway/docs/contract.md` | security/properties.md:414 | 일치 |
| 39 | 속성 ID LIVE-P256 | `rg -n --fixed-strings '/ LIVE-P256 /' security/properties.md gateway/docs/contract.md` | security/properties.md:415 | 일치 |
| 39 | 속성 ID LIVE-P257 | `rg -n --fixed-strings '/ LIVE-P257 /' security/properties.md gateway/docs/contract.md` | security/properties.md:416 | 일치 |
| 39 | 속성 ID LIVE-P258 | `rg -n --fixed-strings '/ LIVE-P258 /' security/properties.md gateway/docs/contract.md` | security/properties.md:417 | 일치 |
| 39 | 속성 ID LIVE-P259 | `rg -n --fixed-strings '/ LIVE-P259 /' security/properties.md gateway/docs/contract.md` | security/properties.md:418 | 일치 |
| 39 | 시험 노드 mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings | `rg -n '^def test_live_p255_p259_same_seed_hides_medical_strings\b' mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py:115 | 일치 |
| 39 | 경로 mesh/rules/care_status.py | `git cat-file -e HEAD:mesh/rules/care_status.py` | mesh/rules/care_status.py | 일치 |
| 39 | 경로 mesh/tests/test_scenario_m7.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py | 일치 |
| 39 | 경로 q491-report.md | `git cat-file -e HEAD:handoff/q491-report.md` | handoff/q491-report.md | 일치 |
| 39 | 커밋 2c08d82 | `git rev-parse --verify 2c08d82^{commit}` | 2c08d82fbf16 조상 예 부모 1 mesh/rules/care_status.py 변경 | 일치 |
| 40 | 속성 ID LIVE-P260 | `rg -n --fixed-strings '/ LIVE-P260 /' security/properties.md gateway/docs/contract.md` | security/properties.md:551 | 일치 |
| 40 | 속성 ID LIVE-P261 | `rg -n --fixed-strings '/ LIVE-P261 /' security/properties.md gateway/docs/contract.md` | security/properties.md:552 | 일치 |
| 40 | 속성 ID LIVE-P262 | `rg -n --fixed-strings '/ LIVE-P262 /' security/properties.md gateway/docs/contract.md` | security/properties.md:553 | 일치 |
| 40 | 속성 ID LIVE-P263 | `rg -n --fixed-strings '/ LIVE-P263 /' security/properties.md gateway/docs/contract.md` | security/properties.md:554 | 일치 |
| 40 | 속성 ID LIVE-P264 | `rg -n --fixed-strings '/ LIVE-P264 /' security/properties.md gateway/docs/contract.md` | security/properties.md:555 | 일치 |
| 40 | 속성 ID LIVE-P265 | `rg -n --fixed-strings '/ LIVE-P265 /' security/properties.md gateway/docs/contract.md` | security/properties.md:556 | 일치 |
| 40 | 속성 ID LIVE-P266 | `rg -n --fixed-strings '/ LIVE-P266 /' security/properties.md gateway/docs/contract.md` | security/properties.md:557 | 일치 |
| 40 | 속성 ID LIVE-P267 | `rg -n --fixed-strings '/ LIVE-P267 /' security/properties.md gateway/docs/contract.md` | security/properties.md:558 | 일치 |
| 40 | 속성 ID LIVE-P268 | `rg -n --fixed-strings '/ LIVE-P268 /' security/properties.md gateway/docs/contract.md` | security/properties.md:559 | 일치 |
| 40 | 속성 ID LIVE-P269 | `rg -n --fixed-strings '/ LIVE-P269 /' security/properties.md gateway/docs/contract.md` | security/properties.md:560 | 일치 |
| 40 | 시험 노드 mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice | `rg -n '^def test_live_p261_p269_same_seed_notice\b' mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py:92 | 일치 |
| 40 | 경로 gateway.kakao_mock | `git cat-file -e HEAD:gateway/gateway/kakao_mock/__init__.py` | gateway/gateway/kakao_mock/__init__.py | 일치 |
| 40 | 경로 mesh/rules/team_status.py | `git cat-file -e HEAD:mesh/rules/team_status.py` | mesh/rules/team_status.py | 일치 |
| 40 | 경로 mesh/tests/test_scenario_m8.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py | 일치 |
| 40 | 경로 q492-report.md | `git cat-file -e HEAD:handoff/q492-report.md` | handoff/q492-report.md | 일치 |
| 40 | 커밋 4c95698 | `git rev-parse --verify 4c95698^{commit}` | 4c95698653c9 조상 예 부모 1 mesh/rules/team_status.py 변경 | 일치 |
| 41 | 속성 ID LIVE-P310 | `rg -n --fixed-strings '/ LIVE-P310 /' security/properties.md gateway/docs/contract.md` | security/properties.md:419 | 일치 |
| 41 | 속성 ID LIVE-P311 | `rg -n --fixed-strings '/ LIVE-P311 /' security/properties.md gateway/docs/contract.md` | security/properties.md:420 | 일치 |
| 41 | 속성 ID LIVE-P312 | `rg -n --fixed-strings '/ LIVE-P312 /' security/properties.md gateway/docs/contract.md` | security/properties.md:421 | 일치 |
| 41 | 속성 ID LIVE-P313 | `rg -n --fixed-strings '/ LIVE-P313 /' security/properties.md gateway/docs/contract.md` | security/properties.md:422 | 일치 |
| 41 | 속성 ID LIVE-P314 | `rg -n --fixed-strings '/ LIVE-P314 /' security/properties.md gateway/docs/contract.md` | security/properties.md:423 | 일치 |
| 41 | 경로 mesh/rules/plaza_profile.py | `git cat-file -e HEAD:mesh/rules/plaza_profile.py` | mesh/rules/plaza_profile.py | 일치 |
| 41 | 경로 mesh/tests/test_rules_plaza.py | `git cat-file -e HEAD:mesh/tests/test_rules_plaza.py` | mesh/tests/test_rules_plaza.py | 일치 |
| 41 | 경로 q496-report.md | `git cat-file -e HEAD:handoff/q496-report.md` | handoff/q496-report.md | 일치 |
| 41 | 커밋 29a12f8 | `git rev-parse --verify 29a12f8^{commit}` | 29a12f84936b 조상 예 부모 1 mesh/rules/plaza_profile.py 변경 | 일치 |
| 42 | 속성 ID LIVE-P310 | `rg -n --fixed-strings '/ LIVE-P310 /' security/properties.md gateway/docs/contract.md` | security/properties.md:419 | 일치 |
| 42 | 속성 ID LIVE-P311 | `rg -n --fixed-strings '/ LIVE-P311 /' security/properties.md gateway/docs/contract.md` | security/properties.md:420 | 일치 |
| 42 | 속성 ID LIVE-P312 | `rg -n --fixed-strings '/ LIVE-P312 /' security/properties.md gateway/docs/contract.md` | security/properties.md:421 | 일치 |
| 42 | 속성 ID LIVE-P313 | `rg -n --fixed-strings '/ LIVE-P313 /' security/properties.md gateway/docs/contract.md` | security/properties.md:422 | 일치 |
| 42 | 속성 ID LIVE-P314 | `rg -n --fixed-strings '/ LIVE-P314 /' security/properties.md gateway/docs/contract.md` | security/properties.md:423 | 일치 |
| 42 | 경로 mesh/rules/meetup_propose.py | `git cat-file -e HEAD:mesh/rules/meetup_propose.py` | mesh/rules/meetup_propose.py | 일치 |
| 42 | 경로 mesh/tests/test_rules_plaza.py | `git cat-file -e HEAD:mesh/tests/test_rules_plaza.py` | mesh/tests/test_rules_plaza.py | 일치 |
| 42 | 경로 q496-report.md | `git cat-file -e HEAD:handoff/q496-report.md` | handoff/q496-report.md | 일치 |
| 42 | 커밋 29a12f8 | `git rev-parse --verify 29a12f8^{commit}` | 29a12f84936b 조상 예 부모 1 mesh/rules/meetup_propose.py 변경 | 일치 |
| 48 | 속성 ID LIVE-P210 | `rg -n --fixed-strings '/ LIVE-P210 /' security/properties.md gateway/docs/contract.md` | security/properties.md:365 | 일치 |
| 48 | 속성 ID LIVE-P211 | `rg -n --fixed-strings '/ LIVE-P211 /' security/properties.md gateway/docs/contract.md` | security/properties.md:366 | 일치 |
| 48 | 속성 ID LIVE-P212 | `rg -n --fixed-strings '/ LIVE-P212 /' security/properties.md gateway/docs/contract.md` | security/properties.md:367 | 일치 |
| 48 | 시험 노드 mesh/tests/test_mcp_adapter.py::test_live_p210_declass_request_matches_http_and_repeats | `rg -n '^def test_live_p210_declass_request_matches_http_and_repeats\b' mesh/tests/test_mcp_adapter.py` | mesh/tests/test_mcp_adapter.py:166 | 일치 |
| 48 | 시험 노드 mesh/tests/test_mcp_adapter.py::test_live_p211_denial_responses_omit_private_body_token_and_keys | `rg -n '^def test_live_p211_denial_responses_omit_private_body_token_and_keys\b' mesh/tests/test_mcp_adapter.py` | mesh/tests/test_mcp_adapter.py:204 | 일치 |
| 48 | 시험 노드 mesh/tests/test_mcp_adapter.py::test_live_p212_unsigned_declass_commit_does_not_grow_shared | `rg -n '^def test_live_p212_unsigned_declass_commit_does_not_grow_shared\b' mesh/tests/test_mcp_adapter.py` | mesh/tests/test_mcp_adapter.py:325 | 일치 |
| 48 | 경로 mesh/mcp_adapter.py | `git cat-file -e HEAD:mesh/mcp_adapter.py` | mesh/mcp_adapter.py | 일치 |
| 48 | 경로 mesh/tests/test_mcp_adapter.py | `git cat-file -e HEAD:mesh/tests/test_mcp_adapter.py` | mesh/tests/test_mcp_adapter.py | 일치 |
| 48 | 경로 q473-report.md | `git cat-file -e HEAD:handoff/q473-report.md` | handoff/q473-report.md | 일치 |
| 48 | 경로 store.json | `rg -l --fixed-strings store.json` | 추적 파일 아님, 소스 참조 web/mesh/tests/test_live_map.py | 일치 |
| 48 | 커밋 03d644a | `git rev-parse --verify 03d644a^{commit}` | 03d644a3c205 조상 예 부모 1 mesh/mcp_adapter.py 변경 | 일치 |
| 49 | 속성 ID LIVE-P280 | `rg -n --fixed-strings '/ LIVE-P280 /' security/properties.md gateway/docs/contract.md` | security/properties.md:368 | 일치 |
| 49 | 속성 ID LIVE-P281 | `rg -n --fixed-strings '/ LIVE-P281 /' security/properties.md gateway/docs/contract.md` | security/properties.md:369 | 일치 |
| 49 | 속성 ID LIVE-P282 | `rg -n --fixed-strings '/ LIVE-P282 /' security/properties.md gateway/docs/contract.md` | security/properties.md:370 | 일치 |
| 49 | 속성 ID LIVE-P283 | `rg -n --fixed-strings '/ LIVE-P283 /' security/properties.md gateway/docs/contract.md` | security/properties.md:371 | 일치 |
| 49 | 속성 ID LIVE-P284 | `rg -n --fixed-strings '/ LIVE-P284 /' security/properties.md gateway/docs/contract.md` | security/properties.md:372 | 일치 |
| 49 | 속성 ID LIVE-P285 | `rg -n --fixed-strings '/ LIVE-P285 /' security/properties.md gateway/docs/contract.md` | security/properties.md:373 | 일치 |
| 49 | 속성 ID LIVE-P286 | `rg -n --fixed-strings '/ LIVE-P286 /' security/properties.md gateway/docs/contract.md` | security/properties.md:374 | 일치 |
| 49 | 속성 ID LIVE-P287 | `rg -n --fixed-strings '/ LIVE-P287 /' security/properties.md gateway/docs/contract.md` | security/properties.md:375 | 일치 |
| 49 | 속성 ID LIVE-P288 | `rg -n --fixed-strings '/ LIVE-P288 /' security/properties.md gateway/docs/contract.md` | security/properties.md:376 | 일치 |
| 49 | 속성 ID LIVE-P289 | `rg -n --fixed-strings '/ LIVE-P289 /' security/properties.md gateway/docs/contract.md` | security/properties.md:377 | 일치 |
| 49 | 경로 mesh/mcp_adapter.py | `git cat-file -e HEAD:mesh/mcp_adapter.py` | mesh/mcp_adapter.py | 일치 |
| 49 | 경로 mesh/tests/test_mcp_approval_file.py | `git cat-file -e HEAD:mesh/tests/test_mcp_approval_file.py` | mesh/tests/test_mcp_approval_file.py | 일치 |
| 49 | 경로 q493-report.md | `git cat-file -e HEAD:handoff/q493-report.md` | handoff/q493-report.md | 일치 |
| 49 | 커밋 91e5ad3 | `git rev-parse --verify 91e5ad3^{commit}` | 91e5ad394b69 조상 예 부모 1 mesh/mcp_adapter.py 변경 | 일치 |
| 55 | 속성 ID KM-P1 | `rg -n --fixed-strings '/ KM-P1 /' security/properties.md gateway/docs/contract.md` | security/properties.md:509 | 일치 |
| 55 | 속성 ID KM-P2 | `rg -n --fixed-strings '/ KM-P2 /' security/properties.md gateway/docs/contract.md` | security/properties.md:510 | 일치 |
| 55 | 속성 ID KM-P3 | `rg -n --fixed-strings '/ KM-P3 /' security/properties.md gateway/docs/contract.md` | security/properties.md:511 | 일치 |
| 55 | 속성 ID KM-P4 | `rg -n --fixed-strings '/ KM-P4 /' security/properties.md gateway/docs/contract.md` | security/properties.md:512 | 일치 |
| 55 | 속성 ID KM-P5 | `rg -n --fixed-strings '/ KM-P5 /' security/properties.md gateway/docs/contract.md` | security/properties.md:513 | 일치 |
| 55 | 경로 gateway.kakao_mock | `git cat-file -e HEAD:gateway/gateway/kakao_mock/__init__.py` | gateway/gateway/kakao_mock/__init__.py | 일치 |
| 55 | 경로 gateway/gateway/kakao_mock/server.py | `git cat-file -e HEAD:gateway/gateway/kakao_mock/server.py` | gateway/gateway/kakao_mock/server.py | 일치 |
| 55 | 경로 q492-report.md | `git cat-file -e HEAD:handoff/q492-report.md` | handoff/q492-report.md | 일치 |
| 55 | 경로 q501-report.md | `git cat-file -e HEAD:handoff/q501-report.md` | handoff/q501-report.md | 일치 |
| 55 | 경로 r22-batch1-report.md | `git cat-file -e HEAD:handoff/r22-batch1-report.md` | handoff/r22-batch1-report.md | 일치 |
| 55 | 경로 tests/kakao_mock/test_km_properties.py | `git cat-file -e HEAD:gateway/tests/kakao_mock/test_km_properties.py` | gateway/tests/kakao_mock/test_km_properties.py | 일치 |
| 55 | 커밋 4578b27 | `git rev-parse --verify 4578b27^{commit}` | 4578b2771115 조상 예 부모 1 | 일치 |
| 55 | 커밋 a76eed0 | `git rev-parse --verify a76eed0^{commit}` | a76eed077847 조상 예 부모 1 gateway/gateway/kakao_mock/server.py 변경 | 일치 |
| 61 | 속성 ID X402-P1 | `rg -n --fixed-strings '/ X402-P1 /' security/properties.md gateway/docs/contract.md` | security/properties.md:521 | 일치 |
| 61 | 속성 ID X402-P2 | `rg -n --fixed-strings '/ X402-P2 /' security/properties.md gateway/docs/contract.md` | security/properties.md:522 | 일치 |
| 61 | 속성 ID X402-P3 | `rg -n --fixed-strings '/ X402-P3 /' security/properties.md gateway/docs/contract.md` | security/properties.md:523 | 일치 |
| 61 | 속성 ID X402-P4 | `rg -n --fixed-strings '/ X402-P4 /' security/properties.md gateway/docs/contract.md` | security/properties.md:524 | 일치 |
| 61 | 속성 ID X402-P5 | `rg -n --fixed-strings '/ X402-P5 /' security/properties.md gateway/docs/contract.md` | security/properties.md:525 | 일치 |
| 61 | 속성 ID X402-P6 | `rg -n --fixed-strings '/ X402-P6 /' security/properties.md gateway/docs/contract.md` | security/properties.md:526 | 일치 |
| 61 | 경로 gateway/gateway/x402/client.py | `git cat-file -e HEAD:gateway/gateway/x402/client.py` | gateway/gateway/x402/client.py | 일치 |
| 61 | 경로 r22-batch1-report.md | `git cat-file -e HEAD:handoff/r22-batch1-report.md` | handoff/r22-batch1-report.md | 일치 |
| 61 | 경로 tests/x402/test_properties.py | `git cat-file -e HEAD:gateway/tests/x402/test_properties.py` | gateway/tests/x402/test_properties.py | 일치 |
| 61 | 커밋 4568986 | `git rev-parse --verify 4568986^{commit}` | 45689863e0ca 조상 예 부모 1 | 일치 |
| 61 | 커밋 c5e7a05 | `git rev-parse --verify c5e7a05^{commit}` | c5e7a057139f 조상 예 부모 1 gateway/gateway/x402/client.py 변경 | 일치 |
| 61 | 커밋 d698b4c | `git rev-parse --verify d698b4c^{commit}` | d698b4c4b161 조상 예 부모 1 | 일치 |
| 62 | 속성 ID X402-P1 | `rg -n --fixed-strings '/ X402-P1 /' security/properties.md gateway/docs/contract.md` | security/properties.md:521 | 일치 |
| 62 | 속성 ID X402-P2 | `rg -n --fixed-strings '/ X402-P2 /' security/properties.md gateway/docs/contract.md` | security/properties.md:522 | 일치 |
| 62 | 속성 ID X402-P3 | `rg -n --fixed-strings '/ X402-P3 /' security/properties.md gateway/docs/contract.md` | security/properties.md:523 | 일치 |
| 62 | 속성 ID X402-P4 | `rg -n --fixed-strings '/ X402-P4 /' security/properties.md gateway/docs/contract.md` | security/properties.md:524 | 일치 |
| 62 | 속성 ID X402-P5 | `rg -n --fixed-strings '/ X402-P5 /' security/properties.md gateway/docs/contract.md` | security/properties.md:525 | 일치 |
| 62 | 속성 ID X402-P6 | `rg -n --fixed-strings '/ X402-P6 /' security/properties.md gateway/docs/contract.md` | security/properties.md:526 | 일치 |
| 62 | 시험 노드 gateway/tests/x402/test_properties.py::test_x402_p5_rejects_mainnet_and_remote_hosts | `rg -n '^def test_x402_p5_rejects_mainnet_and_remote_hosts\b' gateway/tests/x402/test_properties.py` | gateway/tests/x402/test_properties.py:411 | 일치 |
| 62 | 시험 노드 gateway/tests/x402/test_properties.py::test_x402_p5_source_has_no_mainnet_or_remote_facilitator | `rg -n '^def test_x402_p5_source_has_no_mainnet_or_remote_facilitator\b' gateway/tests/x402/test_properties.py` | gateway/tests/x402/test_properties.py:456 | 일치 |
| 62 | 시험 노드 gateway/tests/x402/test_properties.py::test_x402_p5_supported_lists_only_allowed_networks | `rg -n '^def test_x402_p5_supported_lists_only_allowed_networks\b' gateway/tests/x402/test_properties.py` | gateway/tests/x402/test_properties.py:469 | 일치 |
| 62 | 경로 gateway/gateway/x402/networks.py | `git cat-file -e HEAD:gateway/gateway/x402/networks.py` | gateway/gateway/x402/networks.py | 일치 |
| 62 | 경로 r22-batch1-report.md | `git cat-file -e HEAD:handoff/r22-batch1-report.md` | handoff/r22-batch1-report.md | 일치 |
| 62 | 경로 security/properties.md | `git cat-file -e HEAD:security/properties.md` | security/properties.md | 일치 |
| 62 | 경로 tests/x402/test_properties.py | `git cat-file -e HEAD:gateway/tests/x402/test_properties.py` | gateway/tests/x402/test_properties.py | 일치 |
| 62 | 커밋 4568986 | `git rev-parse --verify 4568986^{commit}` | 45689863e0ca 조상 예 부모 1 | 일치 |
| 62 | 커밋 c5e7a05 | `git rev-parse --verify c5e7a05^{commit}` | c5e7a057139f 조상 예 부모 1 gateway/gateway/x402/networks.py 변경 | 일치 |
| 62 | 커밋 d698b4c | `git rev-parse --verify d698b4c^{commit}` | d698b4c4b161 조상 예 부모 1 | 일치 |
| 63 | 속성 ID P900 | `rg -n --fixed-strings '/ P900 /' security/properties.md gateway/docs/contract.md` | security/properties.md:534 | 일치 |
| 63 | 속성 ID P901 | `rg -n --fixed-strings '/ P901 /' security/properties.md gateway/docs/contract.md` | security/properties.md:535 | 일치 |
| 63 | 속성 ID P902 | `rg -n --fixed-strings '/ P902 /' security/properties.md gateway/docs/contract.md` | security/properties.md:536 | 일치 |
| 63 | 속성 ID P903 | `rg -n --fixed-strings '/ P903 /' security/properties.md gateway/docs/contract.md` | security/properties.md:537 | 일치 |
| 63 | 속성 ID P904 | `rg -n --fixed-strings '/ P904 /' security/properties.md gateway/docs/contract.md` | security/properties.md:538 | 일치 |
| 63 | 속성 ID P905 | `rg -n --fixed-strings '/ P905 /' security/properties.md gateway/docs/contract.md` | security/properties.md:539 | 일치 |
| 63 | 경로 gateway/gateway/x402_binding.py | `git cat-file -e HEAD:gateway/gateway/x402_binding.py` | gateway/gateway/x402_binding.py | 일치 |
| 63 | 경로 q482-report.md | `git cat-file -e HEAD:handoff/q482-report.md` | handoff/q482-report.md | 일치 |
| 63 | 경로 tests/test_x402_binding.py | `git cat-file -e HEAD:gateway/tests/test_x402_binding.py` | gateway/tests/test_x402_binding.py | 일치 |
| 63 | 커밋 fc5b613 | `git rev-parse --verify fc5b613^{commit}` | fc5b613a4b30 조상 예 부모 1 gateway/gateway/x402_binding.py 변경 | 일치 |
| 64 | 속성 ID P900 | `rg -n --fixed-strings '/ P900 /' security/properties.md gateway/docs/contract.md` | security/properties.md:534 | 일치 |
| 64 | 속성 ID P904 | `rg -n --fixed-strings '/ P904 /' security/properties.md gateway/docs/contract.md` | security/properties.md:538 | 일치 |
| 64 | 시험 노드 gateway/tests/test_x402_binding.py::test_p900_header_absent_before_all_lanes_sign | `rg -n '^def test_p900_header_absent_before_all_lanes_sign\b' gateway/tests/test_x402_binding.py` | gateway/tests/test_x402_binding.py:114 | 일치 |
| 64 | 시험 노드 gateway/tests/test_x402_binding.py::test_p904_same_seed_repeats_the_audit_root | `rg -n '^def test_p904_same_seed_repeats_the_audit_root\b' gateway/tests/test_x402_binding.py` | gateway/tests/test_x402_binding.py:225 | 일치 |
| 64 | 경로 gateway/gateway/enforce.py | `git cat-file -e HEAD:gateway/gateway/enforce.py` | gateway/gateway/enforce.py | 일치 |
| 64 | 경로 q482-report.md | `git cat-file -e HEAD:handoff/q482-report.md` | handoff/q482-report.md | 일치 |
| 64 | 경로 tests/test_x402_binding.py | `git cat-file -e HEAD:gateway/tests/test_x402_binding.py` | gateway/tests/test_x402_binding.py | 일치 |
| 64 | 커밋 fc5b613 | `git rev-parse --verify fc5b613^{commit}` | fc5b613a4b30 조상 예 부모 1 gateway/gateway/enforce.py 변경 | 일치 |
| 66 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/mesh/README.md | 일치 |
| 70 | 속성 ID LIVE-P400 | `rg -n --fixed-strings '/ LIVE-P400 /' security/properties.md gateway/docs/contract.md` | security/properties.md:621 | 일치 |
| 70 | 속성 ID LIVE-P401 | `rg -n --fixed-strings '/ LIVE-P401 /' security/properties.md gateway/docs/contract.md` | security/properties.md:622 | 일치 |
| 70 | 속성 ID LIVE-P402 | `rg -n --fixed-strings '/ LIVE-P402 /' security/properties.md gateway/docs/contract.md` | security/properties.md:623 | 일치 |
| 70 | 속성 ID LIVE-P403 | `rg -n --fixed-strings '/ LIVE-P403 /' security/properties.md gateway/docs/contract.md` | security/properties.md:624 | 일치 |
| 70 | 속성 ID LIVE-P404 | `rg -n --fixed-strings '/ LIVE-P404 /' security/properties.md gateway/docs/contract.md` | security/properties.md:625 | 일치 |
| 70 | 속성 ID LIVE-P405 | `rg -n --fixed-strings '/ LIVE-P405 /' security/properties.md gateway/docs/contract.md` | security/properties.md:626 | 일치 |
| 70 | 속성 ID LIVE-P406 | `rg -n --fixed-strings '/ LIVE-P406 /' security/properties.md gateway/docs/contract.md` | security/properties.md:627 | 일치 |
| 70 | 속성 ID LIVE-P407 | `rg -n --fixed-strings '/ LIVE-P407 /' security/properties.md gateway/docs/contract.md` | security/properties.md:628 | 일치 |
| 70 | 속성 ID LIVE-P408 | `rg -n --fixed-strings '/ LIVE-P408 /' security/properties.md gateway/docs/contract.md` | security/properties.md:629 | 일치 |
| 70 | 속성 ID LIVE-P409 | `rg -n --fixed-strings '/ LIVE-P409 /' security/properties.md gateway/docs/contract.md` | security/properties.md:630 | 일치 |
| 70 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 70 | 경로 q516-report.md | `git cat-file -e HEAD:handoff/q516-report.md` | handoff/q516-report.md | 일치 |
| 70 | 경로 web/mesh/live.py | `git cat-file -e HEAD:web/mesh/live.py` | web/mesh/live.py | 일치 |
| 70 | 경로 web/mesh/tests/test_live_secret_file.py | `git cat-file -e HEAD:web/mesh/tests/test_live_secret_file.py` | web/mesh/tests/test_live_secret_file.py | 일치 |
| 70 | 커밋 ae706e4 | `git rev-parse --verify ae706e4^{commit}` | ae706e46818c 조상 예 부모 1 web/mesh/live.py 변경 | 일치 |
| 70 | 개수 한 건 | `rg -n '^def test_' web/mesh/live.py` | web/mesh/tests/test_live_secret_file.py::test_live_p409_same_seed_repeats_audit_root | 일치 |
| 71 | 속성 ID A3-P1 | `rg -n --fixed-strings '/ A3-P1 /' security/properties.md gateway/docs/contract.md` | security/properties.md:586 | 일치 |
| 71 | 시험 노드 web/mesh/tests/test_live_map.py::test_A3_P1_live_response_omits_planted_secrets | `rg -n '^def test_A3_P1_live_response_omits_planted_secrets\b' web/mesh/tests/test_live_map.py` | web/mesh/tests/test_live_map.py:252 | 일치 |
| 71 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 71 | 경로 r22-batch1-report.md | `git cat-file -e HEAD:handoff/r22-batch1-report.md` | handoff/r22-batch1-report.md | 일치 |
| 71 | 경로 web/chat/server.py | `git cat-file -e HEAD:web/chat/server.py` | web/chat/server.py | 일치 |
| 71 | 경로 web/mesh/tests/test_live_map.py | `git cat-file -e HEAD:web/mesh/tests/test_live_map.py` | web/mesh/tests/test_live_map.py | 일치 |
| 71 | 커밋 596d703 | `git rev-parse --verify 596d703^{commit}` | 596d70343a60 조상 예 부모 1 web/chat/server.py 변경 | 일치 |
| 72 | 속성 ID LIVE-P350 | `rg -n --fixed-strings '/ LIVE-P350 /' security/properties.md gateway/docs/contract.md` | security/properties.md:572 | 일치 |
| 72 | 속성 ID LIVE-P461 | `rg -n --fixed-strings '/ LIVE-P461 /' security/properties.md gateway/docs/contract.md` | security/properties.md:573 | 일치 |
| 72 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 72 | 경로 q544-report.md | `git cat-file -e HEAD:handoff/q544-report.md` | handoff/q544-report.md | 일치 |
| 72 | 경로 web/mesh/static/memory_map.js | `git cat-file -e HEAD:web/mesh/static/memory_map.js` | web/mesh/static/memory_map.js | 일치 |
| 72 | 경로 web/mesh/tests/test_meetup_reason.py | `git cat-file -e HEAD:web/mesh/tests/test_meetup_reason.py` | web/mesh/tests/test_meetup_reason.py | 일치 |
| 72 | 경로 web/mesh/tests/test_reason_table.py | `git cat-file -e HEAD:web/mesh/tests/test_reason_table.py` | web/mesh/tests/test_reason_table.py | 일치 |
| 72 | 커밋 c9d630e | `git rev-parse --verify c9d630e^{commit}` | c9d630e596ad 조상 예 부모 1 web/mesh/static/memory_map.js 변경 | 일치 |
| 73 | 속성 ID LIVE-P350 | `rg -n --fixed-strings '/ LIVE-P350 /' security/properties.md gateway/docs/contract.md` | security/properties.md:572 | 일치 |
| 73 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 73 | 경로 web/mesh/tests/test_reason_table.py | `git cat-file -e HEAD:web/mesh/tests/test_reason_table.py` | web/mesh/tests/test_reason_table.py | 일치 |
| 73 | 커밋 8c021e9 | `git rev-parse --verify 8c021e9^{commit}` | 8c021e903e88 조상 예 부모 1 web/mesh/tests/test_reason_table.py 변경 | 일치 |
| 74 | 속성 ID LIVE-P461 | `rg -n --fixed-strings '/ LIVE-P461 /' security/properties.md gateway/docs/contract.md` | security/properties.md:573 | 일치 |
| 74 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 74 | 경로 q544-report.md | `git cat-file -e HEAD:handoff/q544-report.md` | handoff/q544-report.md | 일치 |
| 74 | 경로 web/mesh/tests/test_meetup_reason.py | `git cat-file -e HEAD:web/mesh/tests/test_meetup_reason.py` | web/mesh/tests/test_meetup_reason.py | 일치 |
| 74 | 커밋 c9d630e | `git rev-parse --verify c9d630e^{commit}` | c9d630e596ad 조상 예 부모 1 web/mesh/tests/test_meetup_reason.py 변경 | 일치 |
| 75 | 속성 ID LIVE-P400 | `rg -n --fixed-strings '/ LIVE-P400 /' security/properties.md gateway/docs/contract.md` | security/properties.md:621 | 일치 |
| 75 | 속성 ID LIVE-P401 | `rg -n --fixed-strings '/ LIVE-P401 /' security/properties.md gateway/docs/contract.md` | security/properties.md:622 | 일치 |
| 75 | 속성 ID LIVE-P402 | `rg -n --fixed-strings '/ LIVE-P402 /' security/properties.md gateway/docs/contract.md` | security/properties.md:623 | 일치 |
| 75 | 속성 ID LIVE-P403 | `rg -n --fixed-strings '/ LIVE-P403 /' security/properties.md gateway/docs/contract.md` | security/properties.md:624 | 일치 |
| 75 | 속성 ID LIVE-P404 | `rg -n --fixed-strings '/ LIVE-P404 /' security/properties.md gateway/docs/contract.md` | security/properties.md:625 | 일치 |
| 75 | 속성 ID LIVE-P405 | `rg -n --fixed-strings '/ LIVE-P405 /' security/properties.md gateway/docs/contract.md` | security/properties.md:626 | 일치 |
| 75 | 속성 ID LIVE-P406 | `rg -n --fixed-strings '/ LIVE-P406 /' security/properties.md gateway/docs/contract.md` | security/properties.md:627 | 일치 |
| 75 | 속성 ID LIVE-P407 | `rg -n --fixed-strings '/ LIVE-P407 /' security/properties.md gateway/docs/contract.md` | security/properties.md:628 | 일치 |
| 75 | 속성 ID LIVE-P408 | `rg -n --fixed-strings '/ LIVE-P408 /' security/properties.md gateway/docs/contract.md` | security/properties.md:629 | 일치 |
| 75 | 속성 ID LIVE-P409 | `rg -n --fixed-strings '/ LIVE-P409 /' security/properties.md gateway/docs/contract.md` | security/properties.md:630 | 일치 |
| 75 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 75 | 경로 q516-report.md | `git cat-file -e HEAD:handoff/q516-report.md` | handoff/q516-report.md | 일치 |
| 75 | 경로 web/mesh/tests/test_live_secret_file.py | `git cat-file -e HEAD:web/mesh/tests/test_live_secret_file.py` | web/mesh/tests/test_live_secret_file.py | 일치 |
| 75 | 커밋 ae706e4 | `git rev-parse --verify ae706e4^{commit}` | ae706e46818c 조상 예 부모 1 web/mesh/tests/test_live_secret_file.py 변경 | 일치 |
| 76 | 속성 ID A3-P1 | `rg -n --fixed-strings '/ A3-P1 /' security/properties.md gateway/docs/contract.md` | security/properties.md:586 | 일치 |
| 76 | 속성 ID A3-P2 | `rg -n --fixed-strings '/ A3-P2 /' security/properties.md gateway/docs/contract.md` | security/properties.md:587 | 일치 |
| 76 | 속성 ID A3-P3 | `rg -n --fixed-strings '/ A3-P3 /' security/properties.md gateway/docs/contract.md` | security/properties.md:588 | 일치 |
| 76 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 76 | 경로 q516-report.md | `git cat-file -e HEAD:handoff/q516-report.md` | handoff/q516-report.md | 일치 |
| 76 | 경로 viewer/secrets.json | `rg -l --fixed-strings viewer/secrets.json` | 추적 파일 아님, 소스 참조 security/properties.md | 일치 |
| 76 | 경로 web/mesh/tests/test_live_map.py | `git cat-file -e HEAD:web/mesh/tests/test_live_map.py` | web/mesh/tests/test_live_map.py | 일치 |
| 76 | 커밋 ae706e4 | `git rev-parse --verify ae706e4^{commit}` | ae706e46818c 조상 예 부모 1 web/mesh/tests/test_live_map.py 변경 | 일치 |
| 77 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 77 | 경로 q502-report.md | `git cat-file -e HEAD:handoff/q502-report.md` | handoff/q502-report.md | 일치 |
| 77 | 경로 web/mesh/server.py | `git cat-file -e HEAD:web/mesh/server.py` | web/mesh/server.py | 일치 |
| 77 | 경로 web/mesh/tests/test_reason_table.py | `git cat-file -e HEAD:web/mesh/tests/test_reason_table.py` | web/mesh/tests/test_reason_table.py | 일치 |
| 77 | 커밋 dd66a28 | `git rev-parse --verify dd66a28^{commit}` | dd66a28fa3d5 조상 예 부모 1 web/mesh/server.py 변경 | 일치 |
| 77 | 개수 여섯 값 | `rg -n choices web/mesh/server.py` | 6 m3 m4 m5 m6 m7 m8 | 일치 |
| 83 | 속성 ID LIVE-P320 | `rg -n --fixed-strings '/ LIVE-P320 /' security/properties.md gateway/docs/contract.md` | security/properties.md:424 | 일치 |
| 83 | 속성 ID LIVE-P321 | `rg -n --fixed-strings '/ LIVE-P321 /' security/properties.md gateway/docs/contract.md` | security/properties.md:425 | 일치 |
| 83 | 속성 ID LIVE-P322 | `rg -n --fixed-strings '/ LIVE-P322 /' security/properties.md gateway/docs/contract.md` | security/properties.md:426 | 일치 |
| 83 | 속성 ID LIVE-P323 | `rg -n --fixed-strings '/ LIVE-P323 /' security/properties.md gateway/docs/contract.md` | security/properties.md:427 | 일치 |
| 83 | 속성 ID LIVE-P324 | `rg -n --fixed-strings '/ LIVE-P324 /' security/properties.md gateway/docs/contract.md` | security/properties.md:428 | 일치 |
| 83 | 속성 ID LIVE-P325 | `rg -n --fixed-strings '/ LIVE-P325 /' security/properties.md gateway/docs/contract.md` | security/properties.md:429 | 일치 |
| 83 | 경로 mesh/launch.py | `git cat-file -e HEAD:mesh/launch.py` | mesh/launch.py | 일치 |
| 83 | 경로 mesh/tests/test_m9_owner_c.py | `git cat-file -e HEAD:mesh/tests/test_m9_owner_c.py` | mesh/tests/test_m9_owner_c.py | 일치 |
| 83 | 경로 q499-report.md | `git cat-file -e HEAD:handoff/q499-report.md` | handoff/q499-report.md | 일치 |
| 83 | 커밋 a45738a | `git rev-parse --verify a45738a^{commit}` | a45738adf9ec 조상 예 부모 1 mesh/launch.py 변경 | 일치 |
| 83 | 개수 기본 묶음 여섯 개 | `rg -n '^BUNDLES' mesh/launch.py` | 6 hub machine-A machine-B owner-A owner-B viewer | 일치 |
| 84 | 속성 ID LIVE-P321 | `rg -n --fixed-strings '/ LIVE-P321 /' security/properties.md gateway/docs/contract.md` | security/properties.md:425 | 일치 |
| 84 | 속성 ID LIVE-P322 | `rg -n --fixed-strings '/ LIVE-P322 /' security/properties.md gateway/docs/contract.md` | security/properties.md:426 | 일치 |
| 84 | 시험 노드 mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin | `rg -n '^def test_live_p325_m1_twice_matches_pin\b' mesh/tests/test_m9_owner_c.py` | mesh/tests/test_m9_owner_c.py:145 | 일치 |
| 84 | 경로 mesh/m9_nodes.py | `git cat-file -e HEAD:mesh/m9_nodes.py` | mesh/m9_nodes.py | 일치 |
| 84 | 경로 mesh/tests/test_m9_owner_c.py | `git cat-file -e HEAD:mesh/tests/test_m9_owner_c.py` | mesh/tests/test_m9_owner_c.py | 일치 |
| 84 | 경로 q499-report.md | `git cat-file -e HEAD:handoff/q499-report.md` | handoff/q499-report.md | 일치 |
| 84 | 커밋 a45738a | `git rev-parse --verify a45738a^{commit}` | a45738adf9ec 조상 예 부모 1 mesh/m9_nodes.py 변경 | 일치 |
| 85 | 속성 ID LIVE-P337 | `rg -n --fixed-strings '/ LIVE-P337 /' security/properties.md gateway/docs/contract.md` | security/properties.md:437 | 일치 |
| 85 | 시험 노드 mesh/tests/test_scenario_m9.py::test_live_p337_owner_cli_signs_only_listed_owner | `rg -n '^def test_live_p337_owner_cli_signs_only_listed_owner\b' mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py:173 | 일치 |
| 85 | 경로 mesh/assistant.py | `git cat-file -e HEAD:mesh/assistant.py` | mesh/assistant.py | 일치 |
| 85 | 경로 mesh/tests/test_scenario_m9.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py | 일치 |
| 85 | 커밋 09c4a70 | `git rev-parse --verify 09c4a70^{commit}` | 09c4a70af422 조상 예 부모 1 mesh/assistant.py 변경 | 일치 |
| 86 | 속성 ID LIVE-P337 | `rg -n --fixed-strings '/ LIVE-P337 /' security/properties.md gateway/docs/contract.md` | security/properties.md:437 | 일치 |
| 86 | 시험 노드 mesh/tests/test_scenario_m9.py::test_live_p337_owner_cli_signs_only_listed_owner | `rg -n '^def test_live_p337_owner_cli_signs_only_listed_owner\b' mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py:173 | 일치 |
| 86 | 경로 mesh/owner_cli.py | `git cat-file -e HEAD:mesh/owner_cli.py` | mesh/owner_cli.py | 일치 |
| 86 | 경로 mesh/tests/test_scenario_m9.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py | 일치 |
| 86 | 커밋 09c4a70 | `git rev-parse --verify 09c4a70^{commit}` | 09c4a70af422 조상 예 부모 1 mesh/owner_cli.py 변경 | 일치 |
| 87 | 속성 ID LIVE-P330 | `rg -n --fixed-strings '/ LIVE-P330 /' security/properties.md gateway/docs/contract.md` | security/properties.md:430 | 일치 |
| 87 | 속성 ID LIVE-P331 | `rg -n --fixed-strings '/ LIVE-P331 /' security/properties.md gateway/docs/contract.md` | security/properties.md:431 | 일치 |
| 87 | 속성 ID LIVE-P332 | `rg -n --fixed-strings '/ LIVE-P332 /' security/properties.md gateway/docs/contract.md` | security/properties.md:432 | 일치 |
| 87 | 속성 ID LIVE-P333 | `rg -n --fixed-strings '/ LIVE-P333 /' security/properties.md gateway/docs/contract.md` | security/properties.md:433 | 일치 |
| 87 | 속성 ID LIVE-P334 | `rg -n --fixed-strings '/ LIVE-P334 /' security/properties.md gateway/docs/contract.md` | security/properties.md:434 | 일치 |
| 87 | 시험 노드 mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed | `rg -n '^def test_live_p330_p334_m9_same_seed\b' mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py:49 | 일치 |
| 87 | 경로 mesh-run-m9.json | `rg -l --fixed-strings mesh-run-m9.json` | 추적 파일 아님, 소스 참조 README.md | 일치 |
| 87 | 경로 mesh/scenarios/m9_plaza.py | `git cat-file -e HEAD:mesh/scenarios/m9_plaza.py` | mesh/scenarios/m9_plaza.py | 일치 |
| 87 | 경로 mesh/tests/test_scenario_m9.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py | 일치 |
| 87 | 커밋 09c4a70 | `git rev-parse --verify 09c4a70^{commit}` | 09c4a70af422 조상 예 부모 1 mesh/scenarios/m9_plaza.py 변경 | 일치 |
| 88 | 속성 ID LIVE-P320 | `rg -n --fixed-strings '/ LIVE-P320 /' security/properties.md gateway/docs/contract.md` | security/properties.md:424 | 일치 |
| 88 | 속성 ID LIVE-P321 | `rg -n --fixed-strings '/ LIVE-P321 /' security/properties.md gateway/docs/contract.md` | security/properties.md:425 | 일치 |
| 88 | 속성 ID LIVE-P322 | `rg -n --fixed-strings '/ LIVE-P322 /' security/properties.md gateway/docs/contract.md` | security/properties.md:426 | 일치 |
| 88 | 속성 ID LIVE-P323 | `rg -n --fixed-strings '/ LIVE-P323 /' security/properties.md gateway/docs/contract.md` | security/properties.md:427 | 일치 |
| 88 | 속성 ID LIVE-P324 | `rg -n --fixed-strings '/ LIVE-P324 /' security/properties.md gateway/docs/contract.md` | security/properties.md:428 | 일치 |
| 88 | 속성 ID LIVE-P325 | `rg -n --fixed-strings '/ LIVE-P325 /' security/properties.md gateway/docs/contract.md` | security/properties.md:429 | 일치 |
| 88 | 경로 mesh/tests/test_m9_owner_c.py | `git cat-file -e HEAD:mesh/tests/test_m9_owner_c.py` | mesh/tests/test_m9_owner_c.py | 일치 |
| 88 | 경로 q499-report.md | `git cat-file -e HEAD:handoff/q499-report.md` | handoff/q499-report.md | 일치 |
| 88 | 커밋 a45738a | `git rev-parse --verify a45738a^{commit}` | a45738adf9ec 조상 예 부모 1 mesh/tests/test_m9_owner_c.py 변경 | 일치 |
| 89 | 속성 ID LIVE-P330 | `rg -n --fixed-strings '/ LIVE-P330 /' security/properties.md gateway/docs/contract.md` | security/properties.md:430 | 일치 |
| 89 | 속성 ID LIVE-P331 | `rg -n --fixed-strings '/ LIVE-P331 /' security/properties.md gateway/docs/contract.md` | security/properties.md:431 | 일치 |
| 89 | 속성 ID LIVE-P332 | `rg -n --fixed-strings '/ LIVE-P332 /' security/properties.md gateway/docs/contract.md` | security/properties.md:432 | 일치 |
| 89 | 속성 ID LIVE-P333 | `rg -n --fixed-strings '/ LIVE-P333 /' security/properties.md gateway/docs/contract.md` | security/properties.md:433 | 일치 |
| 89 | 속성 ID LIVE-P334 | `rg -n --fixed-strings '/ LIVE-P334 /' security/properties.md gateway/docs/contract.md` | security/properties.md:434 | 일치 |
| 89 | 속성 ID LIVE-P335 | `rg -n --fixed-strings '/ LIVE-P335 /' security/properties.md gateway/docs/contract.md` | security/properties.md:435 | 일치 |
| 89 | 속성 ID LIVE-P336 | `rg -n --fixed-strings '/ LIVE-P336 /' security/properties.md gateway/docs/contract.md` | security/properties.md:436 | 일치 |
| 89 | 속성 ID LIVE-P337 | `rg -n --fixed-strings '/ LIVE-P337 /' security/properties.md gateway/docs/contract.md` | security/properties.md:437 | 일치 |
| 89 | 속성 ID LIVE-P338 | `rg -n --fixed-strings '/ LIVE-P338 /' security/properties.md gateway/docs/contract.md` | security/properties.md:438 | 일치 |
| 89 | 속성 ID LIVE-P339 | `rg -n --fixed-strings '/ LIVE-P339 /' security/properties.md gateway/docs/contract.md` | security/properties.md:439 | 일치 |
| 89 | 시험 노드 test_live_p330_p334_m9_same_seed | `rg -n '^def test_live_p330_p334_m9_same_seed\b' -g '*.py'` | mesh/tests/test_scenario_m9.py:49 | 일치 |
| 89 | 경로 mesh/tests/test_scenario_m9.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py | 일치 |
| 89 | 커밋 09c4a70 | `git rev-parse --verify 09c4a70^{commit}` | 09c4a70af422 조상 예 부모 1 mesh/tests/test_scenario_m9.py 변경 | 일치 |
| 89 | 개수 한 건 | `rg -n '^def test_live_p330_p334_m9_same_seed\b' -g '*.py'` | 정의 1곳 | 일치 |
| 90 | 속성 ID LIVE-P334 | `rg -n --fixed-strings '/ LIVE-P334 /' security/properties.md gateway/docs/contract.md` | security/properties.md:434 | 일치 |
| 90 | 시험 노드 mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed | `rg -n '^def test_live_p330_p334_m9_same_seed\b' mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py:49 | 일치 |
| 90 | 경로 mesh/tests/test_scenario_m9.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9.py` | mesh/tests/test_scenario_m9.py | 일치 |
| 90 | 경로 r22-batch4-report.md | `git cat-file -e HEAD:handoff/r22-batch4-report.md` | handoff/r22-batch4-report.md | 일치 |
| 90 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 90 | 경로 web/mesh/fixtures/m9-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m9-state.json` | web/mesh/fixtures/m9-state.json | 일치 |
| 90 | 커밋 c5b385a | `git rev-parse --verify c5b385a^{commit}` | c5b385ad40d1 조상 예 부모 1 web/mesh/fixtures/m9-state.json 변경 | 일치 |
| 96 | 속성 ID LIVE-P480 | `rg -n --fixed-strings '/ LIVE-P480 /' security/properties.md gateway/docs/contract.md` | security/properties.md:678 | 일치 |
| 96 | 속성 ID LIVE-P481 | `rg -n --fixed-strings '/ LIVE-P481 /' security/properties.md gateway/docs/contract.md` | security/properties.md:679 | 일치 |
| 96 | 시험 노드 mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots | `rg -n '^def test_live_p480_p481_m9_owner_roots\b' mesh/tests/test_scenario_m9_two_owners.py` | mesh/tests/test_scenario_m9_two_owners.py:11 | 일치 |
| 96 | 경로 mesh/scenarios/m9_plaza.py | `git cat-file -e HEAD:mesh/scenarios/m9_plaza.py` | mesh/scenarios/m9_plaza.py | 일치 |
| 96 | 경로 mesh/tests/test_scenario_m9_two_owners.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9_two_owners.py` | mesh/tests/test_scenario_m9_two_owners.py | 일치 |
| 96 | 경로 q565-report.md | `git cat-file -e HEAD:handoff/q565-report.md` | handoff/q565-report.md | 일치 |
| 96 | 경로 web/mesh/fixtures/m9-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m9-state.json` | web/mesh/fixtures/m9-state.json | 일치 |
| 96 | 커밋 0065097 | `git rev-parse --verify 0065097^{commit}` | 00650971e089 조상 예 부모 1 mesh/scenarios/m9_plaza.py 변경 | 일치 |
| 96 | 개수 0건 | `rg -n '== 0/not in' mesh/scenarios/m9_plaza.py` | mesh/scenarios/m9_plaza.py 비교 있음 | 일치 |
| 96 | 개수 한 건 | `rg -n '^def test_live_p480_p481_m9_owner_roots\b' -g '*.py'` | 정의 1곳 | 일치 |
| 97 | 속성 ID LIVE-P480 | `rg -n --fixed-strings '/ LIVE-P480 /' security/properties.md gateway/docs/contract.md` | security/properties.md:678 | 일치 |
| 97 | 경로 mesh.scenarios.m9_plaza | `git cat-file -e HEAD:mesh/scenarios/m9_plaza.py` | mesh/scenarios/m9_plaza.py | 일치 |
| 97 | 경로 q565-report.md | `git cat-file -e HEAD:handoff/q565-report.md` | handoff/q565-report.md | 일치 |
| 97 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 97 | 커밋 0065097 | `git rev-parse --verify 0065097^{commit}` | 00650971e089 조상 예 부모 1 scripts/ci_scenario_roots.py 변경 | 일치 |
| 97 | 개수 네 노드 | `python3 -c 'len M9-2owner'` | 4 private-A gateway shared private-B | 일치 |
| 98 | 속성 ID LIVE-P480 | `rg -n --fixed-strings '/ LIVE-P480 /' security/properties.md gateway/docs/contract.md` | security/properties.md:678 | 일치 |
| 98 | 속성 ID LIVE-P481 | `rg -n --fixed-strings '/ LIVE-P481 /' security/properties.md gateway/docs/contract.md` | security/properties.md:679 | 일치 |
| 98 | 시험 노드 mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots | `rg -n '^def test_live_p480_p481_m9_owner_roots\b' mesh/tests/test_scenario_m9_two_owners.py` | mesh/tests/test_scenario_m9_two_owners.py:11 | 일치 |
| 98 | 경로 mesh/tests/test_scenario_m9_two_owners.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m9_two_owners.py` | mesh/tests/test_scenario_m9_two_owners.py | 일치 |
| 98 | 경로 q565-report.md | `git cat-file -e HEAD:handoff/q565-report.md` | handoff/q565-report.md | 일치 |
| 98 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 98 | 커밋 0065097 | `git rev-parse --verify 0065097^{commit}` | 00650971e089 조상 예 부모 1 scripts/scenario_roots.json 변경 | 일치 |
| 98 | 개수 다섯 노드 | `python3 -c 'len M9'` | 5 gateway private-A private-B private-C shared | 일치 |
| 104 | 속성 ID LIVE-P204 | `rg -n --fixed-strings '/ LIVE-P204 /' security/properties.md gateway/docs/contract.md` | security/properties.md:391 | 일치 |
| 104 | 속성 ID LIVE-P420 | `rg -n --fixed-strings '/ LIVE-P420 /' security/properties.md gateway/docs/contract.md` | security/properties.md:392 | 일치 |
| 104 | 경로 q484-report.md | `git cat-file -e HEAD:handoff/q484-report.md` | handoff/q484-report.md | 일치 |
| 104 | 경로 q520-report.md | `git cat-file -e HEAD:handoff/q520-report.md` | handoff/q520-report.md | 일치 |
| 104 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 104 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 104 | 커밋 ada2e6b | `git rev-parse --verify ada2e6b^{commit}` | ada2e6bafb02 조상 예 부모 1 scripts/ci_scenario_roots.py 변경 | 일치 |
| 104 | 개수 본문 런 목록 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help` | 본문 12, 현재 13, 본문에 없는 런 M9-2owner | 불일치 |
| 104 | 개수 종료 코드 0 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help` | HELP:0 | 일치 |
| 105 | 속성 ID LIVE-P204 | `rg -n --fixed-strings '/ LIVE-P204 /' security/properties.md gateway/docs/contract.md` | security/properties.md:391 | 일치 |
| 105 | 속성 ID LIVE-P420 | `rg -n --fixed-strings '/ LIVE-P420 /' security/properties.md gateway/docs/contract.md` | security/properties.md:392 | 일치 |
| 105 | 경로 q520-report.md | `git cat-file -e HEAD:handoff/q520-report.md` | handoff/q520-report.md | 일치 |
| 105 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 105 | 경로 tests/test_scenario_roots.py | `git cat-file -e HEAD:gateway/tests/test_scenario_roots.py` | gateway/tests/test_scenario_roots.py | 일치 |
| 105 | 커밋 463d01b | `git rev-parse --verify 463d01b^{commit}` | 463d01b2ea0f 조상 예 부모 1 scripts/scenario_roots.json 변경 | 일치 |
| 105 | 개수 런 12개 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py --help` | scenario_roots.json 13키, --help 13개 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia | 불일치 |
| 106 | 속성 ID LIVE-P204 | `rg -n --fixed-strings '/ LIVE-P204 /' security/properties.md gateway/docs/contract.md` | security/properties.md:391 | 일치 |
| 106 | 속성 ID LIVE-P420 | `rg -n --fixed-strings '/ LIVE-P420 /' security/properties.md gateway/docs/contract.md` | security/properties.md:392 | 일치 |
| 106 | 경로 gateway/tests/test_scenario_roots.py | `git cat-file -e HEAD:gateway/tests/test_scenario_roots.py` | gateway/tests/test_scenario_roots.py | 일치 |
| 106 | 경로 q520-report.md | `git cat-file -e HEAD:handoff/q520-report.md` | handoff/q520-report.md | 일치 |
| 106 | 경로 tests/test_scenario_roots.py | `git cat-file -e HEAD:gateway/tests/test_scenario_roots.py` | gateway/tests/test_scenario_roots.py | 일치 |
| 106 | 커밋 463d01b | `git rev-parse --verify 463d01b^{commit}` | 463d01b2ea0f 조상 예 부모 1 gateway/tests/test_scenario_roots.py 변경 | 일치 |
| 106 | 개수 한 건 | `rg -n '^def test_' gateway/tests/test_scenario_roots.py` | gateway/tests/test_scenario_roots.py::test_live_p420_scenario_variant_roots_match_twice | 일치 |
| 107 | 속성 ID LIVE-P204 | `rg -n --fixed-strings '/ LIVE-P204 /' security/properties.md gateway/docs/contract.md` | security/properties.md:391 | 일치 |
| 107 | 경로 q520-report.md | `git cat-file -e HEAD:handoff/q520-report.md` | handoff/q520-report.md | 일치 |
| 107 | 경로 security/properties.md | `git cat-file -e HEAD:security/properties.md` | security/properties.md | 일치 |
| 107 | 경로 tests/test_design_docs_property_refs.py | `git cat-file -e HEAD:gateway/tests/test_design_docs_property_refs.py` | gateway/tests/test_design_docs_property_refs.py | 일치 |
| 107 | 경로 tests/test_docs_property_ids_defined.py | `git cat-file -e HEAD:gateway/tests/test_docs_property_ids_defined.py` | gateway/tests/test_docs_property_ids_defined.py | 일치 |
| 107 | 커밋 c9d630e | `git rev-parse --verify c9d630e^{commit}` | c9d630e596ad 조상 예 부모 1 security/properties.md 변경 | 일치 |
| 107 | 개수 네 가지 | `rg -n 'LIVE-P204' security/properties.md` | 감사 루트 핀의 런 이름은 메시 시나리오 기본 런 일곱 가지(M3~M9), M8 모의 카카오 런, M9 주인 2명 런, B3 결제 런 네 가지를 합한 13개 런의 집합과 같다. | 불일치 |
| 108 | 속성 ID LIVE-P338 | `rg -n --fixed-strings '/ LIVE-P338 /' security/properties.md gateway/docs/contract.md` | security/properties.md:438 | 일치 |
| 108 | 경로 scripts/ci_audit_roots.py | `git cat-file -e HEAD:scripts/ci_audit_roots.py` | scripts/ci_audit_roots.py | 일치 |
| 108 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 108 | 경로 scripts/final4.sh | `git cat-file -e HEAD:scripts/final4.sh` | scripts/final4.sh | 일치 |
| 108 | 커밋 95b234c | `git rev-parse --verify 95b234c^{commit}` | 95b234c727fa 조상 예 부모 1 scripts/final4.sh 변경 | 일치 |
| 109 | 속성 ID LIVE-P338 | `rg -n --fixed-strings '/ LIVE-P338 /' security/properties.md gateway/docs/contract.md` | security/properties.md:438 | 일치 |
| 109 | 속성 ID LIVE-P421 | `rg -n --fixed-strings '/ LIVE-P421 /' security/properties.md gateway/docs/contract.md` | security/properties.md:394 | 일치 |
| 109 | 경로 media/explainer | `git cat-file -e HEAD:media/explainer` | media/explainer | 일치 |
| 109 | 경로 q539-report.md | `git cat-file -e HEAD:handoff/q539-report.md` | handoff/q539-report.md | 일치 |
| 109 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 109 | 경로 scripts/rerecord_scan.py | `git cat-file -e HEAD:scripts/rerecord_scan.py` | scripts/rerecord_scan.py | 일치 |
| 109 | 커밋 f340972 | `git rev-parse --verify f340972^{commit}` | f340972f348d 조상 예 부모 1 scripts/ci_gate.sh 변경 | 일치 |
| 110 | 속성 ID LIVE-P421 | `rg -n --fixed-strings '/ LIVE-P421 /' security/properties.md gateway/docs/contract.md` | security/properties.md:394 | 일치 |
| 110 | 경로 q532-report.md | `git cat-file -e HEAD:handoff/q532-report.md` | handoff/q532-report.md | 일치 |
| 110 | 경로 scripts/rerecord_scan.py | `git cat-file -e HEAD:scripts/rerecord_scan.py` | scripts/rerecord_scan.py | 일치 |
| 110 | 경로 tests/test_rerecord_scan.py | `git cat-file -e HEAD:gateway/tests/test_rerecord_scan.py` | gateway/tests/test_rerecord_scan.py | 일치 |
| 110 | 커밋 0337da5 | `git rev-parse --verify 0337da5^{commit}` | 0337da5630df 조상 예 부모 1 scripts/rerecord_scan.py 변경 | 일치 |
| 111 | 속성 ID LIVE-P421 | `rg -n --fixed-strings '/ LIVE-P421 /' security/properties.md gateway/docs/contract.md` | security/properties.md:394 | 일치 |
| 111 | 경로 gateway/tests/test_rerecord_scan.py | `git cat-file -e HEAD:gateway/tests/test_rerecord_scan.py` | gateway/tests/test_rerecord_scan.py | 일치 |
| 111 | 경로 q532-report.md | `git cat-file -e HEAD:handoff/q532-report.md` | handoff/q532-report.md | 일치 |
| 111 | 경로 tests/test_rerecord_scan.py | `git cat-file -e HEAD:gateway/tests/test_rerecord_scan.py` | gateway/tests/test_rerecord_scan.py | 일치 |
| 111 | 커밋 0337da5 | `git rev-parse --verify 0337da5^{commit}` | 0337da5630df 조상 예 부모 1 gateway/tests/test_rerecord_scan.py 변경 | 일치 |
| 112 | 속성 ID LIVE-P440 | `rg -n --fixed-strings '/ LIVE-P440 /' security/properties.md gateway/docs/contract.md` | security/properties.md:393 | 일치 |
| 112 | 경로 README.md | `git cat-file -e HEAD:README.md` | README.md | 일치 |
| 112 | 경로 gateway/tests/test_readme_commands_exist.py | `git cat-file -e HEAD:gateway/tests/test_readme_commands_exist.py` | gateway/tests/test_readme_commands_exist.py | 일치 |
| 112 | 경로 mesh.mcp_adapter | `git cat-file -e HEAD:mesh/mcp_adapter.py` | mesh/mcp_adapter.py | 일치 |
| 112 | 경로 mesh/README.md | `git cat-file -e HEAD:mesh/README.md` | mesh/README.md | 일치 |
| 112 | 경로 r22-batch4-report.md | `git cat-file -e HEAD:handoff/r22-batch4-report.md` | handoff/r22-batch4-report.md | 일치 |
| 112 | 경로 tests/test_readme_commands_exist.py | `git cat-file -e HEAD:gateway/tests/test_readme_commands_exist.py` | gateway/tests/test_readme_commands_exist.py | 일치 |
| 112 | 커밋 ada2e6b | `git rev-parse --verify ada2e6b^{commit}` | ada2e6bafb02 조상 예 부모 1 gateway/tests/test_readme_commands_exist.py 변경 | 일치 |
| 112 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
| 113 | 속성 ID LIVE-P270 | `rg -n --fixed-strings '/ LIVE-P270 /' security/properties.md gateway/docs/contract.md` | security/properties.md:389 | 일치 |
| 113 | 시험 노드 gateway/tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned | `rg -n '^def test_live_p270_doc_roots_are_pinned\b' gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py:28 | 일치 |
| 113 | 경로 gateway/tests/test_doc_roots_are_pinned.py | `git cat-file -e HEAD:gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py | 일치 |
| 113 | 경로 q488-report.md | `git cat-file -e HEAD:handoff/q488-report.md` | handoff/q488-report.md | 일치 |
| 113 | 경로 tests/test_doc_roots_are_pinned.py | `git cat-file -e HEAD:gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py | 일치 |
| 113 | 커밋 df684e0 | `git rev-parse --verify df684e0^{commit}` | df684e05893d 조상 예 부모 1 gateway/tests/test_doc_roots_are_pinned.py 변경 | 일치 |
| 113 | 개수 한 건 | `rg -n '^def test_live_p270_doc_roots_are_pinned\b' -g '*.py'` | 정의 1곳 | 일치 |
| 119 | 속성 ID LIVE-P410 | `rg -n --fixed-strings '/ LIVE-P410 /' security/properties.md gateway/docs/contract.md` | security/properties.md:637 | 일치 |
| 119 | 속성 ID LIVE-P411 | `rg -n --fixed-strings '/ LIVE-P411 /' security/properties.md gateway/docs/contract.md` | security/properties.md:638 | 일치 |
| 119 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected | `rg -n '^def test_live_p410_single_owner_meetup_declassify_is_rejected\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:78 | 일치 |
| 119 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p411_m9_multisign_success_and_missing_signature | `rg -n '^def test_live_p411_m9_multisign_success_and_missing_signature\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:115 | 일치 |
| 119 | 경로 mesh/meetup.py | `git cat-file -e HEAD:mesh/meetup.py` | mesh/meetup.py | 일치 |
| 119 | 경로 mesh/tests/test_meetup_multisign_only.py | `git cat-file -e HEAD:mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py | 일치 |
| 119 | 경로 q517-report.md | `git cat-file -e HEAD:handoff/q517-report.md` | handoff/q517-report.md | 일치 |
| 119 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 mesh/meetup.py 변경 | 일치 |
| 120 | 속성 ID LIVE-P410 | `rg -n --fixed-strings '/ LIVE-P410 /' security/properties.md gateway/docs/contract.md` | security/properties.md:637 | 일치 |
| 120 | 속성 ID LIVE-P411 | `rg -n --fixed-strings '/ LIVE-P411 /' security/properties.md gateway/docs/contract.md` | security/properties.md:638 | 일치 |
| 120 | 속성 ID LIVE-P412 | `rg -n --fixed-strings '/ LIVE-P412 /' security/properties.md gateway/docs/contract.md` | security/properties.md:639 | 일치 |
| 120 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected | `rg -n '^def test_live_p410_single_owner_meetup_declassify_is_rejected\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:78 | 일치 |
| 120 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p412_owner_c_read_then_plaza_write_is_no_write_down | `rg -n '^def test_live_p412_owner_c_read_then_plaza_write_is_no_write_down\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:156 | 일치 |
| 120 | 경로 /v1/declassify | `rg -l --fixed-strings /v1/declassify web gateway deploy` | mesh/private_node.py | 일치 |
| 120 | 경로 mesh/gateway_node.py | `git cat-file -e HEAD:mesh/gateway_node.py` | mesh/gateway_node.py | 일치 |
| 120 | 경로 mesh/tests/test_meetup_multisign_only.py | `git cat-file -e HEAD:mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py | 일치 |
| 120 | 경로 q517-report.md | `git cat-file -e HEAD:handoff/q517-report.md` | handoff/q517-report.md | 일치 |
| 120 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 mesh/gateway_node.py 변경 | 일치 |
| 121 | 속성 ID LIVE-P410 | `rg -n --fixed-strings '/ LIVE-P410 /' security/properties.md gateway/docs/contract.md` | security/properties.md:637 | 일치 |
| 121 | 속성 ID LIVE-P411 | `rg -n --fixed-strings '/ LIVE-P411 /' security/properties.md gateway/docs/contract.md` | security/properties.md:638 | 일치 |
| 121 | 속성 ID LIVE-P412 | `rg -n --fixed-strings '/ LIVE-P412 /' security/properties.md gateway/docs/contract.md` | security/properties.md:639 | 일치 |
| 121 | 속성 ID LIVE-P413 | `rg -n --fixed-strings '/ LIVE-P413 /' security/properties.md gateway/docs/contract.md` | security/properties.md:640 | 일치 |
| 121 | 시험 노드 mesh/tests/test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins | `rg -n '^def test_live_p413_same_seed_scenario_roots_match_pins\b' mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py:199 | 일치 |
| 121 | 경로 mesh/tests/test_meetup_multisign_only.py | `git cat-file -e HEAD:mesh/tests/test_meetup_multisign_only.py` | mesh/tests/test_meetup_multisign_only.py | 일치 |
| 121 | 경로 q517-report.md | `git cat-file -e HEAD:handoff/q517-report.md` | handoff/q517-report.md | 일치 |
| 121 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 mesh/tests/test_meetup_multisign_only.py 변경 | 일치 |
| 121 | 개수 한 건 | `rg -n '^def test_live_p413_same_seed_scenario_roots_match_pins\b' -g '*.py'` | 정의 1곳 | 일치 |
| 122 | 속성 ID LIVE-P310 | `rg -n --fixed-strings '/ LIVE-P310 /' security/properties.md gateway/docs/contract.md` | security/properties.md:419 | 일치 |
| 122 | 속성 ID LIVE-P311 | `rg -n --fixed-strings '/ LIVE-P311 /' security/properties.md gateway/docs/contract.md` | security/properties.md:420 | 일치 |
| 122 | 속성 ID LIVE-P312 | `rg -n --fixed-strings '/ LIVE-P312 /' security/properties.md gateway/docs/contract.md` | security/properties.md:421 | 일치 |
| 122 | 속성 ID LIVE-P313 | `rg -n --fixed-strings '/ LIVE-P313 /' security/properties.md gateway/docs/contract.md` | security/properties.md:422 | 일치 |
| 122 | 속성 ID LIVE-P314 | `rg -n --fixed-strings '/ LIVE-P314 /' security/properties.md gateway/docs/contract.md` | security/properties.md:423 | 일치 |
| 122 | 경로 mesh/tests/test_rules_plaza.py | `git cat-file -e HEAD:mesh/tests/test_rules_plaza.py` | mesh/tests/test_rules_plaza.py | 일치 |
| 122 | 경로 q517-report.md | `git cat-file -e HEAD:handoff/q517-report.md` | handoff/q517-report.md | 일치 |
| 122 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 mesh/tests/test_rules_plaza.py 변경 | 일치 |
| 122 | 개수 0건 | `rg -n '== 0/not in' mesh/tests/test_rules_plaza.py` | mesh/tests/test_rules_plaza.py 비교 있음 | 일치 |
| 128 | 속성 ID LIVE-P232 | `rg -n --fixed-strings '/ LIVE-P232 /' security/properties.md gateway/docs/contract.md` | security/properties.md:397 | 일치 |
| 128 | 속성 ID LIVE-P233 | `rg -n --fixed-strings '/ LIVE-P233 /' security/properties.md gateway/docs/contract.md` | security/properties.md:398 | 일치 |
| 128 | 시험 노드 mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text | `rg -n '^def test_live_p232_p233_same_seed_roots_and_private_text\b' mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py:38 | 일치 |
| 128 | 경로 mesh/scenarios/a2_decision.py | `git cat-file -e HEAD:mesh/scenarios/a2_decision.py` | mesh/scenarios/a2_decision.py | 일치 |
| 128 | 경로 mesh/tests/test_scenario_m3.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py | 일치 |
| 128 | 경로 q489-report.md | `git cat-file -e HEAD:handoff/q489-report.md` | handoff/q489-report.md | 일치 |
| 128 | 커밋 db25e0c | `git rev-parse --verify db25e0c^{commit}` | db25e0ccf3a1 조상 예 부모 1 mesh/scenarios/a2_decision.py 변경 | 일치 |
| 128 | 개수 0건 | `rg -n '== 0/not in' mesh/scenarios/a2_decision.py` | mesh/scenarios/a2_decision.py 비교 있음 | 일치 |
| 129 | 속성 ID LIVE-P232 | `rg -n --fixed-strings '/ LIVE-P232 /' security/properties.md gateway/docs/contract.md` | security/properties.md:397 | 일치 |
| 129 | 속성 ID LIVE-P233 | `rg -n --fixed-strings '/ LIVE-P233 /' security/properties.md gateway/docs/contract.md` | security/properties.md:398 | 일치 |
| 129 | 경로 mesh/tests/test_scenario_m3.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py | 일치 |
| 129 | 경로 q489-report.md | `git cat-file -e HEAD:handoff/q489-report.md` | handoff/q489-report.md | 일치 |
| 129 | 커밋 db25e0c | `git rev-parse --verify db25e0c^{commit}` | db25e0ccf3a1 조상 예 부모 1 mesh/tests/test_scenario_m3.py 변경 | 일치 |
| 129 | 개수 한 건 | `rg -n '^def test_' mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text | 일치 |
| 130 | 속성 ID LIVE-P230 | `rg -n --fixed-strings '/ LIVE-P230 /' security/properties.md gateway/docs/contract.md` | security/properties.md:395 | 일치 |
| 130 | 속성 ID LIVE-P231 | `rg -n --fixed-strings '/ LIVE-P231 /' security/properties.md gateway/docs/contract.md` | security/properties.md:396 | 일치 |
| 130 | 경로 mesh/tests/test_rule_meeting_decision.py | `git cat-file -e HEAD:mesh/tests/test_rule_meeting_decision.py` | mesh/tests/test_rule_meeting_decision.py | 일치 |
| 130 | 경로 q489-report.md | `git cat-file -e HEAD:handoff/q489-report.md` | handoff/q489-report.md | 일치 |
| 130 | 커밋 db25e0c | `git rev-parse --verify db25e0c^{commit}` | db25e0ccf3a1 조상 예 부모 1 mesh/tests/test_rule_meeting_decision.py 변경 | 일치 |
| 131 | 속성 ID LIVE-P232 | `rg -n --fixed-strings '/ LIVE-P232 /' security/properties.md gateway/docs/contract.md` | security/properties.md:397 | 일치 |
| 131 | 시험 노드 mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text | `rg -n '^def test_live_p232_p233_same_seed_roots_and_private_text\b' mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py:38 | 일치 |
| 131 | 경로 mesh/tests/test_scenario_m3.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m3.py` | mesh/tests/test_scenario_m3.py | 일치 |
| 131 | 경로 q489-report.md | `git cat-file -e HEAD:handoff/q489-report.md` | handoff/q489-report.md | 일치 |
| 131 | 경로 web/mesh/fixtures/m3-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m3-state.json` | web/mesh/fixtures/m3-state.json | 일치 |
| 131 | 커밋 db25e0c | `git rev-parse --verify db25e0c^{commit}` | db25e0ccf3a1 조상 예 부모 1 web/mesh/fixtures/m3-state.json 변경 | 일치 |
| 132 | 속성 ID LIVE-P240 | `rg -n --fixed-strings '/ LIVE-P240 /' security/properties.md gateway/docs/contract.md` | security/properties.md:399 | 일치 |
| 132 | 속성 ID LIVE-P249 | `rg -n --fixed-strings '/ LIVE-P249 /' security/properties.md gateway/docs/contract.md` | security/properties.md:408 | 일치 |
| 132 | 시험 노드 mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff | `rg -n '^def test_live_p240_m5_same_seed_handoff\b' mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py:55 | 일치 |
| 132 | 경로 mesh/scenarios/b1_handoff.py | `git cat-file -e HEAD:mesh/scenarios/b1_handoff.py` | mesh/scenarios/b1_handoff.py | 일치 |
| 132 | 경로 mesh/tests/test_scenario_m5.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py | 일치 |
| 132 | 경로 q490-report.md | `git cat-file -e HEAD:handoff/q490-report.md` | handoff/q490-report.md | 일치 |
| 132 | 커밋 3daa491 | `git rev-parse --verify 3daa491^{commit}` | 3daa4912c830 조상 예 부모 1 mesh/scenarios/b1_handoff.py 변경 | 일치 |
| 133 | 속성 ID LIVE-P240 | `rg -n --fixed-strings '/ LIVE-P240 /' security/properties.md gateway/docs/contract.md` | security/properties.md:399 | 일치 |
| 133 | 속성 ID LIVE-P241 | `rg -n --fixed-strings '/ LIVE-P241 /' security/properties.md gateway/docs/contract.md` | security/properties.md:400 | 일치 |
| 133 | 속성 ID LIVE-P242 | `rg -n --fixed-strings '/ LIVE-P242 /' security/properties.md gateway/docs/contract.md` | security/properties.md:401 | 일치 |
| 133 | 속성 ID LIVE-P243 | `rg -n --fixed-strings '/ LIVE-P243 /' security/properties.md gateway/docs/contract.md` | security/properties.md:402 | 일치 |
| 133 | 속성 ID LIVE-P244 | `rg -n --fixed-strings '/ LIVE-P244 /' security/properties.md gateway/docs/contract.md` | security/properties.md:403 | 일치 |
| 133 | 속성 ID LIVE-P245 | `rg -n --fixed-strings '/ LIVE-P245 /' security/properties.md gateway/docs/contract.md` | security/properties.md:404 | 일치 |
| 133 | 속성 ID LIVE-P246 | `rg -n --fixed-strings '/ LIVE-P246 /' security/properties.md gateway/docs/contract.md` | security/properties.md:405 | 일치 |
| 133 | 속성 ID LIVE-P247 | `rg -n --fixed-strings '/ LIVE-P247 /' security/properties.md gateway/docs/contract.md` | security/properties.md:406 | 일치 |
| 133 | 속성 ID LIVE-P248 | `rg -n --fixed-strings '/ LIVE-P248 /' security/properties.md gateway/docs/contract.md` | security/properties.md:407 | 일치 |
| 133 | 속성 ID LIVE-P249 | `rg -n --fixed-strings '/ LIVE-P249 /' security/properties.md gateway/docs/contract.md` | security/properties.md:408 | 일치 |
| 133 | 경로 mesh/tests/test_scenario_m5.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py | 일치 |
| 133 | 경로 q490-report.md | `git cat-file -e HEAD:handoff/q490-report.md` | handoff/q490-report.md | 일치 |
| 133 | 커밋 3daa491 | `git rev-parse --verify 3daa491^{commit}` | 3daa4912c830 조상 예 부모 1 mesh/tests/test_scenario_m5.py 변경 | 일치 |
| 134 | 속성 ID LIVE-P249 | `rg -n --fixed-strings '/ LIVE-P249 /' security/properties.md gateway/docs/contract.md` | security/properties.md:408 | 일치 |
| 134 | 시험 노드 mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff | `rg -n '^def test_live_p240_m5_same_seed_handoff\b' mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py:55 | 일치 |
| 134 | 경로 mesh/tests/test_scenario_m5.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m5.py` | mesh/tests/test_scenario_m5.py | 일치 |
| 134 | 경로 q490-report.md | `git cat-file -e HEAD:handoff/q490-report.md` | handoff/q490-report.md | 일치 |
| 134 | 경로 web/mesh/fixtures/m5-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m5-state.json` | web/mesh/fixtures/m5-state.json | 일치 |
| 134 | 커밋 3daa491 | `git rev-parse --verify 3daa491^{commit}` | 3daa4912c830 조상 예 부모 1 web/mesh/fixtures/m5-state.json 변경 | 일치 |
| 135 | 속성 ID LIVE-P255 | `rg -n --fixed-strings '/ LIVE-P255 /' security/properties.md gateway/docs/contract.md` | security/properties.md:414 | 일치 |
| 135 | 속성 ID LIVE-P258 | `rg -n --fixed-strings '/ LIVE-P258 /' security/properties.md gateway/docs/contract.md` | security/properties.md:417 | 일치 |
| 135 | 속성 ID LIVE-P259 | `rg -n --fixed-strings '/ LIVE-P259 /' security/properties.md gateway/docs/contract.md` | security/properties.md:418 | 일치 |
| 135 | 시험 노드 mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings | `rg -n '^def test_live_p255_p259_same_seed_hides_medical_strings\b' mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py:115 | 일치 |
| 135 | 경로 mesh/scenarios/b4_care.py | `git cat-file -e HEAD:mesh/scenarios/b4_care.py` | mesh/scenarios/b4_care.py | 일치 |
| 135 | 경로 mesh/tests/test_scenario_m7.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py | 일치 |
| 135 | 경로 q491-report.md | `git cat-file -e HEAD:handoff/q491-report.md` | handoff/q491-report.md | 일치 |
| 135 | 커밋 2c08d82 | `git rev-parse --verify 2c08d82^{commit}` | 2c08d82fbf16 조상 예 부모 1 mesh/scenarios/b4_care.py 변경 | 일치 |
| 135 | 개수 0건 | `rg -n '== 0/not in' mesh/scenarios/b4_care.py` | mesh/scenarios/b4_care.py 비교 있음 | 일치 |
| 136 | 속성 ID LIVE-P250 | `rg -n --fixed-strings '/ LIVE-P250 /' security/properties.md gateway/docs/contract.md` | security/properties.md:409 | 일치 |
| 136 | 속성 ID LIVE-P251 | `rg -n --fixed-strings '/ LIVE-P251 /' security/properties.md gateway/docs/contract.md` | security/properties.md:410 | 일치 |
| 136 | 속성 ID LIVE-P252 | `rg -n --fixed-strings '/ LIVE-P252 /' security/properties.md gateway/docs/contract.md` | security/properties.md:411 | 일치 |
| 136 | 속성 ID LIVE-P253 | `rg -n --fixed-strings '/ LIVE-P253 /' security/properties.md gateway/docs/contract.md` | security/properties.md:412 | 일치 |
| 136 | 속성 ID LIVE-P254 | `rg -n --fixed-strings '/ LIVE-P254 /' security/properties.md gateway/docs/contract.md` | security/properties.md:413 | 일치 |
| 136 | 속성 ID LIVE-P255 | `rg -n --fixed-strings '/ LIVE-P255 /' security/properties.md gateway/docs/contract.md` | security/properties.md:414 | 일치 |
| 136 | 속성 ID LIVE-P256 | `rg -n --fixed-strings '/ LIVE-P256 /' security/properties.md gateway/docs/contract.md` | security/properties.md:415 | 일치 |
| 136 | 속성 ID LIVE-P257 | `rg -n --fixed-strings '/ LIVE-P257 /' security/properties.md gateway/docs/contract.md` | security/properties.md:416 | 일치 |
| 136 | 속성 ID LIVE-P258 | `rg -n --fixed-strings '/ LIVE-P258 /' security/properties.md gateway/docs/contract.md` | security/properties.md:417 | 일치 |
| 136 | 속성 ID LIVE-P259 | `rg -n --fixed-strings '/ LIVE-P259 /' security/properties.md gateway/docs/contract.md` | security/properties.md:418 | 일치 |
| 136 | 경로 mesh/tests/test_scenario_m7.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py | 일치 |
| 136 | 경로 q491-report.md | `git cat-file -e HEAD:handoff/q491-report.md` | handoff/q491-report.md | 일치 |
| 136 | 커밋 2c08d82 | `git rev-parse --verify 2c08d82^{commit}` | 2c08d82fbf16 조상 예 부모 1 mesh/tests/test_scenario_m7.py 변경 | 일치 |
| 137 | 속성 ID LIVE-P258 | `rg -n --fixed-strings '/ LIVE-P258 /' security/properties.md gateway/docs/contract.md` | security/properties.md:417 | 일치 |
| 137 | 시험 노드 mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings | `rg -n '^def test_live_p255_p259_same_seed_hides_medical_strings\b' mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py:115 | 일치 |
| 137 | 경로 mesh/tests/test_scenario_m7.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m7.py` | mesh/tests/test_scenario_m7.py | 일치 |
| 137 | 경로 q491-report.md | `git cat-file -e HEAD:handoff/q491-report.md` | handoff/q491-report.md | 일치 |
| 137 | 경로 web/mesh/fixtures/m7-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m7-state.json` | web/mesh/fixtures/m7-state.json | 일치 |
| 137 | 커밋 2c08d82 | `git rev-parse --verify 2c08d82^{commit}` | 2c08d82fbf16 조상 예 부모 1 web/mesh/fixtures/m7-state.json 변경 | 일치 |
| 138 | 속성 ID LIVE-P340 | `rg -n --fixed-strings '/ LIVE-P340 /' security/properties.md gateway/docs/contract.md` | security/properties.md:561 | 일치 |
| 138 | 속성 ID LIVE-P341 | `rg -n --fixed-strings '/ LIVE-P341 /' security/properties.md gateway/docs/contract.md` | security/properties.md:562 | 일치 |
| 138 | 시험 노드 mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice | `rg -n '^def test_live_p261_p269_same_seed_notice\b' mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py:92 | 일치 |
| 138 | 경로 mesh/scenarios/b5_notice.py | `git cat-file -e HEAD:mesh/scenarios/b5_notice.py` | mesh/scenarios/b5_notice.py | 일치 |
| 138 | 경로 mesh/tests/test_scenario_m8.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py | 일치 |
| 138 | 경로 mesh/tests/test_scenario_m8_kakao.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py | 일치 |
| 138 | 경로 q504-report.md | `git cat-file -e HEAD:handoff/q504-report.md` | handoff/q504-report.md | 일치 |
| 138 | 커밋 7882094 | `git rev-parse --verify 7882094^{commit}` | 7882094e2bbf 조상 예 부모 1 mesh/scenarios/b5_notice.py 변경 | 일치 |
| 138 | 개수 문구 한 건 | `rg -n '== 1' mesh/tests` | 비교 있음 | 일치 |
| 139 | 속성 ID LIVE-P340 | `rg -n --fixed-strings '/ LIVE-P340 /' security/properties.md gateway/docs/contract.md` | security/properties.md:561 | 일치 |
| 139 | 속성 ID LIVE-P341 | `rg -n --fixed-strings '/ LIVE-P341 /' security/properties.md gateway/docs/contract.md` | security/properties.md:562 | 일치 |
| 139 | 속성 ID LIVE-P342 | `rg -n --fixed-strings '/ LIVE-P342 /' security/properties.md gateway/docs/contract.md` | security/properties.md:563 | 일치 |
| 139 | 속성 ID LIVE-P343 | `rg -n --fixed-strings '/ LIVE-P343 /' security/properties.md gateway/docs/contract.md` | security/properties.md:564 | 일치 |
| 139 | 속성 ID LIVE-P344 | `rg -n --fixed-strings '/ LIVE-P344 /' security/properties.md gateway/docs/contract.md` | security/properties.md:565 | 일치 |
| 139 | 속성 ID LIVE-P345 | `rg -n --fixed-strings '/ LIVE-P345 /' security/properties.md gateway/docs/contract.md` | security/properties.md:566 | 일치 |
| 139 | 시험 노드 mesh/tests/test_scenario_m8_kakao.py::test_live_p341_p342_p344_p345_kakao_notice | `rg -n '^def test_live_p341_p342_p344_p345_kakao_notice\b' mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py:11 | 일치 |
| 139 | 경로 gateway/scripts/scenario_b5_team_notice.py | `git cat-file -e HEAD:gateway/scripts/scenario_b5_team_notice.py` | gateway/scripts/scenario_b5_team_notice.py | 일치 |
| 139 | 경로 mesh/tests/test_scenario_m8_kakao.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py | 일치 |
| 139 | 경로 q504-report.md | `git cat-file -e HEAD:handoff/q504-report.md` | handoff/q504-report.md | 일치 |
| 139 | 커밋 7882094 | `git rev-parse --verify 7882094^{commit}` | 7882094e2bbf 조상 예 부모 1 gateway/scripts/scenario_b5_team_notice.py 변경 | 일치 |
| 139 | 개수 0건 | `rg -n '== 0/not in' gateway/scripts/scenario_b5_team_notice.py` | gateway/scripts/scenario_b5_team_notice.py 비교 있음 | 일치 |
| 140 | 속성 ID LIVE-P260 | `rg -n --fixed-strings '/ LIVE-P260 /' security/properties.md gateway/docs/contract.md` | security/properties.md:551 | 일치 |
| 140 | 속성 ID LIVE-P261 | `rg -n --fixed-strings '/ LIVE-P261 /' security/properties.md gateway/docs/contract.md` | security/properties.md:552 | 일치 |
| 140 | 속성 ID LIVE-P262 | `rg -n --fixed-strings '/ LIVE-P262 /' security/properties.md gateway/docs/contract.md` | security/properties.md:553 | 일치 |
| 140 | 속성 ID LIVE-P263 | `rg -n --fixed-strings '/ LIVE-P263 /' security/properties.md gateway/docs/contract.md` | security/properties.md:554 | 일치 |
| 140 | 속성 ID LIVE-P264 | `rg -n --fixed-strings '/ LIVE-P264 /' security/properties.md gateway/docs/contract.md` | security/properties.md:555 | 일치 |
| 140 | 속성 ID LIVE-P265 | `rg -n --fixed-strings '/ LIVE-P265 /' security/properties.md gateway/docs/contract.md` | security/properties.md:556 | 일치 |
| 140 | 속성 ID LIVE-P266 | `rg -n --fixed-strings '/ LIVE-P266 /' security/properties.md gateway/docs/contract.md` | security/properties.md:557 | 일치 |
| 140 | 속성 ID LIVE-P267 | `rg -n --fixed-strings '/ LIVE-P267 /' security/properties.md gateway/docs/contract.md` | security/properties.md:558 | 일치 |
| 140 | 속성 ID LIVE-P268 | `rg -n --fixed-strings '/ LIVE-P268 /' security/properties.md gateway/docs/contract.md` | security/properties.md:559 | 일치 |
| 140 | 속성 ID LIVE-P269 | `rg -n --fixed-strings '/ LIVE-P269 /' security/properties.md gateway/docs/contract.md` | security/properties.md:560 | 일치 |
| 140 | 속성 ID LIVE-P340 | `rg -n --fixed-strings '/ LIVE-P340 /' security/properties.md gateway/docs/contract.md` | security/properties.md:561 | 일치 |
| 140 | 경로 mesh/tests/test_scenario_m8.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py | 일치 |
| 140 | 경로 q492-report.md | `git cat-file -e HEAD:handoff/q492-report.md` | handoff/q492-report.md | 일치 |
| 140 | 경로 q504-report.md | `git cat-file -e HEAD:handoff/q504-report.md` | handoff/q504-report.md | 일치 |
| 140 | 커밋 7882094 | `git rev-parse --verify 7882094^{commit}` | 7882094e2bbf 조상 예 부모 1 mesh/tests/test_scenario_m8.py 변경 | 일치 |
| 140 | 개수 0건 | `rg -n '== 0/not in' mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py 비교 있음 | 일치 |
| 141 | 속성 ID LIVE-P341 | `rg -n --fixed-strings '/ LIVE-P341 /' security/properties.md gateway/docs/contract.md` | security/properties.md:562 | 일치 |
| 141 | 속성 ID LIVE-P342 | `rg -n --fixed-strings '/ LIVE-P342 /' security/properties.md gateway/docs/contract.md` | security/properties.md:563 | 일치 |
| 141 | 속성 ID LIVE-P343 | `rg -n --fixed-strings '/ LIVE-P343 /' security/properties.md gateway/docs/contract.md` | security/properties.md:564 | 일치 |
| 141 | 속성 ID LIVE-P344 | `rg -n --fixed-strings '/ LIVE-P344 /' security/properties.md gateway/docs/contract.md` | security/properties.md:565 | 일치 |
| 141 | 속성 ID LIVE-P345 | `rg -n --fixed-strings '/ LIVE-P345 /' security/properties.md gateway/docs/contract.md` | security/properties.md:566 | 일치 |
| 141 | 경로 mesh/tests/test_scenario_m8_kakao.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py | 일치 |
| 141 | 경로 q504-report.md | `git cat-file -e HEAD:handoff/q504-report.md` | handoff/q504-report.md | 일치 |
| 141 | 커밋 7882094 | `git rev-parse --verify 7882094^{commit}` | 7882094e2bbf 조상 예 부모 1 mesh/tests/test_scenario_m8_kakao.py 변경 | 일치 |
| 141 | 개수 0건 | `rg -n '== 0/not in' mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py 비교 있음 | 일치 |
| 141 | 개수 1건 | `rg -n '== 1/not in' mesh/tests/test_scenario_m8_kakao.py` | mesh/tests/test_scenario_m8_kakao.py 비교 있음 | 일치 |
| 142 | 속성 ID LIVE-P261 | `rg -n --fixed-strings '/ LIVE-P261 /' security/properties.md gateway/docs/contract.md` | security/properties.md:552 | 일치 |
| 142 | 시험 노드 mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice | `rg -n '^def test_live_p261_p269_same_seed_notice\b' mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py:92 | 일치 |
| 142 | 경로 mesh/tests/test_scenario_m8.py | `git cat-file -e HEAD:mesh/tests/test_scenario_m8.py` | mesh/tests/test_scenario_m8.py | 일치 |
| 142 | 경로 q504-report.md | `git cat-file -e HEAD:handoff/q504-report.md` | handoff/q504-report.md | 일치 |
| 142 | 경로 web/mesh/fixtures/m8-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m8-state.json` | web/mesh/fixtures/m8-state.json | 일치 |
| 142 | 커밋 4c95698 | `git rev-parse --verify 4c95698^{commit}` | 4c95698653c9 조상 예 부모 1 web/mesh/fixtures/m8-state.json 변경 | 일치 |
| 143 | 속성 ID LIVE-P290 | `rg -n --fixed-strings '/ LIVE-P290 /' security/properties.md gateway/docs/contract.md` | security/properties.md:386 | 일치 |
| 143 | 속성 ID LIVE-P291 | `rg -n --fixed-strings '/ LIVE-P291 /' security/properties.md gateway/docs/contract.md` | security/properties.md:387 | 일치 |
| 143 | 속성 ID LIVE-P292 | `rg -n --fixed-strings '/ LIVE-P292 /' security/properties.md gateway/docs/contract.md` | security/properties.md:388 | 일치 |
| 143 | 경로 deal-quota.json | `rg -l --fixed-strings deal-quota.json` | 추적 파일 아님, 소스 참조 mesh/DESIGN.md | 일치 |
| 143 | 경로 mesh/tests/test_deal_quota_persist.py | `git cat-file -e HEAD:mesh/tests/test_deal_quota_persist.py` | mesh/tests/test_deal_quota_persist.py | 일치 |
| 143 | 경로 q494-report.md | `git cat-file -e HEAD:handoff/q494-report.md` | handoff/q494-report.md | 일치 |
| 143 | 커밋 da8b952 | `git rev-parse --verify da8b952^{commit}` | da8b95218da7 조상 예 부모 1 mesh/tests/test_deal_quota_persist.py 변경 | 일치 |
| 144 | 속성 ID LIVE-P280 | `rg -n --fixed-strings '/ LIVE-P280 /' security/properties.md gateway/docs/contract.md` | security/properties.md:368 | 일치 |
| 144 | 속성 ID LIVE-P281 | `rg -n --fixed-strings '/ LIVE-P281 /' security/properties.md gateway/docs/contract.md` | security/properties.md:369 | 일치 |
| 144 | 속성 ID LIVE-P282 | `rg -n --fixed-strings '/ LIVE-P282 /' security/properties.md gateway/docs/contract.md` | security/properties.md:370 | 일치 |
| 144 | 속성 ID LIVE-P283 | `rg -n --fixed-strings '/ LIVE-P283 /' security/properties.md gateway/docs/contract.md` | security/properties.md:371 | 일치 |
| 144 | 속성 ID LIVE-P284 | `rg -n --fixed-strings '/ LIVE-P284 /' security/properties.md gateway/docs/contract.md` | security/properties.md:372 | 일치 |
| 144 | 속성 ID LIVE-P285 | `rg -n --fixed-strings '/ LIVE-P285 /' security/properties.md gateway/docs/contract.md` | security/properties.md:373 | 일치 |
| 144 | 속성 ID LIVE-P286 | `rg -n --fixed-strings '/ LIVE-P286 /' security/properties.md gateway/docs/contract.md` | security/properties.md:374 | 일치 |
| 144 | 속성 ID LIVE-P287 | `rg -n --fixed-strings '/ LIVE-P287 /' security/properties.md gateway/docs/contract.md` | security/properties.md:375 | 일치 |
| 144 | 속성 ID LIVE-P288 | `rg -n --fixed-strings '/ LIVE-P288 /' security/properties.md gateway/docs/contract.md` | security/properties.md:376 | 일치 |
| 144 | 속성 ID LIVE-P289 | `rg -n --fixed-strings '/ LIVE-P289 /' security/properties.md gateway/docs/contract.md` | security/properties.md:377 | 일치 |
| 144 | 경로 mesh/tests/test_mcp_approval_file.py | `git cat-file -e HEAD:mesh/tests/test_mcp_approval_file.py` | mesh/tests/test_mcp_approval_file.py | 일치 |
| 144 | 경로 q493-report.md | `git cat-file -e HEAD:handoff/q493-report.md` | handoff/q493-report.md | 일치 |
| 144 | 커밋 91e5ad3 | `git rev-parse --verify 91e5ad3^{commit}` | 91e5ad394b69 조상 예 부모 1 mesh/tests/test_mcp_approval_file.py 변경 | 일치 |
| 150 | 속성 ID P906 | `rg -n --fixed-strings '/ P906 /' security/properties.md gateway/docs/contract.md` | security/properties.md:540 | 일치 |
| 150 | 속성 ID P907 | `rg -n --fixed-strings '/ P907 /' security/properties.md gateway/docs/contract.md` | security/properties.md:541 | 일치 |
| 150 | 속성 ID P908 | `rg -n --fixed-strings '/ P908 /' security/properties.md gateway/docs/contract.md` | security/properties.md:542 | 일치 |
| 150 | 속성 ID P909 | `rg -n --fixed-strings '/ P909 /' security/properties.md gateway/docs/contract.md` | security/properties.md:543 | 일치 |
| 150 | 시험 노드 test_p909_v1_sepolia_same_seed_repeats_the_audit_root | `rg -n '^def test_p909_v1_sepolia_same_seed_repeats_the_audit_root\b' -g '*.py'` | gateway/tests/test_x402_b3_variants.py:147 | 일치 |
| 150 | 경로 gateway/scripts/scenario_b3_copurchase.py | `git cat-file -e HEAD:gateway/scripts/scenario_b3_copurchase.py` | gateway/scripts/scenario_b3_copurchase.py | 일치 |
| 150 | 경로 q506-report.md | `git cat-file -e HEAD:handoff/q506-report.md` | handoff/q506-report.md | 일치 |
| 150 | 경로 tests/test_x402_b3_variants.py | `git cat-file -e HEAD:gateway/tests/test_x402_b3_variants.py` | gateway/tests/test_x402_b3_variants.py | 일치 |
| 150 | 커밋 1c5e304 | `git rev-parse --verify 1c5e304^{commit}` | 1c5e304f0723 조상 예 부모 1 gateway/scripts/scenario_b3_copurchase.py 변경 | 일치 |
| 150 | 개수 한 건 | `rg -n '^def test_p909_v1_sepolia_same_seed_repeats_the_audit_root\b' -g '*.py'` | 정의 1곳 | 일치 |
| 151 | 속성 ID P906 | `rg -n --fixed-strings '/ P906 /' security/properties.md gateway/docs/contract.md` | security/properties.md:540 | 일치 |
| 151 | 속성 ID P907 | `rg -n --fixed-strings '/ P907 /' security/properties.md gateway/docs/contract.md` | security/properties.md:541 | 일치 |
| 151 | 속성 ID P908 | `rg -n --fixed-strings '/ P908 /' security/properties.md gateway/docs/contract.md` | security/properties.md:542 | 일치 |
| 151 | 속성 ID P909 | `rg -n --fixed-strings '/ P909 /' security/properties.md gateway/docs/contract.md` | security/properties.md:543 | 일치 |
| 151 | 경로 gateway/tests/test_x402_b3_variants.py | `git cat-file -e HEAD:gateway/tests/test_x402_b3_variants.py` | gateway/tests/test_x402_b3_variants.py | 일치 |
| 151 | 경로 q506-report.md | `git cat-file -e HEAD:handoff/q506-report.md` | handoff/q506-report.md | 일치 |
| 151 | 경로 tests/test_x402_b3_variants.py | `git cat-file -e HEAD:gateway/tests/test_x402_b3_variants.py` | gateway/tests/test_x402_b3_variants.py | 일치 |
| 151 | 커밋 1c5e304 | `git rev-parse --verify 1c5e304^{commit}` | 1c5e304f0723 조상 예 부모 1 gateway/tests/test_x402_b3_variants.py 변경 | 일치 |
| 151 | 개수 0건 | `rg -n '== 0/not in' gateway/tests/test_x402_b3_variants.py` | gateway/tests/test_x402_b3_variants.py 비교 있음 | 일치 |
| 152 | 속성 ID LIVE-P360 | `rg -n --fixed-strings '/ LIVE-P360 /' security/properties.md gateway/docs/contract.md` | 정의 행 없음 | 불일치 |
| 152 | 속성 ID LIVE-P361 | `rg -n --fixed-strings '/ LIVE-P361 /' security/properties.md gateway/docs/contract.md` | security/properties.md:607 | 일치 |
| 152 | 속성 ID LIVE-P362 | `rg -n --fixed-strings '/ LIVE-P362 /' security/properties.md gateway/docs/contract.md` | security/properties.md:608 | 일치 |
| 152 | 속성 ID LIVE-P450 | `rg -n --fixed-strings '/ LIVE-P450 /' security/properties.md gateway/docs/contract.md` | security/properties.md:614 | 일치 |
| 152 | 속성 ID LIVE-P451 | `rg -n --fixed-strings '/ LIVE-P451 /' security/properties.md gateway/docs/contract.md` | security/properties.md:615 | 일치 |
| 152 | 경로 q536-report.md | `git cat-file -e HEAD:handoff/q536-report.md` | handoff/q536-report.md | 일치 |
| 152 | 경로 r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 152 | 경로 web/x402view/server.py | `git cat-file -e HEAD:web/x402view/server.py` | web/x402view/server.py | 일치 |
| 152 | 경로 web/x402view/tests/test_host_network.py | `git cat-file -e HEAD:web/x402view/tests/test_host_network.py` | web/x402view/tests/test_host_network.py | 일치 |
| 152 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 152 | 커밋 f60199f | `git rev-parse --verify f60199f^{commit}` | f60199f2d946 조상 예 부모 1 web/x402view/server.py 변경 | 일치 |
| 153 | 속성 ID LIVE-P452 | `rg -n --fixed-strings '/ LIVE-P452 /' security/properties.md gateway/docs/contract.md` | security/properties.md:616 | 일치 |
| 153 | 시험 노드 web/x402view/tests/test_host_network.py::test_mainnet_recording_displays_rejection | `rg -n '^def test_mainnet_recording_displays_rejection\b' web/x402view/tests/test_host_network.py` | web/x402view/tests/test_host_network.py:53 | 일치 |
| 153 | 경로 q568-report.md | `git cat-file -e HEAD:handoff/q568-report.md` | handoff/q568-report.md | 일치 |
| 153 | 경로 web/x402view/server.py | `git cat-file -e HEAD:web/x402view/server.py` | web/x402view/server.py | 일치 |
| 153 | 경로 web/x402view/tests/test_host_network.py | `git cat-file -e HEAD:web/x402view/tests/test_host_network.py` | web/x402view/tests/test_host_network.py | 일치 |
| 153 | 커밋 a35ecbf | `git rev-parse --verify a35ecbf^{commit}` | a35ecbfba6a5 조상 예 부모 1 web/x402view/server.py 변경 | 일치 |
| 153 | 개수 종료 코드 2 | `rg -n 'exit 2/SystemExit\(2\)'` | 소스에 종료 비교 있음 | 일치 |
| 154 | 속성 ID LIVE-P361 | `rg -n --fixed-strings '/ LIVE-P361 /' security/properties.md gateway/docs/contract.md` | security/properties.md:607 | 일치 |
| 154 | 경로 r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 154 | 경로 web/x402view/index.html | `git cat-file -e HEAD:web/x402view/index.html` | web/x402view/index.html | 일치 |
| 154 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 154 | 커밋 f60199f | `git rev-parse --verify f60199f^{commit}` | f60199f2d946 조상 예 부모 1 web/x402view/index.html 변경 | 일치 |
| 155 | 속성 ID LIVE-P360 | `rg -n --fixed-strings '/ LIVE-P360 /' security/properties.md gateway/docs/contract.md` | 정의 행 없음 | 불일치 |
| 155 | 속성 ID LIVE-P361 | `rg -n --fixed-strings '/ LIVE-P361 /' security/properties.md gateway/docs/contract.md` | security/properties.md:607 | 일치 |
| 155 | 속성 ID LIVE-P362 | `rg -n --fixed-strings '/ LIVE-P362 /' security/properties.md gateway/docs/contract.md` | security/properties.md:608 | 일치 |
| 155 | 경로 r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 155 | 경로 web/x402view/README.md | `git cat-file -e HEAD:web/x402view/README.md` | web/x402view/README.md | 일치 |
| 155 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 155 | 커밋 f60199f | `git rev-parse --verify f60199f^{commit}` | f60199f2d946 조상 예 부모 1 web/x402view/README.md 변경 | 일치 |
| 156 | 속성 ID LIVE-P360 | `rg -n --fixed-strings '/ LIVE-P360 /' security/properties.md gateway/docs/contract.md` | 정의 행 없음 | 불일치 |
| 156 | 속성 ID LIVE-P361 | `rg -n --fixed-strings '/ LIVE-P361 /' security/properties.md gateway/docs/contract.md` | security/properties.md:607 | 일치 |
| 156 | 속성 ID LIVE-P362 | `rg -n --fixed-strings '/ LIVE-P362 /' security/properties.md gateway/docs/contract.md` | security/properties.md:608 | 일치 |
| 156 | 경로 r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 156 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 156 | 커밋 f60199f | `git rev-parse --verify f60199f^{commit}` | f60199f2d946 조상 예 부모 1 web/x402view/tests/test_view.py 변경 | 일치 |
| 157 | 속성 ID LIVE-P450 | `rg -n --fixed-strings '/ LIVE-P450 /' security/properties.md gateway/docs/contract.md` | security/properties.md:614 | 일치 |
| 157 | 속성 ID LIVE-P451 | `rg -n --fixed-strings '/ LIVE-P451 /' security/properties.md gateway/docs/contract.md` | security/properties.md:615 | 일치 |
| 157 | 속성 ID LIVE-P452 | `rg -n --fixed-strings '/ LIVE-P452 /' security/properties.md gateway/docs/contract.md` | security/properties.md:616 | 일치 |
| 157 | 경로 q536-report.md | `git cat-file -e HEAD:handoff/q536-report.md` | handoff/q536-report.md | 일치 |
| 157 | 경로 web/x402view/tests/test_host_network.py | `git cat-file -e HEAD:web/x402view/tests/test_host_network.py` | web/x402view/tests/test_host_network.py | 일치 |
| 157 | 커밋 67f0f2e | `git rev-parse --verify 67f0f2e^{commit}` | 67f0f2e86fcd 조상 예 부모 1 web/x402view/tests/test_host_network.py 변경 | 일치 |
| 157 | 커밋 a35ecbf | `git rev-parse --verify a35ecbf^{commit}` | a35ecbfba6a5 조상 예 부모 1 | 일치 |
| 157 | 개수 종료 코드 2 | `rg -n 'exit 2/SystemExit\(2\)'` | 소스에 종료 비교 있음 | 일치 |
| 163 | 속성 ID LIVE-P390 | `rg -n --fixed-strings '/ LIVE-P390 /' security/properties.md gateway/docs/contract.md` | security/properties.md:594 | 일치 |
| 163 | 속성 ID LIVE-P391 | `rg -n --fixed-strings '/ LIVE-P391 /' security/properties.md gateway/docs/contract.md` | security/properties.md:595 | 일치 |
| 163 | 속성 ID LIVE-P392 | `rg -n --fixed-strings '/ LIVE-P392 /' security/properties.md gateway/docs/contract.md` | security/properties.md:596 | 일치 |
| 163 | 속성 ID LIVE-P393 | `rg -n --fixed-strings '/ LIVE-P393 /' security/properties.md gateway/docs/contract.md` | security/properties.md:597 | 일치 |
| 163 | 속성 ID LIVE-P394 | `rg -n --fixed-strings '/ LIVE-P394 /' security/properties.md gateway/docs/contract.md` | security/properties.md:598 | 일치 |
| 163 | 속성 ID LIVE-P395 | `rg -n --fixed-strings '/ LIVE-P395 /' security/properties.md gateway/docs/contract.md` | security/properties.md:599 | 일치 |
| 163 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 163 | 경로 deploy/tests/test_endpoint_check.py | `git cat-file -e HEAD:deploy/tests/test_endpoint_check.py` | deploy/tests/test_endpoint_check.py | 일치 |
| 163 | 경로 http://127.0.0.1:8765 | `rg -n '127.0.0.1:8765' deploy/endpoint_check.py` | 소스에 있음 | 일치 |
| 163 | 경로 q512-report.md | `git cat-file -e HEAD:handoff/q512-report.md` | handoff/q512-report.md | 일치 |
| 163 | 커밋 667549b | `git rev-parse --verify 667549b^{commit}` | 667549bf406d 조상 예 부모 1 deploy/endpoint_check.py 변경 | 일치 |
| 163 | 개수 한 건 | `rg -n '^def test_' deploy/endpoint_check.py` | deploy/tests/test_endpoint_check.py::test_live_p395_same_seed_repeats_audit_root | 일치 |
| 164 | 속성 ID LIVE-P390 | `rg -n --fixed-strings '/ LIVE-P390 /' security/properties.md gateway/docs/contract.md` | security/properties.md:594 | 일치 |
| 164 | 속성 ID LIVE-P391 | `rg -n --fixed-strings '/ LIVE-P391 /' security/properties.md gateway/docs/contract.md` | security/properties.md:595 | 일치 |
| 164 | 속성 ID LIVE-P392 | `rg -n --fixed-strings '/ LIVE-P392 /' security/properties.md gateway/docs/contract.md` | security/properties.md:596 | 일치 |
| 164 | 속성 ID LIVE-P393 | `rg -n --fixed-strings '/ LIVE-P393 /' security/properties.md gateway/docs/contract.md` | security/properties.md:597 | 일치 |
| 164 | 속성 ID LIVE-P394 | `rg -n --fixed-strings '/ LIVE-P394 /' security/properties.md gateway/docs/contract.md` | security/properties.md:598 | 일치 |
| 164 | 속성 ID LIVE-P395 | `rg -n --fixed-strings '/ LIVE-P395 /' security/properties.md gateway/docs/contract.md` | security/properties.md:599 | 일치 |
| 164 | 경로 deploy/tests/test_endpoint_check.py | `git cat-file -e HEAD:deploy/tests/test_endpoint_check.py` | deploy/tests/test_endpoint_check.py | 일치 |
| 164 | 경로 q512-report.md | `git cat-file -e HEAD:handoff/q512-report.md` | handoff/q512-report.md | 일치 |
| 164 | 커밋 667549b | `git rev-parse --verify 667549b^{commit}` | 667549bf406d 조상 예 부모 1 deploy/tests/test_endpoint_check.py 변경 | 일치 |
| 164 | 개수 종료 코드 1 | `rg -n 'exit 1/SystemExit\(1\)'` | 소스에 종료 비교 있음 | 일치 |
| 165 | 경로 deploy/tests/test_endpoint_check_surfaces.py | `git cat-file -e HEAD:deploy/tests/test_endpoint_check_surfaces.py` | deploy/tests/test_endpoint_check_surfaces.py | 일치 |
| 165 | 경로 q526-report.md | `git cat-file -e HEAD:handoff/q526-report.md` | handoff/q526-report.md | 일치 |
| 165 | 커밋 d5c142a | `git rev-parse --verify d5c142a^{commit}` | d5c142a1af1f 조상 예 부모 1 deploy/tests/test_endpoint_check_surfaces.py 변경 | 일치 |
| 165 | 개수 상태 11건 | `python3 -c 'count expected_checks'` | demo/mcp 점검 목록 11, 닫힌 포트 status None 단언 있음 | 일치 |
| 165 | 개수 점검 11건 | `python3 -c 'count expected_checks'` | demo/mcp 점검 목록 11, 닫힌 포트 status None 단언 있음 | 일치 |
| 165 | 개수 종료 코드 1 | `rg -n 'exit 1/SystemExit\(1\)'` | 소스에 종료 비교 있음 | 일치 |
| 166 | 경로 deploy/BUILDER.md | `git cat-file -e HEAD:deploy/BUILDER.md` | deploy/BUILDER.md | 일치 |
| 166 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 166 | 경로 deploy/tests/test_endpoint_check.py | `git cat-file -e HEAD:deploy/tests/test_endpoint_check.py` | deploy/tests/test_endpoint_check.py | 일치 |
| 166 | 경로 http://127.0.0.1:8765 | `rg -n '127.0.0.1:8765' deploy/endpoint_check.py` | 소스에 있음 | 일치 |
| 166 | 경로 q512-report.md | `git cat-file -e HEAD:handoff/q512-report.md` | handoff/q512-report.md | 일치 |
| 166 | 커밋 667549b | `git rev-parse --verify 667549b^{commit}` | 667549bf406d 조상 예 부모 1 deploy/BUILDER.md 변경 | 일치 |
| 167 | 시험 노드 deploy/tests/test_builder_dockerfile.py::test_builder_copies_endpoint_check | `rg -n '^def test_builder_copies_endpoint_check\b' deploy/tests/test_builder_dockerfile.py` | deploy/tests/test_builder_dockerfile.py:4 | 일치 |
| 167 | 경로 deploy/Dockerfile | `git cat-file -e HEAD:deploy/Dockerfile` | deploy/Dockerfile | 일치 |
| 167 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 167 | 경로 deploy/tests/test_builder_dockerfile.py | `git cat-file -e HEAD:deploy/tests/test_builder_dockerfile.py` | deploy/tests/test_builder_dockerfile.py | 일치 |
| 167 | 커밋 808b448 | `git rev-parse --verify 808b448^{commit}` | 808b448be043 조상 예 부모 1 deploy/Dockerfile 변경 | 일치 |
| 168 | 시험 노드 deploy/tests/test_builder_dockerfile.py::test_builder_copies_endpoint_check | `rg -n '^def test_builder_copies_endpoint_check\b' deploy/tests/test_builder_dockerfile.py` | deploy/tests/test_builder_dockerfile.py:4 | 일치 |
| 168 | 경로 deploy/Dockerfile.dockerignore | `git cat-file -e HEAD:deploy/Dockerfile.dockerignore` | deploy/Dockerfile.dockerignore | 일치 |
| 168 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 168 | 경로 deploy/tests/test_builder_dockerfile.py | `git cat-file -e HEAD:deploy/tests/test_builder_dockerfile.py` | deploy/tests/test_builder_dockerfile.py | 일치 |
| 168 | 커밋 808b448 | `git rev-parse --verify 808b448^{commit}` | 808b448be043 조상 예 부모 1 deploy/Dockerfile.dockerignore 변경 | 일치 |
| 169 | 속성 ID LIVE-P472 | `rg -n --fixed-strings '/ LIVE-P472 /' security/properties.md gateway/docs/contract.md` | security/properties.md:662 | 일치 |
| 169 | 시험 노드 deploy/tests/test_smoke_local.py::test_live_p472_smoke_uses_demo_endpoint_result | `rg -n '^def test_live_p472_smoke_uses_demo_endpoint_result\b' deploy/tests/test_smoke_local.py` | deploy/tests/test_smoke_local.py:7 | 일치 |
| 169 | 경로 deploy/smoke_local.py | `git cat-file -e HEAD:deploy/smoke_local.py` | deploy/smoke_local.py | 일치 |
| 169 | 경로 deploy/tests/test_smoke_local.py | `git cat-file -e HEAD:deploy/tests/test_smoke_local.py` | deploy/tests/test_smoke_local.py | 일치 |
| 169 | 커밋 4a4a2bd | `git rev-parse --verify 4a4a2bd^{commit}` | 4a4a2bdd48ba 조상 예 부모 1 deploy/smoke_local.py 변경 | 일치 |
| 170 | 속성 ID LIVE-P490 | `rg -n --fixed-strings '/ LIVE-P490 /' security/properties.md gateway/docs/contract.md` | security/properties.md:684 | 일치 |
| 170 | 시험 노드 gateway/tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container | `rg -n '^def test_live_p490_checks_demo_endpoints_inside_builder_container\b' gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py:9 | 일치 |
| 170 | 경로 .github/workflows/deploy-smoke.yml | `git cat-file -e HEAD:.github/workflows/deploy-smoke.yml` | .github/workflows/deploy-smoke.yml | 일치 |
| 170 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 170 | 경로 http://127.0.0.1:8765 | `rg -n '127.0.0.1:8765' deploy/endpoint_check.py` | 소스에 있음 | 일치 |
| 170 | 경로 q569-report.md | `git cat-file -e HEAD:handoff/q569-report.md` | handoff/q569-report.md | 일치 |
| 170 | 경로 tests/test_deploy_smoke_workflow.py | `git cat-file -e HEAD:gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py | 일치 |
| 170 | 커밋 07fe9b1 | `git rev-parse --verify 07fe9b1^{commit}` | 07fe9b1e236b 조상 예 부모 1 .github/workflows/deploy-smoke.yml 변경 | 일치 |
| 176 | 경로 gateway/.gitleaks.toml | `git cat-file -e HEAD:gateway/.gitleaks.toml` | gateway/.gitleaks.toml | 일치 |
| 176 | 경로 r22-batch3-report.md | `git cat-file -e HEAD:handoff/r22-batch3-report.md` | handoff/r22-batch3-report.md | 일치 |
| 176 | 경로 tests/test_c1_properties.py | `git cat-file -e HEAD:gateway/tests/test_c1_properties.py` | gateway/tests/test_c1_properties.py | 일치 |
| 176 | 경로 tests/test_gitleaks_allowlist_scope.py | `git cat-file -e HEAD:gateway/tests/test_gitleaks_allowlist_scope.py` | gateway/tests/test_gitleaks_allowlist_scope.py | 일치 |
| 176 | 커밋 bf7de94 | `git rev-parse --verify bf7de94^{commit}` | bf7de944f45c 조상 예 부모 1 gateway/.gitleaks.toml 변경 | 일치 |
| 177 | 경로 gateway/tests/test_gitleaks_allowlist_scope.py | `git cat-file -e HEAD:gateway/tests/test_gitleaks_allowlist_scope.py` | gateway/tests/test_gitleaks_allowlist_scope.py | 일치 |
| 177 | 경로 q527-report.md | `git cat-file -e HEAD:handoff/q527-report.md` | handoff/q527-report.md | 일치 |
| 177 | 경로 tests/test_gitleaks_allowlist_scope.py | `git cat-file -e HEAD:gateway/tests/test_gitleaks_allowlist_scope.py` | gateway/tests/test_gitleaks_allowlist_scope.py | 일치 |
| 177 | 커밋 85536e4 | `git rev-parse --verify 85536e4^{commit}` | 85536e43267a 조상 예 부모 1 gateway/tests/test_gitleaks_allowlist_scope.py 변경 | 일치 |
| 183 | 속성 ID LIVE-P270 | `rg -n --fixed-strings '/ LIVE-P270 /' security/properties.md gateway/docs/contract.md` | security/properties.md:389 | 일치 |
| 183 | 시험 노드 gateway/tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned | `rg -n '^def test_live_p270_doc_roots_are_pinned\b' gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py:28 | 일치 |
| 183 | 경로 mesh/DESIGN.md | `git cat-file -e HEAD:mesh/DESIGN.md` | mesh/DESIGN.md | 일치 |
| 183 | 경로 q488-report.md | `git cat-file -e HEAD:handoff/q488-report.md` | handoff/q488-report.md | 일치 |
| 183 | 경로 tests/test_doc_roots_are_pinned.py | `git cat-file -e HEAD:gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py | 일치 |
| 183 | 커밋 9d3e258 | `git rev-parse --verify 9d3e258^{commit}` | 9d3e258ab0bc 조상 예 부모 1 mesh/DESIGN.md 변경 | 일치 |
| 184 | 속성 ID LIVE-P270 | `rg -n --fixed-strings '/ LIVE-P270 /' security/properties.md gateway/docs/contract.md` | security/properties.md:389 | 일치 |
| 184 | 속성 ID LIVE-P440 | `rg -n --fixed-strings '/ LIVE-P440 /' security/properties.md gateway/docs/contract.md` | security/properties.md:393 | 일치 |
| 184 | 경로 mesh/README.md | `git cat-file -e HEAD:mesh/README.md` | mesh/README.md | 일치 |
| 184 | 경로 tests/test_doc_roots_are_pinned.py | `git cat-file -e HEAD:gateway/tests/test_doc_roots_are_pinned.py` | gateway/tests/test_doc_roots_are_pinned.py | 일치 |
| 184 | 경로 tests/test_readme_commands_exist.py | `git cat-file -e HEAD:gateway/tests/test_readme_commands_exist.py` | gateway/tests/test_readme_commands_exist.py | 일치 |
| 184 | 커밋 a93ebdf | `git rev-parse --verify a93ebdf^{commit}` | a93ebdf6d5f1 조상 예 부모 1 mesh/README.md 변경 | 일치 |
| 185 | 경로 q502-report.md | `git cat-file -e HEAD:handoff/q502-report.md` | handoff/q502-report.md | 일치 |
| 185 | 경로 web/mesh/README.md | `git cat-file -e HEAD:web/mesh/README.md` | web/mesh/README.md | 일치 |
| 185 | 경로 web/mesh/tests/test_reason_table.py | `git cat-file -e HEAD:web/mesh/tests/test_reason_table.py` | web/mesh/tests/test_reason_table.py | 일치 |
| 185 | 커밋 dd66a28 | `git rev-parse --verify dd66a28^{commit}` | dd66a28fa3d5 조상 예 부모 1 web/mesh/README.md 변경 | 일치 |
| 185 | 개수 여섯 값 | `rg -n choices web/mesh/server.py` | 6 m3 m4 m5 m6 m7 m8 | 일치 |
| 186 | 속성 ID LIVE-P370 | `rg -n --fixed-strings '/ LIVE-P370 /' security/properties.md gateway/docs/contract.md` | security/properties.md:579 | 일치 |
| 186 | 경로 q509-report.md | `git cat-file -e HEAD:handoff/q509-report.md` | handoff/q509-report.md | 일치 |
| 186 | 경로 web/chat/tests/test_host_body_same.py | `git cat-file -e HEAD:web/chat/tests/test_host_body_same.py` | web/chat/tests/test_host_body_same.py | 일치 |
| 186 | 커밋 bf910aa | `git rev-parse --verify bf910aa^{commit}` | bf910aa38d93 조상 예 부모 1 web/chat/tests/test_host_body_same.py 변경 | 일치 |
| 187 | 경로 q495-report.md | `git cat-file -e HEAD:handoff/q495-report.md` | handoff/q495-report.md | 일치 |
| 187 | 경로 web/mesh/tests/test_host_check.py | `git cat-file -e HEAD:web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py | 일치 |
| 187 | 커밋 4a3431c | `git rev-parse --verify 4a3431c^{commit}` | 4a3431c61f3f 조상 예 부모 1 web/mesh/tests/test_host_check.py 변경 | 일치 |
| 189 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 193 | 속성 ID LIVE-P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 193 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 193 | 경로 .github/workflows/live-p23.yml | `git cat-file -e HEAD:.github/workflows/live-p23.yml` | .github/workflows/live-p23.yml | 일치 |
| 193 | 경로 https://github.com/Kairose-master/kakao-ai-gateway | `rg -n expected_origin .github/workflows/live-p23.yml` | https://github.com/Kairose-master/kakao-ai-gateway | 일치 |
| 193 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 193 | 핀 c36dba3dbf46 | `git rev-parse HEAD:gateway` | 6b38ff3:gateway와 같음 | 불일치 |
| 193 | 커밋 6b38ff3 | `git rev-parse --verify 6b38ff3^{commit}` | 6b38ff3de43f 조상 예 부모 1 .github/workflows/live-p23.yml 변경 | 일치 |
| 197 | 커밋 45f2ddf | `git rev-parse --verify 45f2ddf^{commit}` | 45f2ddf63d07 조상 예 부모 1 | 일치 |
| 199 | 경로 q479-report.md | `git cat-file -e HEAD:handoff/q479-report.md` | handoff/q479-report.md | 일치 |
| 205 | 경로 deal-quota.json | `rg -l --fixed-strings deal-quota.json` | 추적 파일 아님, 소스 참조 mesh/DESIGN.md | 일치 |
| 205 | 커밋 da8b952 | `git rev-parse --verify da8b952^{commit}` | da8b95218da7 조상 예 부모 1 | 일치 |
| 207 | 경로 q480-report.md | `git cat-file -e HEAD:handoff/q480-report.md` | handoff/q480-report.md | 일치 |
| 209 | 경로 mesh/rules/care_status.py | `git cat-file -e HEAD:mesh/rules/care_status.py` | mesh/rules/care_status.py | 일치 |
| 211 | 경로 q490-report.md | `git cat-file -e HEAD:handoff/q490-report.md` | handoff/q490-report.md | 일치 |
| 213 | 개수 네 슬롯 | `rg -n '^STATUSES' mesh/rules/work_handoff.py` | 4 wait run block done | 일치 |
| 219 | 경로 q491-report.md | `git cat-file -e HEAD:handoff/q491-report.md` | handoff/q491-report.md | 일치 |
| 227 | 경로 q492-report.md | `git cat-file -e HEAD:handoff/q492-report.md` | handoff/q492-report.md | 일치 |
| 229 | 경로 gateway/gateway/live.py | `git cat-file -e HEAD:gateway/gateway/live.py` | gateway/gateway/live.py | 일치 |
| 237 | 경로 q499-report.md | `git cat-file -e HEAD:handoff/q499-report.md` | handoff/q499-report.md | 일치 |
| 239 | 경로 web/mesh/fixtures/m9-state.json | `git cat-file -e HEAD:web/mesh/fixtures/m9-state.json` | web/mesh/fixtures/m9-state.json | 일치 |
| 239 | 커밋 b17c858 | `git rev-parse --verify b17c858^{commit}` | b17c858751a7 조상 예 부모 1 | 일치 |
| 239 | 커밋 c5b385a | `git rev-parse --verify c5b385a^{commit}` | c5b385ad40d1 조상 예 부모 1 | 일치 |
| 241 | 경로 mesh.common.OWNERS | `git cat-file -e HEAD:mesh/common.py` | mesh/common.py OWNERS | 일치 |
| 241 | 경로 mesh.verify_audit.NODE_DIRS | `git cat-file -e HEAD:mesh/verify_audit.py` | mesh/verify_audit.py NODE_DIRS | 일치 |
| 241 | 경로 mesh/scenarios/m9_plaza.py | `git cat-file -e HEAD:mesh/scenarios/m9_plaza.py` | mesh/scenarios/m9_plaza.py | 일치 |
| 248 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 248 | 커밋 716bcf8 | `git rev-parse --verify 716bcf8^{commit}` | 716bcf87af87 조상 예 부모 1 | 일치 |
| 249 | 경로 scripts/final4.sh | `git cat-file -e HEAD:scripts/final4.sh` | scripts/final4.sh | 일치 |
| 250 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 251 | 경로 scripts/ci_audit_roots.py | `git cat-file -e HEAD:scripts/ci_audit_roots.py` | scripts/ci_audit_roots.py | 일치 |
| 254 | 경로 scripts/ci_audit_roots.py | `git cat-file -e HEAD:scripts/ci_audit_roots.py` | scripts/ci_audit_roots.py | 일치 |
| 257 | 핀 S1 sha256:27183bff058e | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | 두 번 동일 ROOTS 3/3 match | 일치 |
| 257 | 개수 S1 auto=7 held=1 | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | ROOTS 3/3 match | 일치 |
| 258 | 핀 S2 sha256:5a57d162134c | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | 두 번 동일 ROOTS 3/3 match | 일치 |
| 258 | 개수 S2 auto=2 held=0 | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | ROOTS 3/3 match | 일치 |
| 259 | 핀 S3 sha256:3f48bae76590 | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | 두 번 동일 ROOTS 3/3 match | 일치 |
| 259 | 개수 S3 auto=1 held=2 | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | ROOTS 3/3 match | 일치 |
| 260 | 개수 ROOTS 3/3 match | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | ROOTS 3/3 match | 일치 |
| 263 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 263 | 경로 .github/workflows/live-p23.yml | `git cat-file -e HEAD:.github/workflows/live-p23.yml` | .github/workflows/live-p23.yml | 일치 |
| 263 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 263 | 경로 scripts/final4.sh | `git cat-file -e HEAD:scripts/final4.sh` | scripts/final4.sh | 일치 |
| 263 | 핀 expected_tree와 HEAD:gateway | `git rev-parse HEAD:gateway` | 87a29e895210e392d9d7d8aeffad2114ebfec639 workflow와 같음 | 일치 |
| 266 | 핀 expected=87a29e895210 | `git rev-parse HEAD:gateway` | HEAD:gateway=87a29e895210e392d9d7d8aeffad2114ebfec639 workflow=87a29e895210e392d9d7d8aeffad2114ebfec639 | 일치 |
| 267 | 핀 actual=87a29e895210 | `git rev-parse HEAD:gateway` | HEAD:gateway=87a29e895210e392d9d7d8aeffad2114ebfec639 workflow=87a29e895210e392d9d7d8aeffad2114ebfec639 | 일치 |
| 270 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 272 | 개수 재현 출력 12줄 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 문서 M3 M4 M5 M6 M7 M8 M9 M8-kakao B3 B3-x402 B3-x402-v1 B3-x402-sepolia; 실행 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia; 문서에 없는 런 M9-2owner | 불일치 |
| 273 | 핀 M3 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 274 | 핀 M4 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 275 | 핀 M5 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 276 | 핀 M6 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 277 | 핀 M7 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 278 | 핀 M8 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 279 | 핀 M9 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 280 | 핀 M8-kakao | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 281 | 핀 B3 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 282 | 핀 B3-x402 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 283 | 핀 B3-x402-v1 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 284 | 핀 B3-x402-sepolia | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 전체 실행에 있음 | 일치 |
| 287 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 287 | 개수 종료 코드 0 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | SCENARIO:0 M3 M4 M5 M6 M7 M8 M9 M8-kakao M9-2owner B3 B3-x402 B3-x402-v1 B3-x402-sepolia | 일치 |
| 289 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 289 | 커밋 716bcf8 | `git rev-parse --verify 716bcf8^{commit}` | 716bcf87af87 조상 예 부모 1 | 일치 |
| 292 | 개수 baseline=32 | `python3 -c 'len(json.load(gitleaks-baseline))'` | 32 | 일치 |
| 292 | 개수 history=0 | `gitleaks git` | 0 | 일치 |
| 292 | 개수 tree=0 | `gitleaks dir` | 0 | 일치 |
| 293 | 핀 7a42755f8d7c | `git rev-parse HEAD:gateway` | 45f2ddf:gateway와 같음 | 불일치 |
| 299 | 경로 scripts/final4.sh | `git cat-file -e HEAD:scripts/final4.sh` | scripts/final4.sh | 일치 |
| 302 | 개수 종료 코드 0 | `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` | ROOTS 3/3 match | 일치 |
| 303 | 개수 종료 코드 0 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9` | M9 감사 루트 일치 | 일치 |
| 304 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 304 | 핀 7a42755f8d7c | `git rev-parse HEAD:gateway` | 45f2ddf:gateway와 같음 | 불일치 |
| 309 | 경로 security/properties.md | `git cat-file -e HEAD:security/properties.md` | security/properties.md | 일치 |
| 309 | 커밋 72748be6854b4b15504800098026dc45dfb94617 | `git rev-parse --verify 72748be6854b4b15504800098026dc45dfb94617^{commit}` | 72748be6854b 조상 예 부모 1 72748be 조상 확인 | 일치 |
| 309 | 커밋 e336be3 | `git rev-parse --verify e336be3^{commit}` | e336be32061b 조상 예 부모 2 | 일치 |
| 309 | 커밋 f10a87364a1d8675483d64fc48c9004e0a211f36 | `git rev-parse --verify f10a87364a1d8675483d64fc48c9004e0a211f36^{commit}` | f10a87364a1d 조상 예 부모 1 작업 시작 HEAD와 같음 | 일치 |
| 315 | 속성 ID LIVE-P492 | `rg -n --fixed-strings '/ LIVE-P492 /' security/properties.md gateway/docs/contract.md` | security/properties.md:580 | 일치 |
| 315 | 시험 노드 web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract | `rg -n '^def test_live_p492_host_reject_contract\b' web/tests/test_host_reject_contract.py` | web/tests/test_host_reject_contract.py:32 | 일치 |
| 315 | 경로 web/chat | `git cat-file -e HEAD:web/chat` | web/chat | 일치 |
| 315 | 경로 web/mesh | `git cat-file -e HEAD:web/mesh` | web/mesh | 일치 |
| 315 | 경로 web/tests/test_host_reject_contract.py | `git cat-file -e HEAD:web/tests/test_host_reject_contract.py` | web/tests/test_host_reject_contract.py | 일치 |
| 315 | 경로 web/x402view | `git cat-file -e HEAD:web/x402view` | web/x402view | 일치 |
| 315 | 커밋 394c54c | `git rev-parse --verify 394c54c^{commit}` | 394c54c5022d 조상 예 부모 2 | 일치 |
| 315 | 커밋 9dee587 | `git rev-parse --verify 9dee587^{commit}` | 9dee587d762b 조상 예 부모 1 | 일치 |
| 315 | 커밋 a28d12e | `git rev-parse --verify a28d12e^{commit}` | a28d12ebe893 조상 예 부모 2 | 일치 |
| 315 | 커밋 b7c3afb | `git rev-parse --verify b7c3afb^{commit}` | b7c3afbe7838 조상 예 부모 1 web/tests/test_host_reject_contract.py 변경 | 일치 |
| 315 | 개수 네 서버 | `rg -n 'results' web/tests/test_host_reject_contract.py` | 4 builder web/chat web/mesh web/x402view | 일치 |
| 316 | 속성 ID LIVE-P470 | `rg -n --fixed-strings '/ LIVE-P470 /' security/properties.md gateway/docs/contract.md` | security/properties.md:600 | 일치 |
| 316 | 시험 노드 deploy/tests/test_endpoint_check_surfaces.py::test_live_p470_invalid_host_response_fails | `rg -n '^def test_live_p470_invalid_host_response_fails\b' deploy/tests/test_endpoint_check_surfaces.py` | deploy/tests/test_endpoint_check_surfaces.py:77 | 일치 |
| 316 | 경로 deploy/tests/test_endpoint_check_surfaces.py | `git cat-file -e HEAD:deploy/tests/test_endpoint_check_surfaces.py` | deploy/tests/test_endpoint_check_surfaces.py | 일치 |
| 316 | 커밋 6d1b427 | `git rev-parse --verify 6d1b427^{commit}` | 6d1b427a2750 조상 예 부모 2 | 일치 |
| 316 | 커밋 808b448 | `git rev-parse --verify 808b448^{commit}` | 808b448be043 조상 예 부모 1 deploy/tests/test_endpoint_check_surfaces.py 변경 | 일치 |
| 316 | 개수 종료 코드 1 | `rg -n 'exit 1/SystemExit\(1\)'` | 소스에 종료 비교 있음 | 일치 |
| 317 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 317 | 경로 web/chat/README.md | `git cat-file -e HEAD:web/chat/README.md` | web/chat/README.md | 일치 |
| 317 | 경로 web/chat/tests/test_host_body_same.py | `git cat-file -e HEAD:web/chat/tests/test_host_body_same.py` | web/chat/tests/test_host_body_same.py | 일치 |
| 317 | 커밋 3098ee8 | `git rev-parse --verify 3098ee8^{commit}` | 3098ee8d2399 조상 예 부모 1 web/chat/README.md 변경 | 일치 |
| 317 | 커밋 ee464fb | `git rev-parse --verify ee464fb^{commit}` | ee464fbaecc4 조상 예 부모 2 | 일치 |
| 318 | 경로 /api/live-state | `rg -l --fixed-strings /api/live-state web gateway deploy` | web/chat/README.md | 일치 |
| 318 | 경로 /api/state | `rg -l --fixed-strings /api/state web gateway deploy` | web/chat/README.md | 일치 |
| 318 | 경로 /index.html | `rg -l --fixed-strings /index.html web gateway deploy` | web/x402view/README.md | 일치 |
| 318 | 경로 /memory_map.css | `rg -l --fixed-strings /memory_map.css web gateway deploy` | web/chat/README.md | 일치 |
| 318 | 경로 /memory_map.js | `rg -l --fixed-strings /memory_map.js web gateway deploy` | web/chat/README.md | 일치 |
| 318 | 경로 web/mesh/README.md | `git cat-file -e HEAD:web/mesh/README.md` | web/mesh/README.md | 일치 |
| 318 | 경로 web/mesh/tests/test_host_check.py | `git cat-file -e HEAD:web/mesh/tests/test_host_check.py` | web/mesh/tests/test_host_check.py | 일치 |
| 318 | 커밋 3098ee8 | `git rev-parse --verify 3098ee8^{commit}` | 3098ee8d2399 조상 예 부모 1 web/mesh/README.md 변경 | 일치 |
| 318 | 커밋 ee464fb | `git rev-parse --verify ee464fb^{commit}` | ee464fbaecc4 조상 예 부모 2 | 일치 |
| 319 | 경로 /index.html | `rg -l --fixed-strings /index.html web gateway deploy` | web/x402view/README.md | 일치 |
| 319 | 경로 web/x402view/README.md | `git cat-file -e HEAD:web/x402view/README.md` | web/x402view/README.md | 일치 |
| 319 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 319 | 커밋 3098ee8 | `git rev-parse --verify 3098ee8^{commit}` | 3098ee8d2399 조상 예 부모 1 web/x402view/README.md 변경 | 일치 |
| 319 | 커밋 ee464fb | `git rev-parse --verify ee464fb^{commit}` | ee464fbaecc4 조상 예 부모 2 | 일치 |
| 325 | 속성 ID LIVE-P490 | `rg -n --fixed-strings '/ LIVE-P490 /' security/properties.md gateway/docs/contract.md` | security/properties.md:684 | 일치 |
| 325 | 시험 노드 gateway/tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container | `rg -n '^def test_live_p490_checks_demo_endpoints_inside_builder_container\b' gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py:9 | 일치 |
| 325 | 경로 .github/workflows/deploy-smoke.yml | `git cat-file -e HEAD:.github/workflows/deploy-smoke.yml` | .github/workflows/deploy-smoke.yml | 일치 |
| 325 | 경로 deploy/endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 325 | 경로 http://127.0.0.1:8765 | `rg -n '127.0.0.1:8765' deploy/endpoint_check.py` | 소스에 있음 | 일치 |
| 325 | 경로 tests/test_deploy_smoke_workflow.py | `git cat-file -e HEAD:gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py | 일치 |
| 325 | 커밋 08144ff | `git rev-parse --verify 08144ff^{commit}` | 08144ff04993 조상 예 부모 2 | 일치 |
| 325 | 커밋 ca2d222 | `git rev-parse --verify ca2d222^{commit}` | ca2d2222a281 조상 예 부모 1 .github/workflows/deploy-smoke.yml 변경 | 일치 |
| 326 | 속성 ID LIVE-P490 | `rg -n --fixed-strings '/ LIVE-P490 /' security/properties.md gateway/docs/contract.md` | security/properties.md:684 | 일치 |
| 326 | 시험 노드 gateway/tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container | `rg -n '^def test_live_p490_checks_demo_endpoints_inside_builder_container\b' gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py:9 | 일치 |
| 326 | 경로 .github/workflows/deploy-smoke.yml | `git cat-file -e HEAD:.github/workflows/deploy-smoke.yml` | .github/workflows/deploy-smoke.yml | 일치 |
| 326 | 경로 tests/test_deploy_smoke_workflow.py | `git cat-file -e HEAD:gateway/tests/test_deploy_smoke_workflow.py` | gateway/tests/test_deploy_smoke_workflow.py | 일치 |
| 326 | 커밋 6134e95 | `git rev-parse --verify 6134e95^{commit}` | 6134e95b872d 조상 예 부모 1 .github/workflows/deploy-smoke.yml 변경 | 일치 |
| 326 | 개수 종료 코드 1 | `rg -n 'exit 1/SystemExit\(1\)'` | 소스에 종료 비교 있음 | 일치 |
| 327 | 속성 ID LIVE-P494 | `rg -n --fixed-strings '/ LIVE-P494 /' security/properties.md gateway/docs/contract.md` | security/properties.md:601 | 일치 |
| 327 | 시험 노드 deploy/tests/test_runbook_matches_checks.py::test_live_p494_runbook_matches_checks | `rg -n '^def test_live_p494_runbook_matches_checks\b' deploy/tests/test_runbook_matches_checks.py` | deploy/tests/test_runbook_matches_checks.py:32 | 일치 |
| 327 | 경로 deploy/tests/test_runbook_matches_checks.py | `git cat-file -e HEAD:deploy/tests/test_runbook_matches_checks.py` | deploy/tests/test_runbook_matches_checks.py | 일치 |
| 327 | 커밋 965fb3c | `git rev-parse --verify 965fb3c^{commit}` | 965fb3c242a5 조상 예 부모 1 deploy/tests/test_runbook_matches_checks.py 변경 | 일치 |
| 327 | 커밋 b6b3a6a | `git rev-parse --verify b6b3a6a^{commit}` | b6b3a6a35603 조상 예 부모 2 | 일치 |
| 333 | 속성 ID LIVE-P360 | `rg -n --fixed-strings '/ LIVE-P360 /' security/properties.md gateway/docs/contract.md` | 정의 행 없음 | 일치 |
| 333 | 속성 ID LIVE-P450 | `rg -n --fixed-strings '/ LIVE-P450 /' security/properties.md gateway/docs/contract.md` | security/properties.md:614 | 일치 |
| 333 | 속성 ID LIVE-P451 | `rg -n --fixed-strings '/ LIVE-P451 /' security/properties.md gateway/docs/contract.md` | security/properties.md:615 | 일치 |
| 333 | 경로 security/properties.md | `git cat-file -e HEAD:security/properties.md` | security/properties.md | 일치 |
| 333 | 경로 web/x402view/README.md | `git cat-file -e HEAD:web/x402view/README.md` | web/x402view/README.md | 일치 |
| 333 | 경로 web/x402view/tests/test_host_network.py | `git cat-file -e HEAD:web/x402view/tests/test_host_network.py` | web/x402view/tests/test_host_network.py | 일치 |
| 333 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 333 | 커밋 817a545 | `git rev-parse --verify 817a545^{commit}` | 817a545f81ce 조상 예 부모 1 web/x402view/README.md 변경 | 일치 |
| 333 | 커밋 84d8d3e | `git rev-parse --verify 84d8d3e^{commit}` | 84d8d3eef31e 조상 예 부모 2 | 일치 |
| 334 | 속성 ID LIVE-P361 | `rg -n --fixed-strings '/ LIVE-P361 /' security/properties.md gateway/docs/contract.md` | security/properties.md:607 | 일치 |
| 334 | 속성 ID LIVE-P362 | `rg -n --fixed-strings '/ LIVE-P362 /' security/properties.md gateway/docs/contract.md` | security/properties.md:608 | 일치 |
| 334 | 시험 노드 test_live_p361_recording_view | `rg -n '^def test_live_p361_recording_view\b' -g '*.py'` | web/x402view/tests/test_view.py:74 | 일치 |
| 334 | 시험 노드 test_live_p362_recording_audit_root | `rg -n '^def test_live_p362_recording_audit_root\b' -g '*.py'` | web/x402view/tests/test_view.py:91 | 일치 |
| 334 | 시험 노드 test_live_p450_p451_p361_p362_recording_view | `rg -n '^def test_live_p450_p451_p361_p362_recording_view\b' -g '*.py'` | web/x402view/tests/test_view.py:63 | 일치 |
| 334 | 경로 web/x402view/tests/test_view.py | `git cat-file -e HEAD:web/x402view/tests/test_view.py` | web/x402view/tests/test_view.py | 일치 |
| 334 | 커밋 57e14ff | `git rev-parse --verify 57e14ff^{commit}` | 57e14ffffbcf 조상 예 부모 2 | 일치 |
| 334 | 커밋 622d773 | `git rev-parse --verify 622d773^{commit}` | 622d773d4218 조상 예 부모 1 web/x402view/tests/test_view.py 변경 | 일치 |
| 334 | 개수 한 건 | `rg -n '^def test_live_p362_recording_audit_root\b' -g '*.py'` | 정의 1곳 | 일치 |
| 335 | 속성 ID LIVE-P500 | `rg -n --fixed-strings '/ LIVE-P500 /' security/properties.md gateway/docs/contract.md` | security/properties.md:736 | 일치 |
| 335 | 시험 노드 gateway/tests/test_x402_sheets_refs.py::test_live_p500_x402_sheet_refs | `rg -n '^def test_live_p500_x402_sheet_refs\b' gateway/tests/test_x402_sheets_refs.py` | gateway/tests/test_x402_sheets_refs.py:24 | 일치 |
| 335 | 경로 gateway/tests/test_x402_sheets_refs.py | `git cat-file -e HEAD:gateway/tests/test_x402_sheets_refs.py` | gateway/tests/test_x402_sheets_refs.py | 일치 |
| 335 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 335 | 경로 tests/test_x402_sheets_refs.py | `git cat-file -e HEAD:gateway/tests/test_x402_sheets_refs.py` | gateway/tests/test_x402_sheets_refs.py | 일치 |
| 335 | 커밋 2a51f1f | `git rev-parse --verify 2a51f1f^{commit}` | 2a51f1f72a9d 조상 예 부모 2 | 일치 |
| 335 | 커밋 a5542b5 | `git rev-parse --verify a5542b5^{commit}` | a5542b5dc2a9 조상 예 부모 1 gateway/tests/test_x402_sheets_refs.py 변경 | 일치 |
| 341 | 경로 scripts/ci_attacks.py | `git cat-file -e HEAD:scripts/ci_attacks.py` | scripts/ci_attacks.py | 일치 |
| 341 | 경로 security/live-regression/attacks/test_attacks_extmcp.py | `git cat-file -e HEAD:security/live-regression/attacks/test_attacks_extmcp.py` | security/live-regression/attacks/test_attacks_extmcp.py | 일치 |
| 341 | 커밋 5d0646a | `git rev-parse --verify 5d0646a^{commit}` | 5d0646a44e4e 조상 예 부모 2 | 일치 |
| 341 | 커밋 bb066e4 | `git rev-parse --verify bb066e4^{commit}` | bb066e484051 조상 예 부모 1 security/live-regression/attacks/test_attacks_extmcp.py 변경 | 일치 |
| 341 | 개수 30초 | `rg -n '30' security/live-regression/attacks/test_attacks_extmcp.py` | 소스에 있음 | 일치 |
| 342 | 속성 ID LIVE-P19 | `rg -n --fixed-strings '/ LIVE-P19 /' security/properties.md gateway/docs/contract.md` | security/properties.md:468 | 일치 |
| 342 | 경로 gateway/tests/live/test_p19_isolation.py | `git cat-file -e HEAD:gateway/tests/live/test_p19_isolation.py` | gateway/tests/live/test_p19_isolation.py | 일치 |
| 342 | 경로 tests/live/test_p19_isolation.py | `git cat-file -e HEAD:gateway/tests/live/test_p19_isolation.py` | gateway/tests/live/test_p19_isolation.py | 일치 |
| 342 | 커밋 0994c42 | `git rev-parse --verify 0994c42^{commit}` | 0994c420ee86 조상 예 부모 1 gateway/tests/live/test_p19_isolation.py 변경 | 일치 |
| 342 | 커밋 a41c78a | `git rev-parse --verify a41c78a^{commit}` | a41c78acd302 조상 예 부모 2 | 일치 |
| 342 | 개수 0.05초 | `rg -n '0.05' gateway/tests/live/test_p19_isolation.py` | 소스에 있음 | 일치 |
| 342 | 개수 30초 | `rg -n '30' gateway/tests/live/test_p19_isolation.py` | 소스에 있음 | 일치 |
| 342 | 개수 30초 | `rg -n '30' gateway/tests/live/test_p19_isolation.py` | 소스에 있음 | 일치 |
| 344 | 속성 ID LIVE-P450 | `rg -n --fixed-strings '/ LIVE-P450 /' security/properties.md gateway/docs/contract.md` | security/properties.md:614 | 일치 |
| 348 | 속성 ID LIVE-P460 | `rg -n --fixed-strings '/ LIVE-P460 /' security/properties.md gateway/docs/contract.md` | security/properties.md:646 | 일치 |
| 348 | 시험 노드 gateway/tests/test_properties_test_paths.py::test_live_p460_properties_test_paths_exist | `rg -n '^def test_live_p460_properties_test_paths_exist\b' gateway/tests/test_properties_test_paths.py` | gateway/tests/test_properties_test_paths.py:12 | 일치 |
| 348 | 경로 gateway/tests/test_properties_test_paths.py | `git cat-file -e HEAD:gateway/tests/test_properties_test_paths.py` | gateway/tests/test_properties_test_paths.py | 일치 |
| 348 | 경로 tests/test_properties_test_paths.py | `git cat-file -e HEAD:gateway/tests/test_properties_test_paths.py` | gateway/tests/test_properties_test_paths.py | 일치 |
| 348 | 커밋 c88d801 | `git rev-parse --verify c88d801^{commit}` | c88d801603f7 조상 예 부모 1 gateway/tests/test_properties_test_paths.py 변경 | 일치 |
| 348 | 커밋 c9705b0 | `git rev-parse --verify c9705b0^{commit}` | c9705b090def 조상 예 부모 2 | 일치 |
| 349 | 속성 ID LIVE-P462 | `rg -n --fixed-strings '/ LIVE-P462 /' security/properties.md gateway/docs/contract.md` | security/properties.md:651 | 일치 |
| 349 | 시험 노드 gateway/tests/test_readme_run_list.py::test_live_p462_readme_run_list | `rg -n '^def test_live_p462_readme_run_list\b' gateway/tests/test_readme_run_list.py` | gateway/tests/test_readme_run_list.py:11 | 일치 |
| 349 | 경로 README.md | `git cat-file -e HEAD:README.md` | README.md | 일치 |
| 349 | 경로 gateway/tests/test_readme_run_list.py | `git cat-file -e HEAD:gateway/tests/test_readme_run_list.py` | gateway/tests/test_readme_run_list.py | 일치 |
| 349 | 경로 mesh/README.md | `git cat-file -e HEAD:mesh/README.md` | mesh/README.md | 일치 |
| 349 | 경로 scripts/ci_scenario_roots.py | `git cat-file -e HEAD:scripts/ci_scenario_roots.py` | scripts/ci_scenario_roots.py | 일치 |
| 349 | 경로 scripts/scenario_roots.json | `git cat-file -e HEAD:scripts/scenario_roots.json` | scripts/scenario_roots.json | 일치 |
| 349 | 경로 tests/test_readme_run_list.py | `git cat-file -e HEAD:gateway/tests/test_readme_run_list.py` | gateway/tests/test_readme_run_list.py | 일치 |
| 349 | 커밋 6790634 | `git rev-parse --verify 6790634^{commit}` | 6790634a52a0 조상 예 부모 2 | 일치 |
| 349 | 커밋 6f1c8f9 | `git rev-parse --verify 6f1c8f9^{commit}` | 6f1c8f9aa368 조상 예 부모 1 gateway/tests/test_readme_run_list.py 변경 | 일치 |
| 350 | 속성 ID LIVE-P471 | `rg -n --fixed-strings '/ LIVE-P471 /' security/properties.md gateway/docs/contract.md` | security/properties.md:657 | 일치 |
| 350 | 시험 노드 gateway/tests/test_doc_commands_dryrun.py::test_live_p471_doc_command | `rg -n '^def test_live_p471_doc_command\b' gateway/tests/test_doc_commands_dryrun.py` | gateway/tests/test_doc_commands_dryrun.py:133 | 일치 |
| 350 | 경로 gateway/tests/test_doc_commands_dryrun.py | `git cat-file -e HEAD:gateway/tests/test_doc_commands_dryrun.py` | gateway/tests/test_doc_commands_dryrun.py | 일치 |
| 350 | 경로 tests/test_doc_commands_dryrun.py | `git cat-file -e HEAD:gateway/tests/test_doc_commands_dryrun.py` | gateway/tests/test_doc_commands_dryrun.py | 일치 |
| 350 | 커밋 90c5509 | `git rev-parse --verify 90c5509^{commit}` | 90c55095b103 조상 예 부모 2 | 일치 |
| 350 | 커밋 d3fd7aa | `git rev-parse --verify d3fd7aa^{commit}` | d3fd7aa07a11 조상 예 부모 1 gateway/tests/test_doc_commands_dryrun.py 변경 | 일치 |
| 350 | 개수 30초 | `rg -n '30' gateway/tests/test_doc_commands_dryrun.py` | 소스에 있음 | 일치 |
| 350 | 개수 5초 | `rg -n '5' gateway/tests/test_doc_commands_dryrun.py` | 소스에 있음 | 일치 |
| 350 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
| 351 | 속성 ID LIVE-P473 | `rg -n --fixed-strings '/ LIVE-P473 /' security/properties.md gateway/docs/contract.md` | security/properties.md:667 | 일치 |
| 351 | 시험 노드 gateway/tests/test_freeze_checklist_steps.py::test_live_p473_freeze_checklist_covers_final4_steps | `rg -n '^def test_live_p473_freeze_checklist_covers_final4_steps\b' gateway/tests/test_freeze_checklist_steps.py` | gateway/tests/test_freeze_checklist_steps.py:10 | 일치 |
| 351 | 경로 docs/freeze-checklist.md | `git cat-file -e HEAD:docs/freeze-checklist.md` | docs/freeze-checklist.md | 일치 |
| 351 | 경로 gateway/tests/test_freeze_checklist_steps.py | `git cat-file -e HEAD:gateway/tests/test_freeze_checklist_steps.py` | gateway/tests/test_freeze_checklist_steps.py | 일치 |
| 351 | 경로 scripts/final4.sh | `git cat-file -e HEAD:scripts/final4.sh` | scripts/final4.sh | 일치 |
| 351 | 경로 tests/test_freeze_checklist_steps.py | `git cat-file -e HEAD:gateway/tests/test_freeze_checklist_steps.py` | gateway/tests/test_freeze_checklist_steps.py | 일치 |
| 351 | 커밋 855c895 | `git rev-parse --verify 855c895^{commit}` | 855c895b8036 조상 예 부모 1 gateway/tests/test_freeze_checklist_steps.py 변경 | 일치 |
| 351 | 커밋 9882caf | `git rev-parse --verify 9882caf^{commit}` | 9882caf42285 조상 예 부모 2 | 일치 |
| 352 | 속성 ID LIVE-P474 | `rg -n --fixed-strings '/ LIVE-P474 /' security/properties.md gateway/docs/contract.md` | security/properties.md:672 | 일치 |
| 352 | 시험 노드 gateway/tests/test_properties_table_format.py::test_live_p474_properties_table_format | `rg -n '^def test_live_p474_properties_table_format\b' gateway/tests/test_properties_table_format.py` | gateway/tests/test_properties_table_format.py:12 | 일치 |
| 352 | 경로 gateway/tests/test_properties_table_format.py | `git cat-file -e HEAD:gateway/tests/test_properties_table_format.py` | gateway/tests/test_properties_table_format.py | 일치 |
| 352 | 경로 tests/test_properties_table_format.py | `git cat-file -e HEAD:gateway/tests/test_properties_table_format.py` | gateway/tests/test_properties_table_format.py | 일치 |
| 352 | 커밋 26084c1 | `git rev-parse --verify 26084c1^{commit}` | 26084c105f95 조상 예 부모 1 gateway/tests/test_properties_table_format.py 변경 | 일치 |
| 352 | 커밋 2c440f0 | `git rev-parse --verify 2c440f0^{commit}` | 2c440f095582 조상 예 부모 2 | 일치 |
| 353 | 속성 ID LIVE-P491 | `rg -n --fixed-strings '/ LIVE-P491 /' security/properties.md gateway/docs/contract.md` | security/properties.md:689 | 일치 |
| 353 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 353 | 시험 노드 gateway/tests/test_audit_request_pins.py::test_live_p491_audit_request_pins | `rg -n '^def test_live_p491_audit_request_pins\b' gateway/tests/test_audit_request_pins.py` | gateway/tests/test_audit_request_pins.py:23 | 일치 |
| 353 | 경로 .github/workflows/live-p23.yml | `git cat-file -e HEAD:.github/workflows/live-p23.yml` | .github/workflows/live-p23.yml | 일치 |
| 353 | 경로 gateway/tests/test_audit_request_pins.py | `git cat-file -e HEAD:gateway/tests/test_audit_request_pins.py` | gateway/tests/test_audit_request_pins.py | 일치 |
| 353 | 경로 tests/test_audit_request_pins.py | `git cat-file -e HEAD:gateway/tests/test_audit_request_pins.py` | gateway/tests/test_audit_request_pins.py | 일치 |
| 353 | 커밋 984fe9f | `git rev-parse --verify 984fe9f^{commit}` | 984fe9f6a1fe 조상 예 부모 2 | 일치 |
| 353 | 커밋 df19db7 | `git rev-parse --verify df19db7^{commit}` | df19db794f93 조상 예 부모 1 gateway/tests/test_audit_request_pins.py 변경 | 일치 |
| 354 | 속성 ID LIVE-P493 | `rg -n --fixed-strings '/ LIVE-P493 /' security/properties.md gateway/docs/contract.md` | security/properties.md:694 | 일치 |
| 354 | 시험 노드 gateway/tests/test_ci_gate_list.py::test_live_p493_ci_gate_lists_stages | `rg -n '^def test_live_p493_ci_gate_lists_stages\b' gateway/tests/test_ci_gate_list.py` | gateway/tests/test_ci_gate_list.py:12 | 일치 |
| 354 | 경로 gateway/tests/test_ci_gate_list.py | `git cat-file -e HEAD:gateway/tests/test_ci_gate_list.py` | gateway/tests/test_ci_gate_list.py | 일치 |
| 354 | 경로 scripts/ci_gate.sh | `git cat-file -e HEAD:scripts/ci_gate.sh` | scripts/ci_gate.sh | 일치 |
| 354 | 경로 tests/test_ci_gate_list.py | `git cat-file -e HEAD:gateway/tests/test_ci_gate_list.py` | gateway/tests/test_ci_gate_list.py | 일치 |
| 354 | 커밋 0c65404 | `git rev-parse --verify 0c65404^{commit}` | 0c65404e643a 조상 예 부모 2 | 일치 |
| 354 | 커밋 5ba9061 | `git rev-parse --verify 5ba9061^{commit}` | 5ba9061e1a88 조상 예 부모 1 gateway/tests/test_ci_gate_list.py 변경 | 일치 |
| 354 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
| 355 | 속성 ID LIVE-P503 | `rg -n --fixed-strings '/ LIVE-P503 /' security/properties.md gateway/docs/contract.md` | security/properties.md:695 | 일치 |
| 355 | 경로 gateway/tests/test_ci_gate_stages.py | `git cat-file -e HEAD:gateway/tests/test_ci_gate_stages.py` | gateway/tests/test_ci_gate_stages.py | 일치 |
| 355 | 경로 tests/test_ci_gate_stages.py | `git cat-file -e HEAD:gateway/tests/test_ci_gate_stages.py` | gateway/tests/test_ci_gate_stages.py | 일치 |
| 355 | 커밋 41a89a8 | `git rev-parse --verify 41a89a8^{commit}` | 41a89a8234c4 조상 예 부모 1 gateway/tests/test_ci_gate_stages.py 변경 | 일치 |
| 355 | 커밋 ebfa545 | `git rev-parse --verify ebfa545^{commit}` | ebfa545448b0 조상 예 부모 2 | 일치 |
| 355 | 개수 단계 일곱 | `rg -n '^stages=' scripts/ci_gate.sh` | 7 pytest mutants roots gitleaks p23 rerecord diffcheck | 일치 |
| 355 | 개수 종료 코드 1 | `rg -n 'exit 1/SystemExit\(1\)'` | 소스에 종료 비교 있음 | 일치 |
| 355 | 개수 종료 코드 2 | `rg -n 'exit 2/SystemExit\(2\)'` | 소스에 종료 비교 있음 | 일치 |
| 356 | 속성 ID LIVE-P495 | `rg -n --fixed-strings '/ LIVE-P495 /' security/properties.md gateway/docs/contract.md` | security/properties.md:701 | 일치 |
| 356 | 경로 gateway/tests/test_proposal_marks.py | `git cat-file -e HEAD:gateway/tests/test_proposal_marks.py` | gateway/tests/test_proposal_marks.py | 일치 |
| 356 | 경로 tests/test_proposal_marks.py | `git cat-file -e HEAD:gateway/tests/test_proposal_marks.py` | gateway/tests/test_proposal_marks.py | 일치 |
| 356 | 커밋 6cdc2a3 | `git rev-parse --verify 6cdc2a3^{commit}` | 6cdc2a373841 조상 예 부모 2 | 일치 |
| 356 | 커밋 a46feec | `git rev-parse --verify a46feec^{commit}` | a46feec07a92 조상 예 부모 1 gateway/tests/test_proposal_marks.py 변경 | 일치 |
| 356 | 개수 네 근거 | `rg -n '^MARKS' scripts/proposal_marks.py` | 4 (제출 시 외부 근거 필요) (운영 환경에서 확인) (기록 시점 값, 날짜) [근거 필요] | 일치 |
| 356 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
| 357 | 속성 ID LIVE-P496 | `rg -n --fixed-strings '/ LIVE-P496 /' security/properties.md gateway/docs/contract.md` | security/properties.md:707 | 일치 |
| 357 | 속성 ID P23 | `rg -n --fixed-strings '/ LIVE-P23 /' security/properties.md gateway/docs/contract.md` | security/properties.md:472 | 일치 |
| 357 | 시험 노드 gateway/tests/test_pins_inventory.py::test_live_p496_pins_inventory | `rg -n '^def test_live_p496_pins_inventory\b' gateway/tests/test_pins_inventory.py` | gateway/tests/test_pins_inventory.py:62 | 일치 |
| 357 | 경로 gateway/tests/test_pins_inventory.py | `git cat-file -e HEAD:gateway/tests/test_pins_inventory.py` | gateway/tests/test_pins_inventory.py | 일치 |
| 357 | 경로 tests/test_pins_inventory.py | `git cat-file -e HEAD:gateway/tests/test_pins_inventory.py` | gateway/tests/test_pins_inventory.py | 일치 |
| 357 | 커밋 1a12b0f | `git rev-parse --verify 1a12b0f^{commit}` | 1a12b0f47f7d 조상 예 부모 1 gateway/tests/test_pins_inventory.py 변경 | 일치 |
| 357 | 커밋 f19658a | `git rev-parse --verify f19658a^{commit}` | f19658a93b4d 조상 예 부모 2 | 일치 |
| 358 | 속성 ID LIVE-P497 | `rg -n --fixed-strings '/ LIVE-P497 /' security/properties.md gateway/docs/contract.md` | security/properties.md:713 | 일치 |
| 358 | 시험 노드 gateway/tests/test_proposal_base_commit.py::test_live_p497_proposal_base_commits | `rg -n '^def test_live_p497_proposal_base_commits\b' gateway/tests/test_proposal_base_commit.py` | gateway/tests/test_proposal_base_commit.py:15 | 일치 |
| 358 | 경로 gateway/tests/test_proposal_base_commit.py | `git cat-file -e HEAD:gateway/tests/test_proposal_base_commit.py` | gateway/tests/test_proposal_base_commit.py | 일치 |
| 358 | 경로 tests/test_proposal_base_commit.py | `git cat-file -e HEAD:gateway/tests/test_proposal_base_commit.py` | gateway/tests/test_proposal_base_commit.py | 일치 |
| 358 | 커밋 16c640a | `git rev-parse --verify 16c640a^{commit}` | 16c640a28209 조상 예 부모 1 gateway/tests/test_proposal_base_commit.py 변경 | 일치 |
| 358 | 커밋 d56019a | `git rev-parse --verify d56019a^{commit}` | d56019a63e8e 조상 예 부모 2 | 일치 |
| 359 | 속성 ID LIVE-P498 | `rg -n --fixed-strings '/ LIVE-P498 /' security/properties.md gateway/docs/contract.md` | security/properties.md:719 | 일치 |
| 359 | 시험 노드 gateway/tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports | `rg -n '^def test_live_p498_builder_docs_ports\b' gateway/tests/test_builder_docs_ports.py` | gateway/tests/test_builder_docs_ports.py:21 | 일치 |
| 359 | 경로 endpoint_check.py | `git cat-file -e HEAD:deploy/endpoint_check.py` | deploy/endpoint_check.py | 일치 |
| 359 | 경로 gateway/tests/test_builder_docs_ports.py | `git cat-file -e HEAD:gateway/tests/test_builder_docs_ports.py` | gateway/tests/test_builder_docs_ports.py | 일치 |
| 359 | 경로 tests/test_builder_docs_ports.py | `git cat-file -e HEAD:gateway/tests/test_builder_docs_ports.py` | gateway/tests/test_builder_docs_ports.py | 일치 |
| 359 | 커밋 361890f | `git rev-parse --verify 361890f^{commit}` | 361890faefa8 조상 예 부모 1 gateway/tests/test_builder_docs_ports.py 변경 | 일치 |
| 359 | 커밋 f98c863 | `git rev-parse --verify f98c863^{commit}` | f98c863f6dc5 조상 예 부모 2 | 일치 |
| 360 | 속성 ID LIVE-P499 | `rg -n --fixed-strings '/ LIVE-P499 /' security/properties.md gateway/docs/contract.md` | security/properties.md:724 | 일치 |
| 360 | 시험 노드 gateway/tests/test_freeze_checklist_1209_commands.py::test_live_p498_freeze_checklist_commands | `rg -n '^def test_live_p498_freeze_checklist_commands\b' gateway/tests/test_freeze_checklist_1209_commands.py` | gateway/tests/test_freeze_checklist_1209_commands.py:50 | 일치 |
| 360 | 경로 gateway/tests/test_freeze_checklist_1209_commands.py | `git cat-file -e HEAD:gateway/tests/test_freeze_checklist_1209_commands.py` | gateway/tests/test_freeze_checklist_1209_commands.py | 일치 |
| 360 | 경로 tests/test_freeze_checklist_1209_commands.py | `git cat-file -e HEAD:gateway/tests/test_freeze_checklist_1209_commands.py` | gateway/tests/test_freeze_checklist_1209_commands.py | 일치 |
| 360 | 커밋 5b1d01d | `git rev-parse --verify 5b1d01d^{commit}` | 5b1d01dfdd8f 조상 예 부모 2 | 일치 |
| 360 | 커밋 8e69179 | `git rev-parse --verify 8e69179^{commit}` | 8e691790ce4a 조상 예 부모 1 gateway/tests/test_freeze_checklist_1209_commands.py 변경 | 일치 |
| 361 | 속성 ID LIVE-P623 | `rg -n --fixed-strings '/ LIVE-P623 /' security/properties.md gateway/docs/contract.md` | security/properties.md:730 | 일치 |
| 361 | 시험 노드 gateway/tests/test_report_commit_shas.py::test_live_p623_report_commit_shas | `rg -n '^def test_live_p623_report_commit_shas\b' gateway/tests/test_report_commit_shas.py` | gateway/tests/test_report_commit_shas.py:77 | 일치 |
| 361 | 경로 gateway/tests/test_report_commit_shas.py | `git cat-file -e HEAD:gateway/tests/test_report_commit_shas.py` | gateway/tests/test_report_commit_shas.py | 일치 |
| 361 | 경로 handoff/q*-report.md | `git ls-files handoff/q*-report.md` | 일치 파일 155 | 일치 |
| 361 | 경로 tests/test_report_commit_shas.py | `git cat-file -e HEAD:gateway/tests/test_report_commit_shas.py` | gateway/tests/test_report_commit_shas.py | 일치 |
| 361 | 커밋 4e64b90 | `git rev-parse --verify 4e64b90^{commit}` | 4e64b9035ae1 조상 예 부모 1 gateway/tests/test_report_commit_shas.py 변경 | 일치 |
| 361 | 커밋 8902a0f | `git rev-parse --verify 8902a0f^{commit}` | 8902a0f6359f 조상 예 부모 2 | 일치 |
| 362 | 속성 ID LIVE-P501 | `rg -n --fixed-strings '/ LIVE-P501 /' security/properties.md gateway/docs/contract.md` | security/properties.md:742 | 일치 |
| 362 | 시험 노드 gateway/tests/test_rerecord_step_numbers.py::test_live_p501_rerecord_step_numbers | `rg -n '^def test_live_p501_rerecord_step_numbers\b' gateway/tests/test_rerecord_step_numbers.py` | gateway/tests/test_rerecord_step_numbers.py:17 | 일치 |
| 362 | 경로 gateway/tests/test_rerecord_step_numbers.py | `git cat-file -e HEAD:gateway/tests/test_rerecord_step_numbers.py` | gateway/tests/test_rerecord_step_numbers.py | 일치 |
| 362 | 경로 tests/test_rerecord_step_numbers.py | `git cat-file -e HEAD:gateway/tests/test_rerecord_step_numbers.py` | gateway/tests/test_rerecord_step_numbers.py | 일치 |
| 362 | 커밋 c0c870f | `git rev-parse --verify c0c870f^{commit}` | c0c870fe51cf 조상 예 부모 1 gateway/tests/test_rerecord_step_numbers.py 변경 | 일치 |
| 362 | 커밋 d9392dc | `git rev-parse --verify d9392dc^{commit}` | d9392dcb22cd 조상 예 부모 2 | 일치 |
| 363 | 속성 ID LIVE-P502 | `rg -n --fixed-strings '/ LIVE-P502 /' security/properties.md gateway/docs/contract.md` | security/properties.md:747 | 일치 |
| 363 | 시험 노드 gateway/tests/test_properties_nodes_exist.py::test_live_p502_properties_nodes_exist | `rg -n '^def test_live_p502_properties_nodes_exist\b' gateway/tests/test_properties_nodes_exist.py` | gateway/tests/test_properties_nodes_exist.py:54 | 일치 |
| 363 | 경로 gateway/tests/test_properties_nodes_exist.py | `git cat-file -e HEAD:gateway/tests/test_properties_nodes_exist.py` | gateway/tests/test_properties_nodes_exist.py | 일치 |
| 363 | 경로 tests/test_properties_nodes_exist.py | `git cat-file -e HEAD:gateway/tests/test_properties_nodes_exist.py` | gateway/tests/test_properties_nodes_exist.py | 일치 |
| 363 | 커밋 e111c2e | `git rev-parse --verify e111c2e^{commit}` | e111c2e36b4b 조상 예 부모 2 | 일치 |
| 363 | 커밋 ffa4686 | `git rev-parse --verify ffa4686^{commit}` | ffa46861356f 조상 예 부모 1 gateway/tests/test_properties_nodes_exist.py 변경 | 일치 |
| 364 | 속성 ID LIVE-P504 | `rg -n --fixed-strings '/ LIVE-P504 /' security/properties.md gateway/docs/contract.md` | security/properties.md:752 | 일치 |
| 364 | 시험 노드 gateway/tests/test_scripts_help.py::test_live_p504_scripts_help | `rg -n '^def test_live_p504_scripts_help\b' gateway/tests/test_scripts_help.py` | gateway/tests/test_scripts_help.py:80 | 일치 |
| 364 | 경로 gateway/tests/test_scripts_help.py | `git cat-file -e HEAD:gateway/tests/test_scripts_help.py` | gateway/tests/test_scripts_help.py | 일치 |
| 364 | 경로 tests/test_scripts_help.py | `git cat-file -e HEAD:gateway/tests/test_scripts_help.py` | gateway/tests/test_scripts_help.py | 일치 |
| 364 | 커밋 b366cc3 | `git rev-parse --verify b366cc3^{commit}` | b366cc3c0fa7 조상 예 부모 1 gateway/tests/test_scripts_help.py 변경 | 일치 |
| 364 | 커밋 c84a10f | `git rev-parse --verify c84a10f^{commit}` | c84a10f0cf59 조상 예 부모 2 | 일치 |
| 364 | 개수 30초 | `rg -n '30' gateway/tests/test_scripts_help.py` | 소스에 있음 | 일치 |
| 364 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
| 365 | 속성 ID LIVE-P504 | `rg -n --fixed-strings '/ LIVE-P504 /' security/properties.md gateway/docs/contract.md` | security/properties.md:752 | 일치 |
| 365 | 시험 노드 gateway/tests/test_scripts_help.py::test_live_p504_scripts_help | `rg -n '^def test_live_p504_scripts_help\b' gateway/tests/test_scripts_help.py` | gateway/tests/test_scripts_help.py:80 | 일치 |
| 365 | 경로 deploy/env_check.py | `git cat-file -e HEAD:deploy/env_check.py` | deploy/env_check.py | 일치 |
| 365 | 경로 deploy/smoke_local.py | `git cat-file -e HEAD:deploy/smoke_local.py` | deploy/smoke_local.py | 일치 |
| 365 | 경로 deploy/startup_check.py | `git cat-file -e HEAD:deploy/startup_check.py` | deploy/startup_check.py | 일치 |
| 365 | 경로 gateway/gateway/demo.py | `git cat-file -e HEAD:gateway/gateway/demo.py` | gateway/gateway/demo.py | 일치 |
| 365 | 경로 tests/test_scripts_help.py | `git cat-file -e HEAD:gateway/tests/test_scripts_help.py` | gateway/tests/test_scripts_help.py | 일치 |
| 365 | 커밋 47dff82 | `git rev-parse --verify 47dff82^{commit}` | 47dff82b73d9 조상 예 부모 1 gateway/gateway/demo.py 변경 deploy/env_check.py 변경 deploy/smoke_local.py 변경 deploy/startup_check.py 변경 | 일치 |
| 365 | 커밋 c84a10f | `git rev-parse --verify c84a10f^{commit}` | c84a10f0cf59 조상 예 부모 2 | 일치 |
| 365 | 개수 종료 코드 0 | `rg -n 'exit 0/SystemExit\(0\)'` | 소스에 종료 비교 있음 | 일치 |
