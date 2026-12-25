보안 감사 대상

## 변경 파일

- `mesh/rules/care_status.py`
- `mesh/scenarios/b4_care.py`
- `mesh/tests/test_scenario_m7.py`
- `security/properties.md`
- `web/mesh/fixtures/m7-state.json`
- `handoff/q491-report.md`

`mesh/run_demo.py`, `mesh/multihost.py`, `mesh/shared_node.py`, `mesh/private_node.py`, `mesh/common.py`, `mesh/gateway_node.py`, `mesh/assistant.py`, `mesh/owner_cli.py`, `mesh/mcp_adapter.py`, `mesh/rules/__init__.py`, `mesh/tests/test_rules_registry.py`, `mesh/DESIGN.md`, `mesh/scenarios/__init__.py`는 수정하지 않았다. `web/mesh/fixtures/m1-state.json`과 `m2-state.json`도 그대로다. `web/mesh/static/memory_map.js`도 그대로다. `gateway/gateway`는 그대로다.

## 감사 지점

`care-status.v1`의 슬롯은 `visit-mon`, `visit-tue`, `visit-wed`, `visit-thu`, `visit-fri`, `pickup-ready`다. 문구 쌍은 슬롯마다 다르다. 방문은 `월요일 방문 가능`/`월요일 방문 불가`부터 `금요일 방문 가능`/`금요일 방문 불가`까지이고, 수령은 `수령 가능`/`수령 불가`다. 열두 문자열은 서로 다르다. 공용 키는 `care-<slot>`이다. 슬롯 이름은 `visit-mon`처럼 둔다. 공유 키는 `KEY_RE`를 만족해야 하고, 요일 한글은 문구에 있다.

표 밖 슬롯은 `check_slot`이 `unknown_slot`로 끝낸다. `judge`는 그 슬롯에 대해 False를 반환하고 예외를 올리지 않는다. 문구표 밖 출력은 `bad_output`이다. `proposal_hash`의 입력은 기존 일곱 필드 `rule_id`, `slot`, `output_text`, `owner`, `node`, `run_id`, `seq`다. 필드가 더 있거나 `seq`가 없으면 `bad_request`다. `output_text`만 바꾸면 `proposal_mismatch`다. 같은 슬롯의 문구표 안 다른 문구는 해시를 다시 계산하면 `check_proposal`을 통과한다.

방문 `judge`는 그 요일 09:00–18:00과 겹치는 `busy` 일정이 있으면 False다. 겹침은 `start < 18:00`이고 `end > 09:00`일 때다. 경계가 맞닿기만 하면 True다. `busy`인데 `start`·`end`가 문자열이 아니거나 본문이 매핑이 아니면 False다. 반환 타입은 bool이다.

수령 `judge`는 개인 키 `pickup`의 `text`가 `ready`이면 True다. 항목이 없거나 `text`가 다르면 False다. 진단·약·병원·식별 문자열은 반환값에 없다. 개인 쓰기 본문의 허용 필드는 `text`, `day`, `start`, `end`, `busy`다. 이 검사는 `mesh/private_node.py`에 있고 이번 작업에서 바꾸지 않았다. 수령 플래그는 키 `pickup`과 본문 `text`의 `ready`다.

`mesh/shared_node.py`의 `RESERVED_PREFIXES`는 import 때 `RULES`의 `key_prefix`로 만든다. `care-`가 그 튜플에 들어간다. 이 파일은 수정하지 않았다. taint가 L3인 직접 쓰기는 공용 노드에 닿기 전에 `no_write_down`이다. 시나리오의 직접 쓰기 키는 `note-copy`다. 사유는 `no_write_down`이고 HTTP 403이다.

M7(seed 42, run_id `m7`) 단계는 열 개다. 비서 A가 개인 A에 가짜 진단명·약 이름·병원명·환자 식별 번호, 화요일 10:00–12:00 busy, 수령 플래그를 저장하고 읽는다. 읽은 뒤 공용 직접 쓰기는 `no_write_down`이다. `declass-request`는 `visit-wed`와 `pickup-ready` 두 건이고, 주인 A가 두 제안을 각각 서명한 뒤 커밋한다. 공용 문구는 `수요일 방문 가능`(`care-visit-wed`, `declassified_by` owner-A)과 `수령 가능`(`care-pickup-ready`, owner-A)이다. 비서 B는 MCP `shared_read`로 그 둘을 읽고, `visit-plan`에 `방문 일정: 수요일`을 일반 쓰기로 남긴다. 이 문장은 서명된 방문 문구의 요일을 다시 적는다. 키 `visit-plan`은 `care-`로 시작하지 않는다. 비서 B가 개인 A를 MCP `private_read`로 읽으면 `not_owner`이고 HTTP 403이며 응답에 `entries`가 없다.

픽스처 문자열은 `급성가상청람열`, `가상푸른정`, `별빛가상병원`, `환자번호가나다-0042`다. 가짜 문자열이며 실제 의료 기록이 아니다. 건수는 M1의 `hospital_in_shared`와 같이 `str.count`의 합이다. 공용 저장, 감사 jsonl, 로그, `mesh-run-m7.json`, MCP 응답, 게이트웨이 `state.json`, `work/`에서 0건이다. 개인 A 저장소에는 네 문자열이 있다. 감사 레코드의 본문 필드는 `content_hash`다. 제안·승인·복사 파일은 결과 기록 전에 지운다.

같은 시드로 두 번 실행하면 노드별 감사 루트와 `mesh-run-m7.json` 바이트가 같고, 그 바이트는 `web/mesh/fixtures/m7-state.json`과 같다. 시나리오를 두 번 돌리는 시험은 `test_live_p255_p259_same_seed_hides_medical_strings` 하나다.

| 노드 | M7 감사 루트 | 건수 |
| --- | --- | --- |
| private-A | `sha256:079ad407c51ff95b3234cd3f07a8a8e771e1b3d8e3e289b33b7e703f05c444ec` | 15 |
| gateway | `sha256:c66091995b33fd6495bfd8dbbee455d8989ae14c59145a8d8efb0d30c06ed6d7` | 18 |
| shared | `sha256:26ef323b81428cf03dad0af9afdf7774a8ef5c78688cf496f5513207f155ac10` | 4 |
| private-B | `sha256:0000000000000000000000000000000000000000000000000000000000000000` | 0 |

개인 B는 요청을 받지 않는다. healthz는 감사를 늘리지 않아 건수가 0이고 루트는 제네시스다. 상태 JSON에 `private_b_records_nonzero`를 넣지 않았다. 메모리 지도는 그 키가 있을 때만 개인 B 감사 줄을 그린다.

단계 1 뒤 taint는 owner-A·owner-B 모두 L1이다. 단계 2 개인 읽기 뒤 owner-A는 L3, owner-B는 L1이고 끝까지 유지된다. `chains_ok`는 true이고 `cross_links`는 12다. `meeting_confirmed`는 false다.

M1 18단계 감사 루트는 `mesh/tests/test_conductor.py`가 기존 핀과 일치했다. 기대값은 바꾸지 않았다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

`mesh/tests/test_rules_registry.py`의 기대 집합은 `mesh/rules/*.py`의 `RULE_ID`에서 만든다. 규칙 파일을 더한 뒤 그 시험은 고치지 않고 통과했다. `mesh/DESIGN.md` 6절 표에는 `slot-availability.v1`, `meeting-reply.v1`, `deal-offer.v1`이 있고 `care-status.v1`은 없다. 이 파일은 수정 범위 밖이다.

속성 ID LIVE-P250–P259는 `security/properties.md`에 정의했다. 시험은 `mesh/tests/test_scenario_m7.py`다.

메모리 지도는 브라우저 도구가 없어 클릭 경로를 확인하지 못했다. `memory_map.js`의 `layout`으로 10단계를 계산했다. 단계 6부터 공용 항목이 `수요일 방문 가능`, 단계 7부터 `수령 가능`, 단계 9부터 `방문 일정: 수요일` 순으로 늘고, 회의 성사 문구는 없다. 병원 언급은 0건, 감사 체인은 정상이다. `web/mesh/server.py`를 127.0.0.1:18767에 `--state web/mesh/fixtures/m7-state.json`으로 띄워 `/`, `/memory_map.js`, `/memory_map.css`, `/api/state`가 200이고 가짜 의료 문자열이 0건인 것을 확인한 뒤 그 프로세스를 종료했다.

## 한계

방문 가능 요일 공개 자체가 건강 정보의 간접 노출일 수 있다. 공개 범위는 주인이 서명한 문구뿐이다.

화요일 10:00–12:00 busy는 개인 노드에만 있다. `visit-tue`를 요청하면 문구는 `화요일 방문 불가`가 된다. 시나리오는 그 슬롯을 게시하지 않는다. 수요일은 겹치는 busy가 없어 `수요일 방문 가능`이다. 비서 B의 `방문 일정: 수요일`은 그 요일을 공용에 한 번 더 적는다.

수령 플래그의 본문 값 `ready`는 공용 문구가 아니다. 공용에 오르는 수령 문구는 `수령 가능`이다. 키 이름 `care-pickup-ready`에는 `ready`라는 글자가 들어 있다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m7.py mesh/tests/test_rules_registry.py mesh/tests/test_conductor.py -q -p no:cacheprovider -n 4` | 7 passed, 27.68s, 종료 코드 0 |
| `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_scenario_m4.py mesh/tests/test_scenario_m6.py -q -p no:cacheprovider -n 4` | 117 passed, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

같은 게이트를 mesh 시나리오와 동시에 돌린 첫 실행은 `tests/live/test_p19_isolation.py`의 서명 소켓 대기에서 1건이 시간 초과했다. 위 표는 그 뒤에 단독으로 다시 돌린 결과다. `scripts/ci_gate.sh --only pytest`는 `gateway/` 시험만 돌린다. mesh 시험은 위 두 명령으로 돌렸다. 공식 S1–S3 핀 파일은 수정하지 않았다. roots 단계는 돌리지 않았다.

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 브랜치는 `q491-b4-care-schedule-retry`다. push하지 않았다.

구현 커밋: `2c08d82fbf1675231435523de8bc62dc6932f7c9`
