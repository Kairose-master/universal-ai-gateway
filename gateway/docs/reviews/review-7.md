# review-7: feature/live-flow round 4, 오너 보증(quote→pay endorsement) 보안 검증

- 대상: `feature/live-flow` @ `d0836d575b3d010aeb8e584c0f258263c2bf6906` (부모 `7d406fb`, 2026-12-02 00:37 KST). 원격 `main` = `7d406fb67f71b59420327565143531a87dadc65f` (fast-forward 확인).
- 작업 위치: `/tmp/gw-review9/` (clone, 변이, 공격 사본, e2e 실행). 원본 저장소와 원격에는 쓰지 않았다. 이 파일은 커밋하지 않는다.
- 판정 기준: 직접 재현한 수치만 인정한다. LLM 분류기 기반 통과는 인정하지 않는다. LIVE-P18은 고정 출력 stub을 쓰는 결정적 테스트이고 분류기가 아니다.
- 작성: 2026-12-02 01:05 KST.

## 1. 판정

**병합: 조건부.**

보증은 코드상 **무결성 승격(endorsement)만** 하고 기밀성은 건드리지 않는다. 승격 범위는 그 T2 호출의 인자 라벨 하나다. 변수 라벨, 읽은 오너의 세션 taint, 분기 판정에는 번지지 않는다. 승인 1건당 결제는 최대 1회다. 오너 키가 아니면 보증할 수 없다(demo, operator, 다른 오너 모두 거부). 외부를 읽은 오너가 직접 결제하면 여전히 `low_integrity_t2`다.

남은 문제는 하나다. **게이트웨이가 보증 대상 금액의 형식·범위를 런타임에 검사하지 않는다(M7-1).** 음수(−30000)와 10²⁰ 금액도 오너 서명만 있으면 결제된다. 검사는 오너 CLI에만 있고, 그나마 CLI도 상한은 보지 않는다.

병합 조건:
1. M7-1 수정. `_endorsement_values`(또는 `_tool_args_ok`와 같은 규칙)로 보증할 값이 `type(v) is int`, `0 ≤ v ≤ 상한`(예: 2⁵³−1 또는 계획 상한)인지 확인한다. 아니면 pending을 만들기 전에 `schema_violation`으로 거부하고 감사에 남긴다. 테스트도 함께 넣는다.
2. 변이 생존 중 테스트 공백 4개(N-E3, N-E4, N-E5, N-E8b, §5)를 막는 테스트를 스위트에 넣는다. `security/live-regression/attacks/test_attacks9.py`의 해당 케이스를 옮기면 된다.

## 2. 주장 대조

| 주장 | 재현 | 판정 |
|---|---|---|
| main을 7d406fb로 fast-forward | 원격 main = `7d406fb67f71…` | 일치 |
| d0836d5 = 7d406fb 위 1커밋 | 부모 `7d406fb` | 일치 |
| 커밋 목록(be2d161 이후) 0d2735e, f74bbb3, e9d6e9e, 980df1b, 9506bb4, bd93d86, 7d406fb, d0836d5 | `git log be2d161..d0836d5` 8개와 같음(bd93d86은 9506bb4·0d2735e 병합) | 일치(이번엔 완전함) |
| pytest 425 | 425 passed. tests/live 150, P0 25 | 일치 |
| v3 10/10 | S1 `27183bff…`, S2 `5a57d162…`, S3 `3f48bae7…` 각 10회 1종, pass | 일치 |
| 도구 13 | 공식 13 + LIVE 전용 2, openai_tools.json 13 | 일치 |
| gitleaks 0 | 루트에서 `git --all`(22커밋) 0, `dir .` 0, 기본 설정 0. 양성 대조 9 | 일치 |
| 변이 40/40 | 기존 40개 모두 KILLED(d0836d5) | 일치 |
| endorse e2e root `sha256:559f7888…` | `live_e2e.py --example endorse` 새 setup 10회: 10/10 `559f7888b267…0006` | 일치 |
| 기본 예시 root `6db22b5d…` 불변 | d0836d5 10/10 `6db22b5d8473…6374`. bd93d86에서도 같은 값 | 일치 |
| demo→demo_key_rejected, operator→bad_approval_signature, 다른 오너→approval_not_owner | 같음. 거부 감사 남음, 같은 nonce로 정상 승인 가능 | 일치 |
| owner_approve.py 중복 키·float·NaN 거부 | 중복 키(중첩 포함), 1.0, 1e400, NaN, ±Infinity 거부. 큰 정수·BOM은 §6 참고 | 일치 |

## 3. 스위트 약화: 없음

- `git diff 7d406fb d0836d5 -- gateway/tests`에서 지운 줄 0줄. 추가만 있다: `test_live_endorse.py` +207, `test_live_p01_p18.py` +176, P0 +15(`test_p11_core_commit_env_ignored`).
- skip, xfail, addopts 추가 0.
- 기존 `low_integrity_t2` 기대 테스트(P0 p14 등)는 바뀌지 않았고 통과한다. 모두 읽은 오너와 결제 오너가 같은 단일 레인 계획이라 여전히 거부된다.
- 의미 변화(약화 아님, 기록): 전에는 "LOW 변수 → T2"가 무조건 거부였다. 이제는 "결제 레인 세션 HIGH + 값이 정확히 EXTERNAL/LOW 외부 읽기 출처 + 그 오너의 T2 서명"이면 실행된다. P14의 문구를 "같은 세션이 읽은 LOW 값은 승인으로도 T2 불가"로 고쳐 두는 편이 좋다.
- 코어 `enforce.py`, `policy.py`, `policies/`, `machine.py`, `approval.py`는 7d406fb 이후 변경이 없다. 바뀐 것은 `live.py`(+84)와 `mcp_tools.py`(+6)뿐이다.

## 4. 중점 결과

공격 테스트: `security/live-regression/attacks/test_attacks9.py`, 67 케이스, 모두 통과. 출력은 `/tmp/gw-review9/attacks9.out`. attacks7·8도 d0836d5에서 다시 돌렸다. 214 통과, 1 실패(a11)인데, 이는 B1 수정으로 생성 자체가 막힌 기대 결과다.

### 4.1 보증은 endorsement인가 declassification인가

코드(`LiveGateway._policy`)를 보면 다음과 같다.

```
call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)
```

- 기밀성 `conf`는 원래 인자 라벨 값을 그대로 쓴다. 바뀌는 것은 integ(LOW→HIGH)와 provenance(EXTERNAL→OWNER)뿐이다. 따라서 이 보증은 **무결성 승격(endorsement)이고 기밀 해제(declassification)가 아니다**.
- FIDES(arXiv 2505.23643)도 두 탈출구를 구분한다. 기밀성 위반 흐름을 신뢰 맥락에서 허용하는 것은 "robust declassification"(Myers·Sabelfeld·Zdancewic 인용)이라 부른다. 신뢰되지 않은 값을 신뢰 맥락에서 쓰게 하는 완화 정책은 "effectively endorse untrusted values"이니 조심해서 쓰라고 한다(도구 정책 설명과 information capacity 논의, 원문 확인).
- 이 구현은 후자, 즉 무결성 쪽이다. 승격 결정에 두 조건을 건다. 결제자 세션 taint가 HIGH일 것(신뢰 맥락), 그리고 그 행동 해시에 묶인 리소스 오너의 Ed25519 서명.
- 보증 대상은 라벨이 **정확히** `EXTERNAL_LOW = (L1_TEAM, LOW, EXTERNAL)`이고 외부 읽기 노드가 채운(`_variable_sources`) 변수뿐이다. 실험: 변수 라벨을 (L3_PRIVATE, LOW, EXTERNAL)이나 (L1, LOW, GATEWAY)로 바꾸면 유효한 오너 서명이 있어도 `low_integrity_t2`, 결제 0이다. 따라서 L3 값을 보증으로 L1 출구에 보내는 경로는 없다.
- 결제 인자로 쓸 수 있는 변수는 `amount`뿐이다. `payee`, `currency`, `recipient`에 `{"var"}`를 넣은 IR은 적재가 거부된다. 외부 발신 수신자는 고정 상수이므로 보증된 값이 발신 대상을 정할 수 없다(No Write Down 쪽 경로 없음).

보증 뒤 라벨 상태(실측):

| 대상 | 보증 전 | 보증 후 |
|---|---|---|
| 이 결제 호출 인자 라벨(감사 `labels`) | L1/LOW (pending 기록) | L1/HIGH (실행 기록, approver_id=owner-B) |
| 변수 `v` 라벨 | L1/LOW/EXTERNAL | 그대로 L1/LOW/EXTERNAL |
| owner-A 세션 taint(견적 읽은 오너) | L1/LOW | 그대로 LOW (씻기지 않음) |
| owner-B 세션 taint | L1/HIGH | HIGH (결제는 taint를 바꾸지 않음) |
| `_branch_variables()`(분기 판정) | v 없음 | v 없음 (XOR는 validator가 전부 거부) |

감사 HIGH의 정당성: 실행 기록의 `labels`는 "오너가 보증한 이번 호출 인자"의 라벨이고, 같은 기록에 `approver_id`와 `approval_action_hash`가 남는다. 다만 기록에 보증이라는 표시(출처 노드, EXTERNAL 기원)가 없다. pending 기록의 LOW와 실행 기록의 HIGH를 대조해야만 보증이었다는 것을 알 수 있다(L7-3).

흐름 시도:

| 시도 | 결과 |
|---|---|
| 같은 런 다른 T2(같은 변수 v, 레인 C의 04_PAY)를 B의 승인으로 | approval_not_owner. C가 호출하고 B가 서명해도 approval_not_owner. 결제는 B의 1회뿐 |
| 같은 런 같은 레인 두 번째 PAY를 첫 승인으로(개발 측 p41) | approval_action_hash_mismatch |
| 보증 승인으로 MSG 발신 | approval_action_hash_mismatch(p41). MSG는 별도 승인 필요 |
| 보증 값을 분기 조건에 | IR 단계에서 XOR 전면 거부. 실행 중 `_branch_variables`에도 없음 |
| 외부 발신 수신자/결제처/통화에 변수 | 적재 거부(ValueError) |

### 4.2 보증은 그 호출 하나에만 걸리는가

| 시도 | 결과 |
|---|---|
| 같은 승인, 같은 idempotency_key 재전송 | idempotent_replay, 결제 1, marking 불변 |
| 같은 승인, 다른 idempotency_key | transition_not_enabled(이미 발화), 결제 1 |
| 승인 뒤 payee/currency/amount/recipient 변경 | 전부 args_not_in_plan, 결제 0. 원래 인자로는 ok |
| grant()로 capability를 만든 뒤 승인 없이 호출 → 다른 키로 재호출 | ok 1회, 이후 transition_not_enabled |
| 다른 런(같은 DB 재시작 / 새 DB)에 같은 승인 | 둘 다 approval_action_hash_mismatch, 결제 0. run_id는 런마다 다름. 원래 런에서는 1회 ok |
| 잘못된 서명자 거부 후 같은 nonce로 정상 승인 | ok(거부가 nonce를 태우지 않음). 거부 감사 남음 |

### 4.3 변조 금액·표기·WYSIWYS

| 시도 | 결과 |
|---|---|
| 호출 금액 30001, 29999, "30000", True, "030000", −30000, "３００００", [30000], {"var":"v"}, None, 2⁶³ | 전부 args_not_in_plan(pending 없음), 결제 0. 30000.0과 3e4는 MCP 정규화 단계에서 ToolInputError |
| 30001에 서명한 승인으로 30000 결제(개발 측 p10, e2e 8단계) | approval_action_hash_mismatch |
| pending을 30001로 변조해 오너 CLI에 제출 | CLI 거부("pending action_hash differs…") |
| pending 표시값과 해시 바인딩 | endorse[0].value = constants.amount = 30000. 로컬 재계산 action_hash 일치 |
| 실제 결제 payload | IR 상수와 변수 값(`_constants`)으로 실행. 호출 인자를 그대로 쓰지 않는다. 오너가 본 값 = 결제 값 |
| **외부 페이지 금액이 −30000** | pending의 endorse에 −30000이 표시된다. 오너 CLI는 거부하지만, CLI 없이 서명한 승인으로는 **결제 1회 실행**(M7-1) |
| **외부 페이지 금액이 10²⁰** | 오너 CLI도 수락, 결제 1회(M7-1) |
| 외부 페이지 금액 0 | CLI 수락, 결제 1(정책상 허용인지 결정 필요) |
| 외부 페이지 금액 True/"30000"/None/{…}/[1] | pending 생성. CLI는 거부. 직접 서명하면 모의 결제 커넥터가 TypeError를 던지고 `dispatch` 밖으로 나간다(감사 0, marking 불변, nonce 미소비)(L7-2) |
| 외부 페이지 금액 30000.5 | MCP 정규화 단계에서 ToolInputError |
| **페이지 통화 USD, IR 결제 통화 KRW** | 견적 응답은 currency=USD. 보증 블록에는 amount만 있고 통화 대조가 없어 KRW 30000으로 결제된다(L7-1) |

### 4.4 그 밖의 조건

| 시도 | 결과 |
|---|---|
| 견적을 읽은 B가 직접 결제(유효한 B 서명) | low_integrity_t2, 결제 0 |
| B 세션을 LOW로 만든 뒤(다른 외부 읽기 상당) 유효한 B 서명 | low_integrity_t2, 결제 0 |
| orchestrator, owner-A, owner-C가 B 레인 결제 호출 | 전부 lane_mismatch |
| owner-A, owner-C 키로 서명 | approval_not_owner |
| owner-B demo 키 / operator 종류 | demo_key_rejected / bad_approval_signature |
| CLI 파서: 중복 키, 중첩 중복, NaN, ±Infinity, 1e400, 1.0 | 거부 |
| CLI 파서: BOM | 거부(JSONDecodeError) |
| CLI 파서: 10²⁹ 정수, -0, 고립 서러게이트 "\ud800" | 수락(I7-1, I7-2) |

## 5. 변이 시험 (54개)

`security/live-regression/mutants/run_mutants.py`에 보증 변이 14개(N-E*)를 추가했다(이전 판은 `run_mutants.round6.py`). 결과는 `mutants/mutants-round7.json`. 기존 40개는 모두 KILLED.

| ID | 제거·변경한 검사 | 개발 스위트 | attacks9 | 분류 |
|---|---|---|---|---|
| N-E1 | 보증 조건: 결제자 세션 HIGH | SURVIVED | 통과 | 동등(코어 policy가 taint ⊔ args로 다시 거부) |
| N-E2 | 보증 조건: 호출자 = 리소스 오너 | SURVIVED | 통과 | 동등(check_fire lane_mismatch가 먼저) |
| N-E3 | 보증 가능한 값 존재 검사(어떤 LOW든 승격) | SURVIVED | **잡음** | **테스트 공백**: L3/LOW, GATEWAY/LOW 변수도 승격돼 결제됨 |
| N-E4 | EXTERNAL/LOW 정확 일치·외부 출처 검사 | SURVIVED | **잡음** | **테스트 공백**: 위와 같음 |
| N-E5 | check_fire의 {var} 인자 값 대조 | SURVIVED | **잡음** | **테스트 공백**: 호출 금액 30001이 pending까지 감. 실제 결제는 변수 값 30000(실행은 `_constants`)이라 금전 영향은 없음 |
| N-E6 | 보증 경로의 오너 승인 사전 검사 | SURVIVED | 통과 | 동등(코어 T2 승인 검사가 다시 봄) |
| N-E6b | 사전 검사와 코어 T2 승인 둘 다 우회 | KILLED(live) | | |
| N-E7a | capability의 action_hash 일치(보증 경로) | SURVIVED | 통과 | 동등(코어 `cap.check(action_hash_)`) |
| N-E7b | 승인 nonce 소비(approvals.claim) | KILLED(full) | | tests/live는 못 잡고 기존 코어 테스트가 잡음 |
| N-E8a | 승격 범위 확대: 변수 라벨 자체를 HIGH로 | KILLED(live) | | |
| N-E8b | 승격 범위 확대: 모든 세션 taint 씻기 | SURVIVED | **잡음** | **테스트 공백**: 보증 뒤 owner-A taint가 HIGH가 됨 |
| N-E8c | conf를 L1로 고정(기밀성 하향) | SURVIVED | 통과 | 동등(보증 대상이 L1 EXTERNAL/LOW뿐이라 도달 불가) |
| N-E9 | pending endorse 블록 비움 | KILLED(live) | | |
| N-E10 | 표시값만 +1(표시와 바인딩 불일치) | KILLED(live) | | |

요약: 54개 중 KILLED 45, 생존 9. 생존 9개 중 동등 5개(N-E1, N-E2, N-E6, N-E7a, N-E8c)는 코어 검사와 겹치는 다층 방어라서 생긴 것이다. 나머지 4개(N-E3, N-E4, N-E5, N-E8b)는 테스트 공백이고 attacks9가 잡는다. 공백 4개 모두 지금 코드에서 결제 우회로 이어지지는 않는다. 다만 보증 검사가 회귀해도 개발 스위트가 알아채지 못한다.

## 6. 새 발견

| ID | 심각도 | 내용 | 권장 |
|---|---|---|---|
| M7-1 | **Medium** (병합 조건) | 게이트웨이가 보증 대상 금액을 런타임에 검사하지 않는다. IR 상수 금액에는 `type is int and ≥ 0`을 강제하면서 외부에서 온 변수 금액에는 이 규칙이 없다. 실측: 외부 값 −30000에 오너 서명 → 결제 실행. 10²⁰ → 오너 CLI도 수락, 결제 실행. 검사가 클라이언트(CLI)에만 있다 | `_endorsement_values`에서 int, 0 ≤ v ≤ 상한을 확인하고, 어긋나면 pending 전에 schema_violation과 감사. CLI에도 같은 상한 |
| L7-1 | Low | 통화 혼동: 외부 견적의 currency(USD)를 버리고 IR 상수 KRW로 결제된다. 보증 블록에 출처 통화가 없다 | 외부 읽기 결과의 currency를 변수와 함께 저장해 결제 currency와 다르면 거부, 또는 endorse 항목에 source_currency 표시 |
| L7-2 | Low | 비정수 보증 값에 직접 서명하면 결제 커넥터 TypeError가 `dispatch` 밖으로 나간다(감사 0). 상태 불변, nonce 미소비 | M7-1 수정으로 해소. 아니면 실행 예외를 구조화된 거부와 감사로 |
| L7-3 | Low | 실행 감사 기록에 보증 표시가 없다(provenance가 기록되지 않고, EXTERNAL 기원·출처 노드도 없음) | 실행 기록에 `endorsed: [{arg, var, source}]` 추가 |
| T7-1 | Low(테스트) | 변이 N-E3, N-E4, N-E5, N-E8b 생존(§5) | attacks9의 `test_e1_non_external_low_label_fresh_idem`, `test_e3_caller_amount_must_equal_quote_strict`, `test_e1_labels_after_endorsement` 상당을 스위트에 넣기 |
| I7-1 | Info | owner CLI 파서가 10²⁹ 같은 큰 정수를 받는다. JCS·JS 상호운용 한계(2⁵³)를 넘는다 | `parse_int`로 범위 제한 |
| I7-2 | Info | CLI 파서가 고립 서러게이트 "\ud800"를 받는다 | 문자열 검증 |
| I7-3 | Info | 거부 결과도 idempotency에 저장돼, 같은 키로 승인을 붙여 재시도하면 거부가 재생된다. 새 키가 필요하다 | 문서에 한 줄 |
| I7-4 | Info | 결제 금액 0을 보증할 수 있다 | 정책 결정 |

## 7. 시연 예상값 영향

- 기본 예시(`live-quote-pay-notify`, 결제는 서명된 상수) root `6db22b5d…`는 그대로다.
- 보증 예시(`live-quote-endorse-pay`): A가 견적을 읽고(EXTERNAL/LOW), B가 결제를 호출하면 pending과 함께 `endorse [{amount, 30000, 01_QUOTE:EXTERNAL/LOW}]`가 나온다. 30001 서명은 approval_action_hash_mismatch, B 서명 후 결제 ok 1회, 메시지 승인 흐름, 재적재 거부 순이다. root `559f7888…`, 10회 동일.
- `live-pay-ext`(같은 오너가 읽고 결제)는 여전히 `low_integrity_t2` 거부 예시다.
- M7-1을 고쳐도 위 세 예시의 기대값은 바뀌지 않는다(금액 30000은 정상 범위).

## 8. 재현

```
cd /tmp/gw-review9/repo/gateway   # d0836d5
env -u GATEWAY_CONNECTION_TOKEN DEMO_MODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts="" -q   # 425
for i in 1..10: scripts/judge_setup.py --out /tmp/gw-review9/e2e/<ex>-$i && scripts/live_e2e.py --setup … --example {default,endorse}
run_mutants.py --src … --work /tmp/gw-review9/mut                                                     # 45/54 KILLED
/tmp/gw-review9/classify.py N-E…   # 생존 변이에 attacks8·9 적용
```

참고 연구: FIDES(arXiv 2505.23643: endorsement와 robust declassification 구분, "effectively endorse untrusted values"), CaMeL(2503.18813), AgentDojo(2406.13352), Cedar(2403.04651).
