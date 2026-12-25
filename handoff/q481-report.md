보안 감사 대상

## 변경 파일

- `handoff/q481-report.md`

`mesh/rules/team_status.py`, `mesh/scenarios/b5_notice.py`, `gateway/scripts/scenario_b5_team_notice.py`, `mesh/tests/test_scenario_m8.py`, `web/mesh/fixtures/m8-state.json`은 없다. 기존 `mesh/*.py`, `gateway/gateway/*`, 시험 기대값, 속성 정의, M1·M2 픽스처는 그대로다.

## 감사 지점

`team-status.v1`을 넣지 않았다. 확인용 모듈을 잠시 두고 지웠다. 지운 뒤 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py -q -p no:cacheprovider -n 4`는 3건 통과다.

1. 문구 꼴. `mesh/rules/__init__.py` `_phrase_pair`(17–25행)는 문구를 서로 다른 문자열 둘의 튜플로만 받는다. 슬롯 `status-ok`, `status-delay`, `status-blocked`의 값을 한 줄 문자열로 두고 `import mesh.rules`하면 `ValueError: bad_phrases`(`__init__.py` 25행)다. 세 슬롯의 두 번째 문구를 같은 문자열 `상태 공지를 취소합니다`로 두면 `_collect`(96–98행)가 `ValueError: duplicate_phrase`를 낸다. 확인 명령은 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'import mesh.rules'`였다.

2. 규칙 수. 세 슬롯에 서로 다른 문구 쌍을 두면 import는 된다. 확인에 쓴 쌍은 `오늘 일정대로 진행합니다`/`정상 공지를 취소합니다`, `오늘 일정이 지연되었습니다`/`지연 공지를 취소합니다`, `오늘 진행이 막혔습니다`/`차단 공지를 취소합니다`다. 슬롯 창은 `mon`, 이름, `09:00`, `18:00`이다. 접두사는 `team-`이고 규칙 id는 `team-status.v1`이다. `judge`는 `True`를 반환한다. 이때 `RULES` 키는 `meeting-reply.v1`, `slot-availability.v1`, `team-status.v1`이다. 같은 pytest 명령의 결과는 2건 실패, 1건 통과다.
- `test_live_p200_added_rule_module_is_in_the_table` 83행은 `{"ok": True, "n": 3}`을 기대한다. 관측값은 `{"ok": True, "n": 4}`다.
- 같은 시험 84행은 이 프로세스의 `set(RULES)`를 `slot-availability.v1`, `meeting-reply.v1`로 고정한다. 83행에서 실패해 84행은 실행되지 않았다.
- `test_live_p202_rules_table_rejects_runtime_writes` 108행은 같은 두 규칙을 기대한다. 관측 집합에 `team-status.v1`이 더 있다.
- `test_live_p201_registry_rejects_conflicting_modules_on_import`는 통과했다.

수집기 `_collect`(74–80행)는 `mesh/rules/*.py`를 import 시점에 모두 읽는다. 새 파일을 빼려면 `mesh/rules/__init__.py`를 고쳐야 하고, 그 파일은 수정 범위 밖이다. 83행과 108행의 기대값을 고치면 기존 시험의 기대값을 바꾸는 일이 된다. 확인용 모듈은 삭제했다.

3. 개인 노드. `mesh/private_node.py` `declass_request`(124–125행)는 등록된 문구 둘을 풀어 `judge`의 bool로 하나를 고른다. 문구 쌍이 표에 있으면 이 함수는 그대로 호출된다. `_check_body`(19–21행)의 본문 키는 `text`, `day`, `start`, `end`, `busy`다. 개인 메모의 `text`는 그 키 안에 들어간다. 이번 중단은 1과 2다.

4. 공용 접두사. `mesh/shared_node.py` `RESERVED_PREFIXES`(18행)는 `avail-`, `reply-`다. `team-`은 이 튜플에 없다. 기밀 해제 커밋의 키는 `rule_key`가 `team-<slot>`으로 만든다. 접두사 표를 규칙에서 만드는 작업은 q486이다(`handoff/r22-batch1-report.md`).

5. 게이트웨이 발신. `gw.message.send`의 인자 키는 `recipient`뿐이다(`gateway/gateway/live_plan.py` 97행). `MockMessenger`(`gateway/gateway/connectors.py` 124–125행)에는 방 허용 목록과 본문 비교가 없다. `MailConnector.allows`(`gateway/gateway/mail.py` 39–45행)는 수신처가 집합에 있는지만 본다. `from_env`(33–36행)는 사서함 정규식에 맞는 주소만 남긴다. 그 검사는 커넥터가 `MailConnector`일 때 돈다(`gateway/gateway/live.py` 447–450행). 승인 없는 `gw.message.send`는 기존 `pending_owner_approval`이고 모의 발신 횟수는 0이다. 본문 비교와 방 포함 검사는 시나리오 스크립트에서 호출 전에 처리할 수 있다. 이 조합은 `gateway/gateway` 수정 없이 가능하다. 규칙 파일을 넣지 않아 `gateway/scripts/scenario_b5_team_notice.py`와 `mesh/scenarios/b5_notice.py`는 쓰지 않았다. `--channel mock-kakao`는 이 브리프 범위 밖이다. `gateway/gateway/kakao_mock`은 호출하지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀(q94)의 기대값은 그대로다. 제품 코드를 바꾸지 않아 그 루트를 다시 재지 않았다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다. 속성 ID는 추가하지 않았다.

선행 확인: `git -C /workspace/kakao-gateway/wt-int21 cat-file -e integration/r21:mesh/rules/__init__.py`는 성공했다. 기준은 integration/r21 `769dc9ec2f915c384abb31f0e40a9ee624052cab`다. `70d0f1e`의 자손이다. `mesh/mcp_adapter.py`가 있다. 작업 브랜치는 `q481-b5-team-notice-mock`다. 작업 사본은 `/workspace/kakao-gateway/wt-q481`다. push하지 않았다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q481-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, 1464 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. pytest 로그의 요약은 `1464 passed, 1 skipped, 29 xfailed in 26.12s`다. 로그는 `/tmp/q481-ci`다. 이 실행 시점의 제품 트리는 integration/r21과 같다.

## 커밋

구현 커밋은 이 보고서가 처음 기록된 커밋이다. SHA는 다음 줄에 적는다.

커밋: 2a2b1c2fd49007113f928321692bd973ab7debf0
