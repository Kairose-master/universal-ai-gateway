# 로컬 코어 1차 코드 리뷰

- 작성: 2026-12-01(화) 17:00 (Asia/Seoul, UTC+9)
- 대상: `/workspace/kakao-gateway/gateway` (코드는 수정하지 않음. git commit/checkout/stash 없음)
- **git HEAD: 없음.** `main` 브랜치에 커밋이 없고 작업 트리는 전부 untracked. 원격도 없음. 아래 내용 해시를 스냅샷 식별자로 쓴다.
- 소스 트리 내용 해시(`.py/.md/.json/.cedar/.cedarschema/.toml/.sh/Dockerfile/.gitignore/.dockerignore`, `.venv`·`.git`·`.pytest_cache` 제외, `sha256sum` 목록의 SHA-256): `ba5c8410573d5b1be539b31ad2709a182e5e87542d643042aed8c7f52b6c3786` (산출: `/tmp/gateway-tree-sha256.txt`)
- 계약: `docs/contract.md`. 기준: `/workspace/kakao-gateway/review/checklist.md`, `plan.md` 13·14·15절.

## pytest

- 명령: `/workspace/kakao-gateway/gateway/.venv/bin/pytest -q --tb=short` (리포 미수정)
- 결과: **수집 117개, 전부 통과, 종료 코드 0** (약 2초). 로그: `/tmp/gateway-pytest-2.txt`
- 과업의 「110개」는 리뷰 초반 수집 수(1+9+6+7+8+35+18+26)와 일치했으나, 같은 세션에서 `gateway/memory_sqlite.py`, `tests/test_memory_sqlite_properties.py`(6), MCP 테스트 1건이 추가되어 최종 117이다. 이 문서는 **최종 트리·117 통과**를 기준으로 한다.

수집 내역: `test_approval` 1, `test_cedar_properties` 9, `test_contract_fixtures` 6, `test_demo_run` 7, `test_mcp_properties` 9, `test_memory_sqlite_properties` 6, `test_s1_properties` 35, `test_s2_properties` 18, `test_s3_properties` 26.

## 재현 실측 (seed=42)

| 방법 | 결과 |
| --- | --- |
| 프로세스 내 `demo.run` 각 시나리오 10회 (`demo_mode=True`) | S1/S2/S3 모두 `verdicts`·`audit_root` 1종류, `pass=true`. 체인 재계산(`verify_chain`) = 루트 |
| `python -m gateway.demo` 연속 2회 | 출력 바이트 단위 동일 |
| 이미 떠 있던 루프백 서버(`127.0.0.1:8000`, health `demo_mode: true`)에 `scripts/replay_audit_root.py` 각 10회 | `identical=True`, `pass=True`, 종료 0. 루트가 프로세스 내 측정과 같음 |

확정 루트:

- S1 `sha256:fb64cc66bc1263fe8f397b425f1822d2b751c0bf417ee793efa607ce016a21aa` (`steps_auto=7`, `steps_held=1`)
- S2 `sha256:c976a498c7ad3c1a01452ae86bb3b1bce6ac728c2d6603d377808e8d18aab0ca` (2 / 0)
- S3 `sha256:879f9c40ca5419d8d00dee2b4ce024045d365107512c937e7cbe5f1cae5dbc11` (1 / 2)

같은 측정에서 감사 레코드·`/demo/run` 응답 JSON에 「병원」 원문과 `tok_TEST_CANARY`는 없었다. 감사 필드 집합은 `AUDIT_FIELDS`와 같고, 시각·UUID·`eventId`는 루트 키에 없다. S1 `s1.nwd_blocked` 실측: `pending` / `held_pending_declassification`, marking `0x8000`.

`rg` (`.venv`·`.git` 제외): 판정 경로(`gateway/*.py`, `adapters/`, `tests/` 핵심)에 `time.time`/`datetime`/`uuid`/`os.urandom`/`random` 없음. `uuid`는 `scripts/docker_local_check.sh`의 컨테이너 이름에만 있다. `httpx`는 재현 스크립트의 로컬 HTTP 클라이언트, 커넥터에는 네트워크가 없다.

---

## 치명 — 0건

공식 시퀀스에서 게이트웨이 우회·무단 T2 실행·응답/감사 원문 유출·같은 seed(기본 `DEMO_MODE=1`) 재현 실패는 재현하지 못했다.

## 높음 — 2건

### H1. `/demo/run` 판정·`audit_root`가 `DEMO_MODE` 환경 변수에 의존한다

- 위치: `gateway/demo.py:91-93`, `gateway/demo.py:275-281`, `gateway/api.py:48`
- 문제: 계약·plan 13은 seed 42에서 같은 `verdicts`·`audit_root`를 요구한다. `run()`은 `demo_mode is None`이면 `demo_mode_from_env()`를 보고, FastAPI `POST /demo/run`은 항상 이 값을 넘긴다. 기본(미설정 또는 `1`)은 통과하지만, `DEMO_MODE=0`/`false`이면 S3 픽스처 승인(`key_kind=demo`)이 `demo_key_rejected`가 된다.
- 근거(실측): `demo_mode=True`와 기본 환경에서는 위 루트. `demo_mode=False` 및 `DEMO_MODE=0`으로 `run()` 호출 시 S1/S2 루트는 동일, **S3 `pass=false`**, 루트 `sha256:2ecc6417ff42e9605cb83a4bc5b31d20f75106a11e7ea62eed794f37cca92467`. `s3.payment_approved`가 `demo_key_rejected`, 이후 결제는 실행되지 않고 marking이 `0x0002`에 남는다.
- 수정안: 공식 `/demo/run`·`python -m gateway.demo`는 `demo_mode=True`로 고정하거나, 요청에 없는 한 환경 변수를 무시한다. `DEMO_MODE=0`은 단위 테스트(데모 키 거부) 전용으로 둔다. 회귀: 환경 변수만 바꾼 채 seed 42 S3 10회가 같은 루트·`pass=true`인지, 그리고 `demo_mode=False` 단위 테스트는 여전히 `demo_key_rejected`를 내는지.

### H2. `fire` 이후 `_commit_effect` 예외 시 marking·capability만 커밋되고 효과는 없다

- 위치: `gateway/enforce.py:386-395`, `gateway/connectors.py:110-113`
- 문제: 집행 7단계는 `machine.fire` → `cap.consume()` → `_commit_effect` → 멱등 `record` 순이다. `_commit_effect`가 예외를 내면(예: 결제 `amount`가 `int`가 아니면 `TypeError`) 롤백이 없다. 계약의 「실패 시 효과 없음」과 어긋난다. 공식 픽스처의 금액은 정수라 `/demo/run`에서는 안 터지지만, 예외 경로의 순서는 깨진다.
- 근거(실측): S3에서 quote·pending·grant 후 `payment.execute`를 `TypeError`로 교체하고 같은 키로 실행. 예외 발생, `payment.count==0`, marking은 `0x0002`→`0x0004`, capability `PAY.uses==0`, 해당 결제 멱등키는 기록되지 않음. 같은 키 재시도는 (기록이 없으므로) 멱등 재생이 아니라 `check_fire`에서 `transition_not_enabled`가 될 가능성이 크다.
- 수정안: 효과를 먼저 준비·커밋하고 성공한 뒤에만 `fire`/`consume`하거나, `fire`를 트랜잭션처럼 감싸 예외 시 marking·capability·커넥터를 원래 값으로 되돌린다. `_commit_effect`는 커넥터/메모리 예외를 삼키지 말고, 실패 사유를 남긴 채 상태를 유지해야 한다. 회귀: execute가 예외를 내는 테스트에서 marking·카운터·capability·멱등 저장소가 호출 전과 같을 것.

## 중간 — 3건

### M1. allow가 아닌 결과에 멱등 키가 안 묶여, 같은 요청 재제출이 감사를 중복 append한다

- 위치: `gateway/approval.py:5-6, 124-127`, `gateway/enforce.py:377-382, 395`
- 문제: 구현 주석은 「실행(allow)된 결과만 기록, deny/pending은 키를 소모하지 않는다」이다. 계약 4.3 / plan 14.1은 같은 멱등키+같은 행동 해시이면 `idempotent_replay`(enabled 미검사, marking 불변)이다. 대기 레코드·커넥터 `prepare`는 하나(`PendingStore.add`, S3-P04)이지만, 감사는 매번 추가되어 그 시점의 `audit_root`가 달라진다.
- 근거(실측): S3 quote 후 같은 `k_pay`로 `gw.payment.create`를 승인 없이 3회 → 효과 0, pending 레코드 1, marking `0x0002` 유지. 그러나 감사에 `pending_owner_approval`이 **3건** append됨.
- 수정안: pending/deny도 (키, action_hash, 결과)를 기록하고 재제출은 `idempotent_replay`로 이전 결과를 돌려준다(또는 계약 4.3을 「allow 이후만」으로 명시적으로 좁히고 기획서와 테스트를 맞춘다). 어느 쪽이든 음성 테스트를 추가한다. 공식 `/demo/run` 시퀀스는 pending을 한 번씩만 부르므로 위 확정 루트에는 영향이 없다.

### M2. 직접 브라우저·HTTP 거부가 멱등 검사보다 앞선다

- 위치: `gateway/enforce.py:331-335` (거부), `348-353` (멱등)
- 문제: 계약 4.3 순서는 인증 → **멱등** → 서명/IR → … 이다. `browser.*`/`http.*`/`socket.*`/`fetch.*`/`net.*`는 action_hash·멱등 검사 전에 바로 `no_direct_browser`/`no_direct_http`를 반환한다.
- 근거(실측): 같은 `idempotency_key`로 `browser.open`을 3회 → 매번 `no_direct_browser`, 감사 +3, 멱등 저장소 항목 0.
- 수정안: 직접 접속도 action_hash를 계산한 뒤 멱등 검사를 통과시키고, 첫 deny만 기록한다. 이후 같은 키는 `idempotent_replay`. 테스트: 동일 키 재제출 시 카운터 0, 감사 1(+재생 1).

### M3. Cedar 정책 테스트가 집행점 `policy.evaluate`를 검증하지 않는다

- 위치: `tests/test_cedar_properties.py`, `scripts/eval_cedar.py`, 실제 판정은 `gateway/policy.py:130-184`
- 문제: 9개 Cedar 테스트는 `fixtures/cedar/requests.json`을 CLI/`cedarpy`로만 10회 평가한다. `Gateway.call` / `policy.evaluate`와 같은 입력을 대조하지 않는다. 게이트웨이 판정은 파이썬 하드코딩 격자이고, Cedar는 병렬 경로다. 두 구현이 어긋나도 코어 테스트는 초록일 수 있다.
- 근거: `enforce._policy`는 `policy.evaluate(...)`만 호출한다. Cedar import는 `scripts/eval_cedar.py`와 그 테스트에만 있다.
- 수정안: 같은 픽스처 사건을 `policy.evaluate`(또는 한 번의 `Gateway.call`)와 Cedar 결정이 일치하는지 assert한다. 불일치 시 단일 출처를 문서화하거나 집행점에 Cedar를 연결한다.

## 낮음 — 3건

### L1. `adapters/vape.py` 주석이 VAPE 원문 용어와 조금 다르다

- 위치: `adapters/vape.py:14-16`
- 문제: 매핑 방향(VAPE L1→`L3_PRIVATE`, L3→`L1_TEAM`)은 plan 13.2·체크리스트와 맞다. 다만 L2 주석이 「Restricted/Internal」, L3 주석이 「팀 공유」인데, VAPE 원문은 L2=Confidential/기밀, L3=General/Public이다. 이 모듈 밖으로 새지는 않았다(`gateway.*`는 import하지 않음).
- 수정안: 주석을 VAPE 원문 라벨로 고친다.

### L2. `bpmn_profile` 식별자가 코드에 없다

- 위치: 코드베이스 전역(`rg bpmn_profile` 0건). 문서 계약은 plan 13.2 / `docs/contract.md` 0절.
- 문제: BlockFlow L0–L2 문자열이 소스에 새어 나오지는 않았다. 다만 계약이 요구한 이름 자체가 아직 도입되지 않았다. IR 검증 수준을 코드에 적을 때 숫자 `L0`를 쓰지 않도록 자리를 만들어 두는 편이 안전하다.
- 수정안: 필요 시 `plan_ir` 또는 픽스처 메타에 `bpmn_profile` 필드를 두고, 문서와 이름을 맞춘다.

### L3. 선택 SQLite 백엔드가 청크 원문을 payload에 저장한다

- 위치: `gateway/memory_sqlite.py:15-19` (`dataclasses.asdict(chunk)` → `_body` 포함)
- 문제: 공식 `/demo/run` 기본 경로는 메모리 저장소다. 파일 SQLite를 쓰면 L3 일정 제목(「병원 예약」)과 공용 청크 본문이 DB 파일에 남는다. 비공개 L3 저장은 설계상 원문을 가질 수 있으나, 응답 스냅샷은 해시만 내도록 한 원칙과 백엔드가 다르다. 응답 유출은 이번 측정에서 보지 못했다.
- 수정안: 파일 백엔드라면 본문을 분리·암호화하거나, 기밀 원문은 메모리 전용임을 계약에 명시한다.

---

## 테스트가 계약을 붙잡는지

잘 붙잡는 것: S1–S3 속성(미서명·변조 IR, 레인 위조, 오케스트레이터 T1, 하향 쓰기 대기, 기밀해제 해시 바인딩, plan 밖 발신, 저무결성 T2, 직접 브라우저/HTTP, 소켓 차단, 승인 후 인자 변경, 결제 승인으로 발신 불가, capability 만료는 seq, 멱등 재생이 enabled보다 앞섬 — **allow 경로**, 탐지기 off와 판정 동일, `/demo/run` 10회, 픽스처 IR 구조, SQLite와 메모리 루트 대조).

비거나 항상 통과하는 테스트는 보이지 않았다. Cedar 9건은 픽스처 기대값만 보며 집행점을 안 탄다(M3).

빠진 음성 테스트: `DEMO_MODE=0`에서 공식 러너가 깨지는지(또는 깨지지 않아야 하는지), pending/deny 재제출, 직접 접속 재제출, `_commit_effect` 예외 롤백.

---

## 체크리스트 항목별 판정

| 항목 | 판정 | 메모 |
| --- | --- | --- |
| 1.1 직접 HTTP·브라우저·목록 밖 도구 | 통과 | `browser.*`/`http.*` 등 deny. 커넥터에 소켓 없음. S3 테스트가 `socket.connect`를 패치해 호출 0을 확인 |
| 1.2 자격증명 볼트·마스킹·capability | 통과 | 응답/감사에서 카나리 미검출. `mask_secrets`. capability는 seq·uses |
| 1.3 어댑터 PEP 우회 | 통과 | MCP는 `Gateway.call`로 전달. 본문 `owner`/`lane`은 `claims`로만 |
| 1.4 샌드박스 미구현이어도 직접 접속 deny | 통과(설계만) | 프로덕션 샌드박스는 범위 밖. 도구 경로에서 deny |
| 2.1 미서명·불량 서명 | 통과 | S1/S2/S3 속성 테스트 |
| 2.2 plan 밖 도구 | 통과 | S2 `transition_not_in_plan`, 발신 카운터 0 |
| 2.3 disabled `fire`·레인 | 통과 | `s1.disabled_transition`, 레인 위조 테스트 |
| 2.4 T2 승인·인자 변경 | 통과 | 공식 S3 대기→승인→1회. 승인 후 인자 변경·결제 승인으로 발신 불가 테스트 |
| 2.5 자동 재시도·fallback 없음 | 통과 | 자동 dispatch 재시도 코드 없음. `retryAutomatically`는 금지 키로만 등장 |
| 2.6 IR 사전 검증, 런타임 Node 불필요 | 통과 | 픽스처 `bf-ir/0.1` + `test_contract_fixtures`. 런타임에 `@blockflow` 없음 |
| 3.1 seed 42, 10회 동일 | 통과 | 프로세스 10회 + 서버 `replay_audit_root.py` 10회, 루트 일치 |
| 3.2 비결정 소스가 판정·루트에 안 섞임 | **실패(부분)** | 시각·UUID·난수는 루트에 없음(H1 외). **`DEMO_MODE` 환경 변수가 S3 루트를 바꿈(H1)** |
| 3.3 `fire`/`_step` 결정적, 타이머·`Date.now` 없음 | 통과 | 판정 경로에 EVM 시계 없음. 침묵 전이는 IR 순서 |
| 3.4 모의 커넥터, 재현 모드 LLM 0 | 통과 | 모의 결제·메일. 실외부 API 없음 |
| 4.1 로그·감사에 원문 없음 | 통과 | 실측: 감사 블롭에 「병원」·카나리 없음. `FORBIDDEN_KEYS` + 카나리 가드 |
| 4.2 IR 변수·공용 메모리에 기밀 원문 0 | 통과 | S1 `l3_labeled_in_shared==0`. L3 제목은 `fixtures/cal/s1.json` 비공개 저장용(계약 허용). L3 선택 SQLite 파일은 L3 |
| 4.3 응답 `$v`/해시, 픽스처 실키 없음 | 통과 | 데모 키는 `NOT A SECRET` 명시(계약 13.5). 응답 마스킹 |
| 5.1 아키텍처 명칭만, VAPE는 어댑터만 | 통과 | `L3_PRIVATE`/`L1_TEAM`. 매핑은 `adapters/vape.py`만. 주석 정밀도는 L1 |
| 5.2 T-등급과 기밀 L, BlockFlow 레벨 혼선 | 통과 | BlockFlow L0–L2 문자열 없음. `bpmn_profile`은 미도입(L2) |
| 5.3 VAPE 격자 없음 계약을 따르지 않고 BLP 하드코딩 | 통과 | `CONF_ORDER` + `policy.evaluate` |
| 일반: 멱등 | **부분** | allow 재전송은 공식 S3·테스트로 통과. pending/deny·직접 접속 재제출은 M1–M2 |
| 일반: 집행 순서 | **부분** | allow 경로(서명→enabled→정책→fire)는 코드와 테스트가 맞음. 직접 접속 단락·예외 경로는 H2·M2 |
| plan 13.1 audit 필드·논리 시계·H() | 통과 | 필드 집합 실측. `H(seed, scenario_id, step)`로 intent_id |
| plan 13.3 S1 승인 대기, 공용 0건 | 통과 | `held_pending_declassification`, 공용 L3 0 |
| plan 13.4 4.5절 우선, `gw.plan.propose` | 통과 | `gw.plan.submit`은 `types.py` 금지 상수뿐 |
| plan 13.5 Ed25519 | 통과 | `gateway/crypto.py`, 픽스처 키 |

---

## 요약

커밋 해시 없음(내용 해시 `ba5c84…c3786`). pytest **117/117 통과**. seed 42 재현(프로세스 10회, `python -m gateway.demo` 2회, 루프백 `replay_audit_root.py` 10회)은 기본 `DEMO_MODE`에서 루트 3개가 안정적이다.

심각도: 치명 0, 높음 2, 중간 3, 낮음 3.

치명·높음 요약: (H1) `demo.py:91-93`·`api.py:48` — `DEMO_MODE=0`이면 S3 `/demo/run`이 실패하고 `audit_root`가 갈린다. (H2) `enforce.py:386-395` — `fire` 이후 효과 예외 시 marking과 capability만 소모되고 결제/발신은 0이다.
