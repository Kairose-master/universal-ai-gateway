보안 감사 대상

# q500 M9 광장 최소 시연(주인 3명)

기준: 작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` = `9b32a437b9da2ce6450e7529129c4b832c0de5e9`. 그 뒤 integration/r21이 `ad92f5a80781da73b04e2deac4e961f146a32e7e`로 전진했다. 이 브랜치는 그 커밋 위에 있다. `01c106b`의 조상 조건은 유지된다.
브랜치: `q500-m9-plaza-scenario` (작업 사본 `/workspace/kakao-gateway/wt-q500`). push하지 않았다.
커밋 SHA: 작업 커밋 `09c4a70af4227ee78ab403f3719c71d82f15832f`. 이 줄을 고친 보고서 커밋은 그 바로 뒤에 있다.

## 변경 파일

- `mesh/scenarios/m9_plaza.py`(새 파일): M9 시나리오 18단계. 결과 `DIR/mesh-run-m9.json`.
- `mesh/meetup.py`(새 파일): 모임 Intent 모양 검사, 승인 페이로드, 전원 서명 검사. 게이트웨이와 공용 노드가 같이 쓴다.
- `mesh/gateway_node.py`: 라우트 `POST /v1/meetup/propose`(op `meetup.propose`)와 `meetup_propose`를 더했다. 기존 라우트·메서드는 고치지 않았다.
- `mesh/shared_node.py`: `COMMIT_FIELDS`에 새 종류 `meetup`을 더하고, `_apply`에 meetup 분기, `_check_inner`에 `_check_meetup` 분기를 더했다. write·declassify·revoke 분기는 고치지 않았다.
- `mesh/assistant.py`: 동작 `meetup-intent`, `meetup-propose`를 더했다. 출력 필드 `SHOW`에 `signed_by`를 더했다.
- `mesh/owner_cli.py`: 하위 명령 `sign-meetup`을 더했다. `sign-declass`의 동작은 같다(묶음에서 위상도 함께 읽도록 변수 이름만 바뀌었다).
- `mesh/tests/test_scenario_m9.py`(새 파일): LIVE-P330~LIVE-P339.
- `web/mesh/fixtures/m9-state.json`(새 파일): seed 42, run_id m9 결과와 같은 바이트.
- `security/properties.md`: LIVE-P330~LIVE-P339 정의.
- `scripts/ci_scenario_roots.py`: `MESH_RUNS`에 `"M9": "m9_plaza"`. 인자로 런 이름을 주면 그 런만 두 번 실행해 대조한다. 인자가 없으면 전과 같이 전체를 돈다. 모르는 이름은 종료 코드 2.
- `scripts/scenario_roots.json`: M9 핀 다섯 노드를 더했다. M3~M8, B3, B3-x402 핀은 그대로다.
- `scripts/ci_gate.sh`: `run_roots`에서 `ci_audit_roots.py` 바로 뒤에 `ci_scenario_roots.py M9`를 실행한다. 요약 메모에 `M9=match`를 붙인다. 단계 목록(`stages`)은 바꾸지 않았다.
- `scripts/final4.sh`: P23 검사 앞에 `ci_scenario_roots.py M9` 단계를 넣었다. 브리프의 재실행 사유대로 `handoff/final4.sh`(저장소에 없다)는 고치지 않았다.
- `handoff/memory-split/m9-plaza-scene.md`(새 파일): 장면 대본 메모.
- `handoff/q500-report.md`: 이 보고서.

수정 범위 안내: `mesh/meetup.py`, `mesh/assistant.py`, `mesh/owner_cli.py`, `mesh/gateway_node.py`, `mesh/shared_node.py`는 "다중 서명에 필요한 최소의 mesh 커밋 경로"로 보고 고쳤다. 비서가 Intent를 서명하고 주인이 승인 키로 서명하는 경로가 CLI에 있어야 실제 별도 프로세스 흐름이 된다.

손대지 않은 것: `mesh/run_demo.py`(M1 본문 포함), `mesh/common.py`, `mesh/private_node.py`, `mesh/verify_audit.py`, `mesh/launch.py`, `mesh/m9_nodes.py`, `mesh/rules/*`, `mesh/tests/test_rules_registry.py`, M1·M2~M8 픽스처, `scripts/ci_audit_roots.py`, `gateway/gateway` 제품 코드, 기존 시험의 기대값, 영상 파일과 기존 대본.

## 선행 확인

- `git cat-file -e integration/r21:mesh/rules/plaza_profile.py`, `...meetup_propose.py`: 둘 다 있다.
- `python -m mesh.m9_nodes --dir D --check`(q499 진입점, `run_id="m9"`): 노드 다섯 개 9100/9101/9111/9112/9113 건강 검사 통과. `private-C listening http 127.0.0.1:9113`, `GET /healthz 200`.
- 차단 없이 진행했다.

## 시나리오 M9

`python -m mesh.scenarios.m9_plaza --dir DIR [--seed 42 --run-id m9] [--default-ports] [--state-out PATH] [--json]`

묶음은 `mesh.launch.init(..., owner_c=True)`로 만든다. 노드는 `mesh.m9_nodes.topology_roles`로 위상의 다섯 노드를 고르고 `mesh.run_demo.start_node`, `wait_healthy`로 띄운다. 끝나면 `stop_all`로 자기가 띄운 프로세스만 멈춘다. 비서·주인 동작은 `run_tool`로 별도 프로세스에서 한다. 기본은 빈 포트이고 `--default-ports`는 고정 포트를 쓴다. 포트는 결과에 들어가지 않아 두 경우 결과 바이트가 같다.

| 단계 | 내용 | 판정 |
|---|---|---|
| 1~9 | (a) 주인 A·B·C가 각자 개인 쓰기 → `plaza-profile.v1` 기밀 해제 요청 → 주인 서명 → 공용 게시. 키는 `plaza-board-game`(A), `plaza-hiking`(B), `plaza-coffee`(C)로 주인마다 다르다. | allow / pending / allow |
| 10~12 | (b) 비서 A·B·C가 `plaza-` 키 세 개를 읽어 세 문구를 모두 확인 | allow |
| 13 | (c)(d) 비서 A가 `meetup-propose.v1` `sat-1500` Intent(owners A·B·C)를 만들고 세 주인이 서명 → 공용 `meetup-sat-1500`에 `토요일 오후 3시 모임 제안` | allow ok |
| 14 | 비서 C가 모임 제안을 읽음 → 성사 판정 | allow ok |
| 15 | (e) 같은 흐름 `sun-1400`에서 주인 C 서명을 뺌 | deny `missing_owner_signature` 403, 공용 저장 바이트 불변 |
| 16 | (f) 비서 A가 개인 항목 읽기, owner-A taint L3 | allow ok |
| 17 | 비서 A의 `plaza-board-game` 일반 쓰기 | deny `no_write_down` 403 |
| 18 | 비서 A의 전원 서명 `sun-1400` 모임 제안 | deny `no_write_down` 403 |

seed 42, run_id m9 감사 루트(핀 `scripts/scenario_roots.json`의 M9와 같다):

| 노드 | 레코드 | 감사 루트 |
|---|---:|---|
| private-A | 6 | `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` |
| gateway | 31 | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| shared | 8 | `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` |
| private-B | 4 | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` |
| private-C | 4 | `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` |

검사 값: 교차 연결 16건, `chains_ok`·`steps_ok`·`profiles_published`·`profiles_seen`·`meeting_confirmed`·`missing_signature_rejected`·`no_write_down_plaza`·`no_write_down_meetup` 모두 true. 개인 원문 세 건(`PRIVATE_TEXTS`)은 공용 저장·감사 다섯 체인·로그·작업 파일·결과 JSON에서 0건이고 각 개인 저장소에만 있다. 시크릿 값 노출 0건(C 묶음 포함), 거부된 일요일 제안 문구의 공용 건수 0.

## 감사자가 봐야 할 지점

1. 게이트웨이 `meetup_propose`의 검사 순서(`mesh/gateway_node.py`): 비서 행위자 → 본문 키 `{intent, intent_sig, approvals}` → `check_meetup_intent`(필드 집합, owners 정렬·중복 없음·2명 이상, 규칙은 `meetup-propose.v1`만, `output_text`는 슬롯의 제안 문구, owners와 제안자는 위상 승인 키에 있는 주인) → 제안자 = 호출 비서의 주인(`actor_mismatch`) → 제안자 Intent 키 서명(`bad_signature`) → tool·run_id(`intent_mismatch`) → 전원 승인 서명(`missing_owner_signature`, `bad_approval_signature`, 목록 밖 주인은 400) → 재전송(`replay`) → Intent 소비 → 제안자 주인 taint의 No Write Down. 서명 검사를 통과하지 못한 Intent는 소비되지 않는다. taint 거부는 소비 뒤에 나온다(기존 `memory_write`와 같은 순서).
2. 승인 페이로드는 `{"kind": "meetup", "owner", "intent_hash", "rule_id", "output_hash"}`다. `kind`가 `declassify` 승인과 달라 단일 주인 승인 서명을 모임 승인으로 다시 쓸 수 없다. 반대로 모임 승인도 `declassify`로 쓸 수 없다.
3. 공용 노드 `_check_meetup`(`mesh/shared_node.py`)은 게이트웨이 서명 뒤 같은 검사를 다시 한다. `declassified_by`는 None이어야 하고, 본문·키·`commit_id`(= Intent 해시)가 Intent와 맞아야 한다. 저장 항목은 `kind: "meetup"`, `author`는 제안 비서·주인, 새 필드 `signed_by`는 owners다. 같은 키에 항목이 있으면 409 `version_conflict`다.
4. 기존 커밋 필드 집합(write·declassify·revoke)은 깨지지 않았다(LIVE-P336). 중단 조건에 해당하지 않는다.
5. 알려진 한계 — 단일 주인 경로: `meetup-propose.v1`은 q496부터 단일 주인 `declassify`로도 `meetup-<slot>`에 문구를 올릴 수 있다(LIVE-P314가 이 경로를 쓴다). 그래서 주인 한 명이 혼자 `토요일 오후 3시 모임 제안` 문구를 `kind: "declassify"`로 올릴 수 있다. M9의 성사 판정은 문구만 보지 않고 `kind == "meetup"`과 `signed_by == owners`를 함께 본다. 같은 주인의 단일 `declassify`가 그 주인이 제안자인 meetup 항목을 덮을 수 있고, 제안자 혼자 `revoke`로 철회할 수 있다. 브리프의 "기존 단일 주인 기밀 해제 경로는 그대로 둔다"에 따라 고치지 않았다. 다중 서명만 인정하려면 `meetup-` 키의 단일 주인 `declassify`를 막는 후속 작업과 LIVE-P314 기대값 조정이 필요하다.
6. 알려진 한계 — owner-C taint: q499 보고서 5항과 같이 게이트웨이 taint 표에는 owner-A, owner-B만 있다. `meetup_propose`는 `self.taint.get(owner)`가 없으면 403 `unknown_owner`로 닫힌 쪽으로 거부한다. M9는 비서 A를 제안자로 쓰고 비서 C의 개인 읽기를 쓰지 않는다. C의 프로필 게시는 기밀 해제 경로(`/v1/declassify`)만 쓰므로 taint 표를 건드리지 않는다.
7. 감사 검증: `mesh.verify_audit`은 private-C를 모른다. `m9_plaza.verify_nodes`가 다섯 노드 체인과 교차 연결을 따로 검사한다. `verify_audit`은 고치지 않았다.
8. CLI의 비밀 처리: `assistant meetup-intent`는 Intent와 서명을 0600 파일에만 쓰고 stdout에는 Intent 해시·owners·슬롯·문구만 낸다. `owner_cli sign-meetup`은 관련 주인 집합에 자기가 없으면 `not_owner`로 서명하지 않는다. 승인 키는 owner 묶음에만 있다(LIVE-P337). `assistant meetup-propose`는 승인 파일의 `owner` 필드로 사전을 만들지만, 서명 진위는 게이트웨이와 공용 노드가 위상의 승인 공개 키로 확인한다.
9. 인증 완화는 없다. 새 라우트도 토큰 판정(`MeshNode.authorize`)과 비서 종류 검사를 거친다.

## 시험(LIVE-P330~P339)

| ID | 시험 |
|---|---|
| LIVE-P330~P334 | `test_live_p330_p334_m9_same_seed`: M9 두 번 실행(시나리오 시험은 이것 하나). 루트·바이트 일치, 픽스처 일치, 프로필 세 건, 개인 원문 0건, 전원 서명 성사, 서명 누락 거부, No Write Down |
| LIVE-P335 | 게이트웨이·공용 노드 프로세스 안 호출로 누락·위조·제안자 불일치·문구 불일치 거부와 전원 서명 수락 |
| LIVE-P336 | 커밋 필드 집합 |
| LIVE-P337 | `sign-meetup`의 `not_owner`와 승인 키 배치 |
| LIVE-P338 | 게이트 목록·핀·`ci_gate.sh`·`final4.sh`의 M9 단계 |
| LIVE-P339 | M1 18단계 핀과 S1~S3 핀 값 |

실행 결과(`ad92f5a` 위 작업 사본):
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m9.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_scenario_roots.py mesh/tests/test_rules_registry.py -q -n 4`: 종료 코드 0.
- `mesh/tests web/mesh/tests` 전체(`-n 4`): 107 passed, 종료 코드 0.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: PASS, `1476 passed, 0 failed, 1 skipped, 0 errors`.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only roots`: PASS, `3/3 match`, 메모 `S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949 M9=match`.
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9`: `M9 감사 루트 일치`, 종료 코드 0.
- `python -m mesh.m9_nodes --dir D --check`: private-C 9113을 포함해 9100/9101/9111/9112/9113 건강 검사 통과, 종료 코드 0.
- `git diff --check`: 깨끗하다.
- `scripts/final4.sh` 전체는 돌리지 않았다. 더한 M9 단계와 같은 `ci_scenario_roots.py M9`는 위에서 종료 코드 0이다.

## M1·S1~S3 핀

작업 전후 같다. `python -m mesh.run_demo --seed 42 --run-id m1` 전후 결과:

| 노드 | M1 감사 루트 |
|---|---|
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` (9) |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` (30) |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` (7) |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` (7) |

`scripts/ci_audit_roots.py` 전후 `ROOTS 3/3 match`(S1 `27183bff…`, S2 `5a57d162…`, S3 `3f48bae7…`). M3~M8 픽스처 바이트 비교 시험(`test_scenario_m3.py`~`m8.py`)과 LIVE-P325도 위 전체 실행에서 통과했다.

## 변이 검사

`gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 필요 없어 돌리지 않았다.

## 폴백

2026-12-07 24:00(Asia/Seoul)까지 integration/r21에 이 런이 들어가지 않으면 주인 2명(A, B, 포트 9111/9112만) 버전으로 축소한다. 축소 때는 `PROFILE_SLOTS`와 `OWNERS`에서 C를 빼고, 서명 누락 단계는 주인 B 누락으로 바꾸며, M9 핀과 픽스처를 다시 만든다. 이 브리프에서는 주인 3명 버전을 구현했다.

## 그 밖의 메모

- 메모리 지도(`web/mesh/static/memory_map.js`)에는 private-C·assistant-C 위치와 `missing_owner_signature` 사유 문장이 없다. LIVE-P350은 모르는 사유를 `사유 확인 필요`로 표시하는 동작이라 통과한다. 지도에 M9를 띄우려면 `web/mesh` 후속 작업이 필요하다. 장면 대본에서 지도 장면은 뺐다.
- `ci_gate.sh` roots 단계는 M9 두 번 실행만큼(약 8초) 길어졌다.
- 자기가 띄운 노드 프로세스만 `stop_all`로 멈췄다. pkill은 쓰지 않았다.
