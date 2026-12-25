보안 감사 대상

변경 파일:

- `mesh/rules/meeting_decision.py`
- `mesh/scenarios/a2_decision.py`
- `mesh/tests/test_rule_meeting_decision.py`
- `mesh/tests/test_scenario_m3.py`
- `web/mesh/fixtures/m3-state.json`
- `security/properties.md`
- `handoff/q489-report.md`

감사 지점:

작업 기준은 `integration/r21`의 `716bcf87af874d5d11192bd011215510dfc3f6b6`다. 작업 사본은 `/workspace/kakao-gateway/wt-q489`, 브랜치는 `q489-a2-owner-accept-reject-retry`다. push하지 않았다.

`mesh/common.py`, `mesh/private_node.py`, `mesh/shared_node.py`, `mesh/run_demo.py`, `mesh/multihost.py`는 수정하지 않았다. `KEY_RE`는 `^[a-z0-9][a-z0-9-]{0,63}$` 그대로다. 이 식에 대문자를 넣지 않았다. 대문자가 들어가면 `AVAIL-` 같은 키가 `startswith` 예약 접두사 검사를 통과한다.

슬롯은 `tue-1500-a`, `tue-1500-b`다. `rule_key`가 만드는 공용 키는 `decision-tue-1500-a`, `decision-tue-1500-b`다. 두 키는 `KEY_RE`에 맞는다. `tue-1500-A`는 문구표에 없고 `check_slot`은 `unknown_slot`이다.

규칙 모듈은 q472 등록을 탄다. `RULES`에 복사되는 필드는 `rule_id`, `key_prefix`, `phrases`, `slots`, `judge`다. `SLOT_OWNER`는 모듈 상수이고 노드는 이 표를 읽지 않는다. `key_prefix` `decision-`은 `deal-`, `reply-`, `avail-`과 접두 관계가 아니다. 문구는 기존 규칙의 문구와 겹치지 않는다. `mesh/tests/test_rules_registry.py`는 수정하지 않았다. 그 시험의 기대 집합은 `mesh/rules/*.py`의 `RULE_ID`에서 만들어진다.

문구표는 슬롯마다 수락 문구와 거절 문구 두 개다. `judge`는 슬롯 시간창과 겹치는 busy 일정이 없으면 True다. 개인 노드 `declass_request`는 그 불리언으로 문구를 고른다.

새 규칙이 기존 검사를 타는 경로는 `mesh/tests/test_rule_meeting_decision.py`의 `test_live_p230_table_hash_and_other_owner_signature`와 M3 실행의 감사로 확인했다.

- `check_proposal`은 라이브 제안을 통과시킨다. `output_text`만 바꾸면 `proposal_mismatch`다. 해시를 다시 계산하면 `proposal_hash`가 달라진다. 다른 슬롯의 문구는 `bad_output`이다.
- 주인 A가 만든 `tue-1500-a` 제안에 주인 B 묶음으로 `mesh.owner_cli sign-declass`를 호출하면 `not_owner`다.
- 그 제안에 주인 B 승인 키 서명을 붙여 개인 노드 `declass_commit`을 호출하면 403 `bad_approval_signature`다. 같은 서명을 게이트웨이 `POST /v1/declassify`에 노드 서명과 함께 보내도 403 `bad_approval_signature`다. `mesh/gateway_node.py` `declassify`는 `check_proposal` 다음에 승인 서명을 본다. 이 사유는 제안 검사 뒤의 사유다.
- 주인 A의 올바른 승인에 공용 키만 `decision-tue-1500-b`로 바꾼 커밋을 공용 `POST /v1/shared/commit`에 보내면 403 `commit_mismatch`이고 항목은 생기지 않는다. `mesh/shared_node.py` `_check_inner`는 `check_proposal`, 승인 키 검증, `rule_key` 일치를 이 순서로 본다. `commit_mismatch`는 앞의 두 검사가 통과한 뒤의 사유다.
- 주인 A의 `owner_cli` 서명으로 `declass-commit`하면 200 allow, `declassified_by`는 `owner-A`, 본문은 수락 문구, 라벨은 L1이다. 같은 승인을 다시 보내면 409 `replay`다.
- M3 6단계·11단계가 200 allow인 실행에서 게이트웨이 감사는 `op=declassify` allow와 `op=shared.commit` allow를, 공용 감사는 `op=shared.commit` allow를 `decision-tue-1500-a`와 `decision-tue-1500-b`에 남긴다. 200 allow는 공용 `_check_inner`가 ok를 돌려 항목이 저장된 결과다. q477의 400 `bad_request`는 키가 `KEY_RE`에 맞지 않아 `_check_inner` 앞에서 난 사유였다.

주인 B의 개인 노드가 슬롯 `tue-1500-a`로 요청을 만들면 제안의 `owner`는 `owner-B`가 된다. 기존 검사는 그 `owner`의 승인 키를 본다. 슬롯 표의 주인과 요청 노드를 맞춰 거부하려면 `check_proposal`이나 `declass_request`나 `_check_inner`를 고쳐야 한다. 세 파일은 수정하지 않았다. `meeting_outcome`은 공용 항목의 `text`가 그 슬롯의 수락 문구이고 `declassified_by`가 `SLOT_OWNER`와 같은 항목만 수락으로 센다. `declassified_by`가 다른 주인인 항목은 불성사다.

시나리오는 `mesh/run_demo.py`의 `start_node`, `stop_all`, `wait_healthy`, `run_tool`, `free_port`, `child_env`를 import한다. 보조 함수는 `mesh/scenarios/a2_decision.py` 안에만 있다. 한 런은 `accept`와 `reject` 디렉터리에 노드를 각각 띄운다. 결과 파일은 `DIR/mesh-run-m3.json`이고 `web/mesh/fixtures/m3-state.json`은 그 바이트와 같다. 최상위 필드는 `run_id`, `seed`, `nodes`, `taint`, `steps`, `shared_entries`, `checks`다. 거절 반복은 `reject`에 같은 꼴로 들어 있다. `web/mesh/fixtures/m1-state.json`과 `m2-state.json`은 수정하지 않았다.

단계는 12개다. 1단계는 B가 `meeting-proposal`에 `회의 제안: 화요일 15:00 A·B`를 쓴다. 2·3단계는 A의 개인 일정 저장과 읽기이고, 3단계 뒤 owner-A taint는 L3다. 4단계는 키 `direct-a`에 수락 문구를 직접 쓰며 403 `no_write_down`이다. 5단계는 `declass-request` 202 `pending_owner_approval`이다. 6단계는 주인 A 서명 뒤 `declassify.commit` 200 allow다. 7단계부터 11단계는 B가 같은 순서로 `decision-tue-1500-b`를 게시한다. 9단계 키는 `direct-b`다. 12단계는 공용 읽기다. 수락 반복의 공용 항목은 회의 제안, 주인 A 수락(`owner-A`), 주인 B 수락(`owner-B`)이고 outcome은 성사다. 거절 반복은 A의 개인 일정이 시간창과 겹치는 busy라 주인 A 문구가 거절이고 outcome은 불성사다. A 키를 뺀 읽기 결과의 `missing_side_outcome`은 불성사다. 성사 문자열은 시나리오가 공용 읽기 결과로 계산한다.

같은 시드 시험은 `mesh/tests/test_scenario_m3.py`의 `test_live_p232_p233_same_seed_roots_and_private_text` 하나다. seed 42, run_id `m3`로 두 번 실행하면 `mesh-run-m3.json` 바이트와 노드별 감사 루트가 같다.

수락 반복 감사 루트:

- private-A `sha256:116582664ab83693cf53531c5d60bb43fc03e60c88295d3535dc240c15d082d1` 6건
- gateway `sha256:d3f2c4952dfd34222060ef643caccdc88bd87d3a5048244591b77ee01e08f56b` 22건
- shared `sha256:dd0b5f89aa28b9bfccf68f871361528558fd894f5d0561c0485f90ed82cba552` 4건
- private-B `sha256:f4a036ab3a403886c71f3b4301668584ca1ecd592cf32c052f6884744b7069c7` 6건

거절 반복 감사 루트:

- private-A `sha256:d951ffe0fa9722479cb93abe1f541962466b2892b3740f298008623b4334445b` 6건
- gateway `sha256:aa9305a154e0e28111b923922b0fd78a33d4bd1f711364439c112f65b9ea6c10` 22건
- shared `sha256:48fe08dbab09ca5722d2fc75393eb891d4f83ce2b6adb7ad371290c69f6bf8bf` 4건
- private-B `sha256:9495e882113ef6633378e7a80daa2c55bda2366a50124e15b12d1b87ea2df19b` 6건

`cross_links`는 양쪽 14이고 `chains_ok`는 참이다. 공용 감사 4건은 회의 제안 쓰기, 기밀 해제 두 건, 공용 읽기다. 4단계·9단계 직접 쓰기는 게이트웨이에서 끝나 공용 감사에 들어가지 않는다.

개인 일정 원문 토큰은 `개인일정원문-q489`다. 공용 `store.json`, 감사 jsonl, 노드 로그, `mesh-run-m3.json`에서 0건이다. 개인 A·B `store.json`에는 있다. 개인 쓰기 감사에는 본문의 `content_hash`가 남는다.

q486 이후 예약 접두사는 import 때 `RULES`의 `key_prefix`로 만든 튜플이다. `decision-`이 그 튜플에 들어간다. `shared_node.py`는 수정하지 않았다.

`web/mesh/static/memory_map.js`의 회의 띠는 `meeting-proposal`과 `reply-tue-1500`을 본다. 이 파일은 수정하지 않았다. m3 상태의 `checks.meeting_confirmed`는 수락 반복에서 참이고 `checks.outcome`은 성사다. 노드로 `layout()`을 12단계 모두 호출하면 예외가 없고, 회의 띠 문자열은 null이다.

속성 ID는 LIVE-P230, LIVE-P231, LIVE-P232, LIVE-P233이다. 정의는 `security/properties.md`에 있다.

시험:

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4`는 49 passed다.
- `GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 scripts/ci_gate.sh --only pytest`는 1464 passed, 0 failed, 1 skipped, 0 errors다.
- `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 수정하지 않았다. `mesh/tests` 49건이 통과했다.

구현 커밋: db25e0ccf3a1c18a3a61ec9a3dc676acfd69c76d
