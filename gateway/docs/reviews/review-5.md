# 보안 리뷰 5차 — 범용 경로 `feature/live-flow`

- 작성: 2026-12-01(화) 23:55 KST, Kakao_보안검증
- 범위: 제출 저장소 `Kairose-master/kakao-ai-gateway` 브랜치 `feature/live-flow`
- 대상 커밋: head `4ee15c4e58f49363f0d40c7fa94026d3566dd60c`
- 비교 기준: `origin/main` = `9ff2b6edb20552c7fb2e21bb3f3b9f059d8b9603`
- 방식:
  - 원격을 `/tmp/gw-review7/repo`에 clone·fetch해서 읽기 전용으로 4ee15c4를 checkout했다.
  - 변이·우회 시도는 사본(`/tmp/gw-review7/mut`, `/tmp/gw-review7/atk`)에서만 했다.
  - git add·commit·push, 병합, 브랜치 조작, 원격 쓰기는 하지 않았다.
  - 운영 비밀 디렉터리와 old-git.tar는 열지 않았다. 연결 토큰은 합성 표만 썼다.
- 재사용 스크립트:
  - 변이: `security/live-regression/mutants/run_mutants.py`
  - 우회 시도: `security/live-regression/attacks/test_attacks7.py`
  - 우회 시도 출력: `/tmp/gw-review7/attacks.out`
  - 변이 결과: `/tmp/gw-review7/mut/mutants.json`

## 결론

**병합 판단: 조건부.** 차단 항목 B1·B2 두 개를 고치면 병합해도 된다.

- P0 검사는 코드에 실제로 들어가 있다. 우회 시도 66건에서 등급 필드 자기지정, 인자 키 변형, 봉투 재사용, 경쟁 조건, 도메인 혼동, 공식 픽스처 적재로 결제·발신이 실행된 경우는 0건이었다.
- 차단 항목은 두 가지다.
  - **B1 (중간)**: 범용 경로가 `DEMO_MODE=1`에서도 기동한다. 이때 `demo-approver` 키로 만든 승인(`key_kind="demo"`)이 오너 승인을 대신해 T2 결제가 실행된다(재현 a11). 설계 문서 `docs/live-flow.md` 22행은 "`DEMO_MODE`=`0`"이라고 적었는데 코드는 이를 강제하지 않는다.
  - **B2 (테스트 공백)**: 봉투 서명 검증을 항상 참으로 바꾼 변이(M11e)와 core_commit 대조를 제거한 변이(M11d)가 `tests/live` 전체에서 살아남는다. 지금 코드는 올바르게 거부한다(a7). 하지만 이 검사가 회귀로 사라져도 아무 테스트도 실패하지 않는다.

## 0. 주장 대조

| 주장 | 확인 결과 | 일치 |
| --- | --- | --- |
| head `4ee15c4` | `origin/feature/live-flow` = `4ee15c4e58f49363f0d40c7fa94026d3566dd60c` (2026-12-01 23:41 KST) | 일치 |
| 부모 main `9ff2b6e` | **head의 직접 부모는 `cf47298b52b30324ee954288ad037af3af02ef42`**다. 브랜치 커밋은 `bcfff59`(23:29) → `cf47298`(23:29) → `4ee15c4`(23:41) 세 개이고, `9ff2b6e`는 분기점(merge-base)이자 현재 main 끝이다. | 표현 차이(분기점으로는 맞음) |
| (참고) main 이동 | main이 `65ce075`(22:51) 이후 8커밋 앞으로 갔다: `371819d` … `9ff2b6e` (23:07–23:27 KST). LIVE 저장소 `core/` 핀(`65ce075`)은 이제 main보다 뒤에 있다. | 기록 |
| pytest 363 통과 | 4ee15c4에서 `363 passed`(합성 토큰 표, DEMO_MODE=1) | 일치 |
| 스위트 19/19 | `tests/live/test_generic_path_p0.py` `19 passed` | 일치 |
| v3 audit_root | `gateway.demo.run` 직접 실행 결과 S1 `sha256:27183bff…9996`, S2 `sha256:5a57d162…4177`, S3 `sha256:3f48bae7…9cc0`, 모두 `pass=True`. plan.md §18 v3 값과 같다. | 일치 |
| gitleaks 0 | `gateway/.gitleaks.toml`로 git 모드 `--all` 스캔(13커밋, main과 feature) 0건. 저장소 루트에서 dir 모드 0건. 양성 대조(`/tmp/gw-review5/samples`, 합성 표본 7개 파일)는 9건 탐지(키 규칙 4개 파일, 토큰 규칙 3개 파일). | 일치 |

참고(낮음): dir 모드를 저장소 **상위** 폴더에서 돌리면 허용 목록 경로 정규식(`^(?:(?:/.*)?/|\./)?…`)이 `repo/` 접두를 받지 못해 16건의 가짜 양성이 나온다. 놓치는 쪽이 아니라 시끄러운 쪽이라 위험하지 않다. 스캔은 저장소 루트에서 돌리면 된다.

## 1. 스위트 약화 여부

내 원본 `security/live-regression/test_generic_path_p0.py`와 통합본 `gateway/tests/live/test_generic_path_p0.py`(4ee15c4)를 비교했다. 결론은 **약화 없음**.

- 단언 삭제·완화 없음. `skip`/`xfail` 없음(`tests/live` 전체 검색).
- 픽스처 IR 4개는 JSON 동등 비교로 모두 같다.
- 바뀐 것:
  - 봉투에 `core_commit` 필드 추가(`gw.core_commit`에서 읽음). 이것은 바인딩 강화다.
  - docstring 두 개에 `LIVE-P11:`·`LIVE-P13:` 접두를 붙였다.
- 어댑터 우회 없음:
  - `_gw()`는 실제 `prepare_unbound_gateway`를 쓴다.
  - `_load()`는 실제 MCP `dispatch(…, "gw.plan.load", …)`를 쓴다. `gw.plan.load`가 TOOL_SPECS에 있다.
  - 이제 예비 경로(`Gateway.load_plan`)로 내려가지 않는다. M00b 변이로 강제로 내려가게 하면 6건이 실패한다.
- 한계: core_commit 값을 게이트웨이 자신에게서 읽으므로 **core_commit 불일치는 이 스위트가 검사하지 않는다**(M11d 생존, B2).

## 2. 변이 빌드 (27종, 각 변이를 사본에 적용한 뒤 P0 스위트와 `tests/live` 전체 실행)

판정 기준:
- `KILLED(P0)`: P0 스위트에서 FAIL이 1건 이상
- `KILLED(live)`: P0 스위트는 통과하지만 `tests/live`의 다른 테스트가 FAIL
- `SURVIVED`: 둘 다 통과

| ID | 속성 | 변이 | 결과 |
| --- | --- | --- | --- |
| M00a | P00 | 범용 경로가 S1~S3 id를 받아들임 | KILLED(P0) |
| M00b | P00 | MCP 목록에서 `gw.plan.load` 제거 | KILLED(P0) |
| M05a | P05 | validator의 `result` 라벨 키 거부 제거 | KILLED(live) (`test_live_validator`) |
| M05b | P05 | `LiveGateway._external_label`이 IR `result`를 읽음 | **SURVIVED** (동등: validator가 먼저 막음) |
| M05ab | P05 | M05a+M05b | KILLED(P0) |
| M06 | P06 | 커넥터 응답의 provenance/integ를 라벨로 신뢰 | KILLED(P0) |
| M07a | P07 | 호출 인자 키 정확일치(`_extra_fire_check`) 제거 | KILLED(P0) |
| M07b | P07 | validator 도구별 인자 키 계약 제거 | KILLED(live) |
| M08a | P08 | 외부 읽기 노드 url 단일 키 검사 제거 | KILLED(live) |
| M08ab | P08 | M08a+M07b | KILLED(live) |
| M08c | P08 | 브라우저 포트에 호출 인자 url 전달 | **SURVIVED** (동등: H1과 `check_fire` 때문에 호출 url은 항상 서명 상수와 같음) |
| M08d | P08 | `mock://` 접두 검사 제거 | KILLED(live) |
| M14 | P14 | policy.py의 LOW→T2 거부 제거(Cedar는 그대로) | KILLED(P0) (`policy_mismatch`) |
| M17a | P17 | LOW 변수 분기 조건 거부 제거 | KILLED(live) |
| M17ab | P17 | 분기 자체 금지까지 제거 | KILLED(live) |
| M17c | P17 | `_branch_variables`가 LOW 변수도 넘김 | **SURVIVED** (동등: 분기 노드 자체가 금지돼 있음) |
| M03a | P03 | 봉투 summary_hash 대조 제거 | KILLED(P0) |
| M03b | P03 | 봉투가 없으면 코어 load_plan으로 적재 | KILLED(P0) |
| M03c | P03 | 요약에서 인자 값 제외 | KILLED(live) |
| M03d | P03 | 요약에서 tool/risk_tier 제외 | KILLED(P0) |
| M11a | P11 | run_id 대조 제거 | KILLED(P0) |
| M11b | P11 | not_after 검사 제거(두 곳) | KILLED(P0) |
| M11c | P11 | nonce 소비 검사 제거 | KILLED(P0) |
| M11d | P11 | core_commit 대조 제거 | **SURVIVED** (실제 공백) |
| M11e | P11 | 봉투 서명 검증 항상 참 | **SURVIVED** (실제 공백) |
| M12 | P12 | domain 대조 제거 | KILLED(P0) |
| M15 | P15 | 코어 계획 서명 없음 허용 | KILLED(P0) |

### 생존 변이: 원인과 추가할 테스트

- **M11e (B2, 꼭 추가)**: P0 스위트의 봉투 거부 테스트는 모두 봉투 *내용*을 바꾼다. 내용을 그대로 두고 *서명만* 틀린 경우가 없다. 추가할 테스트는 a7에서 확인한 세 가지다. 셋 다 `bad_signature`·미설치여야 한다.
  1. `signature_hex` 변조
  2. 다른 키로 서명하고 그 공개키를 기재
  3. 등록 공개키를 기재하고 다른 키로 서명
- **M11d (B2, 꼭 추가)**: `core_commit="sha256:0…0"`인 봉투를 올바른 키로 서명 → `plan_envelope_invalid`·미설치(a7).
- **M05b / M08c / M17c (권장)**: 두 겹 방어 중 한 겹만 지운 동등 변이다. 각 겹을 따로 증명하려면 validator를 거치지 않는 단위 테스트를 둔다.
  - `LiveGateway._external_label(call)`에 `result={"integ":"HIGH","provenance":"OWNER"}` 노드를 직접 넘기면 EXTERNAL/LOW여야 한다.
  - `_browser_url`은 호출 인자 url이 달라도 노드 상수를 돌려줘야 한다.
  - `_branch_variables()`는 LOW 라벨 변수를 빼야 한다.

## 3. 우회 점검 (결정적, `atk` 사본, 66건 실행)

### 등급·신원에 영향 없음 (막힘)

- **P05 별칭**: `result` 안에 `Integ`·`INTEG`·`"integ "`·전각 `ｉｎｔｅｇ`·`provenance`·`labels`·`conf`를 넣으면 전부 `label_in_ir`. 노드 최상위에 `integ`·`provenance`·`labels`·`Integ`를 넣으면 `schema_violation`. `result.variable`을 객체로 바꾸면 `schema_violation`. 모두 미설치.
- **인자 키 정규화**:
  - 호출에서 `URL`, `"url "`, `Url`과 `url` 동시, 영폭 공백 붙인 키, 빈 인자, 앞 공백 url, `MOCK://` → 전부 `args_not_in_plan`. 포트 호출 0회, marking 그대로.
  - IR 쪽 `URL`, 추가 키, 목록 url, `{"var"}` url → `args_not_in_plan`.
  - 중복 JSON 키: MCP 계층에서 dict로 파싱된 뒤 들어온다. 게이트웨이가 계산한 `ir_hash`·`summary_hash`에 묶이므로, 서명기가 다르게 파싱하면 해시가 달라져 거부된다(fail-closed). 정보.
- **LOW 간접 사용**:
  - IR 문법에 연산·복사·문자열 연결이 없다. 변수는 외부 읽기만 만들고, 허용 도구에 T1이 없다. 그래서 파생값·복사·T1 경유는 구조적으로 불가능하다.
  - 금액 변수 없이 상수로 결제해도, 외부 읽기 뒤에는 세션 taint 때문에 `low_integrity_t2`이고 결제는 0회다.
- **'적재 후 실행 시 거부' 결정의 부작용**: LOW 금액으로 PAY를 처음 호출하면 `low_integrity_t2`. 승인 대기 0건, 결제 커넥터 `prepare` 레코드 0건, 커넥터 카운터 그대로, 감사 1건만 늘었다. 승인 요청 화면이 생기지 않는다. 남는 부작용은 그 전에 실행된 T0 외부 읽기(모의)뿐이다.
- **nonce**:
  - 같은 봉투를 다른 DB 파일의 게이트웨이에 넣으면 `plan_envelope_invalid`(run_id 불일치). 그래서 파일 단위 nonce는 run_id 바인딩 위의 보조 방어다.
  - 같은 DB에서 같은 run_id로 재시작한 뒤 같은 봉투를 넣으면 `plan_nonce_reused`.
  - 4개 게이트웨이가 같은 DB·같은 nonce로 동시에 적재(10회 반복): 매 회 정확히 1개만 `ok`.
  - 대소문자만 다른 nonce는 다른 nonce로 취급된다. 단 오너가 새로 서명해야 하므로 우회가 아니다.
- **not_after 형식**: `-1`·`0` → `plan_expired`. float는 JCS 단계에서 거부. 문자열·`True` → `plan_envelope_invalid`. `10**30`은 JCS로 표현할 수 없어 서명 불가.
- **core_commit 불일치**와 **봉투 서명 위조 세 가지** → `plan_envelope_invalid` / `bad_signature`, 미설치.
- **domain 혼동**: T2 승인 payload에 대한 서명을 봉투 서명으로 쓰면 `bad_signature`.
- **요약 해시 범위**: 수신자·금액·결제처·통화·레인·변수 이름을 바꾸면 summary_hash가 바뀐다. `name`·`label`을 바꾸면 바뀌지 않는데, 이는 설계상 의도다(자유 텍스트는 요약에 넣지 않음). 대신 `ir_hash`가 바뀌어 봉투 대조에서 걸린다.
- **공식 픽스처를 범용 경로로 적재**: `s1-meeting`·`s2-document`·`s3-payment` → `transition_not_in_plan`. `s3-payment-ext` → `label_in_ir`. 모두 미설치.
- **orchestrator 토큰**:
  - 아무 서명 없음 → `plan_envelope_invalid`
  - 코어 서명만 → `plan_envelope_invalid`
  - 봉투만 → `unsigned_plan`
  - 오너가 서명한 봉투와 코어 서명이 모두 있으면 `ok`. 오너 서명을 중계하는 것이라 의도된 동작이다.
- **감사**: 거부된 적재 4건이 각각 감사 1건(`gw.plan.load`, 거부 코드)으로 남았고, marking은 그대로였다.

### 발견 (심각도별)

| ID | 심각도 | 내용 | 재현 | 권고 |
| --- | --- | --- | --- | --- |
| R5-1 (B1) | **중간** | `prepare_unbound_gateway`가 `DEMO_MODE=1`에서도 `LiveGateway`를 연다. 이때 범용 계획의 T2 승인을 `key_kind="demo"`(demo-approver 키)로 받아 결제가 실행된다(`grant ok`, 결제 1회). 오너 승인 대신 운영자 키가 쓰이는 셈이고, 설계 문서의 DEMO_MODE=0 전제와 어긋난다. | a11 | `prepare_unbound_gateway`에서 `demo_mode`가 참이면 `ValueError`(또는 LiveGateway가 `key_kind="demo"` 승인을 거부). 이를 고정하는 테스트 추가 |
| R5-2 (B2) | 중간 (테스트) | 봉투 서명 검증과 core_commit 대조가 회귀로 사라져도 테스트가 실패하지 않는다(M11e, M11d). | 변이 표 | 2절 추가 테스트 2건 |
| R5-3 | 낮음 | `not_after` 상한이 없다. `2**63`·`10**20`이 `ok`라서 사실상 만료 없는 봉투를 만들 수 있다. run_id·nonce가 재사용을 막으므로 실해는 작다. 경계값 `now == not_after`는 허용된다(포함 경계). | a6 | `not_after - now ≤ 900초` 같은 상한을 두고 문서에 경계를 명시 |
| R5-4 | 낮음 | 외부 읽기 url은 `mock://` 접두만 본다. `mock://evil.example/x`가 적재되고 포트까지 간다. 모의 포트는 경로를 무시하고, Playwright 포트는 정확한 상수만 받으므로 지금은 네트워크 효과가 없다. | a3 | 실제 커넥터를 붙이기 전에 정확한 허용 목록으로 바꾼다 |
| R5-5 | 낮음 | `variables`·`roles`·`flows`·`process`·IR 최상위에 알 수 없는 키(`integ` 등)를 넣어도 적재된다. 라벨에는 영향이 없다(a1, 결제 0회). 다만 이 값들은 `ir_hash`에는 들어가고 요약에는 보이지 않는다. | a1 | 닫힌 키 목록을 노드 외 요소에도 적용 |
| R5-6 | 낮음 | `GATEWAY_CORE_COMMIT` 환경 변수가 core_commit을 임의 값으로 덮는다. 그러면 봉투의 코어 바인딩이 운영자 설정에 따라 무력화된다. core_commit은 git SHA가 아니라 `gateway/`·`adapters/` *.py와 `policies/`의 내용 해시다(`fixtures/keys`·의존성은 미포함). | a7 | LIVE에서는 덮어쓰기를 금지하거나 기동 로그에 출력. 이름이나 문서에서 "내용 해시"임을 명시 |
| R5-7 | 낮음 | `_live_precheck`의 `ToolInputError` 거부(예: float 인자)는 감사 레코드를 남기지 않는다. 우회 시도가 감사에 남지 않는 경로다. | a13 | 감사 1건을 남기거나 문서에 예외로 명시 |
| R5-8 | 낮음 | nonce를 소비한 뒤 코어 서명이 거부돼도 nonce는 되돌리지 않는다(fail-closed, 문서화됨). 봉투를 중계하는 쪽이 코어 서명을 틀리게 붙여 오너의 봉투를 소진시킬 수 있다. 서비스 방해일 뿐 우회는 아니다. | a12 | nonce 소비 전에 이미 만든 `Machine(plan, bundle).signature_reason`이 OK인지 먼저 확인 |
| 정보 | — | 외부 읽기 뒤에는 같은 오너의 모든 T2가 세션 taint로 거부된다(상수 결제 포함). 안전하지만 견적→결제 흐름은 범용 경로에서 끝까지 실행되지 않는다. 시연 기대값에 반영할 것. | a4 | — |

LLM 분류기에 기댄 판정은 없다. 모든 거부는 validator·봉투·`check_fire`·policy/Cedar의 결정적 코드에서 나온다.

## 4. 병합 조건

1. **B1**: 범용 경로에서 DEMO_MODE=1을 거부하거나, LIVE에서 demo 승인을 거부한다. 테스트로 고정한다.
2. **B2**: P0 스위트에 봉투 서명 위조 3종과 core_commit 불일치 테스트를 추가한다. `run_mutants.py --only M11d,M11e`로 두 변이가 KILLED(P0)인지 확인한다.
3. 재확인: pytest 전체, v3 audit_root 3개, gitleaks(저장소 루트, 양성 대조 포함).

권장 항목(병합 뒤 12/10까지 가능하면): R5-3, R5-4, R5-5, R5-7, R5-8, 동등 변이 3종의 단위 테스트.
