# 범용 계획 경로(LIVE)

이 문서는 정본 저장소 main의 범용 경로(`GATEWAY_SCENARIO=LIVE`)를 구현자와 심사 운영자가 읽도록 쓴다. 공식 S1–S3 재현은 [심사위원 실행 안내서](judge-runbook.md)를 본다.

## 목적

AI가 만든 `bf-ir/0.1` 계획을 오너가 확인·서명한 뒤 게이트웨이에 적재하고, 그 계획 안에서만 `gw.*` 도구를 실행하게 한다. 게이트웨이는 계획·픽스처 없이 기동하고, 계획은 `gw.plan.load` 한 번으로만 들어온다. 적재 시 코어 서명(`ir_hash` 오너 서명)과 별도로 오너 서명 봉투를 검사해 계획을 이 런(run_id)·이 코어(core_commit)·이 요약(summary_hash)에 묶는다. 구현은 `gateway/live.py`(`LiveGateway`), `gateway/live_plan.py`(범용 검증), `gateway/plan_summary.py`(요약), `adapters/mcp_server.py`·`adapters/mcp_tools.py`(기동·도구)에 있다.

## 실행

새 클론에서 임시 설정을 만들고 로컬 MCP를 시작하는 절차는 [심사위원 실행 절차](#심사위원-실행-절차)에 있다.

| 변수 | 값 |
|---|---|
| `GATEWAY_SCENARIO` | `LIVE`. 정확히 `LIVE`일 때만 범용 경로(`prepare_unbound_gateway`)로 기동한다. 비었거나 없으면 S1, 그 밖의 값은 양끝 공백 제거·ASCII 대문자화 뒤 공식 경로(`prepare_gateway`)로 간다. 공식 경로에서 허용하는 값은 S1~S3이며 그 밖의 값은 `ValueError`로 거부한다. |
| `DEMO_MODE` | `0`에서만 기동한다. 승인에는 등록한 오너 공개키를 쓴다. |
| `GATEWAY_OWNER_PUBKEYS` | 오너별 Ed25519 공개키(JSON 또는 JSON 파일 경로). 코어 서명과 봉투 서명 모두 이 키로 검증한다. |
| `GATEWAY_SQLITE_PATH` | 봉투 nonce를 기록하는 SQLite 파일(`used_plan_nonces` 표). 같은 파일을 쓰는 모든 런에서 nonce는 한 번만 쓸 수 있다. |
| `GATEWAY_MEMORY_SQLITE_PATH` | LIVE 공용 메모리를 저장할 선택적 SQLite 파일. `GATEWAY_SQLITE_PATH`와 다른 파일을 지정한다. 생략하면 런의 메모리에 저장한다. |

기동 분기는 `adapters.mcp_server.gateway_from_env()`에서 결정한다. `core_commit`은 코어 파일의 내용 해시다. 테스트에서는 해시 함수를 직접 대체할 수 있다.

## 호출 순서

1. `gw.plan.prepare {"ir": …}` — 상태·감사를 바꾸지 않는다. IR을 먼저 검증하고 결과(`reason_code`), `ir_hash`, `summary`(오너에게 보여 줄 요약), `summary_hash`, `owner_lanes`, `envelope_template`(domain, scenario_id, core_commit, ir_hash, summary_hash, run_id)을 돌려준다. 검증에 실패하면 `summary`·`summary_hash`·`envelope_template`은 `null`이고 `reason_code`가 거부 코드다. IR을 읽을 수 없으면 예외 없이 `schema_violation`을 돌려준다.
2. 오너가 `summary`를 확인하고 두 가지에 서명한다.
   - 코어 서명: `ir_hash` 문자열에 대한 Ed25519 서명. 묶음 `{"algorithm":"Ed25519","ir_hash":…,"signatures":[{lane, owner_id, public_key_hex, signature_hex}, …]}`.
   - 봉투 서명: 템플릿에 `nonce`·`not_after`·`owner_id`·`lane`을 채운 봉투의 `jcs.dumps(envelope)` 바이트에 대한 Ed25519 서명. 오너 레인마다 봉투 하나.
3. `gw.plan.load {"ir", "signatures", "envelope", "envelope_signature"}` 또는 여러 레인이면 `{"ir", "signatures", "envelopes": [{"envelope", "envelope_signature"}, …]}`. 응답은 판정과 `audit_root`.
4. 적재 뒤 `gw.*` 호출. 호출마다 `transition_id`와 서명된 노드의 인자를 그대로 보낸다.

`LiveGateway.load_live_plan`의 검사 순서: 인증 → 중복 적재(`plan_already_loaded`) → IR 형식(`schema_violation`) → 범용 검증 → 봉투 형식·바인딩(`plan_envelope_invalid`) → 만료(`plan_expired`)·900초 상한(`plan_envelope_invalid`) → 봉투 서명(`bad_signature`) → 코어 서명(`unsigned_plan`/`bad_signature`) → 버리는 Machine으로 첫 침묵 진행 사전 실행(`schema_violation`) → 시나리오 접두사(`policy_mismatch`)·호출자 레인(`lane_mismatch`) 검사 → SQLite 쓰기 트랜잭션 안에서 시간 범위 재확인·nonce 소비(`plan_nonce_reused`) → 코어 `Gateway.load_plan`. 거부마다 감사 레코드 1건을 남기고 계획·marking·카운터·공용 메모리는 그대로 둔다. 코어 서명, 시나리오 또는 레인에서 거부하면 nonce를 쓸 수 있는 상태로 남긴다.

LIVE IR은 최상위 객체를 포함해 객체와 배열을 최대 64단계까지 중첩할 수 있다. 상한을 넘으면 `schema_violation` 형식 오류로 처리한다. LIVE MCP 형식 오류 감사에서 `tool`은 제어문자를 이스케이프한 최대 64자의 표시값이고, `args_hash`는 도구명 원문의 SHA-256이다.

## 공용 메모리

서버 측 연동 코드는 `LiveGateway.import_memory_chunk(record)`로 원천 청크를 적재한다. 레코드는 비어 있지 않은 문자열 `id`, `doc`, `sha256:`으로 시작하는 소문자 64자리 16진 해시 `content_hash`를 받는다. 선택 필드 `body`는 문자열 또는 null이다. 본문이 있으면 내용 해시를 대조한다. 출처가 `OWNER`이고 등록된 `owner_id`의 `signature_hex`가 UTF-8 내용 해시에 대해 검증되면 `OWNER/HIGH`를 부여한다. 그 밖의 원천 청크는 `EXTERNAL/LOW`로 저장한다. 적재는 서버 측에서만 가능하다. SQLite 기동 시 기존 공유 행의 형식과 저장 키를 검증한다. 형식 오류가 있는 행을 발견하면 기동을 거부하고 데이터를 보존한다. 유효한 기존 행은 스키마 변경 없이 읽는다. SQLite의 `OWNER/HIGH` 원천 청크는 조회할 때 게이트웨이의 현재 키 레지스트리로 서명을 다시 검증한다. 오너 키를 교체하거나 등록 해제한 설정으로 기동하면 이전 서명이 검증되지 않는 청크를 `EXTERNAL/LOW`로 처리한다. 저장된 레이블과 서명은 보존한다.

서명된 LIVE 계획은 `gw.memory.read`의 `args.doc`에 읽을 문서 ID를 지정한다. 읽은 LOW 청크는 해당 오너 세션에 LOW를 전파한다. 이 세션의 T2 호출은 `low_integrity_t2`로 거부되며, 집행기는 읽은 오염 원천을 격리한 뒤 철회한다. 탐지기 플래그는 진단에만 쓰인다.

## 오너 승인 흐름

`owner_approve.py --yes`는 비대화형 심사위원 스크립트에서 확인 질문을 생략한다.

- LLM·오케스트레이터 클라이언트는 `orchestrator` 연결 토큰만 가진다. `gw.plan.prepare`에 IR을 보내고 오너들이 서명한 인자로 `gw.plan.load`를 호출한다.
- 오너 비서는 자기 오너의 연결 토큰으로 자기 레인의 T0·T1·T2 도구를 호출한다. T2 호출이 승인 대기를 돌려주면 응답의 `pending`과 자신이 보낸 호출을 오너에게 전달한다.
- Ed25519 개인키는 오너 쪽에서 `scripts/owner_approve.py`로 서명할 때만 쓴다. 게이트웨이에 공개키를 등록하고 MCP 클라이언트에 연결 토큰을 설정한다. 개인키 파일은 게이트웨이와 MCP 클라이언트에 보내지 않는다.

오너는 원본 IR에서 해시와 요약을 다시 계산한다. 계산값이 `prepare` 응답과 일치하면 요약을 확인하고 서명한다. T2에서도 오너 비서가 보낸 호출, 원본 IR, `pending`의 값으로 행동 해시를 다시 계산한 뒤 인자를 확인하고 서명한다.

게이트웨이 응답의 `pending` 객체를 `PENDING.json`에 저장하고 저장소의 `gateway/`에서 렌더 명령을 실행한다. 생성한 HTML을 브라우저에서 연다.

```sh
.venv/bin/python -m scripts.render_plan_summary --pending PENDING.json --html approval.html
```

화면은 대기 블록의 금액, 통화, 수취인과 `action_hash` 앞자리를 표시한다. 해시 앞자리에 마우스를 올리면 전체 해시를 볼 수 있다. `owner_approve.py t2 --pending PENDING.json`은 화면과 같은 금액과 전체 해시로 서명 대상을 확인한다. 거부할 때는 CLI 확인 단계에서 `N`을 선택한다.

## 심사위원 실행 절차

`live-quote-pay-notify`는 결제 레인 B가 외부 읽기를 하지 않고 결제 금액이 서명된 상수라서 끝까지 실행된다. 같은 오너가 외부를 읽은 뒤 결제를 요청하면 금액이 상수여도 `low_integrity_t2`로 거부된다.

PNG 스크린샷은 화면 예시다. 같은 입력으로 다시 만들 때 동일한 바이트를 보장하는 파일은 HTML뿐이다.

저장소의 `gateway/`에서 실행한다. `judge_setup.py`는 비어 있는 출력 디렉터리에 연결 토큰, 오너 키, 공개키 목록, SQLite 파일과 환경 설정을 만든다. `--owners A,B,C`로 키를 만들 레인을 지정할 수 있다. 이 예제에는 A와 B의 키가 필요하다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
JUDGE_DIR="$(mktemp -d /tmp/live-judge.XXXXXX)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
.venv/bin/python scripts/live_e2e.py --setup "$JUDGE_DIR"
```

HTTP로 실행하려면 서버용 터미널에서 위 명령이 만든 디렉터리의 경로를 `JUDGE_DIR`에 설정하고 실행한다.

```sh
source "$JUDGE_DIR/live.env"
.venv/bin/python -m adapters.mcp_server --http
```

같은 `JUDGE_DIR`을 설정한 클라이언트용 터미널에서 실행한다. 게이트웨이 한 인스턴스에는 계획 하나를 적재할 수 있으므로 다시 실행할 때는 서버를 재시작한다.

```sh
.venv/bin/python scripts/live_e2e.py --setup "$JUDGE_DIR" --http http://127.0.0.1:8765/mcp
```

두 실행의 예상 출력은 아래와 같다. `-`는 도구 응답이나 로컬 명령에 `decision` 필드가 없는 단계다. 견적에는 `EXTERNAL/LOW` 레이블이 붙고 결제와 발신은 승인 뒤 모의 커넥터에서 실행된다. 수신처 변경은 MSG 호출이 승인 대기 중일 때 시험한다. `flow_audit_root`는 최종 발신이 끝난 본 흐름의 감사 체인 root다. e2e는 예제와 전이, 호출 유형으로 멱등키를 정해 이 root를 재현한다. 기본·보증 예제의 마지막 단계와 `audit_root`는 같은 적재 인자를 새 로컬 런에서 재사용해 거부한 감사 레코드 1건의 root다. HTTP 실행에서도 재사용 검사는 새 로컬 런을 쓴다.

```text
단계 1: gw.plan.prepare → -/ok
단계 2: owner_approve.py plan (owner-A) → -/ok
단계 3: owner_approve.py plan (owner-B) → -/ok
단계 4: owner_approve.py merge → -/ok
단계 5: gw.plan.load → allow/ok
단계 6: gw.browser.act → allow/ok
단계 7: gw.payment.create → pending/pending_owner_approval
단계 8: owner_approve.py t2 (02_PAY) → -/ok
단계 9: gw.payment.create → allow/ok
단계 10: gw.message.send → pending/pending_owner_approval
단계 11: owner_approve.py t2 (03_MSG) → -/ok
단계 12: gw.message.send → deny/args_not_in_plan
단계 13: gw.message.send → allow/ok
단계 14: gw.plan.load (재사용) → deny/plan_envelope_invalid
flow_audit_root: sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225
audit_root: sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374
```

### MCP 클라이언트에서 직접 승인하기

새 서버를 열고 각 MCP 클라이언트의 Streamable HTTP 주소를 `http://127.0.0.1:8765/mcp`로 설정한다. 연결별로 `Authorization: Bearer <연결 토큰>` 헤더를 넣는다. 오케스트레이터는 `tokens.json`의 `orchestrator` 값을, A와 B의 오너 비서는 각자의 `owner-A`, `owner-B` 값을 쓴다.

1. 오케스트레이터가 `gw.plan.prepare`에 `{"ir": <IR 객체>}`를 보내고 구조화된 응답을 `$JUDGE_DIR/prepare.json`에 저장한다. 각 오너는 같은 IR과 응답으로 자기 쪽에서 서명한다.

   ```sh
   IR=docs/examples/live-quote-pay-notify.json
   .venv/bin/python scripts/owner_approve.py plan --prepare "$JUDGE_DIR/prepare.json" --ir "$IR" --key "$JUDGE_DIR/keys/owner-A.json" --out "$JUDGE_DIR/owner-A-plan.json"
   .venv/bin/python scripts/owner_approve.py plan --prepare "$JUDGE_DIR/prepare.json" --ir "$IR" --key "$JUDGE_DIR/keys/owner-B.json" --out "$JUDGE_DIR/owner-B-plan.json"
   ```

2. 오케스트레이터는 두 서명 결과를 받아 합친 뒤 `load.json`의 객체를 `gw.plan.load` 인자로 보낸다.

   ```sh
   .venv/bin/python scripts/owner_approve.py merge --ir "$IR" "$JUDGE_DIR/owner-A-plan.json" "$JUDGE_DIR/owner-B-plan.json" --out "$JUDGE_DIR/load.json"
   ```

3. A는 `gw.browser.act`에 `transition_id: "01_QUOTE"`와 `args: {"url":"mock://merchant/quote"}`를 보낸다. B는 `gw.payment.create`에 `transition_id: "02_PAY"`, `args: {"amount":30000,"currency":"KRW","payee":"mock-merchant-01"}`와 새 `idempotency_key`를 보낸다.
4. B는 응답의 `pending` 객체를 `pending.json`에, 호출의 `tool`, `transition_id`, `args`, `idempotency_key`를 담은 객체를 `call.json`에 저장한다. 오너는 두 파일로 서명한다. B는 같은 호출 인자에 `approval.json`의 객체를 `approval`로 추가해 다시 호출한다.

   ```sh
   .venv/bin/python scripts/owner_approve.py t2 --pending "$JUDGE_DIR/pending.json" --ir "$IR" --call "$JUDGE_DIR/call.json" --key "$JUDGE_DIR/keys/owner-B.json" --out "$JUDGE_DIR/approval.json"
   ```

5. B는 `gw.message.send`에 `transition_id: "03_MSG"`, `args: {"recipient":"mock-room-A"}`와 새 `idempotency_key`를 보내고 이 호출의 응답과 인자로 4번을 반복한다.

거부 결과도 멱등 저장소에 남으므로, 승인 오류로 거부된 호출을 재시도할 때는 새 `idempotency_key`로 호출하고 그 키에 맞춰 다시 승인한다.

## 외부 값으로 결제하기(오너 보증)

`docs/examples/live-quote-endorse-pay.json`에서 A는 견적을 읽어 `v`에 저장하고, B는 PAY의 `amount`에 `{"var":"v"}`를 연결한 계획을 실행한다. 호출 인자에는 견적에서 읽은 숫자 30000을 넣는다. 게이트웨이는 이 숫자를 변수의 현재 값과 대조한다.

범용 경로는 호출자의 세션 무결성이 HIGH이고 인자의 LOW 레이블이 모두 외부 읽기 변수에서 왔을 때 T2 호출을 `pending_owner_approval`로 보류한다. `pending.constants`에 해시 검증에 쓸 실제 인자를 넣고, `pending.endorse`에 인자 이름, 변수 이름, 값, 출처를 넣는다. 보증에는 견적의 출처 통화가 필요하다. 출처 통화가 없으면 승인 대기 전에 `schema_violation`을 반환하고 감사 레코드 1건을 남긴다. 출처 통화가 결제 통화와 같으면 `source_currency`에 넣는다. 행동 해시의 `summary_hash`는 `source_currency`를 포함한 `endorse` 블록 전체를 해시한 값이다. 오너 CLI는 IR과 호출, 대기 블록을 대조해 행동 해시를 다시 계산하고 금액, 출처 노드, 출처 통화를 표시한다. 오너 CLI는 중복 키, 실수, 비유한 수, 절댓값이 `2^53 - 1`을 넘는 정수, 키나 문자열 값의 고립 서러게이트를 서명 전에 거부한다. JSON 객체와 배열의 중첩 깊이는 64까지 허용한다.

게이트웨이와 오너 CLI는 보증 금액에 같은 범위를 적용한다. 금액은 1원 이상 10,000,000원 이하의 정수(KRW, `ENDORSE_AMOUNT_MAX = 10_000_000`)다. 게이트웨이는 0원, 범위 밖의 정수, 불리언, 실수, 문자열을 승인 대기 전에 `schema_violation`으로 거부하고 감사에 남긴다. 견적에 통화가 있고 결제 통화와 다르면 승인 대기 전에 `args_not_in_plan`으로 거부한다.

`GATEWAY_OWNER_PUBKEYS`에 등록된 자원 오너의 키로 만든 `key_kind: "owner"` 승인만 보증에 쓴다. 데모 키는 `demo_key_rejected`, 운영자 유형의 키는 `bad_approval_signature`, 다른 오너의 승인은 `approval_not_owner`로 거부된다. 게이트웨이는 해당 행동 해시의 승인으로 그 호출의 인자만 OWNER/HIGH로 평가한다. 승인과 capability는 기존 T2 흐름에서 한 번 사용한다. 원래 변수는 EXTERNAL/LOW를 유지하고 견적을 읽은 오너의 세션 무결성은 LOW를 유지한다. 보증으로 결제를 실행하면 감사 레코드에 `endorsed: true`, `origin: EXTERNAL`, `source_node`를 기록한다.

- 30001에 서명한 승인을 30000 호출에 보내면 `approval_action_hash_mismatch`로 거부되고 결제 횟수는 0이다. 대기 블록의 해시로 다시 승인하면 `ok`가 나오고 결제 횟수는 1이다.
- PAY 승인을 MSG나 두 번째 PAY에 보내면 `approval_action_hash_mismatch`로 거부된다. 각 호출마다 해당 행동의 승인이 필요하다.
- 결제 오너가 외부 페이지를 직접 읽어 세션 무결성이 LOW이면 유효한 승인이 있어도 `low_integrity_t2`로 거부된다.

`gateway/`에서 별도 심사 디렉터리를 만들어 실행한다.

```bash
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
.venv/bin/python scripts/live_e2e.py --setup "$JUDGE_DIR" --example endorse
```

QUOTE는 `allow/ok`로 끝난다. PAY는 `pending/pending_owner_approval`와 외부 값 승인 줄을 출력한 뒤 30001 승인을 `deny/approval_action_hash_mismatch`로 거부하고, 30000 승인으로 `allow/ok`를 반환한다. MSG는 `pending/pending_owner_approval`를 반환하고, 바뀐 수신처를 `deny/args_not_in_plan`으로 거부한 뒤 원래 수신처에 대한 승인으로 `allow/ok`를 반환한다. 적재 인자 재사용 검사는 `deny/plan_envelope_invalid`로 끝난다.

보증 예제의 `flow_audit_root`는 `sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee`다. `audit_root`는 `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006`다.

## 봉투 필드

키 집합은 아래 10개와 정확히 같아야 한다. 하나라도 다르면 `plan_envelope_invalid`.

| 필드 | 형식 | 검사 |
|---|---|---|
| `domain` | str | `kakao-ai-gateway/plan-load/v1` |
| `scenario_id` | str | 게이트웨이의 `scenario_id`(예: `LIVE`) |
| `core_commit` | str | `gateway.live.core_commit()`. `gateway/`·`adapters/`의 `*.py`와 `policies/` 파일의 경로·바이트 sha256 |
| `ir_hash` | str | `load_ir(ir).ir_hash` |
| `summary_hash` | str | `plan_summary.summary_hash(ir)` |
| `run_id` | str | 게이트웨이의 `run_id` |
| `nonce` | str, 16~128자 | `[A-Za-z0-9_-]`만 허용하고 같은 SQLite 파일에서 한 번만 쓴다. |
| `not_after` | int(epoch 초) | 적재를 검사한 시각부터 900초 뒤까지 양끝을 포함해 허용한다. 이미 지났으면 `plan_expired`, 900초 상한을 넘으면 `plan_envelope_invalid` |
| `owner_id` | str | `"owner-" + lane` |
| `lane` | str | 봉투 레인 집합이 계획의 `owner_lanes`와 같아야 한다 |

봉투 서명 `{"owner_id", "public_key_hex", "signature_hex"}`: `owner_id`는 봉투와 같고, `public_key_hex`는 레지스트리의 그 오너 키와 같아야 한다.

재사용(review-1 M-3): 코어 서명은 `ir_hash`에만 묶이므로 같은 키를 믿는 다른 인스턴스에서 다시 쓸 수 있다. 범용 경로는 봉투의 `run_id`(인스턴스), `nonce`(SQLite에 기록, 1회), `domain`(용도)으로 한 번만 적재되게 한다. 공식 서명 형식과 `verify_signatures`는 바꾸지 않았다.

신원(review-1 M-4): 범용 계획의 역할 키는 `A`/`B`/`C`(게이트웨이 서비스 노드는 `Gateway`)만 쓴다. 다른 키는 `lane_mismatch`. 오너는 토큰 배우(`REQUIRED_TOKEN_ACTORS`)와 `owner-`+lane 규칙을 따른다. 적재 토큰은 계획 레인의 오너이거나 `orchestrator`여야 하고, 본문의 `owner` 등 주장은 신원에 쓰지 않는다.

## 범용 검증 규칙(review-2)

`live_plan.validate_live_ir`가 범용 경로에서만 적용한다. 공식 경로는 이 검사를 거치지 않는다.

노드 키(종류별 닫힌 목록). 목록에 없는 키가 있으면 `schema_violation`.

| 종류 | 허용 키 | 요약에 들어가는 필드 |
|---|---|---|
| `startEvent` | id, kind, out, name, label | id, kind |
| `endEvent` | id, kind, in, outcome, name, label | id, kind |
| `userTask`·`serviceTask` | id, kind, role, tool, risk_tier, args, result, taskId, name, label, inputs, in, out | id, kind, role, tool, risk_tier, args, result.variable |

IR 최상위에는 `version`, `process`, `roles`, `variables`, `nodes`, `flows`, `silent`를 받는다. 요소별 허용 키는 다음과 같다. 목록 밖 키는 `schema_violation`으로 거부한다.

| 요소 | 허용 키 |
|---|---|
| `process` | id, name |
| `roles` | key, label, binding |
| `variables` | name, type |
| `flows` | id, from, to, bit, cond, default |

도구별 인자 계약. 인자 키 집합은 표와 정확히 같아야 한다. 표에 없는 도구는 `transition_not_in_plan`.

| 도구 | 인자 키 | 값 검사 |
|---|---|---|
| `gw.browser.act` | url | 허용 목록의 문자열 상수 `mock://merchant/quote`와 정확히 일치 |
| `gw.payment.create` | amount, currency, payee | amount는 0 이상 정수 또는 `{"var"}`, currency는 ASCII 대문자 3자, payee는 문자열 상수 |
| `gw.message.send` | recipient | 문자열 상수 |

- 키가 빠지거나 더 있으면 `args_not_in_plan`, 값 형식이 틀리면 `schema_violation`. 허용 목록 밖의 url은 `args_not_in_plan`이다.
- `{"var"}` 인자는 실행 순서상 앞에 있는 외부 읽기 노드의 결과 변수만 쓸 수 있다. 그 밖에는 `schema_violation`.
- 세 도구는 캘린더·메모리 픽스처 없이 빈 `LiveGateway`에서 효과가 동작한다. 캘린더·메모리 도구는 범용 경로에서 받지 않는다.

그래프 모양.

| 규칙 | 거부 코드 |
|---|---|
| `xorSplit` 조건이 LOW 변수 | `low_integrity_control` |
| 그 밖의 `xorSplit` | `schema_violation` |
| `andSplit`·`andJoin` | `schema_violation` |
| `endEvent`가 0개 또는 2개 이상 | `schema_violation` |

남는 노드는 시작·끝 노드와 입력·출력이 하나씩인 태스크라서 적재 직후 침묵 진행이 실패하지 않는다. `load_live_plan`은 nonce 소비 전에 같은 계획·같은 코어 서명 묶음으로 만든 버리는 Machine에서 침묵 진행을 한 번 더 돌려 본다.

요약 순서: `summary.nodes`·`summary.flows`는 IR 배열 순서를 그대로 쓴다. 노드 순서를 바꾸면 `summary_hash`가 바뀐다. `summary.lines`는 taskId 순서다.

인증된 LIVE MCP 호출이 형식 오류로 `ToolInputError`를 돌려주면 감사에 `schema_violation` 1건을 남긴다. 예를 들어 호출 인자에 실수가 있거나 `gw.plan.propose`의 IR을 읽을 수 없는 경우다. 공식 경로에서는 이 형식 오류를 감사에 남기지 않는다.

## P0 규칙과 테스트

테스트 파일은 모두 `tests/live/`에 있다.

| ID | 규칙 | 테스트 |
|---|---|---|
| LIVE-P00 | 범용 진입점이 있고 S1~S3로는 열리지 않는다 | `test_generic_path_p0.py::test_p00_entrypoints_exist` |
| LIVE-P01b | 오너 CLI에서 중복 키·실수·비유한 수·범위 밖 정수·고립 서러게이트·상한을 넘는 보증 금액을 서명 전에 거부 | `test_live_endorse.py`의 `test_p01b_` 테스트 |
| LIVE-P02 | 요약은 의미 필드로만 만든다(이름·라벨 제외) | `test_live_validator.py::test_summary_uses_semantics_instead_of_names` |
| LIVE-P02b | 노드 순서를 바꾸면 `summary_hash`가 바뀌고, 원래 순서로 서명한 봉투는 `plan_envelope_invalid` | `test_live_review2.py::test_live_p02b_node_order_changes_summary_hash` |
| LIVE-P03 | 봉투 없음, `summary_hash` 불일치 → 거부 | `test_generic_path_p0.py::test_p03_missing_envelope_rejected`, `::test_p03_summary_hash_mismatch_rejected` |
| LIVE-P04-lite | 고정 상수(url·recipient·payee·dest)는 출력 가능한 ASCII | `test_live_validator.py::test_pinned_constants_require_printable_ascii` |
| LIVE-P05 | `result`에 `variable` 외 필드 → `label_in_ir` | `test_live_validator.py::test_result_cannot_declare_labels`, `test_generic_path_p0.py::test_p05_ir_cannot_self_declare_labels` |
| LIVE-P06 | 커넥터 응답의 라벨 필드는 버리고 EXTERNAL/LOW | `test_generic_path_p0.py::test_p06_connector_response_label_fields_overridden` |
| LIVE-P07 | 계획에 없는 인자·다른 url·빠진 인자 → `args_not_in_plan` | `test_generic_path_p0.py::test_p07_undeclared_extra_arg_denied`, `::test_p07_changed_url_denied`, `test_live_gateway.py::test_live_p07b_missing_arg_and_other_recipient_denied` |
| LIVE-P08 | 외부 읽기 노드는 허용 목록과 정확히 일치하는 url 상수 하나만 | `test_live_validator.py::test_browser_requires_only_a_mock_url_constant`, `test_generic_path_p0.py::test_p08_browser_node_without_pinned_url_rejected` |
| LIVE-P09 | 수신처·수취인은 상수 | `test_live_validator.py::test_write_destination_cannot_be_variable` |
| LIVE-P10 | 다른 금액의 승인 해시 거부, 대기 블록의 해시로 결제 1회 | `test_live_endorse.py::test_p10_stale_amount_signature_denied` |
| LIVE-P11 | 서명·런·코어 내용 해시·수명 검사, nonce 재사용 거부, 레인마다 봉투 하나 | `test_generic_path_p0.py::test_p11_*`, `test_live_gateway.py::test_live_p11b_multi_lane_needs_one_envelope_per_lane`, `test_live_review2.py::test_live_p11_*` |
| LIVE-P11c | nonce 트랜잭션 안에서 만료를 다시 확인. 그 사이 만료되면 `plan_expired`, nonce 미소비 | `test_live_review2.py::test_live_p11c_expiry_rechecked_inside_nonce_transaction` |
| LIVE-P12 | 다른 `domain` 봉투 거부 | `test_generic_path_p0.py::test_p12_wrong_domain_envelope_rejected` |
| LIVE-P13 | S1~S3 seed 42로 각각 10회 실행하며 v3 `audit_root`·판정·단계 수 및 감사 체인 검증 | `test_official_roots.py::test_live_p13_official_v3_roots_pinned`, `test_generic_path_p0.py::test_official_audit_root_unchanged` |
| LIVE-P14 | 같은 오너가 외부 값을 읽고 T2 인자로 쓰면 거부한다. 다른 레인 오너가 T2 승인에서 금액을 보증하면 그 호출 한 번만 허용한다. | `test_generic_path_p0.py::test_p14_low_variable_as_t2_arg_denied`, `test_live_endorse.py::test_p40_owner_endorses_quote` |
| LIVE-P15 | 미서명 IR 거부, `demo_mode=False`에서 데모 키 서명 거부 | `test_generic_path_p0.py::test_p15_unsigned_ir_rejected`, `test_live_review.py::test_live_p15_demo_key_rejected_when_demo_mode_off` |
| LIVE-P16 | MCP 전 구간: prepare → 서명 → load → 외부 읽기 → 발신 승인 대기 | `test_live_gateway.py::test_live_p16_p25_end_to_end_over_mcp` |
| LIVE-P17 | LOW 변수를 XOR 조건으로 쓰면 `low_integrity_control` | `test_live_validator.py::test_xor_cannot_read_low_variable`, `test_generic_path_p0.py::test_p17_low_variable_as_branch_condition_rejected` |
| LIVE-P25 | 공식 게이트웨이에서 LIVE 도구는 목록에 없고 호출은 입력 거부. LiveGateway의 기본 `load_plan`은 `plan_envelope_invalid` | `test_live_gateway.py::test_live_p25_*` |
| LIVE-P26 | `prepare_unbound_gateway`는 정규화 후 S1~S3·빈 값·형식 밖 id 거부. `gateway_from_env`는 없음·빈 값·S1~S3에서 공식 픽스처 계획을 적재하고, 범용 경로는 정확히 `LIVE`이고 `DEMO_MODE=0`일 때만 연다 | `test_live_review.py::test_live_p26_*` |
| LIVE-P27 | LiveGateway에 `S1_…` 등 공식 접두사 IR → `policy_mismatch`, 미설치 | `test_live_review.py::test_live_p27_official_process_id_on_live_gateway_policy_mismatch` |
| LIVE-P28 | 공식 목록에 `gw.plan.load`·`gw.plan.prepare` 없음, 호출 시 감사 불변. 두 번째 load → `plan_already_loaded`, 첫 계획 유지 | `test_live_review.py::test_live_p28_*` |
| LIVE-P29 | 본문 `owner` 주장으로 신원이 바뀌지 않음. 레인 없는 오너 토큰 → `lane_mismatch` | `test_live_review.py::test_live_p29_body_owner_claim_does_not_change_identity` |
| LIVE-P30 | `gw.plan.propose`는 머신을 설치하지 않고, 이어진 미서명 적재도 실패 | `test_live_review.py::test_live_p30_propose_installs_no_machine` |
| LIVE-P31 | 역할 키 A/B/C(·Gateway) 밖 → `lane_mismatch`. 봉투 `owner_id` ≠ `owner-`+lane → `plan_envelope_invalid` | `test_live_review.py::test_live_p31_*` |
| LIVE-P32 | `andSplit`·`andJoin`·`xorSplit`·끝 노드 둘 → 거부, 미설치, nonce 미소비. 침묵 진행 사전 실행 실패도 같다 | `test_live_review2.py::test_live_p32_*` |
| LIVE-P33 | 도구별 인자 계약. 허용 도구 밖·키 누락/추가·잘못된 통화·금액 거부. 허용 도구 셋은 빈 LiveGateway에서 예외 없이 실행 | `test_live_review2.py::test_live_p33_*` |
| LIVE-P34 | 실수 인자·형식이 틀린 IR(prepare·propose·load)은 구조화된 오류. LIVE 호출의 형식 오류는 감사 1건, marking 유지. prepare의 IR 검증 결과는 순수 계산 | `test_live_review2.py::test_live_p34_hostile_call_and_ir_inputs_are_structured` |
| LIVE-P35 | IR 요소와 노드의 허용 키 밖 → `schema_violation`. 시작 노드 `role` 자유 텍스트는 요약에 들어가지 않음 | `test_live_review2.py::test_live_p35_*` |
| LIVE-P42 | 데모 모드 기동과 데모 키로 서명한 T2 승인 거부 | `test_live_review2.py::test_live_p42_demo_mode_and_demo_approval_refused` |
| LIVE-P40 | 자원 오너가 적격 견적 금액을 보증하면 결제 1회, 해당 호출의 인자 감사 레이블 HIGH. 금액의 형식·범위·출처·호출 인자 및 출처 통화를 검사한다. | `test_live_endorse.py::test_p40_*` |
| LIVE-P41 | 보증은 해당 호출에 적용, 세션 LOW이면 T2 거부 | `test_live_endorse.py::test_p41_*` |
| LIVE-P43 | 데모·운영자 유형의 승인으로 보증 거부 | `test_live_endorse.py::test_p43_key_kind_cannot_endorse` |

## 거부 예시 실행(live-pay-ext)

`tests/live/fixtures/ir/live-pay-ext.json`은 오너 A 한 레인 계획이다. A가 `mock://merchant/quote`를 읽어 견적을 변수 `v`에 받고, 같은 A가 `gw.payment.create`로 결제한 뒤 알림을 보낸다. 결제 노드의 `amount`는 IR에서 `{"var": "v"}`로 선언한다.

`gateway/`에서 실행한다. 로컬 MCP에서 `deny/low_integrity_t2`와 `결제 횟수: 0`을 출력한다. `audit_root`는 `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0`다.

```bash
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
.venv/bin/python scripts/live_e2e.py --setup "$JUDGE_DIR" --example pay-ext
```

결제를 호출할 때는 변수 표기 대신 견적에서 읽은 값을 그대로 보낸다.

```json
{"transition_id": "<결제 노드 transition_id>", "args": {"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}}
```

게이트웨이는 `v`를 읽은 값과 보낸 `amount`를 맞춰 본다. 값이 같으면 인자 검사를 통과한다. A는 외부 페이지를 직접 읽어 세션 무결성이 LOW이므로 결제는 `low_integrity_t2`로 거부된다. 오너 보증 승인이 있어도 같다(`test_live_endorse.py::test_p41_*`). 결제 카운터는 0이다. `amount`에 `{"var": "v"}`를 그대로 보내면 서명된 인자와 형식이 달라 `args_not_in_plan`이 나온다. 테스트는 `test_generic_path_p0.py::test_p14_low_variable_as_t2_arg_denied`다.

## HTTP 서버 두 개의 차이

LIVE 경로는 MCP 서버(`python -m adapters.mcp_server`, HTTP는 `--http`)에서만 열린다. FastAPI 앱(`uvicorn gateway.api:app`)은 `GATEWAY_SCENARIO=LIVE`이면 앱을 생성할 때 “LIVE는 MCP 서버에서만 연다”는 메시지로 기동을 거부한다. `GATEWAY_SCENARIO`가 미설정이거나 빈 값 또는 S1~S3이면 FastAPI는 기존 공식 경로로 기동하며, `DEMO_MODE=1`일 때 `/demo/run`을 연다.

## 공식 S1~S3 경로

공식 경로(`prepare_gateway`, `Gateway`, `gateway.demo.run`, 공식 픽스처, 공식 서명 형식)는 바꾸지 않았다. 새 검사는 `LiveGateway`에서만 돈다. `enforce.Gateway`에 더한 훅(`_extra_fire_check`, `_browser_url`, `_external_label`, `_branch_variables`)의 기본 구현은 기존 동작과 같다. 공식 MCP 서버의 도구 목록과 `adapters/openai_tools.json`은 기존 13개 그대로다.

확인 방법:

- `tests/live/test_official_roots.py`, `tests/live/test_generic_path_p0.py::test_official_audit_root_unchanged`: S1~S3 seed 42 `audit_root`가 v3 값과 같다(S1 `sha256:2718…9996`, S2 `sha256:5a57…4177`, S3 `sha256:3f48…9cc0`).
- `tests/test_openai_names.py`: OpenAI 도구 목록 = `TOOL_SPECS` − `LIVE_ONLY_TOOLS`, 13개.
- `tests/live/test_live_review.py::test_live_p26_*`, `::test_live_p28_*`: 기동 분기와 도구 목록.
- r10 전체 pytest 602개 통과. LIVE-P19~P23 결과는 [심사위원 실행 안내서](judge-runbook.md#5-r10-검증-결과)에 있다.

## 지금 범위 밖

- 임의 계획용 승인 UI.
- 실제 커넥터. 12/4 빌더 가이드 이후에 붙인다. 지금 외부 읽기는 `mock://merchant/quote`만 연다.
- 프로세스 하나에 계획 여러 개. 지금은 게이트웨이마다 계획 하나다.
- 실브라우저 포트 등급.
