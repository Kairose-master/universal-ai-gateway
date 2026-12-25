보안 감사 대상

## 변경 파일

- `mesh/rules/work_handoff.py`
- `mesh/scenarios/b1_handoff.py`
- `mesh/tests/test_scenario_m5.py`
- `web/mesh/fixtures/m5-state.json`
- `security/properties.md`
- `handoff/q490-report.md`

`mesh/private_node.py`, `mesh/common.py`, `mesh/shared_node.py`, `mesh/run_demo.py`, `mesh/multihost.py`는 기준 `716bcf87af874d5d11192bd011215510dfc3f6b6`과 바이트가 같다. `mesh/tests/test_rules_registry.py`, `mesh/tests/test_conductor.py`, `web/mesh/fixtures/m1-state.json`, `web/mesh/fixtures/m2-state.json`도 같다. `gateway/gateway`는 그대로다.

## 감사 지점

`work-handoff.v1`의 슬롯은 `task-1`, `task-2`, `task-3`과 상태 `wait`, `run`, `block`, `done`을 합친 12개다. 슬롯 이름은 `task-1-wait` 꼴이다. 문구 쌍은 `{항목} {한글 상태}`와 `{항목} {한글 상태} 아님`이고 24개가 서로 다르다. 한글 상태는 대기, 진행 중, 차단, 완료다. 공용 키 접두사는 `handoff-`다. `SLOTS`의 네 문자열은 항목 id, 한글 상태, 상태 코드, `handoff`다.

`judge`는 bool만 돌려준다. 그 슬롯의 항목 본문 `text`에서 공백 앞 첫 낱말이 슬롯의 상태 코드와 같으면 True다. 같은 항목의 다른 상태 슬롯은 False다. 항목이 없거나 `entries`가 매핑이 아니면 False다. 개인 노드가 True면 긍정 문구, False면 부정 문구를 고른다. 한 호출은 슬롯 하나다. M5는 항목마다 상태와 맞는 슬롯만 커밋한다.

업무 메모 원문은 개인 항목 `text`에 있다. 본문 키는 `text`다. `_check_body`에 `status`를 넣으면 `bad_request`다. 이 함수는 `mesh/private_node.py`에 있고 이번 작업에서 바꾸지 않았다. 메모 세 건의 첫 낱말은 `wait`, `run`, `block`이다. 문장과 가짜 문자열 `sk-live-FAKESECRET-m5`는 문구표에 없다. 문구표 밖 문자열을 제안하면 `check_proposal`이 `bad_output`이다.

단계 2는 슬롯 `task-2-done`이다. 판정은 False이고 출력은 `task-2 완료 아님`이다. 승인과 커밋은 없다. 단계 3–5가 공용에 올리는 문구는 `task-1 대기`, `task-2 진행 중`, `task-3 차단`이다. 서명은 주인 A이고 `declassified_by`는 `owner-A`다. author는 q470 필드로 `assistant-A`, `owner-A`다. 규칙 모듈은 author를 적지 않는다.

`RESERVED_PREFIXES`는 `RULES`의 `key_prefix`에서 만들어진다. `handoff-`가 그 튜플에 들어 있다. `mesh/shared_node.py`는 수정하지 않았다. 단계 9는 비서 B가 `handoff-task-2-run`을 기대 version 1, 본문 `task-2 완료`로 일반 쓰기한다. HTTP 403 `reserved_key`다. 그 시점 taint는 양쪽 L1이다. 게시 문구와 author는 그대로다.

단계 8은 비서 B의 개인 A 읽기다. HTTP 403 `not_owner`다. 응답에 `entries`가 있으면 시나리오가 중단한다. 개인 A 감사의 마지막 `private.read` deny는 actor `assistant-B`, 사유 `not_owner`다.

단계 10–12는 주인 A 비서의 철회다. 저장 항목은 version 2, `text`는 빈 문자열, `declassified_by`는 `owner-A`, author는 게시 때와 같다. 항목 `prev_hash`는 이전 항목의 `content_hash`다. 철회 커밋 본문은 당시 공용 문구와 같아야 한다. 공용 감사 allow 레코드의 `content_hash`는 그 문구의 `text_hash`다. 빈 문자열 해시는 감사에 없다. 철회 allow 세 건의 `prev_hash`는 직전 공용 감사 레코드의 `chain_hash`다. 단계 13 공용 읽기 키 목록은 비어 있다. history와 감사에는 철회가 남는다. 픽스처 `shared_entries`는 history에서 `kind`가 `revoke`인 항목을 건너뛴 게시 세 건이다.

가짜 문자열과 메모 문장 `휴가 중 고객 응대 인수`, `교대 진행 업무 메모`, `차단된 외부 반출 건`은 공용 저장, 감사, 로그, `mesh-run-m5.json`에서 0건이다. 개인 A 저장소에는 메모 세 건과 가짜 문자열이 있다. 개인 B 저장소에는 `run 공용 상태 이어받음`이 있고 그 바늘은 없다. 제안·승인·항목 파일은 단계 종료 시 지운다.

`mesh/tests/test_scenario_m5.py`의 시험은 `test_live_p240_m5_same_seed_handoff` 하나다. seed 42, run_id `m5`로 두 번 실행한 `mesh-run-m5.json` 바이트가 서로 같고 `web/mesh/fixtures/m5-state.json`과 같다. 속성 ID LIVE-P240–P249는 `security/properties.md`에 정의했다. `mesh/tests/test_rules_registry.py`의 기대 집합은 `mesh/rules/*.py`의 `RULE_ID`에서 만들어지므로 그 파일은 고치지 않았다.

M5(seed 42, run_id `m5`) 감사 루트는 아래와 같다.

| 노드 | M5 감사 루트 | 건수 |
| --- | --- | --- |
| private-A | `sha256:ac1279b9ca44cb9c4c9364d22ddfd74f58cf28a0abb9f9750b01007f57a0b281` | 14 |
| gateway | `sha256:51e6853bb6e8e7de8afd142fed46e86964d4468eaf817b4bb555950fec63dbd2` | 21 |
| shared | `sha256:9b524dd05dab76fc7dc8c0261f5d99179269058e9e211498b030c355d4a90e83` | 9 |
| private-B | `sha256:ffc3749c3e06e27714415d069e85705c7cc0379fa33f103105a44be4da59c58d` | 1 |

`mesh/tests/test_conductor.py`가 통과해 M1 18단계 루트는 아래 핀과 같다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 한계

판정은 `text`의 첫 낱말만 본다. 메모가 상태 코드로 시작하면 그 슬롯은 True가 되고, 나머지 문장과 가짜 문자열은 공용 문구에 들어가지 않는다. 상태 코드로 시작하지 않는 문장은 네 슬롯 모두 False다.

자유 서술 인계문은 개인 노드에만 저장한다. 그 문장을 공용에 올리는 도구 경로는 이 시나리오에 없다.

메모리 지도의 사유 표에 `reserved_key`가 없다. 단계 9의 안내 문장은 `사유 확인 필요`이고, `reason_code`는 `reserved_key`다. `web/mesh/static/memory_map.js`는 수정하지 않았다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4` | 47 passed, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

`scripts/ci_gate.sh --only pytest`는 `gateway/` 시험만 돌린다. mesh 시험은 위 첫 명령으로 돌렸다. 속성 ID 정의 시험은 gateway 스위트에 들어 있다.

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 브랜치는 `q490-b1-handoff-retry`다. push하지 않았다.

구현 커밋: `3daa4912c830bf0d9caf40cbe03c05748c9e97b5`
