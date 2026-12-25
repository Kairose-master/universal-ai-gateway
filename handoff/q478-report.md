보안 감사 대상

변경 파일

- `handoff/q478-report.md`

`mesh/rules/work_handoff.py`, `mesh/scenarios/b1_handoff.py`, `mesh/tests/test_scenario_m5.py`, `web/mesh/fixtures/m5-state.json`은 이 브랜치에 없다. 제품 코드의 바이트는 integration/r21 `b00ac2dafc495acacf8bea98f224e28f133032d3`와 같다.

감사 지점

감사자는 아래 네 곳을 본다. 상태 4종 규칙 파일을 두면 기존 시험 기대값이 바뀌고, 문구를 고르려면 기존 `mesh/private_node.py`를 고쳐야 한다. 브리프의 중단 조건에 해당해 규칙·시나리오·시험·픽스처를 넣지 않았다.

1. 문구 길이. `mesh/rules/__init__.py` `_phrase_pair`(17–25행)는 문구를 문자열 둘의 튜플로만 받는다. 슬롯 `task-1`~`task-3`에 대기·진행·차단·완료 네 문자열을 둔 모듈을 임시 디렉터리에 넣고 import하면 `ValueError: bad_phrases`가 난다. 같은 예외는 `mesh.common`의 규칙 적재를 멈춘다. 확인 명령은 임시 트리에 `work_handoff.py`를 복사한 뒤 `import mesh.rules`였다.

2. 문구 선택. `mesh/private_node.py` `declass_request`(124–125행)는 문구 둘을 풀어 `judge(entries, slot) -> bool`로 하나를 고른다. q472 등록 구조의 judge도 bool이다. 상태 4종에서 하나를 고르려면 이 함수를 고쳐야 한다. 이 파일은 기존 `mesh/*.py`다.

3. 상태 필드. `_check_body`(19–21행)는 본문 키를 `text`, `day`, `start`, `end`, `busy` 안으로 둔다. `status` 키는 400 `bad_request`다. judge가 업무 항목의 상태 필드를 읽으려면 이 검사를 고쳐야 한다.

4. 시험 기대값. `mesh/tests/test_rules_registry.py` LIVE-P200(83–84행)은 복사한 트리에 모듈을 하나 더할 때 규칙 수를 3으로 두고, 이 프로세스의 `RULES` 키를 `slot-availability.v1`, `meeting-reply.v1`로 둔다. LIVE-P202(108행)도 같은 두 키를 둔다. `mesh/rules/work_handoff.py`를 추가하면 두 값이 바뀐다. 기대값을 유지한 채 파일을 추가하면 두 시험이 실패한다.

공용 항목의 저자·version·철회는 `mesh/shared_node.py` `_apply`에 있다. 기밀 해제가 성립하면 author는 서명한 주인의 비서 하나다(`_author_for`, 108–116행). `RESERVED_PREFIXES`(18행)는 `avail-`, `reply-`다. `handoff-`로 시작하는 새 키의 일반 쓰기는 이 튜플에 걸리지 않는다. 이미 있는 항목을 다른 주인이 덮으면 `other_owner`다. 철회 성공 기록은 감사 체인과 `history`에 남고, 읽기 목록에서는 빠진다. 접두사 표를 규칙에서 만드는 작업은 q486이다.

M1 18단계 감사 루트와 공식 S1~S3 핀은 이 브랜치에서 그대로다. 제품 코드를 바꾸지 않아 `mesh.run_demo`를 다시 돌리지 않았다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다. pytest와 `scripts/ci_gate.sh`도 실행하지 않았다.

선행 확인: `git -C /workspace/kakao-gateway/wt-int21 cat-file -e integration/r21:mesh/rules/__init__.py`는 성공했다. 기준은 integration/r21 `b00ac2dafc495acacf8bea98f224e28f133032d3`이고 `70d0f1e`의 후손이다.

작업 브랜치: `q478-b1-handoff-scenario`. push하지 않았다.

커밋: `5b4b4257e8643d92c4e4a85a1e2f3d0359a9ba2c`
