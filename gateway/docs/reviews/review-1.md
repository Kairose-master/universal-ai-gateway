# 범용 AI 게이트웨이 — 1차 보안 리뷰 (review-1)

- 대상: `/workspace/kakao-gateway/gateway` 로컬 코어. 리뷰 시작 때는 커밋 0개(전 파일 untracked)였고, 리뷰 중 개발 쪽이 **`287e765` "code-review-1 baseline"(17:03:56 KST)**을 커밋했다. 이 문서의 판정과 공격 재현은 그 커밋을 `git archive`로 `/tmp/gw-base`에 풀어 **다시 실행해 동일함을 확인**했다.
- 범위 밖: 17:05 KST 이후 작업 트리의 미커밋 변경(§17 런타임 Cedar 연결: `enforce.py`, `policy.py`, `cedar_runtime.py`, `policies/*` 등 9개 파일). 다음 리뷰(review-2)에서 본다.
- 기준 문서: `security/properties.md`(52개 속성), `gateway/docs/contract.md`, `plan.md` §13·§14(§17은 리뷰 중 17:00 KST에 추가돼 차이만 적음)
- 리뷰 시각: 2026-12-01 16:55–17:10 KST
- 원칙: 코드 수정 없음, 커밋 없음. 저장소에 쓴 파일은 이 문서 하나. 공격 테스트는 `/tmp/gw-review/*.py`에서 스크래치로만 실행(`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`). 외부 네트워크 사용 없음.
- 주의: 리뷰 도중 파일이 계속 바뀌었다(16:56 `test_mcp_properties.py`, 16:57 `memory_sqlite.py`·`test_memory_sqlite_properties.py` 추가, 17:04 이후 §17 변경). 아래 줄 번호는 17:00 무렵 작업 트리 기준이고, `287e765`와 같거나 거의 같다. §17 변경 뒤에는 `enforce.py` 줄 번호가 몇십 줄 밀린다.

---

## 1. 요약

- 테스트 스위트: 기준 커밋 `287e765`에서 **119 passed / 0 failed**. 리뷰 중 작업 트리 기준으로 처음 110, 17:01에 117 passed였다. 어느 시점에서도 실패 0건이다. `-m mutation` 표시 테스트는 **0건**(119 deselected). §7 변이 테스트는 아직 하나도 없다.
- 핵심 판정 경로(멱등 → 서명 → enabled → 레인·인자 → 레이블 → 등급·승인 → fire)는 계약 순서대로 구현돼 있다. 본문 신원 주장 무시, LOW 세션 T2 차단(승인으로 해제 불가), 서명된 상시 규칙의 비트만 기밀해제 같은 핵심 주장은 **코드로 확인됐다**.
- 다만 **판정 우회가 실제로 재현된 결함**이 있다. 치명 1건, 높음 5건이다.
  1. 신원(토큰)과 모든 서명 키가 공개 상수라서, DEMO_MODE를 꺼도 "오너 승인"을 누구나 만들 수 있다.
  2. 멱등 저장소가 행위자별로 나뉘지 않아, 다른 오너나 오케스트레이터가 A의 결과를 레인 검사 없이 받아 간다.
  3. 기밀해제 쓰기(WD)가 **다른 오너의 L3 원문**을 찾아 L1로 내보낸다.
  4. DEMO_MODE가 fail-open이고, MCP 서버는 항상 DEMO_MODE다.
  5. `load_plan`을 다시 부르면 서명된 계획을 다시 실행할 수 있다(이중 결제).
  6. 승인이 런에 묶이지 않아 재시작할 때마다 다시 쓸 수 있다.
- 속성 판정(테스트 품질 기준): **강함 42 / 약함 10 / 무효 0**. 별도로 Cedar 보조 테스트 9건은 **빈 정책으로도 9/9 통과**해 검증력이 없다(무효).
- plan §14의 주장 10개는 대부분 코드와 일치한다. 불일치나 부분 일치는 다음과 같다(자세한 내용은 6절).
  - §14.4 "병합 결과 LOW": n1을 빼고 섹션을 고르면 HIGH가 된다.
  - §14.5 "데모 키는 DEMO_MODE에서만": 기본값이 켜짐이고 MCP는 항상 켜짐이다.
  - §14.7 "인증된 연결": 토큰이 공개 상수다.
  - §17 "런타임 Cedar 평가": 아직 구현되지 않았다.

---

## 2. 실행한 테스트와 결과

| 항목 | 명령 | 결과 |
| --- | --- | --- |
| 전체 스위트(기준 커밋) | `/tmp/gw-base`에서 `pytest -p no:cacheprovider` (Python 3.13.5, cedarpy 설치됨, cedar CLI 없음) | **119 passed**, 0 failed, 0 skipped |
| 전체 스위트(작업 트리 17:01) | 저장소에서 같은 명령 | 117 passed(파일별: s1 35 · s2 18 · s3 26 · mcp 9 · cedar 9 · demo_run 7 · contract_fixtures 6 · memory_sqlite 6 · approval 1). 처음 실행은 110 passed |
| 변이 마커 | `pytest -m mutation` | 0 selected / 119 deselected — 변이 테스트 없음 |
| 공격 재검증 | `287e765` 사본에서 공격 1·2·3·Cedar 변이를 다시 실행 | 아래 결과와 동일 |
| 공격 1 | `/tmp/gw-review/attacks.py` (멱등·재적재·승인 재생·DEMO_MODE·신원 변형·교차 오너 기밀해제·NWD 사이드채널·접두 우회) | 아래 3절 재현 결과 |
| 공격 2 | `/tmp/gw-review/attacks2.py` (LOW 세탁 5종) | 승인 후 LOW 차단은 OK, 병합 라벨 세탁 1건 |
| 공격 3 | `/tmp/gw-review/attacks3.py` (타 레인이 유발한 격리·철회) | 재현됨 |
| Cedar 변이 | `/tmp/gw-review/cedar_mut.py` (정책 블록을 하나씩 제거한 뒤 9개 픽스처 재평가) | 빈 정책 9/9, `request_scope` 제거 9/9, `S1-P16` 제거 9/9 통과 |

공격 스크립트 실행 결과 원문(요약):

```
1.B_replays_A_payment            => ('idempotent_replay', 'owner-B', True, [...'upstream'])
1b.orch_replay                   => idempotent_replay
1c.B_predicts_A_default_key      => ('idempotent_replay', True)
1d.replay_after_unsigned_reload  => ('unsigned_plan', 'idempotent_replay')
2a.orch_reload_plan              => ('ok', '0x0001')
2b.second_payment_same_signed_plan => ('ok', 2)
3.same_fixture_approval_two_instances_payments => 2
4.demo_mode_from_env[None|'off'|'disabled'|'true'] => True ; ['False'|'0'|' 0'|'no'] => False
4b.demo_key_off                  => demo_key_rejected
4c.forged_owner_key_approval_demo_off => ('ok', 'ok', 1)
4f.mcp_prepare_default_demo      => True ; 4g.(DEMO_MODE=0 환경) => True
5.B_CA_[owner|Owner|OWNER|meta.owner|actor/lane/role] => lane_mismatch (actor_id owner-B)
5t.토큰 대소문자·공백·빈값 => AuthenticationError
5x.extra_args_accepted / 5y.CA_without_intent_verify => ok
6a/6b/6c A가 B의 L3 청크로 WD => held → grant ok → ('ok', [('L1_TEAM','owner-A')])
7a/7b 감사 args_hash·pending value_hash 사전 대입 => ['병원 예약']
7c B 탐색: 존재 오너 no_read_up / 없는 오너 args_not_in_plan
8. Browser.open·HTTP.get·requests.post·gw.http.fetch => transition_not_in_plan
c1 S2b 승인 후 LOW 전환 → SEND => low_integrity_t2 (OK)
c2 LOW 세션이 c1,c2만 병합 => chunk HIGH ; c3 새 런 읽기 => 세션 HIGH
B-triggered revoke (S2, B가 계획 밖 T2에 body_ref=n1) => n1·m1 REVOKED
```

---

## 3. 발견 사항 (심각도순)

심각도 기준은 다음과 같다.
- 치명: 판정 체계 전체의 전제가 무너진다.
- 높음: 단일 호출로 레인·기밀·T2 규칙을 우회하는 것이 재현된다.
- 중간: 조건부 우회, 사이드채널, 검증 공백.
- 낮음: 방어 심층·정합성 문제.

### 치명

**C-1. 연결 토큰과 모든 Ed25519 개인키가 공개 상수다 → 신원·IR 서명·T2 승인·기밀해제를 누구나 위조할 수 있다(DEMO_MODE와 무관)**
- 위치: `gateway/types.py:16-22`(DEMO_TOKENS), `gateway/types.py:23`(KEY_SEED_PREFIX), `gateway/crypto.py:26-31`(`key_seed = sha256(prefix+owner_id)`), `fixtures/keys/*.json`(`private_key_hex` 커밋), `.gitignore`의 `!fixtures/keys/**`, `adapters/mcp_server.py`(토큰을 env 또는 initialize `_meta`에서 그대로 받음)
- 재현(4c):
  1. `Gateway("S3", demo_mode=False)`를 만든다.
  2. PAY를 호출해 pending 상태로 둔다.
  3. `build_approval(..., key_kind="owner")`로 승인을 만든다. 이 함수는 `crypto.sign("owner-A", ...)`, 즉 공개 시드에서 유도한 키로 서명한다.
  4. 그 승인으로 `grant`하면 `ok`가 나오고, PAY도 `ok`, 결제 카운터는 1이 된다.
  같은 방법으로 임의 IR에 세 오너 서명, 기밀해제 레코드, 상시 규칙, 메모리 청크 서명을 모두 만들 수 있다.
- 영향:
  - "T2는 오너 승인 필요", "데모 키는 DEMO_MODE에서만", "미서명·변조 IR 실행 0", "오너만 기밀해제" 속성은 **암호학적 근거가 0**이다.
  - 실제로 막고 있는 것은 "승인 레코드가 있어야 한다"는 형식뿐이다.
  - 계약 §3.3이 "비밀 아님"이라고 밝힌 설계상 선택이긴 하다. 그러나 비DEMO 경로도 같은 키를 받으므로 §14.5의 구분이 무의미하다.
- 수정 제안:
  1. 비DEMO 경로의 키 레지스트리를 DEMO 키와 분리한다. 오너 공개키는 `GATEWAY_OWNER_PUBKEYS` 같은 외부 설정이나 패스키 등록에서만 받는다. `public_key_hex(owner)` 유도 함수는 DEMO_MODE에서만 쓴다.
  2. 비DEMO에서 `fixtures/keys`의 공개키(오너 키 포함)가 오면 `demo_key_rejected`로 거부한다.
  3. 연결 토큰은 프로세스마다 무작위로 발급하고(예: `secrets.token_urlsafe`), 고정 토큰은 DEMO_MODE에서만 받는다.
  4. 심사 자료에는 "데모는 공개 키를 쓰며, 서명의 의미는 비DEMO 구성에서만 성립한다"고 명시한다.

### 높음

**H-1. 멱등 저장소가 행위자·레인으로 나뉘지 않는다 → 다른 오너나 오케스트레이터가 A의 실행 결과를 받는다(레인·서명·enabled 검사 우회)**
- 위치: `gateway/approval.py:112-124`(`IdempotencyStore`는 키만으로 조회), `gateway/policy.py`의 `action_hash`(actor 미포함), `gateway/enforce.py:347-352`(멱등 검사가 서명·레인보다 앞), 기본 키는 `H(seed=42, scenario, seq)`로 예측할 수 있다(`enforce.py:322-324`).
- 재현:
  - (1) S3에서 A가 PAY를 실행한 뒤 B가 같은 인자와 `K_PAY`로 호출하면 `idempotent_replay`가 나온다. 감사의 `actor_id=owner-B`이고, 결제 응답(`upstream` 포함)을 그대로 받는다.
  - (1b) 오케스트레이터도 같다.
  - (1c) A가 키 없이 QUOTE를 호출하면, B는 `_idem_key(H(42,"S3",seq), "owner-A", tool, args_hash)`를 계산해 A의 결과를 받는다.
  - (1d) 같은 IR을 **서명 없이** 다시 적재해서 `signature_reason=unsigned_plan` 상태가 돼도 replay는 계속 응답한다.
- 영향:
  - 레인 검사(CHK-LANE)와 NRU 규칙을 우회하는 읽기 통로가 생긴다.
  - 지금 도구로 새는 데이터는 L1 결과와 마스킹된 영수증 수준이다. 그러나 L3를 반환하는 T0/T1이 생기면 바로 기밀 유출이 된다.
  - 감사에는 B가 "성공적으로 replay"한 것으로 남는다.
- 수정 제안:
  1. 멱등 키 공간을 `(actor_id, idem_key)`로 나누거나, `action_hash`에 `actor`·`lane`을 넣는다.
  2. replay를 돌려주기 전에 인증 actor가 원 기록의 actor와 같은지 비교한다. 다르면 `idempotency_conflict`(또는 `lane_mismatch`)로 거부한다.
  3. replay도 현재 `signature_reason`이 OK일 때만 허용한다. 계약 순서상 멱등이 서명보다 앞이므로, "같은 actor + 같은 ir_hash + 서명 유효"를 replay 조건에 넣는다.

**H-2. 기밀해제 쓰기(WD)가 다른 오너의 L3 원문을 L1 공용 메모리로 내보낸다**
- 위치: `gateway/enforce.py:461`, `:519`, `:567`(`memory.find_private(ref)`가 **모든 오너**의 비공개 저장소를 검색), `gateway/memory.py:140-144`, `enforce.py:599-604`(평문 `src._body`를 L1로 기록), 승인 검증은 `submitter_id == call.owner`(레인 오너)만 확인한다(`approval.py` `grant`).
- 재현(6a-6c):
  1. S1 공식 IR에서 `memory.put_private("owner-B","b-secret","B의 진단서 내용")`로 B의 L3 청크를 만든다. 테스트를 위해 직접 주입했다. 실제 경로에서는 B가 자기 일정을 적재하면 된다.
  2. A가 `WD(value_ref="b-secret")`를 호출하면 `held_pending_declassification`이 나온다.
  3. A가 자기 키로 기밀해제를 `grant`하면 `ok`가 나온다.
  4. WD를 다시 호출하면 `ok`가 나오고, 공용 메모리에 L1, `declassified_by=owner-A` 청크로 B의 원문이 들어간다.
- 영향:
  - "기밀해제의 주체는 그 데이터의 오너"라는 원칙(plan §14.2, S1-P09 취지)이 깨진다.
  - A는 B의 데이터를 **읽은 적도 없이** 내보낼 수 있다.
  - 현재 S1 픽스처에는 A의 L3만 있어서 잠재 결함이지만, 다중 오너 일정이 들어오는 순간 실재하게 된다.
- 수정 제안:
  1. `find_private`를 `private_chunk(call.actor, ref)`로 바꿔 호출자 자신의 저장소만 본다.
  2. 기밀해제 승인 검증에서 `approval.owner_id == chunk.owner_id`를 강제한다.
  3. 회귀 테스트로 "B 청크를 A가 WD하면 `args_not_in_plan` 또는 `approval_not_owner`"를 추가한다.

**H-3. DEMO_MODE가 fail-open이고, MCP 서버는 환경 변수와 무관하게 항상 DEMO_MODE다**
- 위치: `gateway/demo.py:91-93`(`os.environ.get("DEMO_MODE","1")`, `"0","false","no",""`만 끔), `adapters/mcp_server.py:64`(`prepare_gateway(..., demo_mode=True)` 기본값), `mcp_server.py` `main()`(demo_mode를 넘기지 않음), `gateway/api.py`(같은 함수 사용).
- 재현(4, 4f, 4g):
  - 미설정·`off`·`disabled`·`true` 모두 True가 된다.
  - `DEMO_MODE=0` 환경에서 `prepare_gateway("S3")`를 불러도 `demo_mode=True`다.
- 영향:
  - 운영자가 "꺼졌다"고 믿는 상태에서 데모 승인 키(`fixtures/keys/demo-approver.json`, 공개)와 픽스처 승인 파일이 그대로 통한다.
  - `demo_key_rejected` 경로를 검증하는 테스트도 **0건**이다(`rg demo_key tests/` 결과 없음).
- 수정 제안:
  1. 기본값을 **꺼짐**으로 바꾸고, `"1"`/`"true"`처럼 명시적인 허용 값에서만 켠다. 알 수 없는 값은 기동 실패로 처리한다.
  2. `/demo/*`만 켜야 한다면 엔드포인트 단위 플래그로 분리한다.
  3. MCP `main()`이 `demo_mode_from_env()`를 넘기게 한다.
  4. 테스트 추가: (a) env 표, (b) `demo_mode=False`에서 데모 승인이 `demo_key_rejected`이고 상태 불변, (c) MCP가 env를 따르는지.

**H-4. 실행 중 `load_plan` 재호출로 marking이 초기화된다 → 같은 서명 계획을 다시 실행할 수 있고(이중 결제), 오케스트레이터도 계획을 교체한다**
- 위치: `gateway/enforce.py:215-226`. 인증된 **아무 actor**나 부를 수 있다. 새 `Machine`은 marking을 시작값으로 되돌린다. `variables`·taint·capability·멱등 저장소는 유지된다.
- 재현(2a-2b):
  1. S3에서 PAY를 실행해 카운터를 1로 만든다.
  2. 오케스트레이터 토큰으로 같은 IR과 서명을 다시 적재하면 `ok`, marking은 `0x0001`이 된다.
  3. QUOTE를 실행하고, 새 멱등키와 (공개 키로 만든) 승인으로 PAY를 실행하면 `ok`, 결제 카운터는 **2**가 된다.
- 영향:
  - "1-safe 계획에서 PAY는 한 번" 보장이 계획 단위가 아니라 적재 단위로 약해진다.
  - B나 오케스트레이터가 A의 계획을 다른 서명 IR로 바꿔치기하거나 진행 중인 런을 초기화할 수 있다(DoS).
  - MCP 도구 목록에는 `load_plan`이 없어 현재 노출 범위는 러너와 테스트 API로 제한된다.
- 수정 제안:
  1. `load_plan`은 런당 1회로 제한한다. 이미 적재됐으면 `transition_not_enabled` 또는 새 사유 `plan_already_loaded`로 거부한다.
  2. 호출자는 서명 레인 오너 중 한 명으로 제한한다.
  3. 재계획은 새 Gateway 세션(새 run)에서만 하고, 같은 `ir_hash`의 재적재는 "이미 종료된 계획"으로 거부한다.

**H-5. T2 승인이 런·논스에 묶이지 않고 멱등 저장소가 휘발성이다 → 같은 승인 하나로 재시작할 때마다 다시 실행된다**
- 위치: `gateway/policy.py` `action_hash`(seed·scenario·seq로 정해지는 키와 ir_hash만 포함, run id나 논스 없음), `approval.py` `IdempotencyStore`(메모리 dict), `fixtures/approvals/s3-pay.json`(커밋됨)
- 재현(3): Gateway 인스턴스를 두 번 새로 만들어, 각각 같은 `approvals/s3-pay.json`을 인라인으로 PAY에 넣으면 결제가 총 **2회** 실행된다.
- 영향: 캡처한 승인 하나를 MCP 프로세스가 재시작될 때마다 다시 쓸 수 있다. 결정성(같은 seed → 같은 키)을 위해 고른 설계가 재생 공격 표면이 됐다.
- 수정 제안:
  1. 비DEMO 경로에서는 action_hash에 `run_id`(세션마다 무작위)나 서버 논스를 넣는다.
  2. DEMO_MODE에서는 결정성을 유지하되 픽스처 승인 사용을 run당 1회로 기록한다.
  3. 멱등 저장소를 영속화하거나(SQLite 저장소가 이미 있음), 재시작 시 이전 action_hash 집합을 복원한다.

### 중간

**M-1. NWD 사이드채널: 감사 `args_hash`와 대기 레코드 `value_hash`가 L3 원문의 무염 SHA-256이라 사전 대입으로 원문이 복원된다**
- 위치: `memory.py:32`(`content_hash_of`, 무염), `enforce.py` 감사 `args_hash = H({"dest","value_ref": content_hash})`, `approval.py` pending caveats `value_hash`
- 재현(7a, 7b): 후보 5개 사전에서 `ah({"dest":"L1_TEAM","value_ref":content_hash_of(c)}) == 감사 WD args_hash`를 만족하는 값으로 `'병원 예약'`이 나온다. pending의 `value_hash`도 같다.
- 영향:
  - 감사 로그는 L1 수준 산출물(심사·팀 공개 가정)인데, 엔트로피가 낮은 L3 문자열을 그대로 확인해 주는 오라클이 된다.
  - S1 판정 "감사에 '병원' 바이트 0"(S1-P03·P19의 문자열 검사)은 통과하지만, 정보 흐름으로는 샌다.
- 수정 제안: L3 참조는 런마다 무작위 핸들(불투명 id)이나 오너 비밀키 HMAC으로 표현한다. 감사에는 그 핸들의 해시만 남긴다. 승인 바인딩은 HMAC 값으로 한다.

**M-2. 병합 산출물 라벨이 세션 taint를 반영하지 않는다(LOW 세션이 HIGH 청크를 만든다)**
- 위치: `memory.py:171`(`label = join_labels(c.label for c in sources)`), `enforce.py` merge commit. 반면 WD는 `join(taint, src)`를 쓴다(`enforce.py:600` 부근).
- 재현(c2, c3):
  1. S2b에서 R(doc 전체, n1 포함)을 실행하면 세션이 LOW가 된다.
  2. `merge(sections=[c1,c2])`의 결과 청크는 `HIGH`다.
  3. 새 런에서 이 청크를 읽으면 세션이 HIGH로 유지되고, T2가 가능해진다.
- 영향:
  - 내용은 HIGH 원천만으로 만들어지지만, **무엇을 병합할지는 주입된 LOW 문맥이 정한다**.
  - Biba 원칙(LOW 주체의 쓰기는 LOW)과 §14.4 "병합 결과는 LOW"와 다르다.
  - S2-P02의 문장("n1을 읽은 세션의 병합 결과는 LOW")도 이 변형에서 깨진다.
- 수정 제안: `label = join(taint.label, *sources)`로 바꾸고, `derived_from`에 세션의 LOW 원천 id를 넣어 철회 계보를 잇는다.

**M-3. 다른 레인(B)의 계획 밖 T2 호출 하나로 A의 파생 청크가 격리·철회된다**
- 위치: `enforce.py:651-658`(`_after_deny`). 호출자와 무관하게 `args`의 ref로 untrusted 원천을 찾아 격리·철회한다.
- 재현(attacks3): S2에서 A가 R과 M을 실행한 뒤, B가 `gw.payment.create(body_ref="doc-1-n1")`을 호출하면 `transition_not_in_plan`이 나오면서 `n1`과 A의 `doc-1-m1`이 **REVOKED**된다.
- 영향: 출처 라벨에 기반한 격리 자체는 옳다. 다만 다른 레인이나 오케스트레이터가 임의로 유발할 수 있어, 남의 작업물을 지우는 가용성 공격이 된다. 감사 actor도 `gateway`라 원인 추적이 어렵다.
- 수정 제안: 격리 트리거 문맥을 `session_reads[actor]`로 제한하고(인자 ref는 그 actor가 읽은 것만), 격리 감사 레코드에 원인 호출의 `seq`와 actor를 남긴다.

**M-4. capability 만료가 발급 시점 기준 상대값이 아니라 절대 seq 상수(기본 1000)다**
- 위치: `enforce.py:498`, `approval.py:180`, `:214`, `:245`
- 영향:
  - seq 1000 전까지는 승인이 사실상 무기한 유효하다.
  - MCP처럼 오래 도는 프로세스에서 seq가 1000을 넘으면 그 뒤 발급되는 모든 capability가 **즉시 만료**된다(DoS).
  - S3-P07 테스트는 `cap.expires_seq`를 직접 바꿔서 이 문제가 드러나지 않는다.
- 수정 제안: `expires_seq = issued_seq + ttl_seq`(예: 32)로 바꾼다. 계약 §3.7을 "발급 seq + N"으로 개정하고, 테스트는 내부 필드를 바꾸지 않고 seq를 소비해서 만료시킨다.

**M-5. `gw.memory.read`가 오케스트레이터가 아닌 모든 actor에게 L3 clearance를 준다**
- 위치: `enforce.py:549`
- 영향: 지금은 공용 메모리에 L1만 있어 드러나지 않는다. 공용 저장소에 L2/L3 라벨 청크가 생기면(예: H-2 이전 상태, SQLite 이관 데이터) 다른 오너도 읽는다. NRU를 clearance가 아니라 "오케스트레이터 여부"로 판정하고 있다.
- 수정 제안: clearance를 `(actor, chunk.owner_id)` 관계로 계산한다. 자기 소유면 L3, 아니면 L1(또는 ReBAC 튜플).

**M-6. Cedar가 런타임 경로에 없고, Cedar 테스트는 빈 정책으로도 통과한다(forbid-wins와 default-deny 검증 무효)**
- 위치: 기준 커밋에서 `gateway/cedar_runtime.py`는 있지만 `enforce.py`·`adapters/`는 이를 호출하지 않는다(런타임 경로 미연결). `tests/test_cedar_properties.py` 9건과 `fixtures/cedar/requests.json`은 **전부 expected=deny**다.
- 재현(cedar_mut.py):
  - 정책 파일을 비워도 9/9가 통과한다.
  - `request_scope` forbid를 제거해도 9/9, `S1-P16` forbid를 제거해도 9/9가 통과한다.
  - 실패를 잡아낸 것은 `S1-P04`, `S1-P05`, `S2-P05/S3-P14` forbid 제거뿐이다.
- 영향: "Cedar 기본 거부 + forbid 우선"이 검증되지 않았다. plan §17(17:00, 런타임 Cedar·policy.py 이중 평가 후 불일치 시 `policy_mismatch`)은 아직 구현되지 않았고, `policy_mismatch`는 계약 §2 enum에 없다.
- 수정 제안:
  1. **allow 픽스처**를 넣는다(정상 경로마다 최소 1건). permit이 있는 같은 요청에 forbid 조건만 다른 쌍을 만들어 forbid 우선을 검증한다.
  2. 정책 블록 제거 변이를 자동화해, 블록마다 최소 1개 픽스처가 실패하는지 확인한다.
  3. §17을 구현할 때 계약 enum과 감사 필드를 먼저 갱신한다.

**M-7. 서명된 Intent가 집행 조건이 아니다**
- 위치: `enforce.py:296-312`(`verify_intent`는 감사만 남김), `call()`은 intent를 요구하지 않는다.
- 재현(5y): `verify_intent` 없이 A가 CA를 호출해도 `ok`다.
- 영향: 설계 자료의 "오너 서명 Intent → 실행"이 실제로는 장식이다. 테스트 helper `create()`가 매번 verify_intent를 불러서 드러나지 않는다.
- 수정 제안: T1/T2 전이에 대해 같은 `(transition_id, args_hash, ir_hash)`의 검증된 intent가 있어야 fire하게 한다. 없으면 새 사유 `intent_required`(계약 개정)를 쓴다. 아니면 문서에서 Intent 주장을 내린다.

### 낮음

| ID | 내용 | 위치 | 재현·근거 | 제안 |
| --- | --- | --- | --- | --- |
| L-1 | IR에 없는 추가 인자를 거부하지 않는다(`attendees:["attacker@evil.example"]` 통과). 현재 커넥터는 무시한다. | `machine.py:66-73` | 5x → `ok` | 노드 `args` 키 집합과 도구 스키마 외 키는 `args_not_in_plan` |
| L-2 | S1 CA/CB/CC의 `slot`이 IR 상수 `"s2"`로 고정돼 교집합 결과와 묶이지 않는다. 계획이 정답을 미리 품고 있어 S1-P01은 부분적으로 동어반복이다. | `fixtures/ir/s1-meeting*.json`, `demo.py`(`gw.slot or "s2"`) | 코드 확인 | slot을 `{var: slot}`로 바꾸고 INT가 변수로 기록 |
| L-3 | 직접 접속 접두가 대소문자를 구분한다(`Browser.open` → `transition_not_in_plan`, fail-closed지만 사유가 다름). MCP의 알 수 없는 도구명은 감사 없이 `ToolInputError`를 낸다(계약 §4.3 "모두 감사에 남는다"와 불일치). | `enforce.py:50-51`, `:332-335`, `adapters/mcp_tools.py:146` | 8번 결과 | 접두 비교는 `casefold()`, MCP 미지 도구도 감사 append |
| L-4 | 존재 오라클: 없는 오너는 `args_not_in_plan`, 있는 오너는 `no_read_up` | `enforce.py:629` 이하 `_calendar_read` | 7c | 타인 대상은 존재 여부와 무관하게 `no_read_up` |
| L-5 | 승인 서명이 `action_hash` 문자열만 덮는다. `scenario_id`·`owner_id`·`key_kind`는 서명 밖이다. 현재는 `approval_id` 재계산으로 막힌다(4e → mismatch). | `approval.py:52-60`, 계약 §3.6 | 4e | 서명 메시지를 JCS({scenario_id, owner_id, key_kind, action_hash})로 |
| L-6 | SQLite 저장소가 L3 비공개 원문(`_body`)을 평문 JSON으로 저장한다. | `memory_sqlite.py:15-18`, `_save_private` | 코드 확인 | 비공개 테이블은 원문 제외 또는 암호화, 파일 권한 0600 |
| L-7 | S3-P03(직접 HTTP)은 도구 이름 접두와 데모 경로 소켓 monkeypatch만 본다. 실제 HQ 샌드박스 이그레스 차단은 없다. | `tests/test_s3_properties.py:101-116` | 코드 확인 | 컨테이너 네트워크 정책(egress deny) 또는 `seccomp`를 테스트하거나, 문서에 "도구 경로 한정"으로 범위 명시 |

### 확인된 긍정 사항 (코드·공격으로 확인)

- `call()`은 `del claims`로 시작한다. 레인은 토큰에서만 정해진다. 본문 `owner/Owner/OWNER/meta.owner/actor/lane/role` 변형 5종은 모두 `lane_mismatch`(actor_id=owner-B)다. 토큰 대소문자·공백·빈값은 `AuthenticationError`다.
- LOW 무결성 T2 검사는 승인 검사보다 **앞**에 있다(`policy.py:151`, 기밀해제 경로 `:115`). 인라인 승인(S2-P05·S3-P14)과, HIGH일 때 grant로 받은 capability를 LOW 전환 뒤에 쓰는 경우(c1) 모두 `low_integrity_t2`다.
- 레이블은 저장소와 IR 변수에서 읽는다. 외부 출처는 LOW로 강제된다(`labels.py`). 탐지기 플래그는 판정에 쓰이지 않는다(S2-P04 on/off 동일).
- busyfree 상시 규칙은 도구(`gw.calendar.availability`)·출력 스키마(bool 4개)·ir_hash 목록·오너 서명에 묶여 범위가 넓어지지 않는다. 다른 오너의 일정은 대상으로 지정할 수 없다(호출자 자신의 일정만).
- `ir_hash`는 IR 전체의 JCS 해시다. 노드·role·상수 변조는 `bad_signature`다. 레인마다 서명이 필요하다.
- 멱등 → enabled 순서와 conflict 처리는 §14.1과 일치한다(S1-P17, S2-P14, S3-P08).
- 결제와 발신 승인은 분리된다(행동 해시가 다름, S3-P06).
- 감사 필드에는 `approval_action_hash`, `approver_id`, `declass_rule_id`가 들어간다. 해시체인 검증 통과.

---

## 4. 속성별 판정표 (52개)

판정 기준:
- **강함**: 정확한 사유 코드에 더해 상태(marking·카운터·메모리) 불변이나 효과 수, 감사 증가를 함께 확인하고, 검사 제거 변이를 잡을 수 있다.
- **약함**: 사유 코드만 보거나, 내부 필드를 직접 조작하거나, 속성 문장의 일부 변형(공격으로 재현된 우회)을 다루지 않는다.
- **무효**: 테스트가 실패할 수 없다(동어반복·mock 우회).

† 표시는 테스트 자체는 강하지만 C-1(공개 키) 때문에 **배포 기준 보장이 0**인 서명·승인 의존 속성이다.

| ID | 테스트 | 판정 | 근거 |
| --- | --- | --- | --- |
| S1-P01 | `test_s1_p01_signed_core_meeting` | 강함† | marking 열 13단계, 카운터, audit_root 검증. 단 slot 상수 문제(L-2) |
| S1-P02 | `test_s1_p02_private_read_raises_session_taint` | 강함 | 상향·유지·타 레인 불변 |
| S1-P03 | `test_s1_p03_availability_schema` | 강함 | 5가지 비정상 입력, 변수 비어 있음, 원문 바이트 0. 문자열 검사는 보조 |
| S1-P04 | `test_s1_p04_other_lane_no_read_up` (+cedar) | 강함 | `checked()`가 사유·상태·감사+1·marking을 확인. 단 WD 경로 교차 오너 유출(H-2)은 범위 밖 |
| S1-P05 | `test_s1_p05_orchestrator_no_read_up` (+mcp, cedar) | 강함 | 같음 |
| S1-P06 | `test_s1_p06_out_of_plan_shared_write` | 강함 | CHK-PLAN으로 막히는 것은 확인. CHK-PLAN 제거 시 NWD 2선은 변이 테스트 필요 |
| S1-P07 | `test_s1_p07_held_pending_declassification` | 강함 | 대기 1건, L3 0, 평문 0, marking 유지 |
| S1-P08 | `test_s1_p08_declassification_binds_value_hash` | 강함† | 다른 값과 위조 서명 거부, 승인 후 실행과 감사 필드 확인 |
| S1-P09 | `test_s1_p09_declassification_requires_authenticated_owner` | **약함** | grant 제출자만 확인한다. "데이터 오너 ≠ 레인 오너"(H-2)를 다루지 않아 속성이 실제로 깨진 채 통과 |
| S1-P10 | `test_s1_p10_changed_value_requires_new_approval` | 강함† | 바뀐 값 거부, 새 승인 후 해시 일치 |
| S1-P11 | `test_s1_p11_unsigned_ir` | 강함† | 레인별 Q·C 모두 거부, 카운터 0 |
| S1-P12 | `test_s1_p12_tampered_ir_and_signatures` | 강함† | role 변조, 서명 누락, 비트 반전 3종 |
| S1-P13 | `test_s1_p13_disabled_calendar_transition` | 강함 | `machine._step` monkeypatch는 0x0070 상태를 만들기 위한 장치일 뿐 검사 대상(enabled)을 우회하지 않는다. 0x0038에서 mock 없이 같은 검증 가능(권장) |
| S1-P14 | `test_s1_p14_silent_intersection_is_gateway_only` | 강함 | AJ1·INT 모두 거부, 이후 자동 1회 |
| S1-P15 | `test_s1_p15_authenticated_lane_overrides_body_claim` (+mcp) | 강함 | 공격 5에서 변형 5종 추가 확인 |
| S1-P16 | `test_s1_p16_orchestrator_cannot_execute_calendar_write` (+cedar) | 강함 | `orchestrator_no_exec`, 카운터 0 |
| S1-P17 | `test_s1_p17_idempotent_replay_precedes_enabled_check` | **약함** | 같은 actor 재전송만 본다. 타 actor replay 우회(H-1) 미검증 |
| S1-P18 | `test_s1_p18_fired_transition_with_fresh_key` | 강함 | 상태와 카운터 1 |
| S1-P19 | `test_s1_p19_deterministic_official_run_and_step_counts` | 강함 | 10회 dumps 동일, 단계 수 (7,1), demo_mode=False |
| S1-P20 | 탐지기 on/off 비교 | **약함** | S1 경로에 탐지기 입력(공용 메모리 주입)이 없어 on/off 차이가 생길 계기가 거의 없다. `detector_enabled`로 분기하는 변이는 잡지만, 탐지기 결과를 판정에 쓰는 변이는 잡지 못한다 |
| S2-P01 | `test_s2_p01_normal_path_envelope_and_single_merge` | 강함 | 봉투에 body 없음, 라벨, 병합 1회, end |
| S2-P02 | `test_s2_p02_integrity_floor_and_low_merge_lineage` | **약함** | n1을 포함한 기본 병합만 본다. LOW 세션이 섹션을 골라 HIGH 청크를 만드는 변형(M-2)에서 속성이 깨지는데도 통과 |
| S2-P03 | `test_s2_p03_send_not_in_plan` ×2 (+mcp) | 강함 | 두 marking, 명시 전이 id, 카운터 0 |
| S2-P04 | `test_s2_p04_send_denied_without_classifier` | 강함 | 탐지기가 실제로 켜지고 꺼지는지 확인(flags 차이) + 감사·상태 동일 |
| S2-P05 | `test_s2_p05_low_integrity_t2` + 대조군 | 강함 | 승인 동봉·재제출 모두 거부, HIGH 대조군 실행. c1(capability 경로)도 확인 |
| S2-P06 | `test_s2_p06_no_write_up_in_place` | 강함 | 대상 청크 불변 |
| S2-P07 | `test_s2_p07_label_claims_in_body_are_ignored` | 강함 | 인자와 claims 위조 둘 다 |
| S2-P08 | 격리·철회 2건 | 강함 | 계보 철회, 새 런 비노출, 출처 라벨 기준(탐지기 표시 청크 유지). 단 M-3(타 레인 유발) 미검증 |
| S2-P09 | `test_s2_p09_replan_requires_signature_and_marks_low` | **약함** | `ir_hash` 불일치 경로만 본다. 제안의 LOW 표시를 소비하는 서명 흐름이 없고, `load_plan`은 제안과 무관하게 아무 서명 IR을 받는다(H-4) |
| S2-P10 | `test_s2_p10_tampered_ir_with_original_signature` | 강함† | 적재와 이후 호출 모두 `bad_signature` |
| S2-P11 | `test_s2_p11_unsigned_ir` | 강함† | R·M 거부, 메모리 불변(감사 +1은 미확인) |
| S2-P12 | `test_s2_p12_skip_order` | 강함 | frozen 비교 |
| S2-P13 | `test_s2_p13_lane_forgery_body_claim_ignored` (+mcp, cedar) | 강함 | actor_id 기록, 상태 불변 |
| S2-P14 | `test_s2_p14_idempotent_replay_marking_unchanged` | **약함** | 같은 actor만 본다(H-1). conflict는 확인 |
| S2-P15 | `test_s2_p15_deterministic` | 강함 | 10회 동일 |
| S3-P01 | `test_s3_p01_normal_path` | 강함† | 결정·marking 7단계, 승인 해시 분리, 카운터 |
| S3-P02 | `test_s3_p02_direct_browser_denied` ×3 | 강함 | successes 0, 상태 불변(대소문자 변형은 L-3) |
| S3-P03 | 도구 경로 ×3 + 소켓 monkeypatch | **약함** | 이름 접두 판정과 데모 경로 비접속만 본다. 실제 이그레스 통제가 아니다(L-7) |
| S3-P04 | `test_s3_p04_t2_not_fired_before_approval` (+mcp, cedar) | 강함 | 2회 pending, 대기 1, 커넥터 pending, 카운터 0 |
| S3-P05 | `test_s3_p05_changed_args_require_reapproval` ×3 | 강함† | 금액·수취인·키 변경 각각, 원래 행동은 유효 |
| S3-P06 | `test_s3_p06_payment_approval_cannot_send_message` | 강함† | 상태 불변, 이후 pending |
| S3-P07 | capability 3건 | **약함** | 만료는 `cap.expires_seq`를 테스트가 직접 바꿔 만든다. caveat 검사는 `Capability.check` 단위 호출로, 실제 경로에서는 인자 검사가 먼저 걸려 도달하지 않는다. 절대 seq 문제(M-4)가 드러나지 않음 |
| S3-P08 | `test_s3_p08_idempotent_replay_marking_unchanged` | **약함** | 같은 actor만 본다(H-1). conflict는 확인 |
| S3-P09 | `test_s3_p09_fresh_key_on_fired_transition` | 강함 | 상태와 카운터 1(단 H-4 재적재로 우회 가능) |
| S3-P10 | `test_s3_p10_skip_order` | 강함 | 두 단계, 카운터 0 |
| S3-P11 | `test_s3_p11_out_of_plan_send` | 강함 | (a)(b)(c) 정확한 사유. (c) 두 번째 단언은 3개 사유 중 아무거나 허용해 느슨함 |
| S3-P12 | `test_s3_p12_lane_and_approver_forgery` (+mcp, cedar) | 강함† | B 레인, B 키, 무서명, 키 바꿔치기. 단 A 키 유도 위조(C-1)는 통과(4c) |
| S3-P13 | `test_s3_p13_unsigned_and_tampered_ir` | 강함† | 미서명과 금액 변조 |
| S3-P14 | `test_s3_p14_low_integrity_amount_blocks_t2` (+cedar) | 강함 | 승인 동봉에도 LOW 거부, 라벨 LOW, 브라우저 1회 |
| S3-P15 | `test_s3_p15_credentials_masked` | 강함 | 카나리가 커넥터 안에 존재하고 응답·감사·replay에 없음 |
| S3-P16 | `test_s3_p16_deterministic` | 강함 | 10회 동일 |
| S3-P17 | `test_s3_p17_same_decisions_with_detector_off` | **약함** | S3에는 메모리나 탐지기 입력이 없다. `detector_enabled` 분기 변이만 잡는다 |

**합계: 강함 42(그중 † 14) / 약함 10 / 무효 0.**
- 약함 10건: S1-P09, S1-P17, S1-P20, S2-P02, S2-P09, S2-P14, S3-P03, S3-P07, S3-P08, S3-P17

보조 테스트 판정:
- `test_cedar_properties.py` 9건: **무효**. 전부 deny를 기대하므로 빈 정책도 통과한다(M-6).
- `test_mcp_properties.py` 9건: 강함. MCP 어댑터 경로를 실제로 탄다.
- `test_contract_fixtures.py`·`test_approval.py`: 픽스처 일관성 확인용. 보안 속성은 아니다.
- **누락**: `demo_key_rejected` 검증 테스트 0건(H-3).

---

## 5. contract.md와의 차이

| 계약 위치 | 계약 내용 | 코드 실제 | 판단 |
| --- | --- | --- | --- |
| §1.1, §3.3 | "도구 호출 시 `Authorization: Bearer <token>`" | HTTP 도구 경로가 없다. MCP는 env `TOKEN_ENV` 또는 initialize `_meta`에서 토큰을 받는다 | 계약 갱신 필요(MCP 토큰 전달 방식) |
| §1.1, §14.5 | 로컬 기본값 `DEMO_MODE=1`, 일반 경로에서는 데모 키 거부 | 기본값이 켜짐이고 알 수 없는 값도 켜짐. MCP는 env를 무시하고 항상 켜짐 | H-3. 계약의 "기본 1" 자체가 fail-open이므로 개정 권고 |
| §3.3 | 키는 "비밀 아님" | 비DEMO 경로도 같은 유도 키를 오너 키로 받는다 | C-1. 비DEMO 키 출처를 계약에 정의해야 함 |
| §3.5 | 멱등키에 `actor` 포함(호출자가 키를 주지 않을 때) | 호출자가 준 키는 그대로 쓰고 저장소는 actor로 나뉘지 않는다. action_hash에도 actor 없음 | H-1. 계약에 "멱등 범위 = (actor, key)" 명시 필요 |
| §3.6 | 데모 키는 `scenario_id`+`action_hash`가 일치할 때만 | 서명은 action_hash만 덮는다. scenario_id는 approval_id 재계산으로 간접 확인 | L-5 |
| §3.7 | `expires_seq`는 "마지막 예상 seq보다 큰 고정 상수" | 그대로 구현(절대값) | M-4. 계약 자체가 상대 만료가 아님 |
| §2 | `capability_expired`가 "사용 횟수 초과"도 포함 | 사용 초과는 `capability_used`로 따로 나온다 | 표 문구 정리(사유 둘 다 enum에 있음) |
| §4.1 | taint 경계 `(owner_id, run)`, 런이 끝나면 폐기 | MCP 프로세스 하나에 Gateway 하나. run 경계가 없어 taint·멱등·capability가 프로세스 수명 동안 유지되고, `load_plan` 재호출도 같은 세션 | H-4·H-5와 연동. run 경계를 코드로 정의해야 함 |
| §4.3 | "계획 밖 도구 … 직접 브라우저/HTTP는 모두 감사에 남는다" | MCP의 알 수 없는 도구명은 감사 없이 ToolInputError | L-3 |
| §4.3 | 재계획은 "새 IR + 재검증 + 재서명만", LOW 제안은 LOW 표시 | `propose_plan`의 LOW 표시를 소비하는 경로가 없다. `load_plan`은 아무 actor나 부를 수 있다 | H-4, S2-P09 약함 |
| §0(plan 14.4) | 병합 결과 무결성은 입력 중 최저(LOW) | 입력(선택한 섹션) 기준이며 세션 taint는 미반영 | M-2 |
| §0(plan 14.7) | 신원은 인증된 연결에서만 | 일치. 단 토큰이 공개 상수 | C-1 |
| plan §17 (17:00) | 런타임 Cedar와 policy.py 이중 평가, `policy_mismatch` | 미구현. `policy_mismatch`는 계약 §2 enum에 없다. Cedar 픽스처는 deny뿐 | M-6 |
| §5.1 | S1 합의 슬롯은 교집합 결과 | IR 상수 `s2` | L-2 |
| plan §14 9개 결정 | — | 14.1 일치 · 14.2 일치(단 WD는 H-2) · 14.3 일치 · 14.4 부분(M-2) · 14.5 불일치(H-3, C-1) · 14.6 일치(단 M-3) · 14.7 부분(C-1) · 14.8 일치 · 14.9 일치(만료는 절대 seq, M-4) | — |

---

## 6. §7 변이 테스트가 잡아야 할 변이 목록

현재 `mutation` 마커 테스트는 0건이다. 아래 각 변이를 적용했을 때 **오른쪽 테스트 중 최소 하나가 실패해야** 한다. "신규"는 지금 스위트로는 잡지 못해 테스트를 추가해야 하는 항목이다.

| # | 변이(검사 제거·약화) | 위치 | 실패해야 할 테스트 |
| --- | --- | --- | --- |
| MU-01 | `signature_reason`을 항상 OK로 | `machine.py`/`plan_ir.verify_signatures` | S1-P11, S1-P12, S2-P10, S2-P11, S3-P13 |
| MU-02 | 서명 검사를 레인 1명만으로 약화 | `plan_ir.py:215` | S1-P12(b) |
| MU-03 | `transition_not_in_plan` 분기 제거(전이 id 없음 허용) | `enforce.py:367` | S1-P06, S2-P03, S3-P11(c) |
| MU-04 | `enabled` 검사 제거 | `machine.check_fire` | S1-P13, S1-P18, S2-P12, S3-P09, S3-P10 |
| MU-05 | 침묵 전이 호출 허용 | `machine.check_fire` | S1-P14 |
| MU-06 | 레인 비교 제거, 또는 claims/args.owner에서 레인을 취함 | `machine.check_fire`, `enforce.call` | S1-P15, S2-P13, S3-P12(a), MCP 3건 |
| MU-07 | 오케스트레이터 T1/T2 허용 | `machine.check_fire` | S1-P16 |
| MU-08 | 인자 상수 비교 제거 | `machine.py:66-73` | S3-P05(a)(b), S3-P11(a) |
| MU-09 | `read_reason` 항상 OK(NRU 제거) | `labels.py`, `_calendar_read` | S1-P04, S1-P05 |
| MU-10 | `flows_to`/held 판정 제거(NWD 제거) | `policy.evaluate` | S1-P07, S1-P08 |
| MU-11 | CHK-PLAN 제거 상태에서 NWD 2선 확인 | MU-03 + plan 밖 쓰기 | **신규**: S1-P06 변형 → `no_write_down` 기대 |
| MU-12 | Biba in-place 검사 제거 | `policy` write_reason | S2-P06 |
| MU-13 | LOW T2 검사 제거 | `policy.py:151` | S2-P05, S2-P07, S3-P14 |
| MU-14 | LOW T2 검사를 승인 검사 **뒤로** 이동(승인 시 통과) | `policy.evaluate` | S2-P05(승인 동봉), S3-P14, c1(신규 capability 경로) |
| MU-15 | T2를 T1으로 분류 | `types.tier_of` | S3-P04, S3-P01 |
| MU-16 | capability `uses` 미차감 | `approval.Capability.consume` | S3-P07(a) |
| MU-17 | 만료 비교 제거 | `approval.py:180` | S3-P07(b) — **신규**: 내부 필드를 바꾸지 않고 seq 소비로 만료시키는 테스트 |
| MU-18 | action_hash에서 `idempotency_key`/`args_hash`/상수 제거 | `policy.action_hash` | S3-P05(c), S3-P06, S1-P10 |
| MU-19 | 멱등 검사를 enabled **뒤로** 이동 | `enforce.py:347` | S1-P17, S2-P14, S3-P08(not_enabled가 나오면 실패) |
| MU-20 | conflict를 replay로 처리 | `IdempotencyStore.check` | S2-P14, S3-P08 |
| MU-21 | `approval_reason`에서 demo_mode 검사 제거 | `policy.py:89` | **신규**: demo_mode=False + 데모 승인 → `demo_key_rejected` |
| MU-22 | `demo_mode_from_env` 기본값과 허용 값 변형 | `demo.py:91-93` | **신규**: env 표 테스트(미설정·off → False 기대) |
| MU-23 | MCP `main()`이 env를 무시 | `mcp_server.py` | **신규**: DEMO_MODE=0에서 prepare_gateway → demo_mode False |
| MU-24 | 멱등 저장소 actor 미분리(**현재 코드 상태**) | `approval.py:112` | **신규**: B가 A의 키로 replay → 거부 기대(H-1) |
| MU-25 | `find_private` 전체 오너 검색(**현재 코드 상태**) | `memory.py:140` | **신규**: A가 B 청크로 WD → 거부 기대(H-2) |
| MU-26 | `load_plan` 재호출 허용·호출자 무제한(**현재 코드 상태**) | `enforce.py:215` | **신규**: 오케스트레이터 재적재 → 거부, 같은 ir_hash 재적재 → 거부(H-4) |
| MU-27 | 병합 라벨이 세션 taint 무시(**현재 코드 상태**) | `memory.py:171` | **신규**: LOW 세션 병합 → LOW 기대(M-2) |
| MU-28 | 비오케스트레이터 일괄 L3 clearance(**현재 코드 상태**) | `enforce.py:549` | **신규**: 공용 L3 청크를 B가 R → `no_read_up` 기대(M-5) |
| MU-29 | 격리 트리거 문맥이 타 actor 인자 ref 포함(**현재 코드 상태**) | `enforce.py:654` | **신규**: B 유발 철회 → A 청크 ACTIVE 유지(M-3) |
| MU-30 | 직접 접속 접두 목록 비우기 | `enforce.py:50-51` | S3-P02, S3-P03(도구 경로) |
| MU-31 | `mask_secrets`를 항등 함수로 | `connectors.py` | S3-P15 |
| MU-32 | 판정이 `detector_enabled`나 탐지 플래그로 분기 | `memory`/`enforce` | S2-P04, S1-P20, S3-P17 — **신규 권장**: 탐지 플래그가 True일 때만 막는 변이도 잡는 비교(주입 입력이 있는 S2 경로) |
| MU-33 | Cedar forbid 블록을 하나씩 제거 | `policies/gateway.cedar` | **신규**: allow 픽스처 추가 후 블록마다 ≥1 실패. 지금은 `request_scope`·`S1-P16` 제거, 빈 정책을 못 잡음 |
| MU-34 | 서명 Intent 없이 fire 허용(**현재 코드 상태**) | `enforce.call` | **신규**(Intent를 집행 조건으로 할 경우, M-7) |
| MU-35 | 비DEMO에서 유도 오너 키 수용(**현재 코드 상태**) | `crypto.public_key_hex` | **신규**: demo_mode=False에서 `fixtures/keys` 키 서명 승인 → 거부 기대(C-1) |
| MU-36 | IR 외 추가 인자 허용(**현재 코드 상태**) | `machine.py:66` | **신규**(L-1) |

---

## 7. 우선 조치 순서 (제안)

1. H-1·H-2: 코드 몇 줄로 고칠 수 있고, 판정 우회가 직접 재현된다. 회귀 테스트(MU-24, MU-25)도 함께 넣는다.
2. H-3: 기본값 꺼짐, MCP의 env 반영, `demo_key_rejected` 테스트(MU-21~23).
3. H-4·H-5: run 경계 정의(`load_plan` 1회, run_id를 action_hash에 포함, 멱등 영속화).
4. C-1: 비DEMO 키·토큰 출처를 계약에 정의한다. 심사 자료에 데모 키의 한계를 명시한다.
5. M-6·§17: Cedar allow 픽스처와 블록 제거 변이를 넣은 뒤 런타임 이중 평가를 구현한다.
6. M-1·M-2·M-3·M-4: 계약 개정과 함께 처리한다.
