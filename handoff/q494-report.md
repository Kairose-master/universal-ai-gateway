보안 감사 대상

## 변경 파일

- `mesh/rules/deal_offer.py`
- `mesh/private_node.py` (추가 8줄, 삭제 1줄)
- `mesh/DESIGN.md`
- `mesh/tests/test_deal_quota_persist.py`
- `security/properties.md`
- `handoff/q494-report.md`

공용 노드와 게이트웨이 코드, `gateway/gateway`는 이 브랜치의 수정 파일에 없다.

## 감사 지점

개인 노드 저장 폴더는 `store.json`과 `audit.jsonl`이 있는 디렉터리다. 판정 기록은 그 폴더의 `deal-quota.json`이다. 쓰기는 `mesh/common.py`의 `write_private_json`이다. 임시 파일 `deal-quota.json.tmp`를 모드 0600으로 연 뒤 fsync하고 바꾼다.

본문은 `{"seen": {슬롯: 불리언}}`이다. 최상위 키는 `seen` 하나다. 슬롯은 `offer-10`부터 `offer-100`까지 만원 단위 5 간격 안이고, 값은 JSON `true` 또는 `false`다. 개수는 2 이하다. 중복 키는 `object_pairs_hook`에서 `bad_quota`가 된다. `0`과 `1`은 불리언으로 받지 않는다.

파일이 없으면 `_seen`은 비고 새 슬롯은 2개까지 연다. 읽기 오류, UTF-8 실패, JSON 실패, 위 모양과 다른 본문은 `_closed`로 두고 `_seen`을 비운다. 닫힌 `judge`는 `compare`를 호출하지 않고 False를 돌려 그 슬롯을 `_seen`에 넣지 않는다. 닫힌 상태에서는 `save_quota`가 파일을 쓰지 않아 깨진 바이트가 다음 기동에도 남는다.

`mesh/private_node.py`의 연결은 두 곳이다. `__init__`이 저장소를 읽은 뒤 `load_quota(self.quota_path)`를 호출한다. `declass_request`는 `rule_id`가 `deal-offer.v1`일 때 `slot_available` 직후 `save_quota(self.quota_path)`를 호출한다. 다른 규칙의 기밀 해제 요청은 이 파일을 쓰지 않는다. `git diff --numstat` 기준 추가 8줄, 삭제 1줄이다.

열린 슬롯과 횟수를 넘어 막힌 슬롯은 기존 `declassify.request` 감사 레코드로 남는다. `decision`은 `pending`, `reason_code`는 `pending_owner_approval`, `key`는 `deal-<slot>`, `content_hash`는 출력 문구의 `text_hash`다. 막힌 요청의 HTTP는 202이고 `proposal.output_text`는 그 슬롯의 `제시안 N원 거부`다. 판정 파일의 `seen`에는 열린 슬롯만 있다.

`_seen`은 프로세스 메모리다. 개인 노드 프로세스는 기동 때 자기 저장 폴더의 파일만 읽는다. 노드는 `mesh.node --role private` 프로세스마다 하나다.

M6(seed 42, run_id `m6`)을 두 번 실행한 `mesh-run-m6.json` 바이트는 `web/mesh/fixtures/m6-state.json`과 같다. 노드별 감사 루트는 아래와 같다.

| 노드 | 감사 루트 | 건수 |
| --- | --- | --- |
| private-A | `sha256:63f0d94c17c5ae278303953a3d7b53e5382972452d8949c9f9451a406da0aaf2` | 2 |
| gateway | `sha256:63e50e3b1fb13ac7fb88a4f5eace3de2121300ef27d290d7fb352c8ab0ef1560` | 19 |
| shared | `sha256:8b32fb0573d40dd983bc8951cdc8a20e41e51d87c669cd5401e69590fd9d0a8e` | 3 |
| private-B | `sha256:64147d976400eb2f71db392c2f6ebed853c63d61bf834c191ed180909b2aaadf` | 12 |

M1 18단계 감사 루트는 `mesh/tests/test_conductor.py`의 `_ROOTS`와 같다. 이 값과 공식 S1~S3 핀 파일은 수정하지 않았다. `mesh/tests` 49건과 `scripts/ci_gate.sh --only pytest`가 통과했다.

| 노드 | M1 감사 루트 |
| --- | --- |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

속성 ID는 LIVE-P290, LIVE-P291, LIVE-P292다. 정의는 `security/properties.md`에 있다. 시나리오 시험은 `test_live_p292_m6_same_seed_matches_fixture` 하나다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4` | 49 passed, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | `1464 passed, 0 failed, 1 skipped, 0 errors` |

`scripts/ci_gate.sh --only pytest`는 `gateway/` 시험을 돌린다. `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 그 안에 있다. mesh 시험은 위 첫 명령으로 돌렸다.

`gateway/gateway` 제품 코드는 변경이 없다. 변이 검사 `handoff/hr/mutlock2.sh`는 돌리지 않았다.

## 커밋

기준은 integration/r21 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. 브랜치는 `q494-deal-quota-persist`다. push하지 않았다.

구현 커밋: `da8b95218da73b1b2db25955beff7e9e3cec2540`
