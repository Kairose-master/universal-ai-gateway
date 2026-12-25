보안 감사 대상

## 변경 파일

- `handoff/q480-report.md`

`mesh/rules/care_status.py`, `mesh/scenarios/b4_care.py`, `mesh/tests/test_scenario_m7.py`, `web/mesh/fixtures/m7-state.json`은 없다. 기존 `mesh/*.py`, 시험 기대값, 속성 정의, M1·M2 픽스처는 그대로다.

## 감사 지점

`care-status.v1`을 넣지 않았다. `mesh/rules/__init__.py`의 `_collect`는 `mesh/rules/*.py`를 import 시점에 모두 읽는다. 그 파일을 추가하면 `mesh/tests/test_rules_registry.py`의 기대값이 다음처럼 어긋난다.

확인용 모듈을 잠시 두고 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_rules_registry.py -q -p no:cacheprovider -n 4`를 실행했다.

- `test_live_p200_added_rule_module_is_in_the_table` 83행은 임시 트리에 모듈을 하나 더한 뒤 `{"ok": True, "n": 3}`을 기대한다. 관측값은 `{"ok": True, "n": 4}`다.
- 같은 시험 84행은 현재 프로세스의 `set(RULES)`를 `slot-availability.v1`과 `meeting-reply.v1`로 고정한다. 83행에서 실패해 84행은 실행되지 않았다.
- `test_live_p202_rules_table_rejects_runtime_writes` 108행은 같은 두 규칙 집합을 기대한다. 관측 집합에 `care-status.v1`이 더 있다.
- `test_live_p201_registry_rejects_conflicting_modules_on_import`는 통과했다.

이 기대값을 고치면 기존 시험의 기대값을 바꾸는 일이 된다. 수집기에서 새 파일을 빼려면 `mesh/rules/__init__.py`를 고쳐야 하고, 그 파일은 수정 범위 밖이다. 확인용 모듈은 삭제했다. 삭제한 뒤 같은 명령은 3건 통과다.

기준은 `integration/r21` `b00ac2dafc495acacf8bea98f224e28f133032d3`다. `70d0f1e`의 자손이다. `git cat-file -e integration/r21:mesh/rules/__init__.py`는 성공했다. 작업 브랜치는 `q480-b4-care-schedule`다. 작업 사본은 `/workspace/kakao-gateway/wt-q480`다. push하지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀(q94)의 기대값은 그대로다. 제품 코드를 바꾸지 않아 그 루트를 다시 재지 않았다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q480-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, 1464 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS다. 로그는 `/tmp/q480-ci`다. 이 실행 시점의 제품 트리는 `integration/r21`과 같다.

## 한계

방문 가능 요일 공개 자체가 건강 정보의 간접 노출일 수 있다. 공개 범위는 주인이 서명한 문구뿐이다. 이 커밋의 트리에는 그 규칙이 없다.

## 커밋

구현 커밋은 이 보고서가 처음 기록된 커밋이다. SHA는 다음 줄에 적는다.

커밋: fe2e65622665e2cacc128279d8040847ed7828b8
