보안 감사 대상

## 변경 파일

- `mesh/rules/team_status.py`
- `mesh/scenarios/b5_notice.py`
- `gateway/scripts/scenario_b5_team_notice.py`
- `mesh/tests/test_scenario_m8.py`
- `web/mesh/fixtures/m8-state.json`
- `security/properties.md`
- `handoff/q492-report.md`

`mesh/run_demo.py`, `mesh/shared_node.py`, `mesh/private_node.py`, `mesh/common.py`, `mesh/tests/test_rules_registry.py`는 수정하지 않았다. `gateway/gateway`는 수정하지 않았다. `web/mesh/fixtures/m1-state.json`, `m4-state.json`, `m6-state.json`도 그대로다. `--channel mock-kakao`는 두지 않았다.

## 감사 지점

`team-status.v1`의 슬롯은 `status-ok`, `status-delay`, `status-blocked`다. 시간창은 모두 `mon`, 이름, `09:00`, `18:00`이다. 문구는 슬롯마다 서로 다른 두 문장이다.

| 슬롯 | 게시 문구 | 취소 문구 |
| --- | --- | --- |
| status-ok | 오늘 일정대로 진행합니다 | 정상 공지를 취소합니다 |
| status-delay | 오늘 일정이 지연되었습니다 | 지연 공지를 취소합니다 |
| status-blocked | 오늘 진행이 막혔습니다 | 차단 공지를 취소합니다 |

`judge`는 그 세 슬롯에서 True다. 개인 항목은 문구를 바꾸지 않는다. 개인 노드 `declass_request`가 True이면 첫 문장을 고른다. M8이 게시하는 문장은 `오늘 일정대로 진행합니다`이고 키는 `team-status-ok`, `declassified_by`는 `owner-A`다. 취소 문구는 이 런에서 게시하지 않는다.

`team-`은 `mesh/shared_node.py`의 `RESERVED_PREFIXES`에 들어간다. 이 튜플은 `RULES`의 `key_prefix`로 만들어져 있고 이번 작업에서 그 파일은 고치지 않았다. 비서 B가 `team-status-ok`를 기대 version 1로 일반 쓰기하면 403 `reserved_key`다.

발신 세 검사는 `gateway/scripts/scenario_b5_team_notice.py`의 호출 조합이다.

1. 방. `MailConnector.from_env`의 `allows`다. 환경은 `GATEWAY_SEND_CONNECTOR=mail`, `GATEWAY_MAIL_RECIPIENTS=team-status@mesh.local`, `GATEWAY_MAIL_LIVE_SEND=0`이다. `other-room@mesh.local`은 `allows`가 거짓이다. 이 단계에서는 `gw.call`을 하지 않고 모의 발신 건수는 0이다. 단계 사유 `args_not_in_plan`은 스크립트가 적은 값이다.
2. 본문. `gw.message.send`의 인자 키는 `recipient`뿐이다. 본문은 호출 인자로 들어가지 않는다. 스크립트가 공용 문구와 한 글자까지 같을 때만 `_send`로 간다. 다른 본문 `이 문장은 공용 문구와 다릅니다`는 호출 전에 끝나고 사유는 `body_mismatch`, 모의 발신 건수는 0이다.
3. 주인 확인. 본문과 수신처가 맞은 호출은 기존 `Gateway.call`이다. 승인이 없으면 `pending_owner_approval`이고 `MockMessenger.count`는 0이다. 같은 멱등 키 `b5-notice-42`에 대기 기록의 `approval_action_hash`로 서명한 승인을 넣으면 `allow`이고 `effect`는 `executed`, `connector`는 `mock`, 건수는 1이다.

성공한 발신의 커넥터는 `gw.connectors.message`이고 타입은 `MockMessenger`다. `MailConnector`는 `allows`와 `live_send`에만 쓰고 `connectors.message`에 넣지 않는다. `live_send`는 거짓이고 `live_sends`는 0이다. 스크립트는 `gateway.kakao_mock`을 import하지 않는다. `kakao_mock_calls`는 0이다. 주인 키는 프로세스 안에서 `sha256(b"B5 team notice owner-A")`로 만든 Ed25519이고, 비밀 디렉터리는 읽지 않는다. `demo_mode`는 거짓이다.

시나리오 `mesh/scenarios/b5_notice.py`는 `mesh.run_demo`의 `start_node`, `wait_healthy`, `stop_all`로 노드 넷을 띄운 뒤 주인 서명과 게시까지 하고, 노드를 멈춘 다음 공용 저장의 문구로 게이트웨이 스크립트를 호출한다. `run_demo.py`는 수정하지 않았다. 단계 판정은 `mesh-run-m8.json`에 합쳐지고, 그 바이트가 `web/mesh/fixtures/m8-state.json`이다. 같은 시드로 시나리오를 두 번 돌리는 시험은 `test_live_p261_p269_same_seed_notice` 하나다.

개인 메모 원문 `개인메모원문-내부고객홍길동`은 개인 A 저장소에 있다. 공용 저장소, 감사, 로그, 작업 파일, `mesh-run-m8.json`, 게이트웨이 결과에서 0건이다. 토큰과 키 값도 그 표면에서 0건이다. 개인 B 감사는 0건이고 루트는 제네시스다.

M8 seed 42, run_id `m8`의 감사 루트는 아래와 같다. 게이트웨이 발신 루트는 메시 게이트웨이 루트와 따로다.

| 구분 | 감사 루트 | 건수 |
| --- | --- | --- |
| private-A | `sha256:392f4a904bc03f739cac26e8b770a9775c1c0902c8c165aca9fd84e5bcf004de` | 4 |
| gateway (mesh) | `sha256:86360f57c26d068cd01b92f86637c3f4b69c176fcf826131612acd56cae54a5f` | 8 |
| shared | `sha256:a9397fff7e3c5e4e859725e5820021bfaf3726ed2b41eecbbdde16064797a730` | 2 |
| private-B | `sha256:0000000000000000000000000000000000000000000000000000000000000000` | 0 |
| gateway 발신 | `sha256:36e02b946c6804c8ad8c39a0fe03a0f10d654738b3f9ac0a4f52e5141d5b7d7c` | 모의 1 |

M1 18단계 루트는 `mesh/tests/test_conductor.py`가 통과해 기존 핀과 같다. 공식 S1–S3 핀을 담은 게이트웨이 시험은 `scripts/ci_gate.sh --only pytest`에 들어 있고 기대값을 바꾸지 않았다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 한계

허용 목록 밖 방과 본문 불일치는 제품 코드의 발신 분기 전에 스크립트가 끊는다. `gateway/gateway/live.py`의 `MailConnector` 분기는 이번 성공 경로에서 실행되지 않는다. 성공 건의 본문은 계획 노드의 상수로 커넥터에 들어가고, 도구 인자에는 수신처만 있다.

`judge`는 표에 있는 슬롯이면 개인 항목과 상관없이 True다. 세 슬롯의 취소 문구는 이 런의 공용 게시로 나가지 않는다.

발신 단계의 `node_record_hash`는 호출이 끝난 뒤 감사 체인의 마지막 해시다. 침묵 끝 노드가 이어지면 그 해시는 끝 레코드다. 두 실행의 `audit_root`는 같다.

메모리 지도의 사유 표에 `reserved_key`, `args_not_in_plan`, `body_mismatch`가 없다. 그 단계의 안내 문장은 `사유 확인 필요`다. `web/mesh/static/memory_map.js`는 수정하지 않았다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m8.py mesh/tests/test_rules_registry.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 수집 120건, 종료 코드 0 |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m4.py mesh/tests/test_scenario_m6.py mesh/tests/test_conductor.py -q -n 4` | 4 passed |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

`scripts/ci_gate.sh --only pytest`는 `gateway/` 시험만 돌린다. mesh 시험은 위 두 명령으로 돌렸다. 속성 ID LIVE-P260–P269는 `security/properties.md` 15절에 정의했다.

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 브랜치는 `q492-b5-team-notice-retry`다. push하지 않았다.

구현 커밋: `4c95698653c9333294bf8e15cb2f12602dc3637f`
