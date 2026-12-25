# 어댑터 SDK 0.1

비서 모델의 도구 호출을 게이트웨이 Intent로 바꾸고, 게이트웨이 판정을 모델용 결과 메시지로 되돌린다.

## 흐름

1. 어댑터가 모델 형식의 도구 호출을 `ToolCall`로 읽는다.
2. `propose_intent`가 인증된 오너와 적재된 계획의 `ir_hash`로 `Intent`를 만든다. 같은 도구, 같은 인자, 같은 전이, 같은 오너, 같은 `ir_hash`는 같은 `digest`다. `digest`는 `hash_json(intent.payload())`이다.
3. `LiveGatewayPort`가 서명된 Intent와 인자를 `Gateway.submit_intent`에 제출한다. 게이트웨이는 한 잠금 안에서 서명, Cedar 정책, 등급, 오너 승인을 확인한 뒤 허가된 효과를 실행한다.
4. 판정이 `allow` 또는 `replay`이면 게이트웨이의 `project_outcome`이 결과 본문을 세션 허가 범위로 걸러 모델 메시지에 넣는다. `deny`와 `pending` 메시지는 `decision`과 `reason_code`만 가진다.
5. 모델 메시지 필드는 `decision`, `reason_code`, 허가 범위 안의 `result`이다. `session_taint`는 필드에서 빠진다. 결과 라벨이 세션 허가 범위보다 높으면 `result`는 `{"withheld": true, "reason_code": "no_read_up"}`이다.

`gw.plan.propose`도 서명된 Intent로 제출한다. 게이트웨이는 `propose_plan`과 같은 경로로 미서명 계획 제안을 저장한다.

## 어댑터

각 어댑터의 `handle`은 호출별 결과 딕셔너리의 리스트를 반환한다. OpenAI와 Anthropic의 `run(request)`은 요청 매핑을 전송 계층의 `exchange`에 전달한 뒤 응답을 `handle`로 처리한다.

| 등록 이름 | 클래스 | `handle` 입력 | 호출별 출력 |
| --- | --- | --- | --- |
| `openai` | `OpenAIAdapter` | Chat Completions 응답의 `choices[0].message` 또는 메시지 자체. `tool_calls[]` 항목의 `id`, `function.name`, `function.arguments`를 읽는다. 인자는 JSON 객체 문자열이나 매핑으로 받는다. | `role: "tool"`, `tool_call_id`, 판정 JSON 문자열 `content` |
| `anthropic` | `AnthropicAdapter` | Messages 응답의 `content[]`에서 `type: "tool_use"`인 블록의 `id`, `name`, `input` 매핑을 읽는다. | `role: "user"`와 `content` 배열. 배열에는 `type: "tool_result"`, `tool_use_id`, 판정 JSON 문자열 `content`, 거부 시 참인 `is_error`를 가진 블록 하나가 들어간다. |
| `mcp` | `McpAdapter` | JSON-RPC `tools/call`의 `params.name`과 `params.arguments`를 읽는다. `name`과 `arguments`를 직접 담은 객체와 요청 목록도 받는다. | `jsonrpc: "2.0"`, `id`, `result.content`의 텍스트 블록에 담긴 판정 JSON 문자열, 거부 시 참인 `result.isError` |
| `webhook` | `WebhookAdapter` | `handle(body, headers)`에 원본 UTF-8 JSON 바이트와 헤더 매핑을 전달한다. 본문의 `tool_calls[]` 항목에서 `id`, `name`, `arguments` 객체를 읽는다. | `tool_call_id`, 판정 JSON 문자열 `content` |

네 어댑터에 계약 ID(`gw.*`)를 사용할 수 있다. OpenAI와 Anthropic에는 `adapters.openai_names`의 별칭도 사용할 수 있다. 본문의 `owner`, `actor`, `lane`, `label`, `integrity`는 `claims`에 보관한다. Intent의 `owner_id`는 인증된 연결의 오너다.

### 어댑터 등록과 조회 (LIVE-P87)

`assistant_adapters.registry.get_adapter(name)`은 등록된 클래스 객체를 반환한다. 미등록 이름을 조회하면 `UnknownAdapterError`가 발생한다. `register_adapter(name, adapter_class)`는 현재 프로세스에 새 이름을 등록한다. 중복 이름은 `DuplicateAdapterError`로 거부하고 기존 등록을 유지한다.

저장소 루트에서 `PYTHONPATH=gateway:sdk`를 지정해 아래 Python 코드를 실행한다. 예제는 합성 키와 `FakeTransport`를 사용한다.

```python
from assistant_adapters import AssistantSession, FakeTransport, OpenAIAdapter, ScriptedGateway
from assistant_adapters.registry import get_adapter, register_adapter
from gateway.types import ConfLevel


class DemoAdapter(OpenAIAdapter):
    pass


assert get_adapter("openai") is OpenAIAdapter
register_adapter("demo", DemoAdapter)
assert get_adapter("demo") is DemoAdapter

port = ScriptedGateway.pending("demo-owner", "sha256:" + "ab" * 32)
session = AssistantSession(port, clearance=ConfLevel.L1_TEAM)
call = {
    "id": "call_demo",
    "type": "function",
    "function": {
        "name": "gw_memory_read",
        "arguments": '{"transition_id":"READ","args":{"doc":"doc-1"}}',
    },
}
transport = FakeTransport({"choices": [{"message": {"tool_calls": [call]}}]})
adapter = get_adapter("demo")(session, transport)
result, = adapter.run({"model": "fake", "messages": [], "api_key": "synthetic-demo-key"})
print(result["role"], result["tool_call_id"], result["content"])
```

```text
tool call_demo {"decision":"pending","reason_code":"pending_owner_approval"}
```

### 웹훅 서명 검증 (B27)

`WebhookAdapter`는 `assistant_adapters.webhook_adapter`에서 가져온다. 생성자에 비어 있지 않은 바이트 키를 `secret=`으로 전달한다.

1. `handle`은 `tool_calls`에서 본문이 `bytes`이고 헤더가 제공됐는지 확인한다.
2. 원본 바이트로 HMAC-SHA256 서명과 SHA-256 본문 해시를 계산한다. `X-Webhook-Signature`를 먼저 대조하고, 성공하면 `X-Webhook-Body-SHA256`을 대조한다. 헤더 이름은 대소문자를 무시하고 각각 정확히 하나를 요구한다. 값은 소문자 16진수로 전달하며 `hmac.compare_digest`로 비교한다. 검증에 실패하면 `WebhookVerificationError`가 발생한다.
3. 두 비교를 통과한 뒤 UTF-8 디코딩과 JSON 파싱을 수행한다. 최상위 객체에 `tool_calls` 배열이 필요하다. 본문 형식이 잘못되면 `WebhookPayloadError`가 발생한다.
4. `handle`은 파싱한 호출을 세션에 전달하고 결과를 렌더링한다. 서명 검증이나 본문 파싱이 실패하면 Intent 제출은 0건이다.

### 인증 값 비기록 (LIVE-P86)

아래 계약 시험에서 합성 토큰과 키의 로그 및 해당 실패의 예외 진단 노출은 0건이다. OpenAI의 전송 실패와 Anthropic의 전송·처리·렌더링 실패는 고정 오류 메시지를 사용하며 원본 예외를 체인에서 제외한다. 웹훅의 서명 검증과 본문 파싱 오류에도 고정 메시지를 사용한다.

| 보호 경로 | LIVE-P86 계약 시험 |
| --- | --- |
| OpenAI 함수 호출 성공과 전송 실패 | `test_live_p86_success_preserves_function_call`, `test_live_p86_transport_failure_hides_credentials` |
| Anthropic 도구 사용 성공과 `run`, `handle`, `render` 실패 | `test_live_p86_tool_use_success`, `test_live_p86_tool_use_failure` |
| 웹훅 서명 검증 성공·실패와 인증된 JSON 파싱 실패 | `test_live_p86_b27_p85_signed_submission_and_render`, `test_live_p86_b27_rejects_failed_verification`, `test_live_p86_b27_invalid_signed_json_has_safe_exception` |

## 공개 API

- `ToolCall`, `ProposedIntent`, `propose_intent`, `intent_digest`
- `AssistantSession`, `Turn`
- `LiveGatewayPort`, `ScriptedGateway`, `Signer`
- `OpenAIAdapter`, `AnthropicAdapter`, `McpAdapter`
- `assistant_adapters.webhook_adapter.WebhookAdapter`
- `assistant_adapters.registry.get_adapter`, `assistant_adapters.registry.register_adapter`
- `FakeTransport`, `read_api_key`
- `project_for_clearance`, `verdict_body`, `model_json`

`ScriptedGateway`는 예제와 변환 테스트가 쓰는 판정 대역이다. `allow` 판정만 `executions`에 센다.

`Signer.sign_intent`는 `jcs.dumps(intent.payload())`의 서명을 만든다. 서명 바이트는 호스트가 제공한다.

## 환경 변수

호스트 전송 계층이 모델 API 키를 읽을 때는 `read_api_key("OPENAI_API_KEY")` 또는 `read_api_key("ANTHROPIC_API_KEY")`를 쓴다. OpenAI와 Anthropic의 로컬 예제는 `FakeTransport`를 사용한다.

라이브 포트의 기동 조건은 게이트웨이와 같다. `Gateway.authenticate`는 `GATEWAY_CONNECTION_TOKEN`을 읽고, SQLite 경로는 `Gateway(..., sqlite_path=)` 또는 `GATEWAY_SQLITE_PATH`다. `demo_mode`를 생략하면 `DEMO_MODE`가 `1` 또는 `0`이어야 한다.

설치 직후에는 저장소 루트에서 `PYTHONPATH=gateway:sdk python -m assistant_adapters --version`으로 패키지 버전 한 줄을 확인하고, `PYTHONPATH=gateway:sdk python -m assistant_adapters doctor`로 파이썬 버전, 의존 모듈의 임포트 가능 여부, 서버 주소 환경 변수 `GATEWAY_HOST`, `GATEWAY_PORT`, `GATEWAY_DEMO_BASE_URL`의 설정 여부를 표로 확인한다. 환경 변수 행에는 설정 여부만 적는다. 파이썬이 3.11 미만이거나 의존 모듈을 불러오지 못하거나 서버 주소 환경 변수가 비어 있으면 종료 코드는 1이다. 이 확인은 LIVE-P546이다.

## 전송 오류 안내

OpenAI·Anthropic·Gemini 어댑터의 `run(request)`은 호스트 전송에서 발생한 연결 오류, 표준 라이브러리의 HTTP 401 오류, 시간 초과, JSON 파싱 및 디코딩 오류를 `RuntimeError`로 안내한다. 연결에 실패하면 서버 주소와 포트, 서버 실행 상태를 확인한다. HTTP 401이면 연결 토큰 설정과 서버의 토큰 표 경로를 확인한다. 시간 초과면 서버 상태와 전송 계층의 시간 제한을 확인한다. 응답을 읽을 수 없으면 서버 응답 본문의 JSON 형식과 인코딩을 확인한다. 메시지에는 토큰 값이 포함되지 않는다.

## 실행

아래 명령은 저장소 루트에서 실행한다.
먼저 저장소 루트에서 `python sdk/examples/openai_fake.py --help`처럼 실행할 예제의 사용법을 확인한다. 게이트웨이의 Python 의존성이 설치된 환경에서 OpenAI, Anthropic, Gemini, MCP 대역 예제를 인자 없이 실행하면 서버와 API 키 없이 대기 판정을 확인할 수 있다. Gemini 예제는 `python sdk/examples/gemini_fake.py`로 실행한다. MCP stdio 예제는 아래 서버 명령을 MCP 클라이언트에 등록한 뒤 클라이언트에서 연결한다.

```bash
PYTHONPATH=gateway:sdk python sdk/examples/openai_fake.py
PYTHONPATH=gateway:sdk python sdk/examples/anthropic_fake.py
PYTHONPATH=gateway:sdk python sdk/examples/mcp_fake.py
python sdk/examples/mcp_stdio_server.py
python -m pytest sdk/tests sdk/conformance -q
```

stdio 예제의 실행 명령을 MCP 클라이언트에 등록하면 `gw.memory.read`를 조회하고 호출할 수 있다. 서버는 줄 단위 JSON-RPC로 통신하고, 호출을 Intent로 제출한 뒤 대기 판정을 돌려준다. 적합성 시험은 같은 입력을 각 어댑터와 stdio 경로에 넣어 제출된 Intent, 모델용 본문, 고정 digest를 검사한다.

게이트웨이에 필요한 진입점은 `docs/design/sdk-gateway-needs.md`에 적혀 있다.
