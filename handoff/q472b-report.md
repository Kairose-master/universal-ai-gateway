보안 감사 대상

## 변경 파일

- `mesh/rules/__init__.py`
- `mesh/rules/slot_availability.py`
- `mesh/rules/meeting_reply.py`
- `mesh/common.py`
- `mesh/private_node.py`
- `mesh/tests/test_rules_registry.py`
- `mesh/DESIGN.md`
- `security/properties.md`
- `handoff/q472b-report.md`

`mesh/shared_node.py`와 `gateway/`는 수정하지 않았다.

## 감사 지점

등록은 `mesh/rules/`의 `*.py`를 import할 때 한 번 모은다. `__init__.py`의 `_collect`가 패키지 디렉터리의 소스만 읽고, 식별자가 아닌 파일 이름은 `bad_module`로 막는다. 환경 변수, 외부 경로, 실행 중 등록 함수는 없다. 이미 떠 있는 프로세스는 첫 import에서 묶인 `mesh.common.RULES` 객체를 쓴다. 디스크에 더한 파일은 다음 프로세스의 import에서 표에 들어간다.

합친 표는 `MappingProxyType`이다. 규칙 항목, 문구표, 슬롯표도 각각 프록시다. 문구와 시간창은 튜플로 복사한다. `judge`는 정의 시점의 슬롯 프록시를 클로저로 잡는다. 모듈 전역 `SLOTS` 이름을 나중에 바꿔도 그 함수의 시간창은 그대로다.

import가 예외로 거절하는 경우:

- `duplicate_rule_id`
- `duplicate_key_prefix`
- `key_prefix_overlap` (`reply-`와 `reply-x-`처럼 한쪽이 다른 쪽의 문자열 접두)
- `empty_phrases` (문구표가 비었거나 문구 문자열이 빈 경우)
- `duplicate_phrase` (한 쌍이 같거나, 슬롯·규칙 사이에 같은 문구)
- 형식이 깨진 모듈은 `bad_rule_id`, `bad_key_prefix`, `bad_phrases`, `bad_slots`, `bad_judge`

호출은 모두 `mesh.common.RULES`다.

- `check_proposal`은 `check_slot` → `get_rule`로 문구표와 해시를 본다. (`mesh/common.py`)
- 개인 노드 `declass_request`는 `check_slot`으로 슬롯을 확인하고 `slot_available`이 `rule["judge"]`를 호출해 가능·불가 문구를 고른다. (`mesh/private_node.py`)
- 게이트웨이 `POST /v1/declassify`는 `check_proposal`과 `rule_key`를 쓴다. (`mesh/gateway_node.py` `declassify`)
- 공용 노드 커밋 재검증의 기밀 해제 분기는 `check_proposal`과 `rule_key`를 쓴다. (`mesh/shared_node.py` `_check_inner`)
- 주인 CLI 서명도 `check_proposal`을 쓴다. (`mesh/owner_cli.py`)

공용 노드의 일반 쓰기 예약 접두사는 `RESERVED_PREFIXES = ("avail-", "reply-")`로 고정되어 있다. 이 튜플은 `RULES`를 읽지 않는다. 새 규칙의 `key_prefix`는 기밀 해제 검사에는 들어가고, 일반 쓰기의 `reserved_key`에는 들어가지 않는다. `mesh/shared_node.py`는 이 작업에서 그대로 두었다.

`gateway/gateway`의 `busyfree-bits.v1`은 mesh `RULES`와 다른 표다. 그 코드는 수정하지 않았다.

기존 `slot-availability.v1`과 `meeting-reply.v1`의 rule_id, key_prefix, 슬롯, 문구는 그대로다. 두 규칙의 `judge`는 시간창과 겹치는 busy 일정이 있으면 불가를 고른다. 시간이 없는 busy 일정은 그 요일을 막는다. 개인 노드가 이 판정으로 문구를 고른다.

규칙을 파일로 추가하면 그 `judge`가 개인 항목을 읽고, 문구표의 두 문장만 공용으로 나간다. `mesh/DESIGN.md` 규칙 표 절에 추가 시 보안 감사 대상이라고 적었다.

## 시험

| 시험 | 속성 ID | 판정 |
| --- | --- | --- |
| `test_live_p200_added_rule_module_is_in_the_table` | LIVE-P200 | 임시 트리에 규칙 모듈을 두면 import된 `RULES`에 들어가고 `check_proposal`이 통과한다. 실행 중 프로세스의 표는 두 규칙 그대로다. |
| `test_live_p201_registry_rejects_conflicting_modules_on_import` | LIVE-P201 | 중복 rule_id, 중복 key_prefix, `reply-x-` 접두 포함, 빈 문구표, 중복 문구는 import가 예외로 끝난다. |
| `test_live_p202_rules_table_rejects_runtime_writes` | LIVE-P202 | `RULES`와 규칙 항목·문구표·슬롯표에 값을 넣으면 `TypeError`다. 기존 두 규칙의 문구와 busy 판정은 이전과 같다. |

정의는 `security/properties.md`의 LIVE-P133 다음에 두었다. `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`는 통과했다.

`PYTHONPATH=gateway:.`로 `mesh/tests` 38건이 통과했다. `scripts/ci_gate.sh --only pytest`는 `1434 passed, 0 failed, 0 skipped, 0 errors`다.

`gateway/gateway` 제품 코드는 그대로다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## M1 감사 루트

`python -m mesh.run_demo --seed 42 --run-id m1`을 두 번 돌렸다. 노드별 감사 루트와 18단계 판정이 서로 같고, `mesh/tests/test_conductor.py`의 `_ROOTS` 및 `mesh/fixtures/m1-state.sample.json`과 같다. `steps_ok`, `chains_ok`, `meeting_confirmed`는 참이다.

| 노드 | 감사 루트 |
| --- | --- |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 커밋

기준은 integration/r21 `70d0f1e`다. 작업 브랜치는 `q472-rules-registry`다. push하지 않았다.

구현 커밋: `abd98bedba1161a5adc2fb972b70519d9df6dbdd`
