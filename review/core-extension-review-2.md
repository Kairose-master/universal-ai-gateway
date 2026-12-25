# 코어 확장 리뷰 2 (병합 가부)

**병합 가능.** 기능 브랜치 `feature/live-flow` head는 공식 S1~S3 v3 `audit_root`·판정·HTTP 본문을 base와 바이트 단위로 유지하고, 1차 리뷰 H-1·M-1~M-4 수정 주장은 코드·실측으로 확인되며, 새로 발견된 치명·높음은 없다. 낮음 3건은 테스트 범위·운영 주의이며 병합을 막지 않는다.

## 기준

| 항목 | SHA / 시각 (Asia/Seoul) |
| --- | --- |
| 저장소 | `Kairose-master/kakao-ai-gateway` (비공개), 브랜치 `feature/live-flow` |
| base main | `9ff2b6edb20552c7fb2e21bb3f3b9f059d8b9603` (2026-12-01 23:27:44 KST) — 테스트 정리, `docs/test-inventory.md` |
| head | `4ee15c4e58f49363f0d40c7fa94026d3566dd60c` (2026-12-01 23:41:04 KST) — 보안 수정·계획 요약 화면 |
| 커밋 1 | `bcfff59be4c7820af1d3832b1448192d449e576f` (작성 23:14:37, 커밋 23:29:23 KST) — LIVE-P13 v3 루트 고정. 추가: `gateway/tests/live/__init__.py`, `test_official_roots.py` |
| 커밋 2 | `cf47298b52b30324ee954288ad037af3af02ef42` (작성 23:29:08, 커밋 23:29:23 KST) — 범용 경로. 서버·도구·`LiveGateway`·문서·테스트 |
| 커밋 3 | `4ee15c4e58f49363f0d40c7fa94026d3566dd60c` — 봉투·검증 강화, `live_summary_view`, 회귀 `test_live_review2.py` |
| 설계 문서 | `gateway/docs/live-flow.md` (head) |
| 스냅샷 | `/tmp/review-liveflow-base`, `/tmp/review-liveflow-head` (중간본 `bcfff59`·`cf47298`도 같은 접두 아래) |

획득: 커넥터 `get_commit`/`get_repository_tree`/`get_file_contents`(읽기만). 로컬 작업 트리에는 해당 오브젝트가 없어 `git archive`는 쓰지 않았다. 전체 트리 재현은 읽기 전용 `gh api .../tarball/<sha>`로 받아 풀었고, tar 최상위 디렉터리 이름이 위 전체 SHA와 같다. 커넥터 stats의 변경 파일 목록과 트리 해시 대조는 일치한다. 코드 수정·commit·push·머지·GitHub 코멘트/리뷰 제출·외부 발신 없음. 작업 트리 checkout 없음.

base→head에서 삭제된 파일은 없다. 런타임 공식 경로 파일 중 내용이 바뀐 것은 `enforce.py`(훅 기본 구현 추출), `types.py`(ReasonCode 5개 추가), `persist.py`(`used_plan_nonces` 표), `mcp_server.py`/`mcp_tools.py`/`openai_names.py`, `docs/contract.md`, `tests/test_openai_names.py`이다. `AUDIT_FIELDS`는 불변. `.gitleaks.toml`은 base와 바이트 동일(예외 확대 없음).

## 실측 요약

환경: `env -i`, 합성 `GATEWAY_CONNECTION_TOKEN`만 `/tmp`에 생성, 저장소 밖 비밀 디렉터리 미사용. pytest·측정 모두 `PYTHONPATH`로 해당 스냅샷의 `gateway/`를 가리키고, HTTP 서버는 기동 시 `gateway.enforce.__file__`이 각각 base/head 스냅샷임을 로그로 확인했다.

| 항목 | 결과 |
| --- | --- |
| pytest head | **363 passed** (12.78s). 수집 363. 주장과 같음. |
| pytest base | **275 passed** (12.47s). 수집 275. base 테스트 ID 중 head에서 사라진 것 **0**. head에 88개 추가. |
| 프로세스 내 `demo.run` seed 42, S1~S3 각 10회 (head·base 모두) | v3 루트와 동일, 판정=`CONTRACT_VERDICTS`, 스텝 (7,1)/(2,0)/(1,2), `verify_chain` = 루트, `pass=true`, 시나리오마다 루트·판정 1종. |
| HTTP `POST /demo/run` 본문 sha256 (각 시나리오 2회, 캐시 포함) | base와 head가 **바이트 단위로 동일**. 재요청 본문도 동일. 루트는 v3. S1 `300fb292…56cc` (7358B), S2 `7d308989…0123` (4611B), S3 `df6d0343…a682` (6174B). |
| 공식 도구 목록 (head `prepare_gateway("S1")`) | **13개**, `gw.plan.prepare`/`gw.plan.load` 없음. `TOOL_SPECS`는 15개(LIVE 전용 2개 포함). |
| gitleaks `--no-git` (각 트리, `gateway/.gitleaks.toml`) | **0건**. 설정 파일 base와 동일. |

v3 기준값(실측과 일치):

- S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`
- S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`
- S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`

LIVE-P13(`tests/live/test_official_roots.py`)은 이 상수를 `response["audit_root"]`·판정·스텝 수와 비교한다. 시나리오당 3회(10회는 아님, `verify_chain` 단언은 없음). 이 파일은 bcfff59 이후 4ee15c4까지 **바이트 불변**.

## GATEWAY_SCENARIO 기동 실측 (head `gateway_from_env`)

공식 경로로 열린 경우 감사 레코드의 `scenario_id`는 **정규화된** 공식 ID이다(`s1`·` S1 `·`S1\n` 모두 감사·`Gateway.scenario_id`가 `S1`). 적재된 공식 IR은 `S1_meeting_wd.v1` 등 픽스처(이 브랜치가 이름을 바꾼 것은 아님).

| 입력 | 경로 | 결과 |
| --- | --- | --- |
| (미설정), `""` | `prepare_gateway` | `Gateway`, `scenario_id=S1`, 공식 계획 적재, 감사 id=`S1` |
| `s1`, ` S1 `, `S1\n`, `S1` | `prepare_gateway` | 위와 같음 (`S1`) |
| `S2`, `S3` | `prepare_gateway` | 각각 공식 픽스처, 감사 id 정규화값 |
| `LIVE` (정확 일치만) | `prepare_unbound_gateway` | `LiveGateway`, 계획 없음, 감사 0건 |
| `live`, `Live`, `LIVE `, `ＬＩＶＥ`(전각), `S4`, `S1_custom` | 기동 거부 | `ValueError: scenario must be one of ['S1', 'S2', 'S3']` |

구현: `adapters/mcp_server.py:140-151`. `raw == "LIVE"`일 때만 언바인드. 그 외는 `normalize_scenario_id`(strip + ASCII 대문자) 후 `prepare_gateway(scenario or "S1")`. `prepare_unbound_gateway`(121–137행)는 정규화 결과가 `OFFICIAL_SCENARIOS`이거나 `^[A-Z][A-Z0-9]{1,15}$`가 아니면 `ValueError`.

## 1차 리뷰 항목 처리표

| 1차 | 주장 | 판정 | 근거 |
| --- | --- | --- | --- |
| H-1 | `GATEWAY_SCENARIO`가 정확 `LIVE`일 때만 범용, 공식 id는 정규화 후 `prepare_gateway`, 그 외 기동 거부 | **해결** | `gateway_from_env` 위 표. 공식 빈 게이트웨이에 커스텀 `S1_…`를 올리는 분기는 기동 경로에 없음. `prepare_unbound_gateway("S1")` 등도 거부(P26). |
| M-1 | 공식 도구 목록에서 live 도구 숨김, 감사 전 거부, 공식 13개 유지 | **해결** | `_tools`가 `LiveGateway`가 아니면 `LIVE_ONLY_TOOLS` 제외(`mcp_server.py:153-157`). 공식 `dispatch`는 `_require_live`에서 `ToolInputError`(감사 전). 실측 13개. P28. |
| M-2 | 공식 id 거부 정규화(공백·대소문자) | **해결** | `normalize_scenario_id`. 실측 `s1`/` S1 `/`S3\n` 등. 전각 `ＬＩＶＥ`는 공식으로 오인되지 않고 기동 거부. |
| M-3 | 봉투가 `run_id`·`nonce`·`not_after`·`core_commit` 바인딩 | **해결** | `LiveGateway._envelopes_bound` / `ENVELOPE_KEYS` 10개 정확 집합. 실측: 잘못된 run_id/core_commit → `plan_envelope_invalid`; nonce 재사용 → `plan_nonce_reused`; 만료 → `plan_expired`. 코어 `verify_signatures`는 변경 없음. |
| M-4 | 레인 A/B/C만, `owner_id == "owner-"+lane` | **해결** | `live_plan.py` `_ROLE_KEYS`, 봉투 검사 195–196행. P31. 직접 측정: `owner-B`로 레인 A 봉투 → `plan_envelope_invalid`. |
| M-5 | (LIVE 저장소 서브모듈 접근성) | **이번 PR 범위 밖** | 제출 저장소 기능 브랜치. 새 문제 없음. |
| L-1 | 오래된 cedar 스펙 루트 | **이번 PR이 그 문서를 게이트 기준으로 쓰지 않음** | 게이트는 `V3_AUDIT_ROOT` / `V3_ROOTS`. |
| L-2 | LIVE gitleaks `core/` allowlist | **해당 없음** | 이 브랜치의 `gateway/.gitleaks.toml`은 base와 동일, 예외 확대 없음. |

## 서명 우회·우회 경로·요약 화면 (실측)

LIVE 경로(`DEMO_MODE=0`, 테스트 전용 키, head `enforce.py` import 확인):

| 케이스 | 결과 | 설치 |
| --- | --- | --- |
| 봉투 없음 | `plan_envelope_invalid` | 아니오 |
| 코어 서명 빈 목록 | `unsigned_plan` | 아니오 |
| 타 키 코어/봉투 서명 | `bad_signature` | 아니오 |
| `not_after` 과거 | `plan_expired` | 아니오 |
| 같은 SQLite nonce 재사용(다른 LiveGateway) | `plan_nonce_reused` | 아니오 |
| 다른 `run_id` / `core_commit` | `plan_envelope_invalid` | 아니오 |
| `owner_id` ≠ `owner-`+lane | `plan_envelope_invalid` | 아니오 |
| 봉투 JSON 키 순서만 변경(같은 JCS) | `ok` (모호성 없음) | 예 |
| nonce를 NFC로 서명 후 NFD로 제출 | `bad_signature` (정규화 우회 없음, fail-closed) | 아니오 |
| `LiveGateway.load_plan` 직접 호출(봉투 우회) | `plan_envelope_invalid` | 아니오 |
| 적재 후 `http.get` / `browser.act` / `socket.connect` | `no_direct_http` / `no_direct_browser` | (실행 없음) |
| T2 `gw.payment.create` 무승인(결제 카운터) | 거부, `payment=0` | — |
| 유효 봉투+코어 서명 | `ok` | 예 |

`not_after`는 `LiveGateway._now()` = `int(time.time())` (`live.py:92-93`)만 쓴다. `Gateway`에는 `_now`가 없다. 공식 `demo.run` / `/demo/run` 경로에서 `time.time` 호출은 없다(head `enforce.py`·`demo.py`·`api.py` 검색). 벽시계는 범용 적재 만료에만 쓰이며 공식 판정·루트에 섞이지 않는다.

자동 재시도 루프는 live 모듈에 없다. nonce는 코어 `load_plan` 거부 후에도 되돌리지 않는다(문서화된 fail-closed).

계획 요약 화면(`live_summary_view.py`): 의미 필드만 표시, 작성자 `name`/`label`은 생략. 사용자 유래 문자열은 `html.escape`로 출력(`process` id, 레인, 도구, 인자 상수, 해시, `run_id`). CSS는 정적. `test_live_summary_view.py`는 `<script>`·`onerror` 등 적대 이름/라벨이 페이지(이스케이프 형태 포함)에 없음을 검사한다. L3 원문·캘린더 제목은 범용 요약에 들어오지 않는다. 수취인·URL 등 **서명된 실행 상수**는 의도적으로 보여 준다.

## P26~P35 ↔ R1~R12 매핑

| R | 요구 | 덮는 테스트 | 공백 |
| --- | --- | --- | --- |
| R1 | S1~S3 seed 42 각 10회, v3 루트, 계약 판정, 스텝, `verify_chain` | **LIVE-P13** `test_live_p13_official_v3_roots_pinned` (상수 비교, 판정·스텝, **3회**). `test_official_audit_root_unchanged` | 테스트는 10회·`verify_chain` 없음. 이번 실측이 10회+체인을 확인. |
| R2 | 도구 등록 전후 공식 루트 | P13이 커밋 1부터 상수를 고정. head HTTP 본문 = base | 전후 자동 비교 테스트는 없고, 상수 단언으로 대체. |
| R3 | 기동 분기·공식 id 정규화 거부 | **P26** (`test_live_p26_*`) | 파라미터에 `Live`/`LIVE `/전각/`S1\n`/`S1_custom`은 없음. 코드 실측은 올바른 거부/정규화. |
| R4 | LIVE에 공식 접두 IR → `policy_mismatch` | **P27** | 없음 |
| R5 | 미서명·타 키·데모 키·봉투 바인딩 | P15, P03, P11, P11c, 이번 프로브 | 테스트가 모든 조합을 나열하진 않음. 핵심 음성은 있음. |
| R6 | 본문 신원 주장 무효 | **P29** | 없음 |
| R7 | 공식 MCP에서 load 숨김·감사 불변, 두 번째 load | **P28** | 없음 |
| R8 | propose만으로 머신 미설치, 미서명 적재 실패 | **P30** | 없음 |
| R9 | 언바인드 적재 후 공식 러너 비호출, 침묵 전이만 | P16 e2e·P32 사전 실행이 간접 포함 | **전용 단언 없음**(낮음 공백). |
| R10 | `AUDIT_FIELDS`·공식 cedar/픽스처 불변 | 파일 diff + 루트 불변으로 간접 | **명시적 해시 테스트 없음**. `AUDIT_FIELDS`는 이번 실측 불변. cedar/픽스처 파일은 이 PR에서 안 바뀜. |
| R11 | pytest 전부, gitleaks 0 | 이번 실행 | CI 기록은 이 리뷰가 대신 확인. |
| R12 | 공식 도구 목록에 load 없음, 13개 | P28, `test_openai_names.py` | 없음. 실측 13개. |

P32~P35는 R 목록 밖의 그래프·인자 계약·적대 입력·노드 키 닫힘이며, 범용 경로 보안을 보강한다.

## 새 항목 (심각도 순)

치명 0, 높음 0, 중간 0, 낮음 3.

**L-A. LIVE-P13은 v3 상수를 실제로 비교하지만, 반복이 3회이고 `verify_chain`이 없다.**

- 위치: `gateway/tests/live/test_official_roots.py:22-36`.
- 근거: `assert roots == {V3_AUDIT_ROOT[scenario]}`는 성립한다. R1의 10회·체인 재계산은 테스트에 없다.
- 수정안(병합 후 가능): 같은 파일에서 10회와 `verify_chain`을 추가. 이번 실측은 이미 통과.

**L-B. P26 기동 파라미터가 리뷰가 요청한 별칭을 다 넣지 않는다.**

- 위치: `tests/live/test_live_review.py:94-118, 227-232`.
- 근거: 테스트는 `None`/`""`/`S1`/` s3 `/`LIVE`/`S4`/`live`/`LIVE2` 등. `Live`, `LIVE `, 전각, `S1\n`, `S1_custom`은 없음. **구현 동작은 이번 표에서 기대로 확인.**
- 수정안: P26 파라미터에 위 값을 보강.

**L-C. `GATEWAY_CORE_COMMIT`가 있으면 계산된 코드 해시 대신 그 문자열이 봉투 바인딩에 쓰인다.**

- 위치: `gateway/live.py:69-74`, 문서 `live-flow.md` 25행.
- 근거: 프로세스 환경 통제권자가 코드를 바꾼 뒤 옛 값을 넣으면 봉투가 새 코드에서도 통과할 수 있다. 공식 경로와 `/demo/run`은 이 값을 쓰지 않는다. 이미 환경을 지배하는 운영자 위협이다.
- 수정안: 운영 문서에 “오버라이드는 재현/핀 전용, 기본은 계산값”을 유지. 필요하면 오버라이드 시 기동 로그에만 남기고 공식 경로 환경과 분리.

참고(결함 아님): `not_after`의 벽시계는 범용 적재에만 쓰이며, 공식 루트 실측·HTTP 본문으로 섞이지 않음을 확인했다. 봉투 키 순서는 JCS로 정규화되어 모호하지 않다.

## 권고

이 브랜치는 main에 합쳐도 공식 v3 재현을 깨뜨리지 않는다. 합친 뒤 L-A·L-B를 테스트 보강으로 넣으면 1차 R1/R3이 테스트만으로도 닫힌다. `prepare_gateway` 본문·공식 픽스처·`AUDIT_FIELDS`·공식 Cedar는 계속 손대지 않는 것이 안전하다.
