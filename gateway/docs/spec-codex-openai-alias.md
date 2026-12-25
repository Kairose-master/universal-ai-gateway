# Codex 세션 — OpenAI tools JSON 함수 이름 별칭 매핑

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
이 세션은 아래 파일만 만들고 고친다. 커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`는 건드리지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `adapters/openai_tools.json`
- `adapters/openai_names.py` (신규)

## 할 일

OpenAI Chat Completions 함수 이름은 `^[a-zA-Z0-9_-]+$`만 허용한다. 계약 정식 id(`gw.plan.propose` 등)의 점은 이 규칙에 맞지 않으므로, JSON의 `function.name`은 별칭으로 두고, 별칭↔정식 id 매핑을 `adapters/openai_names.py`에 둔다.

권장 별칭: 점을 밑줄로 바꾼다. `gw.plan.propose` → `gw_plan_propose`. 13개 도구 모두 대응한다. 모듈은 `to_openai_name(contract_id) -> alias`, `to_contract_id(alias) -> contract_id`를 제공한다. JSON의 `name`은 별칭이다. 설명 또는 JSON 안의 `contract_id` 필드로 정식 id를 읽을 수 있게 해도 된다.

테스트 파일은 추가하지 않는다. 세션 안에서 13개 별칭이 정규식에 맞고, 왕복 매핑이 닫히는지 스크립트로 확인한 뒤 표준출력에 표를 적는다. MCP 도구 이름(계약 정식 id)은 바꾸지 않는다. 오너 승인 화면은 만들지 않는다.
