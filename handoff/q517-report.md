보안 감사 대상

# q517 모임 키는 다중 서명 커밋만 허용하고 taint 표는 위상 주인을 따른다

기준: 작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` = `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`. 이 브랜치의 부모다. 보고서 작성 시 같은 명령은 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다. integration/r21이 그 사이에 전진했다. 이 브랜치는 `2b49f76` 위에 있다.
브랜치: `q517-meetup-multisign-only` (작업 사본 `/workspace/kakao-gateway/wt-q517`). push하지 않았다.
커밋 SHA: 작업 커밋 `b17c858751a7545eff7dbf8acd6fabffe41e2ec0`. 이 줄을 고친 보고서 커밋은 그 바로 뒤에 있다.

## 변경 파일

- `mesh/meetup.py`: 고정 사유 `meetup_multisign_only`와 `meetup_declassify_reason`.
- `mesh/gateway_node.py`: `POST /v1/declassify`에서 그 사유로 거절. 새 taint 표는 `topology_owners`로 만든다.
- `mesh/shared_node.py`: `_check_inner`의 기밀 해제 재검증에서 같은 사유로 거절.
- `mesh/tests/test_rules_plaza.py`: LIVE-P314만 거절 확인으로 바꿨다.
- `mesh/tests/test_meetup_multisign_only.py`(새 파일): LIVE-P410~LIVE-P413.
- `security/properties.md`: LIVE-P410~LIVE-P413 정의.
- `handoff/q517-report.md`: 이 보고서.

손대지 않은 것: `web/mesh/fixtures/m9-state.json`, `scripts/scenario_roots.json`, `mesh/tests/test_scenario_m9.py`, `mesh/common.py`의 `OWNERS`, `mesh/tests/test_rules_registry.py`, `mesh/rules/*`, `mesh/scenarios/m9_plaza.py`, `gateway/gateway`, M1 픽스처, 공식 S1~S3 핀.

## 감사자가 봐야 할 지점

1. 사유 코드는 `meetup_multisign_only`다. `mesh/meetup.py`의 `meetup_declassify_reason`은 규칙이 `meetup-propose.v1`이거나 키가 `meetup-`로 시작하면 이 문자열을 돌려준다.
2. 게이트웨이 `declassify`(`mesh/gateway_node.py`)는 노드 인증, `actor_mismatch`, `bad_signature`, `intent_mismatch` 다음에 이 사유를 본다. `check_proposal`과 `used_proposals` 소비보다 앞이다. 거절은 403이다. 슬롯이 `rule_key`를 통과하면 감사 필드에 `meetup-<slot>`을 남긴다.
3. 공용 `_check_inner`(`mesh/shared_node.py`)는 `write`·`revoke`·`meetup` 분기 다음에, `check_proposal` 앞에 같은 함수를 본다. `kind`가 `meetup`인 커밋은 `_check_meetup`으로 끝나고 이 거절에 닿지 않는다. 키가 `meetup-`로 시작하는 `declassify`도 같은 사유다. LIVE-P410은 규칙 `slot-availability.v1`과 키 `meetup-sat-1500`의 조합이 403인 것을 본다. `COMMIT_FIELDS`는 그대로다.
4. LIVE-P314를 바꾼 이유: 그 시험은 단일 주인 `declassify`로 `meetup-sat-1500`에 `토요일 오후 3시 모임 사양`을 올렸다. 그 요청은 이제 403 `meetup_multisign_only`다. 시험은 요청·주인 서명 뒤 그 거절과 공용 `meetup-` 항목 0건을 확인한다. `plaza-board-game` `보드게임 관심 있음`, `plaza-hiking` `산책 관심 없음`, 둘의 `declassified_by == owner-A`, 같은 시드 두 번의 감사 루트, 개인 원문 부재는 그대로다. 다른 기존 시험의 기대값은 고치지 않았다. `security/properties.md`의 LIVE-P314 행은 같은 시드 두 번과 개인 원문 부재만 말하므로 그대로 두었다.
5. `topology_owners`는 위상 `nodes`와 `actors`에 적힌 주인을 모아 정렬한다. 새 `state.json`의 taint 표는 그 주인마다 L1이다. 저장분이 있으면 그 표를 읽는다. `mesh.common.OWNERS`는 `("owner-A", "owner-B")` 그대로다. 확인한 init 결과에서 m1~m8의 주인 튜플은 `("owner-A", "owner-B")`이고 m9는 `("owner-A", "owner-B", "owner-C")`다.
6. M9 결과 바이트: seed 42, run_id m9를 한 번 실행해 `web/mesh/fixtures/m9-state.json`과 비교했다. 노드별 감사 루트는 `scripts/scenario_roots.json`의 M9 및 픽스처와 같다. 단계 `(step, decision, reason_code)`와 `checks`도 같다. `taint`와 `taint_after`를 뺀 문서는 같다. 파일 바이트는 20589대 19286으로 다르다. 1~18단계의 `taint_after`는 픽스처의 owner-A·owner-B 값을 유지한 채 owner-C `L1_TEAM`이 더해진다. 최종 `taint`도 owner-A `L3_PRIVATE`, owner-B `L1_TEAM`에 owner-C `L1_TEAM`이 더해진다. 감사 레코드에는 taint 표 본문이 없어 루트는 그대로다.
7. 기존 시험 `test_live_p330_p334_m9_same_seed`는 59행 `mesh-run-m9.json` 바이트를 픽스처와 비교한다. 이 비교는 실패한다(1 failed, 5.68s). 픽스처, `scripts/scenario_roots.json`, `mesh/tests/test_scenario_m9.py`는 수정 범위 밖이라 고치지 않았다. 여기서 기대값 갱신을 멈췄다.
8. 인증 완화는 없다. 거절은 기존 토큰·서명 검사 뒤에 있다. `gateway/gateway`는 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 이 작업 사본에 없고, 제품 코드 변이가 필요 없어 실행하지 않았다.

## 시험

| ID | 내용 |
|---|---|
| LIVE-P410 | 단일 주인 `meetup-propose.v1` 기밀 해제는 게이트웨이와 공용 노드가 403 `meetup_multisign_only`다. 제안 해시는 소비되지 않는다. 키가 `meetup-`인 다른 규칙의 `declassify`도 같은 사유다. 공용 항목은 0건이다. |
| LIVE-P411 | 게이트웨이에서 주인 C 서명이 빠지면 403 `missing_owner_signature`이고 Intent는 소비되지 않는다. 공용 노드에서 A·B·C 서명의 `meetup-sat-1500`은 `kind` `meetup`, 문구 `토요일 오후 3시 모임 제안`, `signed_by` 세 주인이다. 서명이 빠진 `meetup-sun-1400`은 403이고 그 키는 생기지 않는다. |
| LIVE-P412 | 기본 위상 taint는 owner-A, owner-B이고 L1이다. M9 실시간 게이트웨이의 처음 taint는 owner-A, owner-B, owner-C이고 L1이다. owner-C 비서가 개인 항목을 읽은 뒤 `plaza-coffee` 쓰기는 403 `no_write_down`이다. 공용 항목은 0건이다. |
| LIVE-P413 | seed 42로 M1을 두 번 실행하면 노드별 감사 루트가 `mesh/fixtures/m1-state.sample.json`과 같다. M3~M9를 각각 두 번 실행하면 `scripts/scenario_roots.json`과 같다. 시나리오를 두 번 돌리는 시험은 이 하나다. |

## 검증

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins -q --tb=short` → 1 passed, 30.46s.
- 같은 해석기로 `mesh/tests/test_meetup_multisign_only.py` `mesh/tests/test_rules_plaza.py` `mesh/tests/test_scenario_m9.py` `mesh/tests/test_rules_registry.py` `gateway/tests/test_docs_property_ids_defined.py` `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4 -k 'not p413 and not test_live_p330_p334_m9_same_seed'` → 종료 코드 0, 131 passed.
- `mesh/tests/test_scenario_m9.py::test_live_p330_p334_m9_same_seed` → 1 failed, 5.68s, 59행 바이트 비교. 6항의 측정과 같다.
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py` → S1·S2·S3 OK, `ROOTS 3/3 match`. 핀 값은 q94와 같다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q517-ci scripts/ci_gate.sh --only pytest` → pytest PASS, 1476 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS. 로그는 `/tmp/q517-ci`다. 이 단계는 `gateway/` pytest만 돌린다.

M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 그대로다. M3~M9 감사 루트 핀도 그대로다.
