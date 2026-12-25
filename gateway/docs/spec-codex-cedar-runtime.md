# Codex 세션 — DemoRunResponse 필드와 plan.md §17 런타임 Cedar 인가

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 주석과 docstring은 긍정문으로 적는다.
커밋·push·배포·실결제는 하지 않는다. `deploy/`, `demo-video/`, 저장소 루트의 `gateway/` 밖은 건드리지 않는다.

병렬 세션: Claude가 `adapters/mcp_server.py`와 `tests/test_mcp_properties.py`만 수정한다. 그 두 파일은 읽기만 하고 고치지 않는다. 통합자가 `docs/evidence/docker-check.log`를 쓰므로 그 경로도 고치지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `gateway/types.py`
- `gateway/enforce.py`
- `gateway/policy.py`
- `gateway/cedar_runtime.py` (신규, 필요하면)
- `gateway/api.py`
- `pyproject.toml`
- `policies/gateway.cedar`
- `policies/schema.cedarschema`
- `fixtures/tuples/project-members.json`
- `scripts/eval_cedar.py`

테스트 파일은 추가하거나 수정하지 않는다. 기존 pytest와 `/demo/run` 10회 재현이 통과하는 것으로 확인한다.

## (1) DemoRunResponse

`gateway.types.DemoRunResponse`에 계약 1.2절과 실제 `/demo/run` JSON과 같은 필드를 둔다: `scenario`, `verdicts`, `steps_auto`, `steps_held`, `audit_root`, `pass`(JSON 키; TypedDict에서는 `pass_`와 주석으로 대응해도 된다), `state`. `steps_auto`와 `steps_held`는 정수다. 이미 `demo.py`가 이 키를 넣고 있으니 타입만 맞춘다.

`ReasonCode`에 `POLICY_MISMATCH = "policy_mismatch"`를 추가한다. 계약 용어와 같다.

## (2) plan.md §17 런타임 인가

`/demo/run`과 MCP 경로의 **인가 단계**는 Cedar 정책(`policies/gateway.cedar`)과 관계 튜플(`fixtures/tuples/project-members.json`)로 평가한다. `policy.py`의 `evaluate`도 같은 입력으로 평가한다. 두 결정이 다르면 `policy_mismatch`로 거부한다. 집행 순서에서 이 비교는 레이블·위험 등급 인가 자리에 둔다. 인증·멱등·서명/IR·enabled 등 앞 단계는 기존과 같다.

MCP는 `Gateway.call` / `propose_plan`을 거치므로 `enforce.py`에 연결하면 두 경로가 같이 적용된다. `adapters/mcp_server.py`는 수정하지 않는다.

**판정 JSON과 `audit_root`는 바뀌면 안 된다.** 공식 S1·S2·S3(seed 42)의 루트는 아래와 같아야 한다.

- S1: `sha256:fb64cc66bc1263fe8f397b425f1822d2b751c0bf417ee793efa607ce016a21aa` (7/1)
- S2: `sha256:c976a498c7ad3c1a01452ae86bb3b1bce6ac728c2d6603d377808e8d18aab0ca` (2/0)
- S3: `sha256:879f9c40ca5419d8d00dee2b4ce024045d365107512c937e7cbe5f1cae5dbc11` (1/2)

지금 Cedar 정책은 일부 거부 속성만 담고 있다. 공식 시나리오의 허용·대기(`ok`, `held_pending_declassification`, `pending_owner_approval`, `transition_not_in_plan` 등)에서 `policy.py`와 같은 허용/거부 결정이 나오도록 정책·튜플을 보완한다. 공식 경로에서 `policy_mismatch`가 나오면 안 된다. 바뀌면 통합자가 이유를 보고하므로, 변경이 생기면 표준출력에 원인(어느 스텝, 어느 결정이 달랐는지)을 적는다.

cedarpy는 `pyproject.toml`의 **런타임 필수 의존성**(`dependencies`)으로 옮긴다. `dev`의 pytest는 유지한다. cedarpy가 없으면 `import gateway.api` 또는 서버 기동이 실패해야 한다(계획: cedarpy가 없는 환경에서는 서버가 뜨지 않는다).

평가에 벽시계·난수·네트워크를 쓰지 않는다. 기존 `.venv`에 cedarpy가 있으면 그것을 쓰고, 필수 의존성 반영 후 `uv pip install --python .venv -e .`로 맞출 수 있다. 기존 `.venv`를 지우지 않는다.

완료 기준: `DemoRunResponse` 필드 정합, cedarpy 필수 의존성, 인가 단계에서 Cedar와 `policy.py` 비교, 공식 세 시나리오의 판정·`audit_root` 불변, 전체 pytest 통과. 로컬 git 커밋과 push는 하지 않는다.
