# Codex — test_contract_fixtures 한 건 수정

파일: `/workspace/kakao-gateway/gateway/tests/test_contract_fixtures.py`만 수정한다.
다른 파일은 읽기만 한다. 커밋과 push는 하지 않는다.

`test_plan_tool_names_in_package_sources`가 `gateway/types.py`의 `FORBIDDEN_PLAN_TOOL_ALIAS = "gw.plan.submit"` 한 줄 때문에 실패한다. 이 상수는 남겨 둔다. 테스트는 그 정의(그 이름, 그 파일)만 허용하고, 다른 소스·테스트·스크립트·어댑터에는 문자열 `gw.plan.submit`이 없으며 `gw.plan.propose`는 존재함을 확인하도록 고친다.

완료: `.venv/bin/python -m pytest tests/test_contract_fixtures.py` 전부 통과.
