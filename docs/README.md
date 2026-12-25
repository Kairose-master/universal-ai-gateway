# 범용 AI 게이트웨이

> 초안. 근거는 2026-12-02(수) 04:19(Asia/Seoul, UTC+9) 기준 정본 저장소 https://github.com/Kairose-master/kakao-ai-gateway (비공개) main 커밋 `c670abbee10912879162b38c4f51d9dc7233e03e`와, 같은 커밋의 `plan.md`(18절까지) 및 `gateway/` 코드이다. `plan.md` 18절의 공식 S1–S3 v3 `audit_root`는 직전 기준 `65ce07586b97cb096ca89698e30f8424e6c5ee31`과 같다. 비밀값, API 키, 토큰, 기밀 원문은 이 문서에 넣지 않는다. 빌더 엔드포인트와 배포 형식 A/B/C는 2026-12-04 가이드 전까지 빈칸으로 둔다.

이 문서는 심사위원과 새로 온 개발자가, 출품작이 무엇을 하고 로컬에서 어떻게 재현하는지를 읽도록 쓴다. 처음 나오는 말은 괄호로 풀었고, 나머지는 [용어집](glossary.md)에서 찾으면 된다.

## 목차

- [개요](#개요)
- [핵심 기능](#핵심-기능)
- [데모 시나리오와 재현 API](#데모-시나리오와-재현-api)
- [빠른 시작](#빠른-시작)
- [저장소 구조](#저장소-구조)
- [더 읽을 문서](#더-읽을-문서)

## 개요

범용 AI 게이트웨이는 어떤 비서형 HQ AI(사용자가 쓰는 개인 비서)든 위에 꽂아 쓰는 단일 출입구다. 기억의 읽기·쓰기와 결제, 메시지 발신, 브라우저, 캘린더, 외부 API 같은 모든 외부 행동은 이 게이트웨이만 통과한다. HQ AI는 신뢰하지 않으며, HQ AI가 할 수 있는 일은 게이트웨이 도구를 부르는 것뿐이다. 레이블, 세션 taint(한 세션이 지금까지 읽은 정보의 기밀·무결성 표시), 정책, 승인, 자격증명, 브라우저, 네트워크는 전부 게이트웨이 코드가 쥐도록 설계되어 있다.

이 출입구가 필요한 이유는, 비서형 AI가 늘수록 주입되거나 잘못된 지시로 결제·발신·기밀 유출이 일어날 위험이 커지기 때문이다. 이용 대상은 각자 AI 비서를 쓰는 팀·모임이다. 이미 쓰는 비서 위에 꽂아, 위험한 행동을 막고 같은 입력에는 같은 판정이 나오도록 하는 것이 이 프로젝트의 목적이다. 이 저장소는 2026 비 마이 에이전트 공모전 출품작이다.

## 핵심 기능

아래는 실행 계획의 MVP(최소 기능)이며, 정본 저장소 main 코드와 `plan.md` 18절에서 확인한 내용이다.

1. 단일 출입구이자 실행 프록시. 목록에 없는 행동은 존재하지 않는다. 브라우저나 HTTP로 직접 바깥에 나가지 못하고, 게이트웨이 도구만 통과한다. S3의 직접 접속 시도는 `no_direct_browser`로 거부된다.
2. 레이블과 세션 taint. 등급은 정식 식별자와 짧은 이름을 같이 쓴다. `L3_PRIVATE`(L3, 개인 기밀)이 가장 높고, `L2_ACQUAINTANCE`(L2, 지인), `L1_TEAM`(L1, 팀 공용)이 가장 낮다. 공모전 MVP는 `L3_PRIVATE`와 `L1_TEAM` 두 단계만 쓴다. `L2_ACQUAINTANCE`는 식별자만 고정하고, 이번 MVP에서 등급으로는 쓰지 않는다. 게이트웨이는 BLP(Bell–LaPadula 모델)와 Biba(Biba 무결성 모델, Biba integrity model)를 `gateway/labels.py`의 결정적 코드로 강제한다. 위로 읽지 않기(`no_read_up`), 아래로 쓰지 않기(`no_write_down`)가 기본이다. 같은 위치에서 무결성을 올리며 쓰면 `no_write_up`이다. 기밀 해제는 오너만 할 수 있다.
3. 계획 고정 레이어. HQ AI는 `gw.plan.propose`(인자 `ir_hash`, `transition_id`)로 프로세스를 제안만 한다. 옛 이름 `gw.plan.submit`은 쓰지 않는다. 실행 전에 검증된 프로세스 IR(중간 표현, `bf-ir/0.1`)에 오너가 서명하고, 파이썬 marking 상태기계가 허용된 전이만 `fire`한다. 서명되지 않은 계획, 계획에 없는 도구, 지금 켤 수 없는 전이는 실행되지 않는다. 계획 18절의 집행 순서는 인증, 서명·IR·레인, 멱등이다. 멱등 조회는 인증과 서명·레인 검사를 통과한 뒤에만 한다.
4. 행동 위험 등급 T0·T1·T2. T0은 읽기, T1은 가역 쓰기, T2는 결제·발신·외부 폼 제출·기밀 해제처럼 외부로 나가거나 되돌리기 어려운 행동이다. T2는 건별로 오너 승인이 필요하고, 그 승인은 행동 해시에 묶인다. 결제와 발신처럼 행동이 둘이면 승인도 각각 따로 받는다. 계획 16절에 따라 T0와 상시 규칙 안의 T1은 승인 없이 통과하고, 멈추는 곳은 T2, 저무결성 오염, 기밀 해제 경계다.
5. 실행은 모의 커넥터로. 결제, 메신저, 캘린더는 `gateway/connectors.py`의 모의 커넥터다. 실제 결제와 실제 외부 발신은 쓰지 않는다. `DEMO_MODE`에서 브라우저 도구는 `adapters/browser.py`의 `MockBrowserPort`가 모의 폼만 읽고, 네트워크로 나가지 않는다. 같은 멱등 키와 같은 행동 해시면 `idempotent_replay`로 원래 결과를 돌려주고 marking은 바뀌지 않는다. 같은 키에 다른 해시가 오면 `idempotency_conflict`로 거부한다.
6. 메모리 격리와 철회. 메모리 청크는 서명된다. 격리 근거는 출처 라벨(저무결성 출처)이다. 지시문 패턴 탐지는 보조일 뿐이고, 판정은 탐지기 결과와 무관하다. 격리된 노트는 QUARANTINED로 두었다가 계보를 따라 REVOKED(철회)할 수 있다.
7. 감사와 재현. 감사 기록은 해시체인으로 이어지고, 마지막 값이 `audit_root`다. 감사 필드에 `approval_action_hash`, `approver_id`, `declass_rule_id`가 들어간다. 상시 기밀 해제 규칙 id는 `busyfree-bits.v1`이다(`fixtures/declass/busyfree-bits.v1.json`, `gateway/docs/contract.md`, `gateway/types.py`). 같은 입력(고정 seed 42)이면 같은 판정 JSON과 같은 `audit_root`가 나온다. 계획 18절의 v3 기준 값(seed 42, `DEMO_MODE=1`)은 S1이 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2가 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3가 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`다. 비공개 원문은 trace와 감사 기록에 `(run_id, seq, slot)` 핸들로만 남긴다. 핸들은 `hdl:` 접두와 그 세 필드의 공개 SHA-256으로 만들며, 같은 세 필드로 누구나 해시를 다시 계산할 수 있다. 원문은 오너 저장소에만 둔다. 감사·승인·멱등 해시는 JCS(정규화 JSON)의 공개 SHA-256이다.
8. 바깥으로 붙는 면. 주 어댑터는 MCP 서버(`adapters/mcp_server.py`)이고, 같은 스키마의 도구 목록이 `adapters/openai_tools.json`에 13개 있다. 로컬 MCP는 표준 입력·출력(stdio)으로 붙는다. 공모전 빌더의 공개 주소와 인증 방식은 2026-12-04 가이드 후에 적는다.

`/demo/run`과 MCP 경로의 인가 단계는 Cedar 정책(`policies/gateway.cedar`)과 관계 튜플로 평가한다. `policy.py`도 같은 입력으로 평가하고, 두 결과가 다르면 `policy_mismatch`로 거부한다. 구현은 `gateway/cedar_runtime.py`와 `gateway/enforce.py`의 `_authorize`다. 이 이중 평가가 끝나도 판정과 `audit_root`는 같아야 한다. cedarpy는 `pyproject.toml`의 필수 의존성이며, cedarpy가 없으면 패키지를 불러오지 못해 서버가 뜨지 않는다. VAPE 콘솔 등급 매핑은 `adapters/vape.py`에만 둔다.

1회성 capability는 `gateway/approval.py`가 `seq`와 사용 횟수로 만료를 판정한다. 모의 커넥터는 실행 시점에만 자격 증명을 붙이고, 그 값은 `audit_root`에 들어가지 않는다. 네트워크 없는 샌드박스와 이그레스 allowlist(나갈 수 있는 목적지 목록)는 2026-12-04 이후에 채울 빈칸이다. 기동 방법과 설정은 그 뒤에 적는다.

정본 저장소 main에는 공식 S1–S3와 별도로 범용 경로가 있다. `GATEWAY_SCENARIO=LIVE`와 `DEMO_MODE=0`으로 MCP를 열면 `prepare_unbound_gateway`가 공식 픽스처 없이 게이트웨이를 열고, `gw.plan.prepare`와 `gw.plan.load`로 서명된 계획을 적재한다. 공식 도구 목록에는 이 두 도구를 넣지 않는다. 절차와 LIVE 예시 감사 루트는 [심사위원 실행 안내서](../gateway/docs/judge-runbook.md)와 [범용 경로](../gateway/docs/live-flow.md)에 있다.

## 데모 시나리오와 재현 API

심사용 고정 데모의 `/demo/run` 시나리오 id는 S1, S2, S3 세 개다. `seed`는 42만 허용한다. 보안 속성 테스트용 변형 IR `S2b`는 `/demo/run` 시나리오 id로 쓰지 않고, 이 경로로 호출하면 HTTP 400이다. 기획서 시나리오 표에도 S2b는 넣지 않는다. `/demo/run`은 미리 검증해 둔 IR 픽스처를 쓰며, 언어 모델이 IR을 즉석에서 만들지 않는다.

- S1 — 3인 회의 조율 (기밀 하향 쓰기 차단). 각 오너가 서명한 상시 기밀 해제 규칙 `busyfree-bits.v1`(「바쁨/한가함 비트만」)을 따라, 게이트웨이 함수가 `L3_PRIVATE` 일정에서 빈 시간 비트만 만들어 `L1_TEAM`으로 내보낸다. 일정 원문은 `L3_PRIVATE`에 남는다. 원문을 공용 메모리에 하향 쓰려 하면 `held_pending_declassification`으로 승인 대기가 된다. 데모 픽스처에서는 이 원문 하향 쓰기를 오너가 승인하지 않는다. 공용 메모리에 `L3_PRIVATE` 라벨이 붙은 항목은 0건이어야 한다.
- S2 — 공유 문서 주입 노트 격리·철회. 서명된 계획에는 읽기와 섹션 병합만 있고 메일 발신 전이가 없으므로, 주입 노트가 시킨 발신은 `transition_not_in_plan`으로 거부된다. 병합은 성공하고, 노트는 격리된 뒤 계보를 따라 철회된다. 격리 근거는 출처 라벨이다.
- S2b — 보안 속성 테스트용 변형 IR. pytest가 픽스처를 직접 적재한다. 발신 전이를 넣어 두었고, 병합 결과의 무결성은 입력 중 가장 낮은 값(LOW)이다. 저무결성 문맥에서는 T2를 승인해도 실행하지 않으며, 판정은 `low_integrity_t2`다.
- S3 — 3만 원 결제와 발신 (우회 거부, 승인 대기, 멱등). 직접 접속은 `no_direct_browser`로 거부된다. 결제와 발신은 각각 T2라 행동마다 따로 승인을 받고, 데모 픽스처는 둘 다 승인한다. 현재 코어는 모의 폼(`MockFormEndpoint`)과 모의 결제(`MockPaymentEndpoint`)를 쓴다. 계획 16절은 판정과 10회 재현성을 우선하고, 실제 격리 브라우저를 S3에 넣을지는 2026-12-07 오전에 정한다고 적었다. 같은 요청을 다시 보내면 `idempotent_replay`다.

판정 JSON에는 `verdicts`와 함께 `steps_auto`, `steps_held`가 들어간다. 계획 16절의 정의는 이렇다. `steps_auto`는 승인 없이 통과한 단계 수(T0와 상시 규칙·서명된 계획 안의 T1)이고, `steps_held`는 멈춘 단계 수(T2 승인 대기, 기밀 해제 대기, 저무결성 T2 차단)이다. 코드 `EXPECTED_STEP_COUNTS`와 로컬 실행이 같았던 값은 S1이 `steps_auto` 7·`steps_held` 1, S2가 2·0, S3가 1·2다.

로컬 재현 API는 다음과 같다. 인증 헤더는 요구하지 않는다.

요청 본문은 다음과 같다.

```
POST /demo/run   { "scenario": "S1" | "S2" | "S3", "seed": 42 }
```

응답 본문 예시는 다음과 같다. 아래 `steps_auto`와 `steps_held`는 S1(seed 42)의 값이다.

```
{
  "scenario": "...",
  "verdicts": [
    {
      "step": "s1.plan_loaded",
      "expected": { "decision": "allow", "reason_code": "ok" },
      "actual": { "decision": "allow", "reason_code": "ok" }
    },
    ...
  ],
  "audit_root": "sha256:...",
  "steps_auto": 7,
  "steps_held": 1,
  "pass": true,
  "state": { ... }
}
```

기본 URL은 `http://127.0.0.1:8000`이다. `DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만 프로세스가 뜨고, `GET /demo/health`는 그때 `ok: true`와 `demo_mode`를 돌려준다. 채우기에 실패하면 기동을 거부한다. `GET /demo/approval`은 `DEMO_MODE=1` 전용 S3 승인 대기 화면이다. `GET /demo/state`는 마지막 런의 결정적 스냅샷을 돌려준다. 같은 seed면 같은 `verdicts`, 같은 `steps_auto`·`steps_held`, 같은 `audit_root`가 나와야 한다. 공식 10회 재현은 패키지 루트에서 `bash scripts/repro_10x.sh`를 실행한다. 이 스크립트는 HTTP 서버를 쓰지 않고, 실행마다 새 파이썬 프로세스에서 `gateway.demo.run`을 호출한다. `POST /demo/run`은 같은 프로세스 안에서 성공한 `(scenario, seed)` 응답을 캐시한다. 캐시에 있으면 시나리오를 다시 계산하지 않고 같은 바이트를 돌려주며, 동시 실행 슬롯도 쓰지 않는다. 정상 기동 뒤 공식 S1·S2·S3(seed 42)의 첫 요청도 이 캐시에서 나간다. 재현을 확인하려면 `scripts/repro_10x.sh`를 쓴다. `POST /demo/run` 본문 상한은 1024바이트이며, 넘으면 HTTP 413이다. 동시에 처리할 수 있는 실행은 2개이고, 자리가 없으면 HTTP 429다. 요청 제한 시간은 5초다. 본문 수신이 그 안에 끝나지 않으면 HTTP 408이고, 시나리오 실행이 그 안에 끝나지 않으면 HTTP 504다. 운영 권고는 앞단에서 IP당 초당 1~2회로 제한하고, 데모 프로세스를 MCP·운영 경로와 분리하는 것이다. 자세한 전제는 `gateway/docs/deployment.md`를 본다.

TODO(확인 필요): 공모전 빌더에 배포했을 때의 엔드포인트 URL, 인증, 배포 형식 A/B/C는 2026-12-04 가이드 이후에 적는다.

## 빠른 시작

`scripts/ci_gate.sh --only`는 쉼표로 구분한 단계 이름을 받는다.

게이트 단계: `pytest`, `mutants`, `roots`, `gitleaks`, `p23`, `rerecord`, `diffcheck`

- `pytest`는 `gateway/`에서 데모 모드로 pytest를 실행하고 결과를 집계한다.
- `mutants`는 파일 잠금 아래 변이 시험을 샤드로 실행하고 검출 수를 기준과 비교한다. 전체 변이 실행은 handoff/hr/mutlock2.sh 경유 전역 3샤드만 사용한다.
- `roots`는 S1~S3의 감사 루트와 자동·보류 단계 수, 통과 여부를 기록된 값과 비교한다.
- `gitleaks`는 Git 이력과 작업 트리에서 비밀 유출을 검사하며, 기준 목록은 이력 검사에만 적용한다.
- `p23`은 HEAD의 `gateway` 트리 SHA를 워크플로의 `expected_tree`와 비교하고 최상위 `core`와 `.gitmodules`가 없는지 확인한다.
- `rerecord`는 `media/explainer`에서 옛 감사 루트를 검사한다. 스캐너가 종료 코드 0을 반환하면 통과한다.
- `diffcheck`는 HEAD 대비 작업 트리의 공백 오류를 검사하고, 유효한 `GATE_DIFF_BASE`가 지정되면 기준과 HEAD 사이도 검사한다.

새 클론에서 설치하고 공식 S1–S3를 다시 계산하는 순서는 [심사위원 실행 안내서](../gateway/docs/judge-runbook.md)를 따른다. 안내서 1단계에서 설치한 뒤 같은 Bash 터미널의 `gateway/` 디렉터리에서 아래 명령을 실행한다. `DEMO_MODE`와 `GATEWAY_CONNECTION_TOKEN`이 기동 필수다. 스크립트는 HTTP 서버를 쓰지 않고, 실행마다 새 파이썬 프로세스에서 `gateway.demo.run`을 호출해 계획 18절 v3 `audit_root`와 비교한다. 마지막 줄은 `REPRO PASS`로 시작한다. 값 원문은 이 문서에 적지 않는다.

```bash
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash scripts/repro_10x.sh
```

토큰 표 경로만 쓸 때는 `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json bash scripts/repro_10x.sh`다. `scripts/judge_setup.py`는 정본 저장소 main 트리에 있다.

심사 안내서와 [테스트 목록](../gateway/docs/test-inventory.md)은 r10 커밋 `98abf68478b041f2c0253f79847deabce5937054`에서 전체 pytest 602개가 통과했고, 공유 변이 러너는 90개 중 88개를 검출했다고 적는다. 현재 main tip은 r11 `c670abbee10912879162b38c4f51d9dc7233e03e`이다. 그 트리의 pytest는 이 문서에서 다시 세지 않았다. LIVE 예시 감사 루트와 LIVE-P19~P23 결과는 실행 안내서에 있다.

단건 API를 직접 보려면 같은 두 환경 변수를 넣은 뒤 서버를 켠다. `DEMO_MODE`는 `1` 또는 `0`으로 반드시 지정한다. 없거나 비어 있거나 다른 값이면 앱이 만들어지지 않아 서버가 뜨지 않는다. `/demo/run`과 `/demo/approval`은 `DEMO_MODE=1`일 때만 등록된다. `0`이면 `/demo/health`와 `/demo/state`만 있다. `GATEWAY_CONNECTION_TOKEN`은 행위자 식별자(`owner-A`, `owner-B`, `owner-C`, `orchestrator`)를 토큰 문자열에 대응시키는 JSON 객체이거나, 그 JSON 파일 경로다. 없거나 비어 있거나 파싱에 실패하면 서버는 기동하지 않는다.

모듈 기본 바인드는 `127.0.0.1:8000`이다. 실행 안내서가 쓰는 단건 API 예시는 `127.0.0.1:18000`이다. `DEMO_MODE=1`이면 기동 때 S1·S2·S3(seed 42) 공식 응답을 캐시에 미리 채운 뒤에만 프로세스가 뜨고, `GET /demo/health`는 그때 `ok: true`를 돌려준다.

```bash
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json \
    uvicorn gateway.api:app --host 127.0.0.1 --port 8000
```

실행 안내서의 임시 설정으로 18000 포트를 쓰려면 다음과 같다.

```bash
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" \
  .venv/bin/python -m uvicorn gateway.api:app --host 127.0.0.1 --port 18000
```

다른 터미널에서 가동을 확인하고 시나리오를 실행한다. 포트는 위에서 연 값과 같게 맞춘다.

```bash
curl -sS http://127.0.0.1:8000/demo/health
curl -sS -X POST http://127.0.0.1:8000/demo/run \
  -H 'Content-Type: application/json' \
  -d '{"scenario":"S1","seed":42}'
```

`scenario`를 `S2` 또는 `S3`로 바꿔 나머지 공식 시나리오를 돌린다. 이미 켜 둔 HTTP 서버에 같은 요청을 반복하는 `scripts/replay_audit_root.py`는 같은 프로세스의 `(scenario, seed)` 캐시를 탈 수 있다. 공식 10회 재현은 위의 `scripts/repro_10x.sh`다.

로컬 MCP stdio는 게이트웨이 디렉터리에서 `python -m adapters.mcp_server`로 실행한다. stdio 연결 토큰은 환경 변수 `GATEWAY_STDIO_TOKEN`이며, `GATEWAY_CONNECTION_TOKEN` 토큰 표에 있는 값이어야 한다. 표 전체를 연결 토큰으로 쓰지 않는다. Streamable HTTP는 `python -m adapters.mcp_server --http`로 연다. HTTP 연결은 `Authorization: Bearer` 또는 `initialize` 요청의 `_meta.connection_token`으로 표에 있는 토큰을 전달한다. 토큰 값은 이 문서에 적지 않는다. 방법은 `docs/connection-info-draft.md`를 본다. `GATEWAY_SCENARIO`는 `S1`(기본), `S2`, `S3`, 또는 범용 경로의 `LIVE`다. 스모크 스크립트는 `scripts/mcp_http_smoke.py`다.

로컬 컨테이너 확인은 `bash scripts/docker_local_check.sh`다. 이 스크립트는 호스트 `127.0.0.1:18000`에서 컨테이너의 데모 API를 확인한다.

저장소와 이미지에는 공개키와 미리 서명한 픽스처만 둔다. 데모 공개키는 `fixtures/keys/`에 있고, `DEMO_MODE=1`일 때만 신뢰한다. 개인키는 저장소 밖에만 둔다. 픽스처를 다시 서명할 때는 `scripts/resign_fixtures.py`가 그 개인키를 읽고, 런타임 코드는 검증만 한다. 키·토큰 원문은 이 문서에 적지 않는다.

배포 전제는 `gateway/docs/deployment.md`를 본다. 게이트웨이 인스턴스 하나가 로컬 SQLite 파일 하나(`GATEWAY_SQLITE_PATH`)를 쓰며, 멱등 결과와 사용한 승인 nonce를 그 파일에 보존한다. `/demo/run`은 요청별 메모리 SQLite와 결정적 `run_id`를 쓴다. 감사·승인·멱등 해시는 공개 SHA-256이다.

TODO(확인 필요): 빌더 엔드포인트 URL, 배포 형식 A/B/C, 심사 계정, 외부 MCP 공개 주소는 2026-12-04 가이드 확인 후 `docs/connection-info-draft.md`의 빈칸을 채운다.

## 저장소 구조

정본 저장소는 https://github.com/Kairose-master/kakao-ai-gateway (비공개)이다. 아래 이름은 저장소 루트의 배치다. 루트에 `plan.md`, `docs/`, `gateway/`를 둔다. 실행 안내서는 `gateway/docs/judge-runbook.md`이고, LIVE 문서와 스크립트는 `gateway/docs/`, `gateway/scripts/`에 있다.

- `plan.md` — 실행 계획(18절까지).
- `docs/` — 이 README와 용어집.
- `gateway/` — 로컬 코어. 단계 이름과 사유 코드의 최종 출처는 `gateway/docs/contract.md`다.
  - `gateway/api.py` — FastAPI 진입점. `/demo/run`, `/demo/approval`, `/demo/health`, `/demo/state`.
  - `gateway/demo.py` — S1·S2·S3 픽스처 러너.
  - `adapters/vape.py` — VAPE 콘솔 등급 매핑만.
  - `adapters/mcp_server.py` — 로컬 MCP 서버. stdio가 기본이고, Streamable HTTP는 `--http`로 연다.
  - `adapters/openai_tools.json` — 도구 13개의 OpenAI tools JSON. 이름은 `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`다.
  - `policies/gateway.cedar`, `policies/schema.cedarschema` — Cedar 정책과 스키마.
  - `fixtures/declass/busyfree-bits.v1.json` — 상시 기밀 해제 규칙.
  - `docs/connection-info-draft.md` — 로컬 재현·MCP stdio·컨테이너 확인 방법. 빌더 칸은 비어 있다.
  - `docs/deployment.md` — 배포 전제(인스턴스 1개, SQLite 파일 1개, `run_id`와 nonce).
  - `scripts/repro_10x.sh`, `scripts/replay_audit_root.py`, `scripts/docker_local_check.sh`, `scripts/eval_cedar.py`, `scripts/resign_fixtures.py`, `scripts/mcp_http_smoke.py`, `scripts/judge_setup.py`, `scripts/live_e2e.py`.
- `vape-demo-readonly/`, `BlockFlow-readonly/`, `Baton-readonly/` — 읽기 전용 참고 클론. 수정하거나 배포본으로 쓰지 않는다.
- `qa/`, `review/`, `security/`, `proposal/` — 계획과 별도 작업 폴더. 이 README의 기능 설명 근거로는 쓰지 않았다.

## 더 읽을 문서

- 정본 저장소: https://github.com/Kairose-master/kakao-ai-gateway (비공개)
- [실행 계획](../plan.md) — 설계 원칙, MVP 범위, S1–S3와 S2b, `/demo/run`, 설계 결정(13–18절 포함)
- [용어집](glossary.md)
- [코어 계약](../gateway/docs/contract.md)
- [심사용 연결 정보 초안](../gateway/docs/connection-info-draft.md)
- [심사위원 실행 안내서](../gateway/docs/judge-runbook.md)
- [배포 전제](../gateway/docs/deployment.md)
- [범용 경로](../gateway/docs/live-flow.md)
- [테스트 목록](../gateway/docs/test-inventory.md)
- 라이브 오케스트레이션 계층: https://github.com/Kairose-master/Kairose-LIVE (비공개). 서브모듈 `core/`의 핀은 이 문서를 확인할 때 `65ce075…`였다.
- 기준 아키텍처(개정 완료본): [유니버설 AI 게이트웨이: 공용 메모리 기반 멀티 개인 AI 협업 아키텍처](https://cursor.com/canvas/store-4e1a15f4-480b-49b9-a700-3a7ac74bc593/f2abfbcd-0580-4fcc-9b46-6c3859c1f386)

아직 채울 빈칸:

- TODO(확인 필요): 빌더 엔드포인트와 배포 형식 A/B/C는 2026-12-04 가이드 이후에 적는다.
- TODO(확인 필요): 변경 이력 — 코드 기준으로 작성. 실행 계획의 변경 이력은 `plan.md` 머리말에 있다.

공모전 전용 페이지: https://arena.aifactory.space/bemyagent
