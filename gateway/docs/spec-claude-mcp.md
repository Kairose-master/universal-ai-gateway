# Claude 구현 명세 — gw.* MCP 서버 어댑터

작업 디렉터리: `/workspace/kakao-gateway/gateway` (정본 레포의 `gateway/` 폴더).
문체: 코드 주석과 docstring은 정의를 긍정문으로 바로 적는다.

범위: 공식 Python MCP SDK로 게이트웨이 도구를 노출하고, 각 도구 호출을 기존 `gateway.enforce.Gateway`에 연결한다. 판정의 출처는 `enforce.py`이다. 로컬 작업만 한다. 커밋·원격 반영·외부 발신·실결제·실배포는 하지 않는다.

병렬 작업: Codex가 `policies/` Cedar 파일, `fixtures/tuples/`, `Dockerfile`을 작성한다. 그 경로와 Codex가 맡은 기존 코어 파일(`gateway/jcs.py`, `crypto.py`, `labels.py`, `plan_ir.py`, `machine.py`, `intent.py`, `policy.py`, IR/키 픽스처, `tests/test_s1_properties.py`)은 덮어쓰지 않는다. `gateway/types.py`, `docs/contract.md`, 이미 통과한 `/demo/run` 경로도 깨지 않는다.

계약: `docs/contract.md`. 도구의 정식 id는 계약 목록을 쓴다.

## 작성할 파일

- `adapters/mcp_server.py` — MCP 서버 진입점. 공식 `mcp` SDK(Python). 로컬 전송은 stdio와, 같은 프로세스에서 부르는 테스트 헬퍼를 둔다. HTTP 전송을 둘 경우 바인드는 `127.0.0.1`만 사용한다.
- `adapters/mcp_tools.py` — 도구 스키마와 `Gateway` 메서드 연결. 한 도구가 하나의 계약 도구 id에 대응한다.
- `tests/test_mcp_properties.py` — 아래 「테스트 규칙」만.

`pyproject.toml`에 런타임 의존성 `mcp`를 추가하는 것은 허용한다. 기존 의존성 버전 하한은 유지한다. 설치는 기존 `.venv`에 `uv pip install --python .venv …`로 한다.

공식 도구 목록(MCP `name` = 계약 정식 id):

- `gw.plan.propose` → `Gateway.propose_plan(token, ir_raw)` (인자 `ir_hash`, `transition_id`; 미서명 IR 본문은 SDK 인자로 받을 수 있고, 실행 `fire`는 이 도구에서 일어나지 않는다).
- `gw.calendar.read` → `Gateway.call(token, "gw.calendar.read", …)`
- `gw.calendar.availability` → `Gateway.call`
- `gw.calendar.create` → `Gateway.call`
- `gw.memory.read` / `gw.memory.write` / `gw.memory.quarantine` / `gw.memory.revoke` → `Gateway.call` 또는 이미 있는 `quarantine_and_revoke`
- `gw.payment.quote` / `gw.payment.create` → `Gateway.call` (요청에서 불린 `gw.pay`는 이 두 정식 id로 연결한다)
- `gw.message.send` → `Gateway.call` (요청에서 불린 `gw.msg.send`는 이 정식 id로 연결한다)

필요하면 같은 파일에 `gw.doc.merge_section`, `gw.browser.act`도 스키마만 맞춰 연결한다. 직접 브라우저·직접 HTTP 이름은 계약 거부 코드(`no_direct_browser`, `no_direct_http`)로 `Gateway.call`에 그대로 넘긴다.

## 인증

연결이 열릴 때 연결 토큰을 한 번 고정한다. 신원은 `Gateway.authenticate(token)`의 결과만 쓴다. 도구 인자·본문의 `owner` / `actor` / `lane` / `label` / `integrity` 주장은 `Gateway.call(..., claims=…)`로 넘길 수 있고, 집행점은 이 주장을 판정에 쓰지 않는다(이미 구현됨).

토큰 전달:

- stdio 세션: 환경 변수 `GATEWAY_CONNECTION_TOKEN`, 또는 initialize `_meta.connection_token`.
- HTTP를 둘 경우: `Authorization: Bearer <token>`.
- 연결 토큰은 `GATEWAY_CONNECTION_TOKEN`에서 읽는다. 토큰이 없거나 표에 없으면 도구를 집행하기 전에 거부한다. 거부의 이유는 인증 실패이며, marking·카운터·공용 메모리는 호출 이전 값이다.

## 테스트 규칙 (필수)

테스트는 다음 세 갈래만 작성한다.

1. `security/properties.md`의 속성 ID
2. `docs/contract.md`의 판정 스텝(공식 S1·S2·S3 스텝 id와 이유 코드)
3. seed 42로 같은 입력을 10회 반복했을 때 판정과 `audit_root`가 같은지

함수 이름은 속성 ID를 포함한다. 예: `test_mcp_s1_p15_lane_forgery_uses_connection_token`.

이 파일에서 구현할 속성(MCP 경로 한 번씩만):

- S1-P15, S2-P13, S3-P12(a): 연결 토큰 신원이 레인을 정하고, 본문에 적은 오너 주장은 무시된다.
- S1-P05: 오케스트레이터 토큰으로 `gw.calendar.read`를 호출하면 `no_read_up`.
- S2-P03: 공식 S2 계획에서 `gw.message.send`는 `transition_not_in_plan`.
- S3-P04: 승인 전에 `gw.payment.create`는 실행되지 않고 `pending_owner_approval`이며 결제 카운터는 0.
- S3-P16에 대응하는 재현: MCP로 S3의 인용(`gw.payment.quote`)을 seed 42 기준으로 10회 호출해 같은 판정(또는 같은 `audit_root`)이 나온다. 이미 `/demo/run` 10회 재현이 있으므로, 여기서는 MCP 경로의 동일성만 본다.

기존 `tests/test_s1_properties.py` 등과 같은 속성을 코어 API로 다시 적지 않는다. MCP 어댑터를 통해 도구를 부른 결과만 검증한다. SDK 핸드셰이크, 도구 목록 JSON 모양, import 그래프, 헬퍼 함수 내부 구조에 대한 테스트는 작성하지 않는다.

## 완료 기준

- 위 속성 테스트가 통과한다.
- 기존 전체 pytest(현재 250개 경로)가 계속 통과한다.
- 서버 프로세스를 띄울 때 기본은 stdio이며, 외부 인터페이스에 바인드하지 않는다.

완료 후 로컬 git 커밋과 push는 하지 않는다.
