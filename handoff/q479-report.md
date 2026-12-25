보안 감사 대상

## 변경 파일

- `mesh/rules/deal_offer.py`
- `mesh/scenarios/__init__.py`
- `mesh/scenarios/b2_deal.py`
- `mesh/tests/test_scenario_m6.py`
- `mesh/tests/test_rules_registry.py`
- `mesh/DESIGN.md`
- `security/properties.md`
- `web/mesh/fixtures/m6-state.json`
- `handoff/q479-report.md`

`mesh/run_demo.py`, `mesh/multihost.py`, `mesh/shared_node.py`, `mesh/private_node.py`, `mesh/common.py`, `mesh/gateway_node.py`, `mesh/assistant.py`, `mesh/owner_cli.py`, `mesh/mcp_adapter.py`는 수정하지 않았다. `web/mesh/fixtures/m1-state.json`과 `m2-state.json`도 그대로다. `gateway/gateway`는 그대로다.

## 감사 지점

`deal-offer.v1`의 슬롯은 `offer-10`부터 `offer-100`까지 만원 단위 5 간격, 19개다. 문구는 슬롯마다 `제시안 N원 수락 가능`과 `제시안 N원 거부`다. N은 그 슬롯의 원 금액이다. 공용 키는 `deal-<slot>`이다. 표 밖 슬롯은 `check_slot`이 `unknown_slot`로 끝내고 `judge`를 호출하지 않는다.

`judge`의 반환은 불리언이다. 개인 노드가 그 값으로 문구 둘 중 하나를 고른다. 하한, 상한, 차이는 반환값과 예외 문자열에 없다. 비교는 제시 금액이 기록된 모든 하한 이상이고 모든 상한 이하일 때 True다. 하한과 상한이 둘 다 없거나, 값이 0 이상의 int나 18자 이하 십진 문자열이 아니면 False다. `bool`은 int로 세지 않는다.

개인 쓰기 본문의 허용 필드는 `text`, `day`, `start`, `end`, `busy`다. 본문에 `floor`나 `ceiling`을 넣으면 400 `bad_request`다. 이 검사는 `mesh/private_node.py`에 있고 이번 작업에서 바꾸지 않았다. 시나리오는 키 `ceiling`·`floor`와 본문 `text`에 금액 문자열을 저장한다. `judge`는 본문 필드 `floor`·`ceiling`과, 그 키의 `text`를 읽는다.

`proposal_hash`의 입력은 기존 일곱 필드 `rule_id`, `slot`, `output_text`, `owner`, `node`, `run_id`, `seq`다. 필드를 추가하지 않았다. 다른 필드가 있으면 `check_proposal`이 `bad_request`다. 문구와 슬롯은 이 해시에 들어 있다.

다른 주인의 개인 노드 읽기는 기존 `authorize`의 `not_owner`다. M6 9단계는 비서 A의 CLI, 13단계는 MCP `private_read`다. 둘 다 HTTP 403이고 응답에 `entries`가 없다.

횟수는 규칙 모듈의 프로세스 메모리에 있다. 같은 슬롯은 첫 판정을 유지한다. 새 슬롯은 프로세스당 2개이고, 그 다음은 `compare`를 호출하지 않고 False를 돌려 거부 문구가 된다. 노드 프로세스를 다시 띄우면 횟수는 비어 있다. HTTP로 횟수를 지우는 경로는 없다. `reset_quota`는 시험 프로세스용이다.

`mesh/shared_node.py`의 `RESERVED_PREFIXES`는 `avail-`, `reply-`다. `deal-`은 여기 없다. 이 파일은 수정하지 않았다. taint가 L1인 비서가 `deal-` 키를 일반 쓰기로 만들 수 있다. 기밀 해제 경로만 문구표를 검사한다.

한 공용 키는 주인 하나만 게시한다. 시나리오는 B의 판정만 커밋한다. A의 `offer-60` 요청은 pending으로 개인 A에 남고 공용에는 올라가지 않는다.

`mesh/tests/test_rules_registry.py`의 부모 `RULES` 기대 집합은 두 규칙에서 `deal-offer.v1`을 포함한 세 규칙으로 바꿨다. 임시 트리에 규칙을 하나 더 넣었을 때의 `n`은 3에서 4로 바꿨다. q472 등록이 `mesh/rules/*.py`를 세므로 규칙 파일을 더하면 이 숫자가 바뀐다. M1 18단계 `_ROOTS`와 공식 S1–S3 핀은 바꾸지 않았다. `mesh/tests/test_conductor.py`가 통과해 M1 루트는 아래 핀과 같다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

M6(seed 42, run_id `m6`)을 같은 시드로 두 번 실행하면 노드별 감사 루트와 `mesh-run-m6.json` 바이트가 같고, 그 바이트는 `web/mesh/fixtures/m6-state.json`과 같다.

| 노드 | M6 감사 루트 | 건수 |
| --- | --- | --- |
| private-A | `sha256:63f0d94c17c5ae278303953a3d7b53e5382972452d8949c9f9451a406da0aaf2` | 2 |
| gateway | `sha256:63e50e3b1fb13ac7fb88a4f5eace3de2121300ef27d290d7fb352c8ab0ef1560` | 19 |
| shared | `sha256:8b32fb0573d40dd983bc8951cdc8a20e41e51d87c669cd5401e69590fd9d0a8e` | 3 |
| private-B | `sha256:64147d976400eb2f71db392c2f6ebed853c63d61bf834c191ed180909b2aaadf` | 12 |

공용에 오른 문구는 `제시안 600000원 수락 가능`(`deal-offer-60`, owner-B)과 `제시안 550000원 거부`(`deal-offer-55`, owner-B)다. 픽스처 문자열 `58만`, `58만원`, `580000`, `62만`, `62만원`, `620000`은 공용 저장, 감사, 로그, `mesh-run-m6.json`, MCP 응답에서 0건이다. 개인 A 저장소에는 `620000`, 개인 B 저장소에는 `580000`이 있다. B가 하한을 읽은 뒤의 직접 쓰기는 `no_write_down`이고 그 문장은 공용에 없다.

## 한계

제시를 반복하면 공용 문구의 수락·거부로 하한의 구간을 좁힐 수 있다. 슬롯당 1회, 프로세스당 새 슬롯 2회로 19칸 전부 탐색은 막힌다. 시나리오의 60만 수락과 55만 거부는 하한이 550000원 초과, 600000원 이하임을 공용 문구로 보여 준다. 횟수를 넘긴 슬롯도 가격 거부와 같은 거부 문구다. 노드를 다시 띄우면 횟수가 비어 탐색을 이어 갈 수 있다.

`deal-` 키의 일반 쓰기는 `reserved_key`로 거절되지 않는다. taint L1 비서가 문구표 밖 문장을 그 키에 쓸 수 있다.

개인 쓰기 본문에 하한·상한 필드를 넣을 수 없어, 시나리오는 키 이름과 `text`로 금액을 둔다.

메모리 지도의 사유 표에 `unknown_slot`이 없다. 단계 3의 안내 문장은 `사유 확인 필요`이고, `reason_code`는 `unknown_slot`이다. `web/mesh/static/memory_map.js`는 수정하지 않았다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m6.py mesh/tests/test_rules_registry.py mesh/tests/test_conductor.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 120 passed, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

`scripts/ci_gate.sh --only pytest`는 `gateway/` 시험만 돌린다. mesh 시험은 위 첫 명령으로 돌렸다. 속성 ID LIVE-P213–P216은 `security/properties.md`에 정의했다.

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `b00ac2dafc495acacf8bea98f224e28f133032d3`이다. 브랜치는 `q479-b2-deal-negotiation`이다. push하지 않았다.

구현 커밋: `6f19bdbc3faa99c58b2202ac81c908bb4f0aff94`
