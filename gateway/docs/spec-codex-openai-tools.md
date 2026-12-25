# Codex 세션 D — OpenAI tools JSON (MCP와 같은 스키마)

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: JSON 설명 필드와 주석은 긍정문으로 적는다.
이 세션은 아래 파일만 만든다. 그 밖의 경로는 읽기만 한다. 커밋·push·배포·실결제는 하지 않는다.

근거: plan.md §5.1 어댑터 — MCP 서버가 주 경로이고, 같은 스키마의 OpenAI tools JSON을 함께 둔다. 계약 도구 정식 id는 `docs/contract.md`와 `adapters/mcp_tools.py`를 읽어서 맞춘다.

병렬 세션:
- Claude: `adapters/mcp_server.py`, `adapters/mcp_tools.py`, `tests/test_mcp_properties.py`, `pyproject.toml` — 이 파일들은 고치지 않는다.
- 세션 A(Cedar): `policies/`, `fixtures/tuples/`, `fixtures/cedar/`, `scripts/eval_cedar.py`, `tests/test_cedar_properties.py`
- 세션 E: `docs/connection-info-draft.md`만.

## 쓸 수 있는 파일 (이 목록만)

- `adapters/openai_tools.json`

OpenAI function-calling 배열(또는 `{ "tools": [ { "type":"function", "function": { "name", "description", "parameters" } } ] }` 형식). `name`은 계약 정식 id이다:

`gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`.

인자 스키마는 `adapters/mcp_tools.py`와 같은 키를 쓴다. 본문 신원 필드(`owner`, `actor`, `lane`)를 필수 인자로 두지 않는다. 신원은 연결 토큰이 정한다.

테스트 파일은 추가하지 않는다. 로컬 git 커밋과 push는 하지 않는다.
