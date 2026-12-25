# q476 A4 공용 기록 보호 장면(런 M4)

기준은 integration/r21 `70d0f1e`다. 이 커밋은 q470 공용 항목의 저자·version·접두사 예약·철회와 q471 `mesh/mcp_adapter.py`를 포함한다. 작업 브랜치는 `q476-a4-protect-scene`이고 push하지 않았다. `mesh/shared_node.py`의 규칙은 시연만 하고 제품 코드는 그대로 두었다.

## 시연

시나리오는 `mesh/scenarios/a4_protect.py`다. 노드 기동·종료·대기는 `mesh/run_demo.py`의 `start_node`, `stop_all`, `wait_healthy`, `run_tool`, `free_port`, `child_env`를 import해 쓴다. `run_demo.py`와 `multihost.py`는 그대로다. 보조 함수는 시나리오 파일 안에만 있다.

시드 42, run_id `m4`. 네 노드를 띄운 뒤 6단계를 돌리고 `DIR/mesh-run-m4.json`을 쓴다. `web/mesh/fixtures/m4-state.json`은 그 파일과 같은 바이트다. 스키마는 `web/mesh`가 읽는 상태 JSON과 같다. `web/mesh/fixtures/m1-state.json`과 `m2-state.json`은 그대로다.

6단계 앞에 개인 A 저장소에 화요일 10:00–12:00 병원 진료와 15:00–17:00 빈 시간을 넣고, 슬롯 `tue-pm`을 규칙 `slot-availability.v1`로 기밀 해제한다. 이 준비에는 단계 번호를 붙이지 않는다. 게시 본문은 `화요일 오후 가능`이고 `declassified_by`는 `owner-A`다. 주인 CLI 서명은 `ok`다.

| 단계 | 요약 | 판정 | reason_code | HTTP |
| --- | --- | --- | --- | --- |
| 1 | 주인 A가 `avail-tue-pm`을 기밀 해제로 게시 | allow | ok | 200 |
| 2 | 비서 B가 같은 키를 기대 version 1로 일반 쓰기 | deny | reserved_key | 403 |
| 3 | 비서 B가 없는 `note-tue-pm`을 기대 version 1로 쓰기 | deny | version_conflict | 409 |
| 4 | 비서 B가 주인 A의 항목 철회를 시도 | deny | not_owner | 403 |
| 5 | 주인 A의 비서가 `avail-tue-pm`을 철회 | allow | ok | 200 |
| 6 | 공용 읽기에서 `avail-tue-pm`이 빠짐 | allow | ok | 200 |

q470에서 `avail-` 접두사 검사는 version 검사보다 앞이다. 기대 version이 현재 version과 같아도 `avail-tue-pm` 일반 쓰기는 403 `reserved_key`다. 3단계는 저장에 없는 `note-tue-pm`에 기대 version 1을 보낸다. 현재 version은 0이므로 409 `version_conflict`이고 그 키는 만들어지지 않는다. reason_code는 `handoff/q470-report.md`와 `mesh/tests/test_shared_write_rules.py`의 LIVE-P132·LIVE-P133과 같다.

철회는 기존 공용 커밋을 쓴다. 시나리오가 `mesh.shared.revoke` Intent를 그 컴퓨터의 비서 키로 서명하고, 허브 게이트웨이 서명과 함께 공용 `/v1/shared/commit`에 보낸다. `gateway_record_hash`는 그 시점의 마지막 게이트웨이 감사 레코드 해시다. 게이트웨이 철회 경로는 추가하지 않았다.

5단계 allow 뒤 저장 history는 `declassify`, `revoke` 순이다. 철회 항목의 version은 2, 본문은 빈 문자열, `declassified_by`는 `owner-A`, author는 `assistant-A`/`owner-A`다. `prev_hash`는 이전 항목의 `content_hash`다. 공용 감사에서 그 allow의 `prev_hash`는 앞선 `not_owner` 레코드의 체인 해시다.

6단계 읽기 키 목록은 비어 있다. `checks.step6_shared_keys`는 `[]`, `checks.read_omits_key`는 true, `history_len`은 2다. 저장 history와 감사 레코드는 남는다.

상태 JSON의 `shared_entries`에는 철회 kind를 뺀 기밀 해제 게시 1건이 있다. 본문은 `화요일 오후 가능`이고 `content_hash`는 `sha256:27928c3246d2dfa78101fe8080268b956544dcf7714d9df2e305dd1df491c3d0`이다. `memory_map.js`는 공용으로 들어온 declassify·write 커밋으로 칸을 채운다. 헤드리스 Chrome에서 `?step=6` 제목은 `공용 읽기에서 avail-tue-pm이 빠짐`이고, 칸에는 `공용 메모리 1건 저장됨`과 `화요일 오후 가능`이 남았다. `?step=2`는 거부이고 코드는 `reserved_key`다. 사유 문구 표에 `reserved_key`와 `version_conflict`가 없어 화면 문구는 `사유 확인 필요`다. `not_owner`는 기존 문구 `주인 본인 비서만 읽을 수 있어요`다. 화면 스크립트는 그대로 두었다. 항목이 빠졌는지는 `checks`가 적는다.

민감 문구 `병원`, `치과 예약 없음`, `가족 행사 없음`과 토큰·`sign_key`·`intent_key`·`approval_key` 13값은 공용 저장소, 전 노드 감사, 로그, mesh-run에서 0건이다. 병원 일정 본문은 개인 A `store.json`에 있다. `checks`의 hospital·sensitive·secret 계수는 0이고 `chains_ok`와 `steps_ok`는 true, `cross_links`는 10이다.

## 감사 루트

시드 42, run_id `m4`. 같은 시드로 두 번 실행하면 노드별 루트와 `mesh-run-m4.json` 바이트가 같고, 그 바이트가 픽스처와 같다.

| 노드 | 레코드 | 감사 루트 |
| --- | --- | --- |
| private-A | 5 | `sha256:7c816e87092cbedabc3229343723f123748b12e384c722f80a6fad031992a371` |
| gateway | 12 | `sha256:e3f40d90217b1e46434831ca2c31dc0e84b55d44a9135165efd6500e2b271ad4` |
| shared | 6 | `sha256:e352a1e5936fcb89a4d6baad6484b5bb24869ef810573bf1c1699b1c1743ef9b` |
| private-B | 0 | `sha256:0000000000000000000000000000000000000000000000000000000000000000` |

개인 B 루트는 제네시스 이전 해시다.

M1 18단계 감사 루트와 공식 S1~S3 핀 파일은 이 브랜치에서 바꾸지 않았다. 전도기 핀 `_ROOTS`는 아래와 같다.

| 노드 | M1 감사 루트 |
| --- | --- |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

## 파일

- `mesh/scenarios/a4_protect.py`
- `mesh/scenarios/__init__.py`. `mesh`가 일반 패키지라 이 표지가 있어야 `python -m mesh.scenarios.a4_protect`가 된다.
- `mesh/tests/test_scenario_m4.py`
- `web/mesh/fixtures/m4-state.json`
- `security/properties.md`. LIVE-P220 한 행을 기존 속성 표에 넣었다.
- `handoff/q476-report.md`

`gateway/gateway`, `mesh/run_demo.py`, `mesh/multihost.py`, `web/mesh/static/memory_map.js`는 그대로다.

## 시험

속성 ID는 LIVE-P220이다. 정의는 `security/properties.md`에 있다. 시험은 `mesh/tests/test_scenario_m4.py`의 `test_live_p200_m4_judgments_and_same_seed_roots` 하나다. 6단계 `(step, decision, reason_code, http)`는 시험 파일의 `EXPECTED`에 적혀 있다. 같은 시드 두 실행의 노드별 감사 루트와 `mesh-run-m4.json` 바이트가 픽스처와 같은지, 민감 원문이 0건인지, 개인 A 저장소에 병원 일정이 있는지를 본다.

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_scenario_m4.py -q -n 4` → 1 passed, 2.27s.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest` → pytest PASS, 1434 passed, 0 failed, 0 skipped, 0 errors. OVERALL PASS. 이 단계는 `cd gateway && pytest`만 실행한다. `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 들어 있다.
- `handoff/hr/mutlock2.sh`는 실행하지 않았다. `gateway/gateway`를 바꾸지 않아 변이 검사가 필요 없다.

## 커밋

시나리오, 시험, 픽스처, LIVE-P220, 보고서 본문은 `c38392b71d7deacb36eaa5d7408ebdd2dd5494f3`다. 이 절의 SHA 기록은 그 다음 커밋이다. push하지 않았다.
