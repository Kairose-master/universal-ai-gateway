# 심사위원 실행 안내서

이 문서는 심사위원과 새로 온 개발자가 새 클론에서 공식 시나리오와 범용 경로를 확인하도록 쓴다. Python 3.11 이상과 Bash가 필요하다. 설치, 공식 시나리오 30회, LIVE 예시 3종, 승인 화면을 순서대로 확인한다. 설치에는 Python 패키지 다운로드가 필요하다. 결제와 메시지 발신은 모의 커넥터에서 실행한다.

## 1. 설치

저장소 최상위에서 시작한다. 아래 명령은 모두 같은 Bash 터미널에서 실행한다.

```bash
cd gateway
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

전체 테스트는 설치 직후 같은 디렉터리에서 실행한다. r10 기준 602개가 통과한다.

```bash
.venv/bin/python -m pytest
```

## 2. 공식 S1~S3 재현

임시 토큰 표를 만든 뒤 각 시나리오를 seed 42로 새 프로세스에서 10회 실행한다. 스크립트는 임시 작업 사본에 별도 venv를 만들고 전체 응답 JSON의 일치 여부를 확인한다.

```bash
JUDGE_DIR="$(mktemp -d)"
.venv/bin/python scripts/judge_setup.py --out "$JUDGE_DIR"
DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$JUDGE_DIR/tokens.json" bash scripts/repro_10x.sh
```

세 줄 모두 `10/10 identical, pass=true`를 표시하고 마지막 줄은 `REPRO PASS`로 시작한다. 이미 떠 있는 HTTP 서버에 `scripts/replay_audit_root.py`를 보내는 확인은 기동 캐시를 탈 수 있다. 공식 10회 재현은 위의 `scripts/repro_10x.sh`다.

| 시나리오 | v3 `audit_root` | `steps_auto` | `steps_held` |
| --- | --- | ---: | ---: |
| S1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | 7 | 1 |
| S2 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 2 | 0 |
| S3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 1 | 2 |

공식 MCP 도구 목록과 OpenAI 도구 정의의 개수는 각각 13개다. 아래 계약 테스트 2개가 통과한다.

```bash
.venv/bin/python -m pytest \
  tests/live/test_live_review.py::test_live_p28_official_listing_hides_live_tools_and_dispatch_leaves_no_audit \
  tests/test_openai_names.py::test_sec_contract_p02_openai_aliases_round_trip_to_mcp_contract_ids
```

## 3. LIVE 범용 흐름

예시마다 새 설정 디렉터리를 만든다. 스크립트가 로컬 MCP 연결에서 계획 준비, 서명, 적재와 도구 호출을 실행한다.

```bash
for example in default endorse pay-ext; do
  LIVE_DIR="$(mktemp -d)"
  .venv/bin/python scripts/judge_setup.py --out "$LIVE_DIR"
  .venv/bin/python scripts/live_e2e.py --setup "$LIVE_DIR" --example "$example"
done
```

| 예시 | `audit_root` | `flow_audit_root` | 결제 | 발신 |
| --- | --- | --- | ---: | ---: |
| 기본 `default` | `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` | `sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225` | 1 | 1 |
| 보증 `endorse` | `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` | `sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee` | 1 | 1 |
| 거부 `pay-ext` | `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0` | 미출력 | 0 | 0 |

- 기본 흐름에서 A가 견적을 읽고 B가 서명된 계획의 상수 금액으로 결제한다. 결제와 발신은 각각 `pending/pending_owner_approval` 뒤 `allow/ok`가 나온다. 바뀐 수신처는 `deny/args_not_in_plan`으로 거부된다.
- 보증 흐름에서 B는 외부 견적의 30,000 KRW를 확인한다. 30,001원에 대한 승인은 `deny/approval_action_hash_mismatch`로 거부된다. 30,000원 승인으로 결제하고 기본 흐름과 같은 방식으로 발신한다.
- 기본과 보증 스크립트는 성공 응답에서 모의 결제와 발신이 각각 1회인지 확인한다. `flow_audit_root`는 발신까지 완료한 흐름의 감사 루트다. `audit_root`는 같은 적재 봉투를 새 런에서 재사용했을 때의 `deny/plan_envelope_invalid` 응답에 들어 있다.
- 거부 흐름은 외부 견적을 읽은 A가 결제까지 요청한다. A의 세션 무결성이 LOW이므로 `deny/low_integrity_t2`가 나오고 `결제 횟수: 0`을 출력한다. 흐름은 결제 거부에서 끝나므로 발신 호출은 0회다. 마지막 `audit_root`는 결제 거부까지 쌓인 본 흐름의 값이다. 스크립트는 고정 멱등 키를 사용한다.

## 4. 오너 승인 화면

기본 계획 요약과 보증 결제의 승인 대기 화면을 HTML로 렌더한다. 승인 대기 입력은 저장소에 포함된 예시다.

```bash
VIEW_DIR="$(mktemp -d)"
.venv/bin/python -m scripts.render_plan_summary docs/examples/live-quote-pay-notify.json --html "$VIEW_DIR/plan.html"
.venv/bin/python -m scripts.render_plan_summary --pending tests/live/pending-quote.json --html "$VIEW_DIR/approval.html"
printf '%s\n' "$VIEW_DIR"
```

출력된 디렉터리의 `plan.html`과 `approval.html`을 브라우저에서 연다. 승인 화면에서 `30000` `KRW`, 수취인 `mock-merchant-01`, 견적 출처 `01_QUOTE`, 행동 해시 앞자리를 확인한다.

## 5. r10 검증 결과

공유 변이 러너에서 90개 중 88개를 검출했다. 미적용은 0개다. gitleaks는 Git 전체 참조 이력과 작업 디렉터리에서 각각 0건을 검출했다.

| 속성 | r10 확인 결과 |
| --- | --- |
| LIVE-P19 | 제안자 실행 환경 제한, 서명 소켓의 peer UID 검사, 기존 오너 서명 검증을 테스트한다. 운영 UID와 디렉터리 권한 설정은 [배포 안내](deploy.md#live-p19-운영-배포)를 따른다. |
| LIVE-P20 | 모의 커넥터의 카나리가 LIVE 응답·감사·로그·모델 입력에 노출되지 않는지 테스트한다. 감사 필드 자르기 전에 카나리를 마스킹하는지도 확인한다. |
| LIVE-P21 | 등록된 오너의 서명을 검증한 메모리에 OWNER/HIGH를 부여한다. 기타 출처는 EXTERNAL/LOW로 격리하고, 해당 메모리를 읽은 LOW 세션의 T2 호출을 거부하는지 테스트한다. |
| LIVE-P22 | 직접 브라우저·HTTP·소켓 도구 요청을 거부하고, 소켓이 열리지 않는지 테스트한다. |
| LIVE-P23 | CI에서 제출 저장소 origin과 트리 구조를 검사하고 `gateway/` 트리를 고정한다. r10 기준 커밋 `98abf68`의 트리 ID는 `c1fcc2dcc89aba2d4e9c0b5ae8a09a22e42f417a`다. 현재 고정값은 [워크플로](../../.github/workflows/live-p23.yml)에 있다. |

## 자주 나는 오류

| 증상 | 해결 |
| --- | --- |
| `.venv/bin/python` 또는 `scripts/live_e2e.py`를 찾지 못한다 | 저장소의 `gateway/`에서 1단계를 실행한 뒤 같은 디렉터리에서 계속한다. |
| `DEMO_MODE=1 is required` 또는 `GATEWAY_CONNECTION_TOKEN` 오류가 나온다 | 2단계에서 임시 토큰 표를 만든 뒤 두 환경 변수가 붙은 재현 명령 전체를 실행한다. |
| `출력 디렉터리가 비어 있어야 합니다.`가 나온다 | 재실행할 예시에 새 임시 디렉터리를 만들고 설정부터 다시 실행한다. |
| LIVE 도구를 FastAPI 데모에서 찾을 수 없다 | 3단계의 로컬 MCP 실행을 사용한다. FastAPI의 `/demo/run`은 공식 S1~S3 데모를 제공한다. |
| `invalid T2 pending block`이 나온다 | 4단계의 예시 파일을 사용한다. 직접 받은 응답을 렌더할 때는 응답에서 `pending` 객체를 꺼내 저장한다. |
