초안, 발송 전 사용자 확인 필요

# 12/7 보안 감사 요청 (r20~r22)

기준 커밋은 feat/r21-multihost `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`이다. 작업 시작 때 integration/r21도 이 커밋이다. 동결은 2026-12-09이다. 표는 q508 목록에 `handoff/r22-batch3-report.md`, `handoff/r22-batch4-report.md`의 12/7 감사 대상과 `716bcf8..45f2ddf`의 `gateway/gateway`, `mesh`, `web`, `deploy`, `scripts` 차이를 더했다. q572 대조의 누락 4개와 q565·q568·q569가 바꾼 파일을 같은 표에 더했다.

확인 명령은 저장소 루트에서 실행한다. `cd gateway`로 시작하는 명령은 `gateway/`에서 pytest를 돌린다. 속성 ID가 없는 행은 (속성 ID 없음)이다. 파일마다 변경 요지 한 줄, 속성 ID, 시험 파일을 적는다.

## Host 허용 목록

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| Host 허용 목록 | `gateway/gateway/host_check.py` | `3f3ec9f` | (속성 ID 없음) | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_host_check.py -q -n 4` | 「이름 대조는 `host_check`와 같이 포트는 빼고 대소문자를 무시하며 정확히 맞춘다. 와일드카드는 없다.」 (q487-report.md). 거절 본문 상수는 `INVALID_HOST_BODY`이고 값은 `{"error":"invalid_host"}`이다. |
| Host 허용 목록 | `web/chat/server.py` | `bf910aa` | LIVE-P370 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/chat/tests/test_host_body_same.py -q -n 4` | 허용 목록 밖 Host의 거절 본문은 `gateway.host_check.INVALID_HOST_BODY`이고 바이트는 `{"error":"invalid_host"}`이다. 상태 코드는 400이다. (q509-report.md) |
| Host 허용 목록 | `web/mesh/server.py` | `cb171e1` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_host_check.py::test_listed_host_returns_200_and_unlisted_host_returns_400 -q -n 4` | `web/mesh/server.py`는 `gateway.host_check`의 `allowed_hosts`와 `host_allowed`를 쓴다. 없거나, 반복되거나, 형식이 틀리거나, 목록 밖인 Host는 400이고 본문은 `INVALID_HOST_BODY`이다. (q487-report.md, q495-report.md) |
| Host 허용 목록 | `web/mesh/server.py` | `4a3431c` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_host_check.py::test_ipv6_loopback_host_and_explicit_allow_list -q -n 4` | 「`web/mesh/server.py`에서 IPv6 루프백에 바인드하고 `MESH_MAP_ALLOWED_HOSTS`가 없을 때만 기본 목록에 `[::1]`을 추가한다.」 「Host 검사 실패 응답에 공용 `INVALID_HOST_BODY` 바이트를 사용한다.」 (q495-report.md) |

## 공용 메모리 저자·버전·철회·예약 접두사

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 공용 메모리 저자·버전·철회·예약 접두사 | `mesh/shared_node.py` | `7a83d32` | LIVE-P131, LIVE-P132, LIVE-P133 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_shared_write_rules.py -q -n 4` | 「저장 항목에 `author`(비서 id와 주인), `version`(1부터), `prev_hash`(첫 항목은 제네시스 `sha256:`+0×64, 이후는 이전 항목의 JCS 해시)를 넣는다.」 「이미 있는 항목은 그 항목의 `author.owner`만 덮어쓸 수 있다. 다른 주인이면 403 `other_owner`다.」 「`kind=revoke`는 항목의 원래 주인 Intent(`mesh.shared.revoke`)만 받는다.」 (q470-report.md) |
| 공용 메모리 저자·버전·철회·예약 접두사 | `mesh/shared_node.py` | `2c6878d` | LIVE-P203 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py::test_live_p203_added_rule_prefix_rejects_general_write -q -n 4` | `RESERVED_PREFIXES`는 import 때 `mesh.common.RULES`의 `key_prefix`로 만든 튜플이다. (q486-report.md) |
| 공용 메모리 저자·버전·철회·예약 접두사 | `mesh/shared_node.py` | `b17c858` | LIVE-P410 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected -q -n 4` | `meetup-` 키의 기밀 해제 재검증은 `check_proposal` 앞에서 403 `meetup_multisign_only`이다. `kind`가 `meetup`인 커밋은 이 분기에 닿지 않는다. (q517-report.md) |
| 공용 메모리 저자·버전·철회·예약 접두사 | `mesh/scenarios/a4_protect.py` | `c38392b` | LIVE-P220 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m4.py::test_live_p200_m4_judgments_and_same_seed_roots -q -n 4` | 「A4(M4): 6단계 판정 고정(reserved_key 403, version_conflict 409, not_owner 403, 철회 allow).」 (r22-batch2-report.md) |

## 규칙 표와 새 규칙들

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 규칙 표와 새 규칙들 | `mesh/rules/__init__.py` | `abd98be` | LIVE-P200, LIVE-P201, LIVE-P202 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py -q -n 4` | 「등록은 `mesh/rules/`의 `*.py`를 import할 때 한 번 모은다.」 「환경 변수, 외부 경로, 실행 중 등록 함수는 없다.」 「합친 표는 `MappingProxyType`이다.」 「규칙을 파일로 추가하면 그 `judge`가 개인 항목을 읽고, 문구표의 두 문장만 공용으로 나간다.」 (q472b-report.md) |
| 규칙 표와 새 규칙들 | `mesh/common.py` | `abd98be` | LIVE-P200, LIVE-P202 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py::test_live_p202_rules_table_rejects_runtime_writes -q -n 4` | 「호출은 모두 `mesh.common.RULES`다.」 (q472b-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/deal_offer.py` | `6f19bdb` | LIVE-P213, LIVE-P214, LIVE-P215, LIVE-P216 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m6.py -q -n 4` | 「하한, 상한, 차이는 반환값과 예외 문자열에 없다.」 (q479-report.md) |
| 규칙 표와 새 규칙들 | `mesh/scenarios/b2_deal.py` | `6f19bdb` | LIVE-P214, LIVE-P216 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m6.py::test_live_p214_p215_p216_same_seed_hides_bounds -q -n 4` | 「픽스처 문자열 `58만`, `58만원`, `580000`, `62만`, `62만원`, `620000`은 공용 저장, 감사, 로그, `mesh-run-m6.json`, MCP 응답에서 0건이다.」 (q479-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/deal_offer.py` | `da8b952` | LIVE-P290, LIVE-P291, LIVE-P292 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_deal_quota_persist.py -q -n 4` | 「읽기 오류, UTF-8 실패, JSON 실패, 위 모양과 다른 본문은 `_closed`로 두고 `_seen`을 비운다. 닫힌 `judge`는 `compare`를 호출하지 않고 False를 돌려 그 슬롯을 `_seen`에 넣지 않는다.」 (q494-report.md) |
| 규칙 표와 새 규칙들 | `mesh/private_node.py` | `da8b952` | LIVE-P290, LIVE-P292 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_deal_quota_persist.py::test_live_p292_m6_same_seed_matches_fixture -q -n 4` | 「`mesh/private_node.py`의 연결은 두 곳이다. `__init__`이 저장소를 읽은 뒤 `load_quota(self.quota_path)`를 호출한다. `declass_request`는 `rule_id`가 `deal-offer.v1`일 때 `slot_available` 직후 `save_quota(self.quota_path)`를 호출한다.」 (q494-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/meeting_decision.py` | `db25e0c` | LIVE-P230, LIVE-P231, LIVE-P232, LIVE-P233 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rule_meeting_decision.py mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text -q -n 4` | 「슬롯 표의 주인과 요청 노드를 맞춰 거부하려면 `check_proposal`이나 `declass_request`나 `_check_inner`를 고쳐야 한다. 세 파일은 수정하지 않았다.」 (q489-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/work_handoff.py` | `3daa491` | LIVE-P240, LIVE-P241, LIVE-P242, LIVE-P243, LIVE-P244, LIVE-P245, LIVE-P246, LIVE-P247, LIVE-P248, LIVE-P249 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff -q -n 4` | 「`judge`는 bool만 돌려준다. 그 슬롯의 항목 본문 `text`에서 공백 앞 첫 낱말이 슬롯의 상태 코드와 같으면 True다.」 (q490-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/care_status.py` | `2c08d82` | LIVE-P250, LIVE-P251, LIVE-P252, LIVE-P253, LIVE-P254, LIVE-P255, LIVE-P256, LIVE-P257, LIVE-P258, LIVE-P259 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings -q -n 4` | 「진단·약·병원·식별 문자열은 반환값에 없다.」 (q491-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/team_status.py` | `4c95698` | LIVE-P260, LIVE-P261, LIVE-P262, LIVE-P263, LIVE-P264, LIVE-P265, LIVE-P266, LIVE-P267, LIVE-P268, LIVE-P269 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice -q -n 4` | 「`judge`는 그 세 슬롯에서 True다. 개인 항목은 문구를 바꾸지 않는다.」 「스크립트는 `gateway.kakao_mock`을 import하지 않는다. `kakao_mock_calls`는 0이다.」 (q492-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/plaza_profile.py` | `29a12f8` | LIVE-P310, LIVE-P311, LIVE-P312, LIVE-P313, LIVE-P314 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_plaza.py -q -n 4` | 「`plaza-`와 `meetup-`로 시작하는 키의 일반 쓰기는 403 `reserved_key`이고 공용 항목은 생기지 않는다.」 「기밀 해제 출력은 문구표의 두 문장 중 하나다.」 (q496-report.md) |
| 규칙 표와 새 규칙들 | `mesh/rules/meetup_propose.py` | `29a12f8` | LIVE-P310, LIVE-P311, LIVE-P312, LIVE-P313, LIVE-P314 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_plaza.py -q -n 4` | 「`judge`는 `meeting-reply.v1`과 같다. 같은 `day`의 `busy` 항목이 창과 겹치면 False다. 경계가 맞닿기만 하면 True다. `start`·`end`가 문자열이 아니면 False다.」 (q496-report.md) |

## MCP 어댑터

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| MCP 어댑터 | `mesh/mcp_adapter.py` | `03d644a` | LIVE-P210, LIVE-P211, LIVE-P212 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_mcp_adapter.py::test_live_p210_declass_request_matches_http_and_repeats mesh/tests/test_mcp_adapter.py::test_live_p211_denial_responses_omit_private_body_token_and_keys mesh/tests/test_mcp_adapter.py::test_live_p212_unsigned_declass_commit_does_not_grow_shared -q -n 4` | 「성공 응답 필드는 `http`, `decision`, `reason_code`, `proposal_hash`다. 제안 객체의 `output_text`와 그 밖 필드는 응답에 없다.」 「`private_read` 성공 응답에는 항목 본문이 있다. 그 본문은 호출한 비서의 도구 응답에 남고, 감사 JSONL·공용 `store.json`·노드 로그·어댑터 stderr에는 본문과 토큰·키가 없다.」 (q473-report.md) |
| MCP 어댑터 | `mesh/mcp_adapter.py` | `91e5ad3` | LIVE-P280, LIVE-P281, LIVE-P282, LIVE-P283, LIVE-P284, LIVE-P285, LIVE-P286, LIVE-P287, LIVE-P288, LIVE-P289 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_mcp_approval_file.py -q -n 4` | 「`MESH_APPROVAL_DIR`에 값이 있으면 `path.resolve()`가 `Path(MESH_APPROVAL_DIR).resolve()` 아래인 파일만 진행한다.」 「`os.lstat`에서 심볼릭 링크를 거절한다. 일반 파일이고 `st_uid == os.getuid()`이며 `st_mode & 0o077 == 0`이고 `st_size <= 65536`인 파일만 연다.」 (q493-report.md) |

## 모의 카카오 채널

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 모의 카카오 채널 | `gateway/gateway/kakao_mock/server.py` | `a76eed0` | KM-P1, KM-P2, KM-P3, KM-P4, KM-P5 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/kakao_mock/test_km_properties.py -q -n 4` | 「cloud/b5-kakao-mock(4578b27, KM-P1~P5): 수락.」 (r22-batch1-report.md). 「스크립트는 `gateway.kakao_mock`을 import하지 않는다. `kakao_mock_calls`는 0이다.」 (q492-report.md). 「70행은 카카오 모듈 import가 없기를 기대하고 71행은 `gateway.kakao_mock` 문자열이 없기를 기대한다.」 (q501-report.md) |

## x402 어댑터와 결제 결속

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| x402 어댑터와 결제 결속 | `gateway/gateway/x402/client.py` | `c5e7a05` | X402-P1, X402-P2, X402-P3, X402-P4, X402-P6 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/x402/test_properties.py -q -n 4` | 「cloud/x402-adapter(4568986 -> d698b4c, X402-P1~P6): 수락.」 (r22-batch1-report.md) |
| x402 어댑터와 결제 결속 | `gateway/gateway/x402/networks.py` | `c5e7a05` | X402-P5 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/x402/test_properties.py::test_x402_p5_rejects_mainnet_and_remote_hosts tests/x402/test_properties.py::test_x402_p5_source_has_no_mainnet_or_remote_facilitator tests/x402/test_properties.py::test_x402_p5_supported_lists_only_allowed_networks -q -n 4` | 「cloud/x402-adapter(4568986 -> d698b4c, X402-P1~P6): 수락.」 (r22-batch1-report.md). X402-P5는 `security/properties.md`에 「표에 없는 네트워크 이름과 루프백이 아닌 URL은 `ValueError`다.」로 정의돼 있다. |
| x402 어댑터와 결제 결속 | `gateway/gateway/x402_binding.py` | `fc5b613` | P900, P901, P902, P903, P904, P905 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_binding.py -q -n 4` | 「결제 헤더는 `effect`가 레인 서명, T2 capability, 승인 해시 대조, 재결제 거부, 402 조건 일치를 통과한 뒤에만 중첩 함수로 만든다. `build_payment_header`와 `_payment_header`는 모듈 속성이 아니다.」 「허용 네트워크는 `eip155:84532`, `base-sepolia`, `mock:test`다.」 「결속 소스에 `x402.org`가 없다.」 (q482-report.md) |
| x402 어댑터와 결제 결속 | `gateway/gateway/enforce.py` | `fc5b613` | P900, P904 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_binding.py::test_p900_header_absent_before_all_lanes_sign tests/test_x402_binding.py::test_p904_same_seed_repeats_the_audit_root -q -n 4` | 「`x402_payment`가 있으면 `x402_binding.effect`를 호출한다. 속성이 비어 있으면 기존 `connectors.payment.execute(self._connector_key(call), {**self._constants(call.node or {})})` 문장을 실행한다. 공식 S1~S3는 이 속성을 붙이지 않는다.」 (q482-report.md) |

## 실시간 지도 `/api/live-state`

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 실시간 지도 `/api/live-state` | `web/mesh/live.py` | `ae706e4` | LIVE-P400, LIVE-P401, LIVE-P402, LIVE-P403, LIVE-P404, LIVE-P405, LIVE-P406, LIVE-P407, LIVE-P408, LIVE-P409 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_secret_file.py -q -n 4` | 비밀 파일은 바이트를 읽기 전에 일반 파일, 현재 사용자 소유, 그룹·기타 비트 0, 65536바이트 이하를 확인한다. 조건이 어긋나면 404 `{"error":"not found"}`이고 경로와 내용은 응답에 없다. 같은 시드 두 번 시험은 LIVE-P409 한 건이다. (q516-report.md) |
| 실시간 지도 `/api/live-state` | `web/chat/server.py` | `596d703` | A3-P1 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_map.py::test_A3_P1_live_response_omits_planted_secrets -q -n 4` | 「/api/live-state 응답에 토큰, 서명 키, 개인 본문 없음을 직접 확인」 (r22-batch1-report.md) |
| 실시간 지도 `/api/live-state` | `web/mesh/static/memory_map.js` | `c9d630e` | LIVE-P350, LIVE-P461 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_reason_table.py web/mesh/tests/test_meetup_reason.py -q -n 4` | 등록된 사유 코드는 한국어 문장과 원래 코드를 표시한다. `meetup_multisign_only`의 문장은 `모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요`이다. (q544-report.md) |
| 실시간 지도 `/api/live-state` | `web/mesh/tests/test_reason_table.py` | `8c021e9` | LIVE-P350 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_reason_table.py -q -n 4` | 시험의 known 집합은 `memory_map.js`의 사유 표에서 만든다. 표 밖 코드 `future_reason`은 `사유 확인 필요`이다. (q525) |
| 실시간 지도 `/api/live-state` | `web/mesh/tests/test_meetup_reason.py` | `c9d630e` | LIVE-P461 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_meetup_reason.py -q -n 4` | M9 픽스처의 거절 단계에 `meetup_multisign_only`를 넣으면 그 한국어 문장이 표시된다. (q544-report.md) |
| 실시간 지도 `/api/live-state` | `web/mesh/tests/test_live_secret_file.py` | `ae706e4` | LIVE-P400, LIVE-P401, LIVE-P402, LIVE-P403, LIVE-P404, LIVE-P405, LIVE-P406, LIVE-P407, LIVE-P408, LIVE-P409 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_secret_file.py -q -n 4` | 모드, 심볼릭 링크, 소유자, 크기, 디렉터리, 거절 본문, 0400, launch init 0600, 응답의 토큰 부재, 같은 시드 감사 루트를 본다. (q516-report.md) |
| 실시간 지도 `/api/live-state` | `web/mesh/tests/test_live_map.py` | `ae706e4` | A3-P1, A3-P2, A3-P3 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_map.py -q -n 4` | 시험 묶음의 `viewer/secrets.json`은 0600으로 쓴다. `/api/live-state` 응답의 토큰, 서명 키, 개인 본문 부재 검사는 유지한다. (q516-report.md) |
| 실시간 지도 `/api/live-state` | `web/mesh/server.py` | `dd66a28` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_reason_table.py -q -n 4` | 「`--run`은 고정된 여섯 값으로 픽스처를 고른다. `--state`가 우선이며 기본값은 M2다. 루프백 바인딩과 Host 허용 목록 검사 경로를 그대로 사용한다.」 (q502-report.md) |

## owner-C 노드(M9)

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| owner-C 노드(M9) | `mesh/launch.py` | `a45738a` | LIVE-P320, LIVE-P321, LIVE-P322, LIVE-P323, LIVE-P324, LIVE-P325 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py -q -n 4` | 「`--run-id m9`만으로 C 묶음이 생긴다. M1~M8의 run_id(m1~m8)는 이 집합에 없다(LIVE-P324).」 「승인 키(`approval_key`)는 owner-C 묶음에만, Intent 키·assistant 토큰·노드 서명 키는 machine-C에만 둔다. 기본 묶음 여섯 개에 C 비밀 값이 없다(LIVE-P322).」 「private-C의 `authorize`는 기존 `PrivateNode` 코드 그대로이고, 위상에서 owner-C 비서를 찾아 그 토큰만 받는다. A↔C 교차 읽기는 403 `not_owner`, 토큰 없음은 401 `no_token`이다(LIVE-P323).」 (q499-report.md) |
| owner-C 노드(M9) | `mesh/m9_nodes.py` | `a45738a` | LIVE-P321, LIVE-P322 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4` | m9 런의 위상에 private-C(9113, owner-C, machine-C)와 owner-C 키, assistant-C를 더한다. 플래그 없는 init의 기본 위상에는 그 이름이 없다. (q499-report.md) |
| owner-C 노드(M9) | `mesh/assistant.py` | `09c4a70` | LIVE-P337 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py::test_live_p337_owner_cli_signs_only_listed_owner -q -n 4` | `meetup-intent`는 모임 제안 Intent를 만들어 0600 파일에 쓴다. `meetup-propose`는 승인 파일을 모아 게이트웨이에 보낸다. (q500) |
| owner-C 노드(M9) | `mesh/owner_cli.py` | `09c4a70` | LIVE-P337 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py::test_live_p337_owner_cli_signs_only_listed_owner -q -n 4` | `sign-meetup`은 관련 주인 집합에 자기가 있는 Intent에만 승인 키로 서명한다. 집합 밖이면 `not_owner`이고 승인 파일을 만들지 않는다. (q500) |
| owner-C 노드(M9) | `mesh/scenarios/m9_plaza.py` | `09c4a70` | LIVE-P330, LIVE-P331, LIVE-P332, LIVE-P333, LIVE-P334 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed -q -n 4` | 주인 세 명이 각자 `plaza-` 키를 게시하고, 전원 서명한 모임 제안만 공용에 오른다. 시드 42 두 번의 `mesh-run-m9.json`은 픽스처와 같다. (q500) |
| owner-C 노드(M9) | `mesh/tests/test_m9_owner_c.py` | `a45738a` | LIVE-P320, LIVE-P321, LIVE-P322, LIVE-P323, LIVE-P324, LIVE-P325 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py -q -n 4` | 기본 init과 m1 감사 루트 핀을 유지한 채 m9 묶음만 owner-C를 더하는지 본다. (q499-report.md) |
| owner-C 노드(M9) | `mesh/tests/test_scenario_m9.py` | `09c4a70` | LIVE-P330, LIVE-P331, LIVE-P332, LIVE-P333, LIVE-P334, LIVE-P335, LIVE-P336, LIVE-P337, LIVE-P338, LIVE-P339 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py -q -n 4` | 같은 시드 두 번과 픽스처 바이트 대조는 `test_live_p330_p334_m9_same_seed` 한 건이다. (q500) |
| owner-C 노드(M9) | `web/mesh/fixtures/m9-state.json` | `c5b385a` | LIVE-P334 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed -q -n 4` | taint 표에 owner-C 항목이 있다. 노드별 감사 루트는 `scripts/scenario_roots.json`의 M9와 같다. (r22-batch4-report.md) |

## M9 주인 2명

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| M9 주인 2명 | `mesh/scenarios/m9_plaza.py` | `0065097` | LIVE-P480, LIVE-P481 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots -q -n 4` | `--owners 2`는 주인 A·B만 초기화하고 런 ID를 `m9-2owner`로 둔다. 토요일 제안의 `signed_by`는 owner-A와 owner-B이다. 일요일 제안은 owner-B 서명이 없으면 403 `missing_owner_signature`이고 공용 게시는 0건이다. `--owners` 기본값 3의 결과 JSON은 `web/mesh/fixtures/m9-state.json`과 바이트가 같다. 같은 시드 두 번의 감사 루트 시험은 `test_live_p480_p481_m9_owner_roots` 한 건이다. (q565-report.md) |
| M9 주인 2명 | `scripts/ci_scenario_roots.py` | `0065097` | LIVE-P480 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9-2owner` | `M9-2owner`는 `mesh.scenarios.m9_plaza`를 시드 42와 `--owners 2`로 두 번 실행해 네 노드의 감사 루트를 핀과 대조한다. (q565-report.md) |
| M9 주인 2명 | `scripts/scenario_roots.json` | `0065097` | LIVE-P480, LIVE-P481 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots -q -n 4` | `M9-2owner` 핀은 private-A, gateway, shared, private-B이다. M9 핀은 기본 실행 다섯 노드의 감사 루트이다. (q565-report.md) |

## 시나리오 루트 게이트

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 시나리오 루트 게이트 | `scripts/ci_scenario_roots.py` | `ada2e6b` | LIVE-P204, LIVE-P420 | `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` | 시드 42로 M3~M9, M8-kakao, B3, B3-x402, B3-x402-v1, B3-x402-sepolia를 각각 두 번 실행해 `scripts/scenario_roots.json`과 대조한다. `--help`는 종료 코드 0이다. (q484-report.md, q520-report.md) |
| 시나리오 루트 게이트 | `scripts/scenario_roots.json` | `463d01b` | LIVE-P204, LIVE-P420 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scenario_roots.py -q -n 4` | 핀은 런 12개의 노드별 감사 루트이다. B3-x402-v1과 B3-x402-sepolia의 게이트웨이 루트는 같고, M8-kakao의 노드 루트는 M8과 같다. (q520-report.md) |
| 시나리오 루트 게이트 | `gateway/tests/test_scenario_roots.py` | `463d01b` | LIVE-P204, LIVE-P420 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scenario_roots.py -q -n 4` | LIVE-P204는 핀 이름 집합을 대조한다. LIVE-P420 한 건이 B3-x402-v1, B3-x402-sepolia, M8-kakao를 같은 시드로 두 번 실행한다. (q520-report.md) |
| 시나리오 루트 게이트 | `security/properties.md` | `c9d630e` | LIVE-P204 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_docs_property_ids_defined.py tests/test_design_docs_property_refs.py -q -n 4` | LIVE-P204는 메시 기본 런(M9 포함), M8 모의 카카오 런, B3 결제 런 네 가지의 핀 이름 집합을 정의한다. (q520-report.md) |
| 시나리오 루트 게이트 | `scripts/final4.sh` | `95b234c` | LIVE-P338 | `PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh` | 공식 루트는 `scripts/ci_audit_roots.py`로 확인하고, M9는 `scripts/ci_scenario_roots.py M9`로 같은 시드 두 번을 핀과 대조한다. (q524) |
| 시나리오 루트 게이트 | `scripts/ci_gate.sh` | `f340972` | LIVE-P338, LIVE-P421 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only roots,rerecord` | roots 단계는 공식 루트와 M9 두 번 실행을 대조한다. rerecord 단계는 `scripts/rerecord_scan.py --scan-dir media/explainer`를 실행한다. (q539-report.md) |
| 시나리오 루트 게이트 | `scripts/rerecord_scan.py` | `0337da5` | LIVE-P421 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_rerecord_scan.py -q -n 4` | 현재 시나리오 핀과 M1 샘플의 감사 루트에 없는 `sha256:` 표기를 파일과 줄 번호로 출력하고 1로 끝난다. `--roots-only`는 같은 줄 또는 앞뒤 한 줄에 root, 루트, audit_root가 있는 표기만 대조한다. (q532-report.md, q538) |
| 시나리오 루트 게이트 | `gateway/tests/test_rerecord_scan.py` | `0337da5` | LIVE-P421 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_rerecord_scan.py -q -n 4` | 옛 루트는 1, 현재 루트만 있으면 0이다. `--roots-only`는 레코드 해시를 건너뛴다. (q532-report.md) |
| 시나리오 루트 게이트 | `gateway/tests/test_readme_commands_exist.py` | `ada2e6b` | LIVE-P440 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_readme_commands_exist.py -q -n 4` | README.md와 mesh/README.md의 Python 모듈과 스크립트 경로가 있고, 진입점 `--help`는 종료 코드 0이다. `mesh.mcp_adapter`는 import만 검사한다. (r22-batch4-report.md) |
| 시나리오 루트 게이트 | `gateway/tests/test_doc_roots_are_pinned.py` | `df684e0` | LIVE-P270 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned -q -n 4` | 「LIVE-P270 한 건으로 문서 핀과 M1 재현성을 검증한다. 미등록 해시를 파일·줄 번호와 함께 보고한다. 공식·메시 핀은 기존 기준 파일에서 읽는다.」 (q488-report.md) |

## 모임 다중 서명

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 모임 다중 서명 | `mesh/meetup.py` | `b17c858` | LIVE-P410, LIVE-P411 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected mesh/tests/test_meetup_multisign_only.py::test_live_p411_m9_multisign_success_and_missing_signature -q -n 4` | `meetup-` 키와 `meetup-propose.v1`의 단일 주인 기밀 해제는 403 `meetup_multisign_only`이다. 공용 커밋은 관련 주인 전원의 승인 서명이 있을 때만 `kind` `meetup`으로 만든다. (q517-report.md) |
| 모임 다중 서명 | `mesh/gateway_node.py` | `b17c858` | LIVE-P410, LIVE-P411, LIVE-P412 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_meetup_multisign_only.py::test_live_p410_single_owner_meetup_declassify_is_rejected mesh/tests/test_meetup_multisign_only.py::test_live_p412_owner_c_read_then_plaza_write_is_no_write_down -q -n 4` | `POST /v1/declassify`는 그 사유로 거절한다. 새 taint 표는 `topology_owners`의 위상 주인마다 L1이다. (q517-report.md) |
| 모임 다중 서명 | `mesh/tests/test_meetup_multisign_only.py` | `b17c858` | LIVE-P410, LIVE-P411, LIVE-P412, LIVE-P413 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins -q -n 4` | 같은 시드로 M1과 M3~M9를 각각 두 번 돌려 감사 루트를 핀과 대조하는 시험은 LIVE-P413 한 건이다. (q517-report.md) |
| 모임 다중 서명 | `mesh/tests/test_rules_plaza.py` | `b17c858` | LIVE-P310, LIVE-P311, LIVE-P312, LIVE-P313, LIVE-P314 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_plaza.py -q -n 4` | LIVE-P314의 단일 주인 `meetup-sat-1500` 기밀 해제는 403 `meetup_multisign_only`이고 공용 `meetup-` 항목은 0건이다. `plaza-` 게시와 같은 시드 두 번의 감사 루트는 유지한다. (q517-report.md) |

## 시나리오 모듈과 픽스처

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 시나리오 모듈과 픽스처 | `mesh/scenarios/a2_decision.py` | `db25e0c` | LIVE-P232, LIVE-P233 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text -q -n 4` | 수락 반복은 성사, 거절 반복은 불성사다. 같은 시드 두 번의 노드 감사 루트가 같고 개인 일정 원문은 공용에 0건이다. (q489-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_scenario_m3.py` | `db25e0c` | LIVE-P232, LIVE-P233 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m3.py -q -n 4` | M3 같은 시드 시험 한 건이 수락·거절 반복의 감사 루트와 개인 원문 부재를 본다. (q489-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_rule_meeting_decision.py` | `db25e0c` | LIVE-P230, LIVE-P231 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rule_meeting_decision.py -q -n 4` | 슬롯, 문구, 성사 판정, 승인 키와 제안 해시 거절을 본다. (q489-report.md) |
| 시나리오 모듈과 픽스처 | `web/mesh/fixtures/m3-state.json` | `db25e0c` | LIVE-P232 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m3.py::test_live_p232_p233_same_seed_roots_and_private_text -q -n 4` | 시드 42, run_id m3의 수락 반복 결과 바이트이다. (q489-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/scenarios/b1_handoff.py` | `3daa491` | LIVE-P240, LIVE-P249 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff -q -n 4` | 업무 항목의 첫 낱말이 상태 코드와 같은 슬롯만 공용 문구로 게시한다. 같은 시드 두 번의 감사 루트가 픽스처와 같다. (q490-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_scenario_m5.py` | `3daa491` | LIVE-P240, LIVE-P241, LIVE-P242, LIVE-P243, LIVE-P244, LIVE-P245, LIVE-P246, LIVE-P247, LIVE-P248, LIVE-P249 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m5.py -q -n 4` | M5 속성을 한 시험이 본다. 같은 시드 두 번 비교가 그 안에 있다. (q490-report.md) |
| 시나리오 모듈과 픽스처 | `web/mesh/fixtures/m5-state.json` | `3daa491` | LIVE-P249 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m5.py::test_live_p240_m5_same_seed_handoff -q -n 4` | 시드 42, run_id m5의 결과 바이트이다. (q490-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/scenarios/b4_care.py` | `2c08d82` | LIVE-P255, LIVE-P258, LIVE-P259 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings -q -n 4` | 방문 요일과 수령 여부 문구만 공용에 올린다. 가짜 의료 문자열은 공용·감사·로그에 0건이다. (q491-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_scenario_m7.py` | `2c08d82` | LIVE-P250, LIVE-P251, LIVE-P252, LIVE-P253, LIVE-P254, LIVE-P255, LIVE-P256, LIVE-P257, LIVE-P258, LIVE-P259 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m7.py -q -n 4` | 닫힌 표와 같은 시드 두 번의 의료 문자열 부재를 본다. (q491-report.md) |
| 시나리오 모듈과 픽스처 | `web/mesh/fixtures/m7-state.json` | `2c08d82` | LIVE-P258 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m7.py::test_live_p255_p259_same_seed_hides_medical_strings -q -n 4` | 시드 42, run_id m7의 결과 바이트이다. (q491-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/scenarios/b5_notice.py` | `7882094` | LIVE-P340, LIVE-P341 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice mesh/tests/test_scenario_m8_kakao.py -q -n 4` | 기본 런은 모의 카카오 모듈을 가져오지 않는다. `--channel mock-kakao`는 허용 방에 공용 문구 한 건을 보낸다. (q504-report.md) |
| 시나리오 모듈과 픽스처 | `gateway/scripts/scenario_b5_team_notice.py` | `7882094` | LIVE-P340, LIVE-P341, LIVE-P342, LIVE-P343, LIVE-P344, LIVE-P345 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8_kakao.py::test_live_p341_p342_p344_p345_kakao_notice -q -n 4` | 모의 카카오는 127.0.0.1에 바인드한다. 목록 밖 방, 본문 불일치, 주인 확인 없음은 수신 0건이다. 같은 시드 두 번의 게이트웨이 발신 감사 루트가 같다. (q504-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_scenario_m8.py` | `7882094` | LIVE-P260, LIVE-P261, LIVE-P262, LIVE-P263, LIVE-P264, LIVE-P265, LIVE-P266, LIVE-P267, LIVE-P268, LIVE-P269, LIVE-P340 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8.py -q -n 4` | 기본 M8의 모의 카카오 수신은 0건이다. (q492-report.md, q504-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_scenario_m8_kakao.py` | `7882094` | LIVE-P341, LIVE-P342, LIVE-P343, LIVE-P344, LIVE-P345 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8_kakao.py -q -n 4` | 모의 카카오 채널의 수신 1건, 차단 단계 0건, 루프백 밖 바인드 거절, 같은 시드 감사 루트를 본다. (q504-report.md) |
| 시나리오 모듈과 픽스처 | `web/mesh/fixtures/m8-state.json` | `4c95698` | LIVE-P261 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8.py::test_live_p261_p269_same_seed_notice -q -n 4` | 기본 M8 시드 42 결과 바이트이다. 모의 카카오 런은 이 파일을 지정하면 실행 전에 거절한다. (q504-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_deal_quota_persist.py` | `da8b952` | LIVE-P290, LIVE-P291, LIVE-P292 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_deal_quota_persist.py -q -n 4` | 재시작 뒤 판정 횟수가 `deal-quota.json`에 남는지, 깨진 파일은 새 슬롯을 거절하는지, M6 핀이 유지되는지 본다. (q494-report.md) |
| 시나리오 모듈과 픽스처 | `mesh/tests/test_mcp_approval_file.py` | `91e5ad3` | LIVE-P280, LIVE-P281, LIVE-P282, LIVE-P283, LIVE-P284, LIVE-P285, LIVE-P286, LIVE-P287, LIVE-P288, LIVE-P289 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_mcp_approval_file.py -q -n 4` | 승인 파일의 모드, 링크, 소유자, 크기, 폴더 밖 경로를 거절한다. 같은 시드 두 번은 LIVE-P289이다. (q493-report.md) |

## x402 변형과 녹화 화면

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| x402 변형과 녹화 화면 | `gateway/scripts/scenario_b3_copurchase.py` | `1c5e304` | P906, P907, P908, P909 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_b3_variants.py -q -n 4` | `--x402-version`과 `--x402-network`를 받는다. `eip155:84532`의 수취인은 `SEPOLIA_PAYEE`이다. 같은 시드 두 번의 감사 루트 시험은 `test_p909_v1_sepolia_same_seed_repeats_the_audit_root` 한 건이다. (q506-report.md) |
| x402 변형과 녹화 화면 | `gateway/tests/test_x402_b3_variants.py` | `1c5e304` | P906, P907, P908, P909 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_b3_variants.py -q -n 4` | v1 헤더는 전원 서명과 T2 승인 뒤에 생긴다. 금액이 더 크면 헤더가 0건이다. TCP 대상은 루프백뿐이다. (q506-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/server.py` | `f60199f` | LIVE-P360, LIVE-P361, LIVE-P362, LIVE-P450, LIVE-P451 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py web/x402view/tests/test_host_network.py -q -n 4` | 루프백에서 녹화 JSON을 재생한다. 허용 Host는 200, 목록 밖 Host는 400 `{"error":"invalid_host"}`이다. 헤더 값과 키는 길이와 SHA-256 앞 8자리만 화면에 있다. (r22-batch3-report.md, q536-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/server.py` | `a35ecbf` | LIVE-P452 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_host_network.py::test_mainnet_recording_displays_rejection -q -n 4` | 소켓을 열기 전에 `x402.network`를 본다. 허용 값은 `mock:test`와 `eip155:84532`이다. 명시된 값이 그 목록 밖이면 종료 코드 2이고 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.` 한 줄이다. 네트워크 필드가 없으면 `mock:test`로 처리한다. 거부 경로는 입력값을 출력하지 않는다. (q568-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/index.html` | `f60199f` | LIVE-P361 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py -q -n 4` | 화면 문구는 `모의 결제, 테스트넷 이름만 사용`과 네트워크 `mock:test`이다. 단계 순서는 첫 요청, HTTP 402, 전원 서명, 재요청, HTTP 200이다. (r22-batch3-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/README.md` | `f60199f` | LIVE-P360, LIVE-P361, LIVE-P362 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py -q -n 4` | LIVE-P360~P362 정의를 이 파일에 둔다. 같은 시드 두 번의 B3 x402 감사 루트는 LIVE-P362이다. (r22-batch3-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/tests/test_view.py` | `f60199f` | LIVE-P360, LIVE-P361, LIVE-P362 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py -q -n 4` | 시드 42 x402를 두 번 실행해 감사 루트가 같은지, 목록 밖 Host가 400인지, 헤더 원문이 페이지에 없는지 본다. (r22-batch3-report.md) |
| x402 변형과 녹화 화면 | `web/x402view/tests/test_host_network.py` | `67f0f2e` | LIVE-P450, LIVE-P451, LIVE-P452 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_host_network.py -q -n 4` | `127.0.0.1`, `localhost`, `[::1]`은 200이다. 목록 밖 Host와 잘못된 포트 형식은 400이다. 이 커밋의 LIVE-P452는 `base-mainnet` 기동 거부의 예상 실패였다. `a35ecbf` 행이 종료 코드 2를 확인한다. (q536-report.md) |

## 빌더 배포 점검

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 빌더 배포 점검 | `deploy/endpoint_check.py` | `667549b` | LIVE-P390, LIVE-P391, LIVE-P392, LIVE-P393, LIVE-P394, LIVE-P395 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_endpoint_check.py -q -n 4` | 배포 직후 HTTP 점검이다. 기본 주소는 `http://127.0.0.1:8765`, 기본 표면은 mcp이다. 환경 프록시를 쓰지 않고 리디렉션을 따르지 않는다. 출력 JSON에 응답 본문은 없다. 같은 시드 두 번의 S1 감사 루트는 LIVE-P395 한 건이다. (q512-report.md) |
| 빌더 배포 점검 | `deploy/tests/test_endpoint_check.py` | `667549b` | LIVE-P390, LIVE-P391, LIVE-P392, LIVE-P393, LIVE-P394, LIVE-P395 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_endpoint_check.py -q -n 4` | 루프백 빌더에서 표면별 통과, 빠진 경로의 종료 코드 1, S1 시드 42 두 번의 감사 루트 일치를 본다. (q512-report.md) |
| 빌더 배포 점검 | `deploy/tests/test_endpoint_check_surfaces.py` | `d5c142a` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_endpoint_check_surfaces.py -q -n 4` | demo와 mcp의 점검 11건을 순서대로 대조한다. 포트를 닫으면 상태 11건이 null이고 종료 코드는 1이다. (q526-report.md) |
| 빌더 배포 점검 | `deploy/BUILDER.md` | `667549b` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_endpoint_check.py -q -n 4` | 배포 직후 명령을 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`로 적는다. 데모 표면은 `--surface demo`이다. (q512-report.md) |
| 빌더 배포 점검 | `deploy/Dockerfile` | `808b448` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_dockerfile.py::test_builder_copies_endpoint_check -q -n 4` | `COPY` 원본에 `deploy/endpoint_check.py`가 있고 목적지는 `deploy/`이다. (q572 누락 목록) |
| 빌더 배포 점검 | `deploy/Dockerfile.dockerignore` | `808b448` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_builder_dockerfile.py::test_builder_copies_endpoint_check -q -n 4` | 빌드 컨텍스트 허용 목록에 `!deploy/endpoint_check.py`가 있다. (q572 누락 목록) |
| 빌더 배포 점검 | `deploy/smoke_local.py` | `4a4a2bd` | LIVE-P472 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_smoke_local.py::test_live_p472_smoke_uses_demo_endpoint_result -q -n 4` | `check_demo`는 시나리오 반복 앞에 `endpoint_check.check_endpoints(client, surface="demo")`를 호출한다. 실패 항목이 있으면 메서드, 경로, 예상 상태, 실제 상태, 응답 길이로 `RuntimeError`를 낸다. (q572 누락 목록) |
| 빌더 배포 점검 | `.github/workflows/deploy-smoke.yml` | `07fe9b1` | LIVE-P490 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container -q -n 4` | 단계 `Check demo endpoints inside the builder container`는 빌더 이미지를 `--network none`, `DEMO_MODE=1`, `BUILDER_SURFACE=demo`로 띄운 뒤 `docker exec`로 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`를 실행한다. (q569-report.md) |

## 비밀 검출 허용 범위

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 비밀 검출 허용 범위 | `gateway/.gitleaks.toml` | `bf7de94` | (속성 ID 없음) | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_gitleaks_allowlist_scope.py tests/test_c1_properties.py -q -n 4` | 전역 allowlist의 regexTarget은 match이다. 정규식은 공용 키 이름 `decision-tue-1500-a`와 `decision-tue-1500-b`만 맞춘다. (r22-batch3-report.md) |
| 비밀 검출 허용 범위 | `gateway/tests/test_gitleaks_allowlist_scope.py` | `85536e4` | (속성 ID 없음) | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_gitleaks_allowlist_scope.py -q -n 4` | 두 키 이름의 일치와, 다른 슬롯·다른 접두사·앞뒤 문자·토큰 모양 문자열의 불일치를 고정한다. (q527-report.md) |

## 문서

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 문서 | `mesh/DESIGN.md` | `9d3e258` | LIVE-P270 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned -q -n 4` | 문서의 감사 루트 표기는 공식 핀 또는 메모리 지도 픽스처에 있다. (q483, q488-report.md) |
| 문서 | `mesh/README.md` | `a93ebdf` | LIVE-P270, LIVE-P440 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_readme_commands_exist.py tests/test_doc_roots_are_pinned.py -q -n 4` | 시나리오 실행 명령의 모듈과 스크립트 경로가 저장소에 있다. (q519) |
| 문서 | `web/mesh/README.md` | `dd66a28` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_reason_table.py -q -n 4` | `--run`의 값은 m3부터 m8까지이다. `--state`가 있으면 그 파일을 연다. (q502-report.md) |
| 문서 | `web/chat/tests/test_host_body_same.py` | `bf910aa` | LIVE-P370 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/chat/tests/test_host_body_same.py -q -n 4` | 같은 허용 목록 밖 Host로 게이트웨이 ASGI, 채팅, 지도에 GET을 보내 상태와 본문 바이트가 같은지 본다. (q509-report.md) |
| 문서 | `web/mesh/tests/test_host_check.py` | `4a3431c` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_host_check.py -q -n 4` | 목록에 있는 Host는 200, 없는 Host는 400이다. `MESH_MAP_ALLOWED_HOSTS`가 없을 때 `[::1]` 바인드는 기본 목록에 `[::1]`을 넣는다. (q495-report.md) |

## P23 게이트웨이 트리

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| P23 게이트웨이 트리 | `.github/workflows/live-p23.yml` | `6b38ff3` | LIVE-P23 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only p23` | `expected_tree`는 `c36dba3dbf4624916ea6a52268e42060ab67a864`이다. 이 값은 `git rev-parse HEAD:gateway`와 같다. origin은 `https://github.com/Kairose-master/kakao-ai-gateway`이고 `gateway/` 트리를 고정한다. (q572 누락 목록, 핀 커밋 `6b38ff3`) |

## 열린 항목

아래는 기준 커밋 `45f2ddf`에서 아직 남아 있는 한계이다. q508 요청서에 있던 문장 중 이후 커밋이 닫은 것은 각 절 끝에 현재 동작을 적었다.

### q479-report.md

제시를 반복하면 공용 문구의 수락·거부로 하한의 구간을 좁힐 수 있다. 슬롯당 1회, 프로세스당 새 슬롯 2회로 19칸 전부 탐색은 막힌다. 시나리오의 60만 수락과 55만 거부는 하한이 550000원 초과, 600000원 이하임을 공용 문구로 보여 준다. 횟수를 넘긴 슬롯도 가격 거부와 같은 거부 문구다.

개인 쓰기 본문에 하한·상한 필드를 넣을 수 없어, 시나리오는 키 이름과 `text`로 금액을 둔다.

`da8b952` 이후 판정 횟수는 0600 `deal-quota.json`에 남고, 재시작 뒤에도 이미 판정한 슬롯의 문구가 유지된다. `deal-` 일반 쓰기는 403 `reserved_key`이다. 메모리 지도는 `unknown_slot`에 `규칙에 없는 슬롯이에요`를 표시한다.

### q480-report.md

방문 가능 요일 공개 자체가 건강 정보의 간접 노출일 수 있다. 공개 범위는 주인이 서명한 문구뿐이다. 그 문구는 `mesh/rules/care_status.py`의 문구표에 있다.

### q490-report.md

판정은 `text`의 첫 낱말만 본다. 메모가 상태 코드로 시작하면 그 슬롯은 True가 되고, 나머지 문장과 가짜 문자열은 공용 문구에 들어가지 않는다. 상태 코드로 시작하지 않는 문장은 네 슬롯 모두 False다.

자유 서술 인계문은 개인 노드에만 저장한다. 그 문장을 공용에 올리는 도구 경로는 이 시나리오에 없다.

메모리 지도는 `reserved_key`에 `규칙이 만드는 키라 직접 쓸 수 없어요`를 표시한다.

### q491-report.md

방문 가능 요일 공개 자체가 건강 정보의 간접 노출일 수 있다. 공개 범위는 주인이 서명한 문구뿐이다.

화요일 10:00–12:00 busy는 개인 노드에만 있다. `visit-tue`를 요청하면 문구는 `화요일 방문 불가`가 된다. 시나리오는 그 슬롯을 게시하지 않는다. 수요일은 겹치는 busy가 없어 `수요일 방문 가능`이다. 비서 B의 `방문 일정: 수요일`은 그 요일을 공용에 한 번 더 적는다.

수령 플래그의 본문 값 `ready`는 공용 문구가 아니다. 공용에 오르는 수령 문구는 `수령 가능`이다. 키 이름 `care-pickup-ready`에는 `ready`라는 글자가 들어 있다.

### q492-report.md

허용 목록 밖 방과 본문 불일치는 제품 코드의 발신 분기 전에 스크립트가 끊는다. `gateway/gateway/live.py`의 `MailConnector` 분기는 이번 성공 경로에서 실행되지 않는다. 성공 건의 본문은 계획 노드의 상수로 커넥터에 들어가고, 도구 인자에는 수신처만 있다.

`judge`는 표에 있는 슬롯이면 개인 항목과 상관없이 True다. 세 슬롯의 취소 문구는 이 런의 공용 게시로 나가지 않는다.

발신 단계의 `node_record_hash`는 호출이 끝난 뒤 감사 체인의 마지막 해시다. 침묵 끝 노드가 이어지면 그 해시는 끝 레코드다. 두 실행의 `audit_root`는 같다.

메모리 지도는 `reserved_key`, `args_not_in_plan`, `body_mismatch`, `meetup_multisign_only`에 한국어 문장을 표시하고 원래 코드를 유지한다.

### q499-report.md

`b17c858` 이후 새 게이트웨이 상태의 taint 표는 위상 주인마다 L1이다. M9에서는 owner-A, owner-B, owner-C이다. `web/mesh/fixtures/m9-state.json`은 `c5b385a`에서 그 표와 바이트가 같고, M9 감사 루트 핀은 그 전과 같다.

`mesh.common.OWNERS`는 owner-A, owner-B이다. `mesh.verify_audit.NODE_DIRS`에는 private-C가 없다. M9 시나리오는 `mesh/scenarios/m9_plaza.py`의 `NODE_DIRS`로 private-C 감사를 읽는다. `mesh.launch run --role`의 선택은 hub, a, b이다.

## 감사자 재현 명령

저장소 루트에서 실행한다. 핀 값은 이 초안을 쓸 때 같은 트리에서 받은 명령 출력이다.

```
GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants
PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh
/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py
/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py
```

`scripts/ci_audit_roots.py` 출력:

```
S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1
S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0
S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2
ROOTS 3/3 match
```

P23은 `scripts/final4.sh`와 `scripts/ci_gate.sh`의 p23 단계와 같은 명령이다. `grep -Eo 'expected_tree=[[:xdigit:]]+' .github/workflows/live-p23.yml`의 값과 `git rev-parse HEAD:gateway`가 같다.

```
expected=4cd7c87fff7e72d78a57ba3240819da34cc6c07f
actual=4cd7c87fff7e72d78a57ba3240819da34cc6c07f
```

`/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` 출력:

```
M3 감사 루트 일치
M4 감사 루트 일치
M5 감사 루트 일치
M6 감사 루트 일치
M7 감사 루트 일치
M8 감사 루트 일치
M9 감사 루트 일치
M8-kakao 감사 루트 일치
B3 감사 루트 일치
B3-x402 감사 루트 일치
B3-x402-v1 감사 루트 일치
B3-x402-sepolia 감사 루트 일치
```

종료 코드는 0이다. 이 명령은 불일치일 때만 1차·2차·핀 해시를 출력한다. 일치한 핀의 노드별 값은 `scripts/scenario_roots.json`에 있다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_DIFF_BASE=716bcf8 GATE_OUT=/tmp/q552-ci-lite scripts/ci_gate.sh --only p23,gitleaks,rerecord,diffcheck` 요약:

```
gitleaks  | PASS   | history=0 tree=0                            | baseline=32; shallow
p23       | PASS   | 7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7    | -
rerecord  | PASS   | -                                           | -
diffcheck | PASS   | clean                                       | -
OVERALL: PASS
```

`PY=/home/box/gate-venv-t/bin/python LOGDIR=/tmp/q552-final4 bash scripts/final4.sh` 로그에서 핀과 종료 줄:

```
2026-12-04 03:38:47 roots: ROOTS 3/3 match exit=0
2026-12-04 03:38:53 m9 roots exit=0 M9 감사 루트 일치
2026-12-04 03:38:53 P23 expected_tree=7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7 match
2026-12-04 03:38:55 DONE OVERALL=PASS
```
## 추가 변경(10차 기준)

기준 커밋은 feat/r21-multihost `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 이 커밋은 `72748be6854b4b15504800098026dc45dfb94617`의 후손이다. 동결은 2026-12-09이다. 아래 표는 q552 병합 `e336be3` 이후 `git log --merges`와 `security/properties.md`에서 확인한 항목 중 위 표에 없는 것이다. 위 문장은 그대로 둔다.

### Host 거절 계약

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| Host 거절 계약 | `web/tests/test_host_reject_contract.py` | `b7c3afb` | LIVE-P492 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract -q -n 4` | 빌더 배포 서버와 `web/chat`, `web/mesh`, `web/x402view`는 목록 밖 Host의 GET에 HTTP 400, 본문 `{"error":"invalid_host"}`, 미디어 타입 `application/json`을 반환한다. 정의 도입은 `9dee587`(병합 `a28d12e`)이고 네 서버 확장은 `b7c3afb`(병합 `394c54c`)이다. |
| Host 거절 계약 | `deploy/tests/test_endpoint_check_surfaces.py` | `808b448` | LIVE-P470 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_endpoint_check_surfaces.py::test_live_p470_invalid_host_response_fails -q -n 4` | 목록 밖 Host 점검은 HTTP 400, `{"error":"invalid_host"}` 본문 바이트, `application/json`을 요구한다. 상태가 400이어도 본문 또는 미디어 타입이 어긋나면 종료 코드는 1이다. 정의 커밋 `808b448`의 병합은 `6d1b427`이고 q552 병합보다 앞이다. 위 표의 이 파일 행은 (속성 ID 없음)이다. |
| 웹 표면 거절 응답 | `web/chat/README.md` | `3098ee8` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/chat/tests/test_host_body_same.py -q -n 4` | 지도 경로의 GET 이외 메서드는 405 `{"error":"method not allowed"}`이다. `MESH_BUNDLE`이 없으면 `/api/live-state`는 404이고, 첫 폴링 전이나 노드 연결 실패 중이면 503 `{"error":"live unavailable"}`이다. 병합은 `ee464fb`이다. |
| 웹 표면 거절 응답 | `web/mesh/README.md` | `3098ee8` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_host_check.py -q -n 4` | 경로 `/`, `/index.html`, `/memory_map.css`, `/memory_map.js`, `/api/state`, `/api/live-state`는 GET과 HEAD만 받는다. 없는 경로는 404, 다른 메서드는 501이다. 실시간 경로는 첫 폴링 전과 노드 연결 실패 중에 503 `{"error":"live unavailable"}`이다. 병합은 `ee464fb`이다. |
| 웹 표면 거절 응답 | `web/x402view/README.md` | `3098ee8` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py -q -n 4` | 경로는 `/`와 `/index.html`이고 GET과 HEAD만 받는다. 질의 문자열이 붙은 경로와 없는 경로는 404, 다른 메서드는 501이며 본문은 `Request rejected`이다. 병합은 `ee464fb`이다. |

### 메시 TLS 인증서 발급

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 메시 서버 인증서 | `mesh/certissue.py` | `7400fac` | (속성 ID 없음) | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_bind.py mesh/tests/test_multihost.py mesh/tests/test_launch_preflight.py mesh/tests/test_launch_status.py mesh/tests/test_m9_owner_c.py -q -n 2` | 서버 인증서 발급은 SAN을 `-copy_extensions copy`가 아니라 `-extfile`로 지정한다. `-copy_extensions`는 macOS 기본 LibreSSL에 없다. 임시 CSR과 ext 파일은 발급 후 지운다. 키 값은 문서와 시험 출력에 남기지 않는다. 변경은 iMac에서 확인했고, 병합은 `d5a71e3`이다. |

### 빌더 컨테이너 안 점검

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 빌더 컨테이너 안 점검 | `.github/workflows/deploy-smoke.yml` | `ca2d222` | LIVE-P490 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container -q -n 4` | 단계 `Check the default MCP surface`는 빌더 컨테이너에서 `docker exec`로 `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp`를 실행한다. LIVE-P490은 mcp와 demo 두 표면을 컨테이너 안에서 점검한다. 병합은 `08144ff`이다. |
| 빌더 컨테이너 안 점검 | `.github/workflows/deploy-smoke.yml` | `6134e95` | LIVE-P490 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_deploy_smoke_workflow.py::test_live_p490_checks_demo_endpoints_inside_builder_container -q -n 4` | 컨테이너 안 MCP 점검과 데모 점검은 토큰 표 파일을 읽기 전용으로 마운트하고 `GATEWAY_CONNECTION_TOKEN`으로 넘긴다. 데모 점검의 준비 실패는 컨테이너 로그를 출력하고 종료 코드 1이다. 이 커밋은 feat/r21-multihost의 단일 부모 커밋이다. |
| 빌더 배포 점검 | `deploy/tests/test_runbook_matches_checks.py` | `965fb3c` | LIVE-P494 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_runbook_matches_checks.py::test_live_p494_runbook_matches_checks -q -n 4` | 절차서에 적은 각 표면의 HTTP 메서드, 경로, 기대 상태는 `check_endpoints` 항목의 값과 순서와 같다. 병합은 `b6b3a6a`이다. |

### x402 변형

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| x402 변형과 녹화 화면 | `web/x402view/README.md` | `817a545` | LIVE-P450, LIVE-P451 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py web/x402view/tests/test_host_network.py -q -n 4` | Host 응답 참조는 LIVE-P450, LIVE-P451이다. `security/properties.md`에 LIVE-P360 정의 행은 없다. 병합은 `84d8d3e`이다. |
| x402 변형과 녹화 화면 | `web/x402view/tests/test_view.py` | `622d773` | LIVE-P361, LIVE-P362 | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_view.py -q -n 4` | 화면 순서는 `test_live_p361_recording_view`가 보고, 같은 시드 두 번의 감사 루트는 `test_live_p362_recording_audit_root` 한 건이다. Host 응답은 `test_live_p450_p451_p361_p362_recording_view`이다. 병합은 `57e14ff`이다. |
| x402 결정 입력 | `gateway/tests/test_x402_sheets_refs.py` | `a5542b5` | LIVE-P500 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_x402_sheets_refs.py::test_live_p500_x402_sheet_refs -q -n 4` | 두 x402 결정 입력 문서의 백틱 경로는 작업 사본을 가리키고, 시나리오 핀 이름은 `scripts/scenario_roots.json`의 키이며, LIVE-P ID는 정의 행에 있다. 시험 도입 병합은 `2a51f1f`이고 ID를 LIVE-P500으로 둔 커밋은 `a5542b5`이다. |

### 회귀 시험 파일

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 회귀 시험 | `security/live-regression/attacks/test_attacks_extmcp.py` | `bb066e4` | (속성 ID 없음) | `/home/box/gate-venv-t/bin/python scripts/ci_attacks.py --jobs 1 --no-netns --out /tmp/q644-attacks.json` | 자식 프로세스 관측과 동기화 대기의 상한은 30초이다. 마커 부재와 성공·실패 기대값은 유지한다. 병합은 `5d0646a`이다. |
| 회귀 시험 | `gateway/tests/live/test_p19_isolation.py` | `0994c42` | LIVE-P19 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/live/test_p19_isolation.py -q -n 4` | 서명기 준비 확인은 소켓 연결이 되면 반환하고, 재시도 간격은 0.05초, 상한은 30초이다. 하위 프로세스 실행과 종료 상한도 30초이다. 병합은 `a41c78a`이다. |

### LIVE-P450 이후 속성 ID

| 영역 | 파일 | 바뀐 커밋 | 속성 ID | 확인 명령 | 감사자가 볼 지점 |
| --- | --- | --- | --- | --- | --- |
| 속성 표의 시험 경로 | `gateway/tests/test_properties_test_paths.py` | `c88d801` | LIVE-P460 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_properties_test_paths.py::test_live_p460_properties_test_paths_exist -q -n 4` | LIVE-P 행의 시험 열에 백틱으로 적은 Python 파일은 저장소에 있고, `::시험이름`이 있으면 그 함수가 파일 최상위에 있다. 병합 `c9705b0`은 q552 병합보다 앞이다. |
| 시나리오 감사 루트 목록 | `gateway/tests/test_readme_run_list.py` | `6f1c8f9` | LIVE-P462 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_readme_run_list.py::test_live_p462_readme_run_list -q -n 4` | `scripts/ci_scenario_roots.py`의 `RUN_NAMES`는 `scripts/scenario_roots.json`의 키와 같다. README.md의 감사 루트 대조 행과 `mesh/README.md`에 그 런 이름이 있다. 병합은 `6790634`이다. |
| 문서 명령 실행 | `gateway/tests/test_doc_commands_dryrun.py` | `d3fd7aa` | LIVE-P471 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_doc_commands_dryrun.py::test_live_p471_doc_command -q -n 4` | 시험이 고른 문서 명령의 서브프로세스 상한은 30초이고 종료 코드 0을 본다. LIVE-P471 정의 문장은 5초이다. 정의 도입 병합 `90c5509`는 q552 병합보다 앞이다. |
| 동결 점검표 | `gateway/tests/test_freeze_checklist_steps.py` | `855c895` | LIVE-P473 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_freeze_checklist_steps.py::test_live_p473_freeze_checklist_covers_final4_steps -q -n 4` | `scripts/final4.sh`의 단계 이름마다 `docs/freeze-checklist.md`의 단계 표에 같은 이름의 행이 있다. 병합은 `9882caf`이다. |
| LIVE 속성 표 행 형식 | `gateway/tests/test_properties_table_format.py` | `26084c1` | LIVE-P474 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_properties_table_format.py::test_live_p474_properties_table_format -q -n 4` | LIVE 속성 표의 행은 열이 세 개이고, 첫 열의 LIVE-P ID는 한 행에만 있으며, 마지막 열에 백틱 경로가 하나 이상 있다. 병합은 `2c440f0`이다. |
| 보안 감사 요청서 핀 | `gateway/tests/test_audit_request_pins.py` | `df19db7` | LIVE-P491 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_audit_request_pins.py::test_live_p491_audit_request_pins -q -n 4` | 같은 시드로 두 번 실행한 S1~S3 감사 루트가 일치하고, 각 루트의 16자 접두사가 이 요청서의 기록과 같다. 이 요청서의 P23 `expected`와 `actual`은 `.github/workflows/live-p23.yml`의 `expected_tree`와 같다. 병합은 `984fe9f`이다. |
| ci_gate 단계 목록 | `gateway/tests/test_ci_gate_list.py` | `5ba9061` | LIVE-P493 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_ci_gate_list.py::test_live_p493_ci_gate_lists_stages -q -n 4` | `scripts/ci_gate.sh --list`는 단계 이름을 한 줄에 하나씩 출력하고 단계 실행 없이 종료 코드 0을 반환한다. 병합은 `0c65404`이다. |
| ci_gate 단계 목록 | `gateway/tests/test_ci_gate_stages.py` | `41a89a8` | LIVE-P503 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_ci_gate_stages.py -q -n 4` | CI 게이트는 단계 일곱 개를 출력한다. 알 수 없는 단계 이름은 종료 코드 2이다. 끝 공백과 gateway 트리 핀 불일치는 종료 코드 1이다. 병합은 `ebfa545`이다. |
| 기획서 근거 표시 집계 | `gateway/tests/test_proposal_marks.py` | `a46feec` | LIVE-P495 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_proposal_marks.py -q -n 4` | 기획서와 README의 네 근거 표시를 파일별로 세고 표와 JSON에 같은 집계를 출력한다. 저장소에서 표를 출력하는 실행은 종료 코드 0이다. 병합은 `6cdc2a3`이다. |
| 핀 목록 | `gateway/tests/test_pins_inventory.py` | `1a12b0f` | LIVE-P496 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_pins_inventory.py::test_live_p496_pins_inventory -q -n 4` | 핀 목록의 P23 워크플로에는 `expected_tree`가 하나 있다. 같은 시드의 공식 S1~S3 명령 두 번은 같은 감사 루트를 출력한다. 목록의 16자 접두사는 공식 루트, M1 노드 루트, 시나리오 루트와 같다. 병합은 `f19658a`이다. |
| 기획서 기준 커밋 | `gateway/tests/test_proposal_base_commit.py` | `16c640a` | LIVE-P497 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_proposal_base_commit.py::test_live_p497_proposal_base_commits -q -n 4` | 두 기획서의 `integration/r21` 기준 커밋 표기는 존재하는 커밋이고 HEAD의 조상이다. 병합은 `d56019a`이다. |
| 빌더 문서의 포트 | `gateway/tests/test_builder_docs_ports.py` | `361890f` | LIVE-P498 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports -q -n 4` | 빌더 문서 세 곳의 기본 포트와 이미지 HEALTHCHECK의 루프백 포트는 빌더 앱의 기본 포트와 같다. `endpoint_check.py --base` 예시는 그 포트 또는 8766을 쓴다. 병합은 `f98c863`이다. |
| 동결 점검표 명령 | `gateway/tests/test_freeze_checklist_1209_commands.py` | `8e69179` | LIVE-P499 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_freeze_checklist_1209_commands.py::test_live_p498_freeze_checklist_commands -q -n 4` | 12/9 동결 점검표의 명령 블록과 표의 명령은 Bash 구문 검사를 통과하고 저장소 스크립트를 참조한다. 명령의 옵션은 그 스크립트 본문에 있다. 시험 함수 이름은 `test_live_p498_freeze_checklist_commands`이다. 병합은 `5b1d01d`이다. |
| 작업 보고서 커밋 SHA | `gateway/tests/test_report_commit_shas.py` | `4e64b90` | LIVE-P623 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_report_commit_shas.py::test_live_p623_report_commit_shas -q -n 4` | `handoff/q*-report.md`에서 뽑은 40자리 소문자 16진수는 Git 커밋으로 확인된다. 기준에 적은 파일의 누락은 제외한다. 병합은 `8902a0f`이다. |
| 재녹화 문서의 단계 번호 | `gateway/tests/test_rerecord_step_numbers.py` | `c0c870f` | LIVE-P501 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_rerecord_step_numbers.py::test_live_p501_rerecord_step_numbers -q -n 4` | 순서표, 자막 초안, 숏리스트에는 `step=N`이 각각 하나 이상 있다. 자막 초안의 단계 번호는 순서표에 있고, 나란히 보기 URL의 단계 번호는 M1 단계 범위 안이다. 병합은 `d9392dc`이다. |
| 속성 표의 시험 참조 | `gateway/tests/test_properties_nodes_exist.py` | `ffa4686` | LIVE-P502 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_properties_nodes_exist.py::test_live_p502_properties_nodes_exist -q -n 4` | 속성 표의 테스트 열 참조는 저장소 파일을 가리킨다. 노드 이름이 있으면 그 함수 또는 클래스가 파일에 있다. 병합은 `e111c2e`이다. |
| 스크립트 도움말 | `gateway/tests/test_scripts_help.py` | `b366cc3` | LIVE-P504 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scripts_help.py::test_live_p504_scripts_help -q -n 4` | 검사 대상 스크립트와 Python 모듈은 `--help`로 30초 안에 코드 0으로 끝나고 `usage`가 포함된 사용법을 출력하며 작업 사본에 새 파일을 남기지 않는다. 병합은 `c84a10f`이다. |
| 스크립트 도움말 | `gateway/gateway/demo.py` | `47dff82` | LIVE-P504 | `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_scripts_help.py::test_live_p504_scripts_help -q -n 4` | `python -m gateway.demo`의 인자가 `-h` 또는 `--help` 하나이면 사용법을 출력하고 종료 코드 0으로 끝난다. 승인 픽스처 쓰기와 `DEMO_MODE` 검사는 그 분기 뒤에 있다. 같은 커밋이 `deploy/env_check.py`, `deploy/smoke_local.py`, `deploy/startup_check.py`의 `main`도 도움말 분기를 본 동작 앞에 둔다. 병합은 `c84a10f`이다. |
