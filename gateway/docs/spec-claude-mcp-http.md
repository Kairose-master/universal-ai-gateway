# Claude 세션 — MCP Streamable HTTP 전송 (빌더 B안 대비)

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 주석과 docstring은 긍정문으로 적는다.
커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`는 건드리지 않는다.

병렬 세션: Codex가 `gateway/types.py`, `enforce.py`, `policy.py`, `api.py`, `pyproject.toml`, Cedar 정책/튜플을 수정한다. 그 파일들은 고치지 않는다. stdio 경로와 기존 MCP 속성 테스트는 통과해야 한다.

## 쓸 수 있는 파일 (이 목록만)

- `adapters/mcp_server.py`
- `tests/test_mcp_properties.py`

## 할 일

공식 MCP SDK의 **Streamable HTTP** 전송을 추가한다. 빌더 B안(게이트웨이를 외부 MCP 서버로 연결)에 대비하는 로컬 구현이다. 기본 바인드는 `127.0.0.1`이다. 포트는 환경 변수 `GATEWAY_MCP_HTTP_PORT`(없으면 8765처럼 `8000`/`18000`과 겹치지 않는 값)로 둔다. 호스트를 `0.0.0.0`으로 열지 않는다.

인증은 연결 토큰만 인정한다. HTTP에서는 `Authorization: Bearer <token>`이다. 도구 인자·본문의 `owner`/`actor`/`lane`/`label` 주장은 기존과 같이 `claims`로만 넘기고 신원으로 쓰지 않는다. 토큰이 없거나 모르면 도구 집행 전에 거부한다. marking·카운터·공용 메모리는 호출 이전 값이다.

stdio 기본 경로와 `GATEWAY_CONNECTION_TOKEN` / initialize `_meta.connection_token`은 유지한다.

## 테스트 규칙

`tests/test_mcp_properties.py`에 속성 테스트를 **정확히 2개만** 추가한다. 기존 테스트는 유지한다.

1. 토큰 없으면 거부. 함수 이름 예: `test_mcp_http_missing_token_rejected`. Streamable HTTP로 토큰 없이(또는 빈 Authorization) 도구를 부르면 집행 전 거부되고, marking·카운터·공용 메모리는 그대로다. 계약의 인증 단계다.
2. 본문 신원 무시(S1-P15). 함수 이름 예: `test_mcp_http_s1_p15_body_identity_ignored`. `Authorization`의 연결 토큰이 신원을 정하고, 본문에 적은 오너 주장은 무시된다.

SDK 핸드셰이크·도구 목록 JSON·포트 바인딩 자체에 대한 테스트는 작성하지 않는다. 오너 승인 화면은 만들지 않는다.

완료 기준: 새 테스트 2개와 기존 MCP 테스트, 전체 pytest가 통과한다. 로컬 git 커밋과 push는 하지 않는다.
