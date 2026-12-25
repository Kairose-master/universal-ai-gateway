# 범용 AI 게이트웨이 — 2차 보안 리뷰 (review-2, 1차 반영분 재검증)

- 리뷰 시각: 2026-12-01 17:32–17:50 KST
- **기준 커밋: `2b0a460`**. 개발총괄이 알린 반영 커밋의 마지막이다(0982fb5 → 90749e7 → a277d50 → d4a9a7e → 85c3fd6 → 324c17e → 8809a95 → 1a5c7db → 2b0a460). 그 앞의 `79f17ae`(DEMO_MODE 명시화), `2260a85`(Cedar 런타임), `1d666c5`(커밋 롤백)도 함께 봤다.
- 리뷰 중 들어온 커밋: 17:33–17:42에 `8d37a97 … b1aeaa2` 8개, 이어서 `3eb0777`(서버 비밀·토큰 기동 검사)과 `7651dff`(/demo/run 감사 trace)가 추가됐다. `3eb0777`·`7651dff`는 재실행하지 않았다. 이 커밋들은 판정 대상이 아니다. 다만 같은 재현 스크립트를 `b1aeaa2`에서도 돌려 **차이만** 표시했다(§2, §5).
- 방법:
  - `git archive`로 `/tmp/gw-review2/at-<커밋>/`에 풀어 테스트와 공격을 실행했다. 공격 스크립트는 `/tmp/gw-review2/`에 있다.
  - 비밀값은 `/workspace/kakao-gateway-secrets/` 파일을 환경 변수로 읽어 로컬 실행에만 썼다. 이 문서와 출력에는 값을 적지 않았다.
  - 코드 수정, git add·commit, 외부 발신은 하지 않았다.
- 표기: 파일:줄은 `2b0a460` 기준이다.

---

## 1. 요약

| 항목 | 판정 | 한 줄 근거 |
| --- | --- | --- |
| C-1 공개 키·토큰 | **해결** (잔여 중간 1·낮음 1) | 키를 교체했고 개인키는 저장소·히스토리 어디에도 없다. 런타임에 서명 코드가 없다. 옛 유도 키 서명은 `bad_approval_signature`. 토큰은 환경 변수로만 받는다. 잔여: 전역 키 레지스트리(N-5), 토큰·비밀 강도 미검사(N-7) |
| H-1 교차 행위자 멱등 재생 | **해결** (잔여 낮음 1) | 멱등 검사가 레인 검사 뒤로 갔다. B·오케스트레이터는 `lane_mismatch`를 받고 데이터는 `{}`. 기본 키는 HMAC. 잔여: 키 존재 오라클(N-6) |
| H-2 교차 오너 기밀해제 | **해결** | `private_chunk(call.actor, ref)`. A가 B의 ref로 WD를 부르면 `args_not_in_plan` |
| H-3 DEMO_MODE fail-open | **해결** (잔여 중간 1) | 값이 '0'·'1'이 아니면 API와 MCP 모두 기동을 거부한다(7가지 값 확인). 잔여: MCP stdio 진입점이 토큰 표를 연결 토큰으로 고정해 모든 호출이 인증 실패(N-2) |
| H-4 `load_plan` 재호출 | **부분 해결** | 재적재는 `plan_already_loaded`. 그러나 첫 적재 권한이 아무에게나 있고, 거부된 재적재 시도 하나가 정상 replay를 망가뜨린다(N-3) |
| H-5 승인 재생 | **부분 해결** | 비DEMO + `GATEWAY_SQLITE_PATH` + 고유 run_id일 때만 막힌다. DEMO_MODE는 항상 `:memory:`, 비DEMO도 환경 변수가 없으면 `:memory:`, run_id 기본값이 결정적이다. 인스턴스 2개에서 같은 승인으로 결제 2회가 재현됐다(N-4) |
| §14 args_hash 사전 대입 (M-1) | **부분 해결** | 감사 `args_hash`는 HMAC이라 사전 대입이 실패한다. 그러나 커밋된 `fixtures/approvals/s1-declass-A.json`의 `value_hash`와 pending의 `value_hash`는 여전히 무염 SHA-256이라 '병원 예약'이 복원된다 |
| §14.4 LOW 섹션 병합 (M-2) | **미해결(설계로 고정됨)** | `memory.py:176`의 라벨은 선택한 섹션의 join뿐이다. LOW 세션이 c1·c2만 고르면 HIGH. a277d50과 SEC-M2-P01이 이 동작을 의도로 고정했다 |
| Cedar (M-6) | **해결** (잔여 낮음) | 런타임 이중 평가(`_authorize`, `policy_mismatch`)가 있다. 빈 정책이면 108건 실패. forbid 5개 중 4개는 제거 시 실패. `request_scope` 제거는 2b0a460에서 미검출(b1aeaa2의 mu_33에서 검출). permit 2개는 제거해도 무검출 |

**새 발견:** 높음 1, 중간 4, 낮음 4 (§4).
- 가장 큰 문제는 N-1이다. **서버 비밀이 감사 해시와 승인 바인딩(action_hash)에 섞였다.** 그래서 비밀 없이 clone한 사람에게는 S3 데모가 `pass:false`, 테스트 23개가 실패하고, `audit_root`도 달라진다. 심사 재현성(plan §16)과 정면으로 충돌한다.

**개발총괄 주장 대조:**
- "테스트 145개 통과": `2b0a460` **145 passed / 0 failed**, 10회 반복 모두 145/0. 확인.
- "10회 재현, audit_root S1 b46a6c4b…, S2 35ee89fb…, S3 d34bd4f0…": 시나리오마다 10회 모두 pass이고 루트는 1종이며 접두가 일치한다. 확인. 단 **비밀 파일의 서버 비밀을 쓸 때만** 성립한다(N-1).
- "C-1 키 교체, 개인키 저장소 밖, 런타임 검증만": 확인.
- "연결 토큰은 환경 변수로만, 없으면 기동 안 함": 확인. 단 서버 비밀은 2b0a460에서 기동 시 검사하지 않는다(N-7).
- "H-2는 승인한 오너의 저장소만": 확인(엄밀히는 호출자=레인 오너의 저장소).
- "H-3 DEMO_MODE 엄격, MCP 동일": 확인(stdio 결함 N-2는 별개).

---

## 2. 실행한 테스트와 결과

| 대상 | 결과 |
| --- | --- |
| `2b0a460` 전체 스위트(`pytest -p no:cacheprovider`, junit 집계) | **145 tests, 0 failures, 0 errors, 0 skipped** |
| 작업 트리 10회 반복(17:33–17:34, 그 시점 HEAD=2b0a460) | 10/10 회 145 passed, 0 failed |
| `-m mutation` (2b0a460) | **0건** — 변이 테스트 없음 |
| `/demo/run` 엔진 10회(`gateway.demo.run`, 비밀 파일 환경) | S1·S2·S3 모두 10/10 pass. 루트는 시나리오마다 1종: `b46a6c4b…`, `35ee89fb…`, `d34bd4f0…` |
| 같은 엔진, **다른** 서버 비밀 | S1 `8bc8a1e7…`, S2 `8338d858…`(pass), **S3 pass=False**(`650e6c27…`) |
| 전체 스위트, **다른** 서버 비밀 | **145건 중 23건 실패**(test_approval 1, demo_run S3 2, h1 2, h4 1, h5 1, commit_rollback 1, s3_properties 15) |
| 참고: `b1aeaa2`(리뷰 중 HEAD) | 186 passed / 0 failed. mutation 표시 22건 통과. 공격 결과는 M-3만 달라짐(§5) |

공격 결과 원문(요약, `2b0a460`):

```
H1.a B replays A PAY(K_PAY)              => lane_mismatch, data {}
H1.b orchestrator replays                => lane_mismatch, data {}
H1.e B calendar.read with A's used key   => idempotency_conflict   (미사용 키라면 no_read_up)
H1.f B QB with A's QA key / fresh key    => idempotency_conflict / ok
H4.a B 재적재 거부 후 A의 정상 replay     => plan_already_loaded / plan_already_loaded, data {}
H4.b 오케스트레이터가 무서명 IR 선적재    => unsigned_plan, 이후 A의 서명 적재 => plan_already_loaded
H4.c B가 다른 서명 IR(s3-payment-ext)을 먼저 적재 => ok
H5.a DEMO 기본, 인스턴스 2개, 같은 픽스처 승인 => 결제 2회
H5.b 비DEMO, GATEWAY_SQLITE_PATH 없음      => :memory:
H5.c 기본 run_id 결정적                   => True
H5.d DEMO + GATEWAY_SQLITE_PATH 지정       => :memory: (무시됨)
H5.e SQLite 파일 모드(umask 022)          => 0644
H5.f 다른 run_id의 승인                    => approval_action_hash_mismatch (OK)
H5.h run-Y 승인을 새 인스턴스(run-Y, 메모리)에 => ok, 결제 1회 (재생 성공)
C1.a 옛 유도 키로 서명한 승인              => bad_approval_signature (OK)
C1.b 비DEMO + 공개키 미등록 + 픽스처 서명 IR => bad_signature (OK)
C1.c 같은 프로세스에서 DEMO GW 생성 뒤 비DEMO GW 적재 => ok (데모 키 신뢰), demo_keys_trusted=True
C1.d 그 비DEMO GW에 데모 키 승인           => demo_key_rejected (승인은 막힘)
H2.a A가 B의 ref로 WD                     => args_not_in_plan (OK)
S14b 감사 args_hash 사전 대입              => [] (OK)
S14c/d pending·커밋 픽스처 value_hash 사전 대입 => ['병원 예약']
S14.4a LOW 세션이 c1,c2만 병합             => HIGH
M3 B가 body_ref=n1로 T2 호출(2b0a460)      => n1·m1 REVOKED  (b1aeaa2: 변화 없음)
L1 IR 밖 추가 인자 / M7 Intent 없이 CA     => ok / ok
```

기동 환경 행렬(`/tmp/gw-review2/envmatrix.py`, API=`import gateway.api`, MCP=`prepare_gateway('S3')`, API와 MCP 결과 동일):

| 조건 | 결과 |
| --- | --- |
| DEMO_MODE 미설정 / `''` / `off` / `true` / `' 1'` | 기동 거부(RuntimeError) |
| DEMO_MODE `0` | 기동. `/demo/run` 미등록. MCP demo=False |
| TOKEN 미설정·빈값·단일 문자열·없는 경로·행위자 누락·중복 값 | 기동 거부 |
| TOKEN 1글자 값 / **옛 공개 데모 토큰 값** | **기동됨**(N-7) |
| SERVER_SECRET 미설정 / 1글자 | **기동됨**. 미설정이면 `/demo/run` 호출이 HTTP 500, 다른 값이면 S3 pass=false |
| MCP stdio `main()` 경로 | 고정 토큰 = `GATEWAY_CONNECTION_TOKEN` 값(경로) → `AuthenticationError`(N-2) |

비밀 노출 검사(`/tmp/gw-review2/secret_scan.py`, 값은 출력하지 않고 존재 여부만 확인):
- 비밀 디렉터리의 개인키 5개, 토큰 4개, 서버 비밀을 대상으로 했다. **작업 트리와 git 전체 객체(모든 커밋 blob)에서 0건**.
- 교체된 공개키는 `fixtures/keys`와 일치한다. **옛 유도 공개키·개인키는 작업 트리에 없다.**
- `rg private_key`로 걸린 파일은 검사 코드·문서·`.gitignore`·`scripts/resign_fixtures.py`(비밀 디렉터리에서 읽기)뿐이다.

---

## 3. 항목별 재검증

### C-1 — 해결 (0982fb5)
- `gateway/crypto.py`: 개인키·`sign`이 삭제됐다. `_read_public_key_file`(38)은 `private_key_hex`가 있으면 예외를 낸다. `configure_key_registry`(81-95)는 demo_mode=True일 때만 데모 공개키를 등록하고, 비DEMO에서는 `GATEWAY_OWNER_PUBKEYS`에서만 받으며 데모 공개키를 걸러낸다.
- `gateway/` 와 `adapters/`에서 `Ed25519PrivateKey|.sign(|private_key` 사용은 0건이다. 서명은 `scripts/resign_fixtures.py`(비밀 디렉터리 읽기)와 테스트 helper에만 있다.
- 토큰: `types.py:26-50`. 환경 변수(JSON 또는 경로)만 받고, 누락·중복·카나리 값이면 기동을 거부한다.
- 재현:
  - C1.a: 옛 유도 키 승인 → `bad_approval_signature`.
  - C1.b: 비DEMO에서 키 미등록 → `bad_signature`.
  - 비밀 스캔: 0건.
- 잔여: N-5(프로세스 전역 레지스트리), N-7(토큰·비밀 강도).

### H-1 — 해결 (d4a9a7e)
- `enforce.py:383-386`에서 레인 검사가 먼저 돈다. 그 뒤 `scope=(actor, lane, run_id, action_hash)`(391)로 `persist.py:41-51`을 조회한다. 기본 키는 `server_hmac([... run_id, intent_id, actor, tool, transition_id, args_hash])`.
- 재현: H1.a·H1.b 모두 `lane_mismatch`, data `{}`. A 자신은 replay된다.
- 순서 변경 뒤 정보 누출 점검:
  - 서명 오류와 레인 오류는 멱등 조회 **앞**에서 나므로 기존 결과의 존재 여부를 흘리지 않는다.
  - 그러나 노드가 없는 도구(`gw.calendar.read`)와 자기 레인 전이에서는 `idempotency_conflict`와 다른 사유가 갈린다(N-6, 낮음).
- HMAC 비밀의 출처: `approval.py:30-34`. `GATEWAY_SERVER_SECRET`만 쓰고, 없으면 예외. **런타임 상수 기본값은 없다.** 상수 `"gateway-stable-test-secret"`은 `tests/conftest.py` 폴백에만 있다(비밀 파일이 없을 때).

### H-2 — 해결 (90749e7)
- `find_private`가 삭제됐다. `enforce.py:529·594·637`이 `private_chunk(call.actor, ref)`를 쓴다.
- 재현:
  - H2.a: B의 L3 ref → `args_not_in_plan`.
  - H2.b: B 저장소에 A의 ref와 같은 키를 심어도 A 자신의 청크가 선택된다.
- B의 승인 없이 B 저장소에 접근하는 경로는 찾지 못했다.

### H-3 — 해결 (79f17ae, 0982fb5)
- `demo.py:91-96`은 값이 정확히 '0'·'1'일 때만 통과시킨다. `api.create_app`(66-)과 `mcp_server.prepare_gateway`가 이를 호출한다. `Gateway(demo_mode=None)`은 `os.environ.get("DEMO_MODE")=="1"`이므로 미설정이면 False(fail-closed).
- 재현: §2 환경 행렬.
- 잔여: N-2(stdio 진입점 결함).

### H-4 — 부분 해결 (85c3fd6)
- `enforce.py:228-236`: 이미 계획이 있으면 `plan_already_loaded`. 재현 H4: 결제 후 재적재 거부, 두 번째 결제 불가.
- 남은 문제 → N-3:
  - 첫 적재에 권한 검사가 없다. 오케스트레이터나 B가 먼저 무서명 IR이나 다른 서명 IR을 적재할 수 있다(H4.b·H4.c).
  - 거부된 재적재 시도가 `_reload_rejected=True`를 세운다(232). 그 뒤 **모든** 정상 replay가 `plan_already_loaded`로 바뀐다(395-396, H4.a).

### H-5 — 부분 해결 (8809a95)
- 좋아진 점: 승인 서명이 `{owner_id, scenario_id, action_hash, run_id, nonce, key_kind}`를 덮는다(`policy.py:76-79`). nonce는 SQLite `used_approval_nonces`에 기록된다(`persist.py:60-64`). 다른 run_id는 거부된다(H5.f).
- 남은 문제 → N-4:
  - `enforce.py:139`: DEMO에서는 항상 `:memory:`이고 `GATEWAY_SQLITE_PATH`를 무시한다(H5.d). 비DEMO도 환경 변수가 없으면 조용히 `:memory:`(H5.b).
  - `enforce.py:128`: run_id 기본값이 `H(seed, scenario, "run")`으로 결정적이다(H5.c).
  - 결과: 같은 승인이 인스턴스마다 다시 통한다(H5.a 결제 2회, H5.h).
  - SQLite 파일은 기본 umask에서 0644로 만들어진다(H5.e).
- 동시성: `call()`이 `RLock` + `BEGIN IMMEDIATE`로 프로세스 안팎을 직렬화하고, nonce는 `INSERT … ON CONFLICT DO NOTHING`으로 원자적이다. 경합 우회는 찾지 못했다.

### §14 args_hash 사전 대입 (M-1) — 부분 해결 (1a5c7db)
- 감사 `args_hash`가 `hmac-sha256:`로 바뀌어 사전 대입이 실패한다(S14b).
- 남은 문제:
  - pending `value_hash`(S14c)와 **커밋된 `fixtures/approvals/s1-declass-A.json:7`의 `value_hash`**(S14d)는 `content_hash_of`(`memory.py:32`, 무염 SHA-256) 그대로다. 저장소를 받은 누구나 '병원 예약'을 복원한다. GitHub에 올리면 영구 공개된다.
  - 이 수정이 N-1(재현성 붕괴)을 만들었다.

### §14.4 LOW 섹션 병합 (M-2) — 미해결(설계 고정)
- a277d50은 라벨을 "선택한 섹션의 join"으로 정의했다. 커밋 메시지와 `SEC-M2-P01`이 "LOW 세션이 HIGH 섹션만 고르면 결과는 HIGH"를 **의도된 동작으로 고정**했다(S14.4a·S14.4c 재현).
- 개발총괄 설명의 "실제로 읽은 섹션"과도 다르다. 읽지 않은 섹션도 고를 수 있다(S14.4b. n1이 포함되면 LOW이므로 라벨 자체는 맞다).
- 판단: Biba의 주체 오염(LOW 문맥이 무엇을 병합할지 정함)은 여전히 반영되지 않는다. 의도라면 plan §14.4와 contract를 "선택 섹션 기준"으로 개정하고, 이 한계를 심사 문서에 적어야 한다.

### Cedar (M-6) — 해결 (2260a85, 324c17e)
- `enforce._authorize`가 `policy.evaluate`와 `cedar_runtime.authorize`를 둘 다 부르고, 결과가 다르면 `POLICY_MISMATCH`를 낸다.
- 정책 변이(`/tmp/gw-review2/cedar_mut2.py`, `2b0a460`과 같은 정책을 담은 사본):

| 변이 | 실패 테스트 수 |
| --- | --- |
| 빈 정책 파일 | 108 |
| forbid `request_scope` 제거 | **0**(b1aeaa2에서는 mu_33이 1건 검출) |
| forbid `S1-P05` 제거 | 6 |
| forbid `S1-P16` 제거 | 2 |
| forbid `S1-P04` 제거 | 15 |
| 무명 forbid(in-place Biba) 제거 | 1 |
| forbid `S2-P05/S3-P14` 제거 | 8 |
| permit 레인 오너 제거 | 96 |
| permit `S3-P04` 제거 | 26 |
| permit 오케스트레이터 T0 제거 | **0** |
| permit owner `calendar.read`(L1) 제거 | **0** |
| permit `plan.propose` 제거 | 1 |

- 주의: Cedar의 `context.approval`·`declassification`은 Python이 서명을 검증한 뒤에만 채운다(`cedar_runtime.authorize`). 그래서 승인 판정에서는 Cedar가 독립 검증이 아니라 Python 결과를 비춘다. 설계상 허용 가능하지만 "이중 평가"의 의미를 문서에 한정해 적어야 한다.

---

## 4. 새 발견

### 높음

**N-1. 서버 비밀이 감사 해시와 승인 바인딩에 섞여 재현성이 무너졌다**
- 위치:
  - `approval.py:37-38`: `args_hash = server_hmac(args)`.
  - `policy.action_hash`가 그 `args_hash`를 포함한다. 그래서 커밋된 `fixtures/approvals/*.json`의 `action_hash`·서명이 특정 비밀에 묶인다(1a5c7db가 픽스처를 재서명).
  - 감사 레코드 `args_hash` → `audit_root`.
- 재현:
  - 다른 비밀에서 S3 `/demo/run` 엔진 결과가 `pass:false`.
  - 루트 3개가 모두 달라진다.
  - 전체 테스트 23건 실패.
  - 비밀이 없으면 `/demo/run`이 HTTP 500(TestClient로 확인).
- 영향:
  - 심사위원·CI·저장소를 받은 사람은 비밀 없이 S3 데모를 통과시킬 수 없다.
  - 비밀을 공개 배포하면 HMAC의 사전 대입 방어가 사라진다. **두 목표가 서로 배타적이다.**
  - `scripts/docker_local_check.sh`는 `GATEWAY_SERVER_SECRET`을 컨테이너에 넘기지 않는다(N-8).
- 수정 제안:
  1. 승인 바인딩(`action_hash`)에는 공개 `sha256(JCS(args))`를 쓴다. L3 참조 값(`value_ref`)만 불투명 핸들(런별 무작위 id 또는 오너 키 HMAC)로 바꿔 사전 대입을 막는다.
  2. 감사 비공개성이 필요하면 HMAC은 별도 감사 필드에 두고, `audit_root` 계산 입력에서는 뺀다. 아니면 DEMO 전용 공개 소금과 운영 비밀을 분리한다.
  3. 회귀 테스트: 임의의 비밀로 S1–S3 `/demo/run`이 pass하고 `audit_root`가 같아야 한다.

### 중간

**N-2. MCP stdio 진입점이 토큰 표를 연결 토큰으로 고정한다 → stdio 경로 전면 인증 실패**
- 위치: `adapters/mcp_server.py:246`(`os.environ.get(TOKEN_ENV)`, 이제 토큰 표 경로·JSON), `ConnectionToken.pin`(59-75. 첫 값으로 고정되므로 initialize `_meta`로 바꿀 수 없음).
- 재현: `prepare_gateway('S3')` 뒤 `ConnectionToken(env 값).value`로 인증하면 `AuthenticationError`. `b1aeaa2`와 작업 트리에서도 그대로다.
- 영향: fail-closed지만 Claude/Codex stdio 연결이 동작하지 않는다. 운영자가 우회하려고 단일 토큰을 넣으면 기동 검사에 걸리므로 혼선이 생긴다.
- 수정: stdio 연결 토큰은 별도 환경 변수(예: `GATEWAY_STDIO_TOKEN`)로 받고 `TOKEN_TO_OWNER`에 있는지 검사한다. stdio 경로 e2e 테스트를 추가한다.

**N-3. 계획 적재 권한 부재와 거부된 재적재가 정상 replay를 망가뜨림 (H-4 수정의 부작용)**
- 위치: `enforce.py:225-243`(첫 적재 권한 검사 없음), `:232`(`_reload_rejected=True`), `:395-396`.
- 재현: H4.a(B의 재적재 시도 하나로 A의 replay가 `plan_already_loaded`, data `{}`), H4.b, H4.c.
- 영향:
  - 계약 §5.4 마지막 스텝(`s3.idempotent_replay`)을 다른 레인이 깨뜨릴 수 있다.
  - 오케스트레이터나 B가 런의 계획을 선점·고장 낼 수 있다(MCP는 기동 시 A가 적재하므로 노출은 API·러너 경로).
- 수정:
  1. 적재는 IR 서명 레인 오너(또는 run 생성자)만 하게 한다.
  2. 재적재 거부는 감사만 남기고 상태 플래그를 세우지 않는다. 무서명 재적재가 replay를 막아야 한다는 H1-P03의 의도는 "현재 machine 서명 유효"를 replay 조건으로 두는 것으로 충분하다.

**N-4. H-5 수정이 DEMO 경로와 환경 변수 누락 시 적용되지 않는다**
- 위치: `enforce.py:128`, `:139`.
- 재현: H5.a~H5.e.
- 수정:
  1. 비DEMO에서 `GATEWAY_SQLITE_PATH`가 없으면 기동을 거부한다.
  2. run_id는 기본값 없이 호출자에게 필수로 받거나 `secrets.token_hex`로 만든다(DEMO의 결정적 run_id는 `/demo/run` 내부로 한정).
  3. 파일은 `os.open(..., 0o600)`으로 미리 만든다.
  4. 비DEMO MCP 서버는 프로세스 재시작 후 nonce 재사용이 `capability_used`인지 확인하는 e2e 테스트를 둔다.

**N-5. 키 레지스트리가 프로세스 전역 상태다 → DEMO와 비DEMO가 섞이면 비DEMO가 데모 키를 신뢰한다**
- 위치: `crypto.py:81-95`(모듈 전역 `_registry`), `enforce.py:132`(Gateway 생성자마다 전역을 다시 설정), `public_key_hex`(102-).
- 재현: C1.c. 비DEMO Gateway를 만든 뒤 같은 프로세스에서 DEMO Gateway를 만들면, 비DEMO 쪽이 데모 키로 서명한 IR을 `ok`로 적재한다. 승인은 `approval_reason`의 데모 키 검사로 여전히 막힌다(C1.d).
- 영향: 단일 모드 서버에서는 드러나지 않는다. 테스트·러너·향후 멀티 런 서버에서 IR·상시 규칙·메모리 서명 신뢰가 모드를 넘나든다.
- 수정: 레지스트리를 Gateway 인스턴스 필드로 옮기고 `verify_signatures` 등에 주입한다.

### 낮음

| ID | 내용 | 위치 | 재현 | 제안 |
| --- | --- | --- | --- | --- |
| N-6 | 멱등 키 존재 오라클: 노드가 없는 도구나 자기 레인 전이에서 남의 키를 넣으면 `idempotency_conflict`, 안 쓴 키면 다른 사유 | `enforce.py:391-398`, `persist.py:41-51` | H1.e, H1.f | 조회 키를 `(run_id, actor, client_key)`로 나눠 다른 actor의 행은 아예 보이지 않게 한다 |
| N-7 | 강도 미검사: 1글자 토큰, **히스토리에 공개된 옛 데모 토큰 값**, 1글자 서버 비밀로도 기동된다. 2b0a460에서는 서버 비밀이 기동 시 검사되지 않는다(이후 `3eb0777`에서 기동 검사가 추가됨. 강도 검사 여부는 미확인) | `types.py:26-40`, `approval.py:30-34`, `api.py:66-` | §2 환경 행렬 | 최소 길이(예: 32바이트)와 옛 토큰 차단 목록, 기동 시 비밀 검사 |
| N-8 | `scripts/docker_local_check.sh`가 `GATEWAY_SERVER_SECRET`을 넘기지 않는다. 코드상 `/demo/run`은 500이어야 하는데, 미커밋 `docs/evidence/docker-check.log`(17:33)는 S1 pass:true라고 적는다. 컨테이너는 실행하지 않았다(네트워크 제한) → **불일치, 미확인** | 스크립트 `--env` 줄 | 코드 대조 | 스크립트가 비밀 파일 경로를 `--env-file`로 넘기고, 증거 로그에 커밋 해시를 남긴다 |
| N-9 | Cedar permit 2개(오케스트레이터 T0, owner `calendar.read` L1)를 제거해도 테스트가 실패하지 않는다. 승인 판정은 Python 검증 결과에 의존한다 | `policies/gateway.cedar` | §3 표 | 각 permit에 allow 픽스처를 1건씩 추가하고, 독립성 한계를 문서화 |

---

## 5. 1차 리뷰 나머지 항목과 약한 속성 현황

| 항목 | 2b0a460 | b1aeaa2(참고) | 근거 |
| --- | --- | --- | --- |
| M-3 타 레인이 유발한 격리·철회 | **미해결**(B 호출로 n1·m1 REVOKED) | 해결(94856d3, 재현 시 followups 없음·전부 ACTIVE) | `enforce.py:729` `self._refs(call.args)` 포함 |
| M-4 capability 절대 seq 만료 | 미해결 | 미해결 | `approval.py` `Capability.check`, `enforce.py:573` `expires_seq=self.approvals.expires_seq` |
| M-5 비오케스트레이터 일괄 L3 clearance | 미해결(policy로 이동) | 미해결 | `policy.py:184-186` |
| M-7 서명 Intent 비집행 | 미해결 | 미해결 | Intent 없이 CA → ok |
| L-1 IR 외 추가 인자 허용 | 미해결 | 미해결 | `machine.py:66-77`, 재현 ok |
| L-2 S1 slot IR 상수 | 미해결 | 미해결 | `fixtures/ir/s1-meeting.json:255/275/295` `"slot": "s2"` |
| L-3 접두 대소문자 | 미해결(fail-closed, 사유만 다름) | 일부 보강(별칭 테스트 추가) | `Browser.open` → `transition_not_in_plan` |
| L-4 존재 오라클(없는 오너) | 미해결 | 미해결 | owner-Z → `args_not_in_plan`, owner-A → `no_read_up` |
| L-5 승인 서명 범위 | **해결** | 해결 | `policy.py:76-79` 페이로드에 scenario·owner·key_kind·run_id·nonce |
| L-6 SQLite 평문 | 미해결(+ `persist.py` 결과 JSON 평문, 파일 0644) | 미해결 | `memory_sqlite.py:15-18` `asdict` 그대로 |
| S1-P20(약함) | 개선 → 강함(공용 메모리 probe 주입 후 on/off 비교) | 강함(참조 probe 추가) | `tests/test_s1_properties.py:398-` |
| S3-P03(약함) | 약함 유지(소켓 monkeypatch) | 약함(별칭 케이스만 추가) | 실제 이그레스 통제 없음 |
| S3-P07(약함) | 약함 유지(`cap.expires_seq` 직접 수정, 179·182줄) | 개선(seq 소비로 만료) — 절대 만료(M-4)는 그대로 | |
| S3-P17(약함) | 약함 유지 | 약함(S3는 메모리 미사용을 명시) | |
| 변이 마커 | **0건** | 22건 통과(`tests/test_mutations.py`) | MU-11·14·17·19·21~26·32·33·35 등 |

---

## 6. 0982fb5 이전 히스토리의 옛 키 — 판정과 권고

**사실 확인**
- 옛 개인키(`private_key_hex`)는 `287e765`(17:03)에서 `0982fb5^`까지의 `fixtures/keys/*.json` 5개에 있다. 옛 데모 토큰 문자열과 `KEY_SEED_PREFIX`도 그 구간에 있다. 원격 저장소는 아직 없다(`git remote -v` 비어 있음, 22커밋).
- **현재 신뢰 여부:**
  - 옛 공개키는 현재 `fixtures/keys`·비밀 디렉터리 어느 쪽과도 일치하지 않는다.
  - 옛 유도 키로 서명한 승인은 `bad_approval_signature`(C1.a)다. `test_sec_c1_p03_legacy_seed_signatures_fail`도 있다.
  - 비DEMO는 `GATEWAY_OWNER_PUBKEYS`만 신뢰한다.
  - → **옛 키는 현재 코드에서 신뢰되지 않는다(교체 확인).**
  - 단 옛 **토큰 값**은 차단 목록이 없어, 운영자가 그 값을 다시 넣으면 그대로 기동된다(N-7).

**히스토리째 GitHub에 올릴 때의 위험**
1. 옛 개인키와 토큰이 영구 공개된다. 원래 결정적 유도라 이미 "공개"였지만, 비공개 저장소라도 협업자·포크·CI 로그·GitHub secret scanning 경보로 퍼진다. 나중에 저장소를 공개 전환하면 되돌릴 수 없다.
2. 옛 커밋을 체크아웃하면 그 시점 코드는 옛 키를 신뢰한다. 누구나 그 버전에서 유효한 IR·승인·기밀해제를 만들 수 있다. 심사나 외부에서 옛 커밋을 실행하면 "서명 검증 통과" 산출물을 위조할 수 있다.
3. 히스토리에는 1차 리뷰 이전의 취약 코드와 재현 절차(`docs/reviews/review-1.md`, `scripts/attacks/`)가 함께 있다. 공격 레시피가 공개된다.
4. 별개로 현재 HEAD의 `fixtures/approvals/s1-declass-A.json`에 L3 원문 '병원 예약'의 무염 해시가 있다(§3 M-1). 히스토리 정리와 무관하게 공개 전에 고쳐야 한다.

**권고**
- **원격에 처음 올리기 전에 히스토리를 정리한다.** 권장안은 `0982fb5` 이후 상태로 새 루트 커밋(orphan 또는 squash)을 만드는 것이다. 차선은 `git filter-repo`로 `fixtures/keys/*` 옛 blob과 토큰 문자열을 제거하는 것이다.
- 히스토리 재작성은 협업자의 로컬 사본과 커밋 해시(리뷰 문서가 인용한 `287e765`·`2b0a460` 등)를 모두 바꾼다. 그러므로 사용자 확인 뒤에 한 번만 하고, 리뷰 문서는 새 해시로 갱신한다.
- 정리 여부와 별개로 다음을 한다.
  1. 옛 토큰·옛 공개키 차단 목록을 기동 검사에 넣는다(N-7).
  2. 서명 검증 경로에 "옛 키 거부" 회귀 테스트를 유지한다.
  3. 원격에 `gitleaks`·secret scanning을 push 전 훅이나 CI로 둔다.
  4. 비밀 디렉터리(`/workspace/kakao-gateway-secrets/`)는 저장소 밖, 0700/0600으로 유지한다(현재 그렇게 돼 있음).

---

## 7. 우선 조치 제안
1. N-1(재현성): 승인 바인딩은 공개 해시로 되돌리고, L3 ref만 불투명 핸들로 바꾼다. 픽스처의 `value_hash`도 같이 교체한다.
2. N-2(stdio), N-3(적재 권한·replay), N-4(SQLite·run_id 필수화).
3. 히스토리 정리(§6). push 전에 사용자 결정이 필요하다.
4. N-5·N-7, 그리고 M-4·M-5·M-7·L-1·L-6 잔여 항목.

---

## A. /demo/run 무인증 노출 (추가 범위, 2026-12-01 17:47–18:05 KST)

- 기준: **HEAD `7651dff`**(`3eb0777` 포함). `/tmp/gw-review3/at-7651dff/`에 `git archive`로 풀어 검증했다.
- 스크립트: `/tmp/gw-review3/input_attack.py`, `isolation.py`, `load.py`. 부하 출력은 `load.out`에 있다.
- 서버 비밀은 `/workspace/kakao-gateway-secrets/`의 env 파일을 로컬 실행에만 썼다. 부하 측정은 `127.0.0.1`의 임시 포트에 띄운 uvicorn(단일 워커)에만 보냈다.
- 받아들인 전제(개발총괄 의도):
  - DEMO_MODE=1에서 `POST /demo/run`은 연결 토큰 없이 열려 있다. 배포에서도 같다.
  - 입력은 S1·S2·S3와 seed 42뿐이다.
  - 모의 커넥터만 쓰고, 요청마다 새 런이다.

### A.0 두 커밋 판정

| 커밋 | 내용 | 판정 |
| --- | --- | --- |
| `3eb0777` | `require_startup_env()`(`demo.py:99-108`). `create_app`(`api.py:69`)과 `prepare_gateway`(stdio·`--http`)가 DEMO_MODE·연결 토큰·서버 비밀을 기동 시 검사한다. 서버 비밀 검사는 `require_server_secret()`(`approval.py:30-35`)으로, 없거나 공백뿐이면 거부한다 | **부분 해결.** 2절의 "비밀 미설정 시 기동 후 `/demo/run` 500"은 해결됐다(기동 거부). 강도 검사는 없어 **1글자 비밀로도 기동된다**(재현). N-2(stdio 진입점이 토큰 표 경로를 연결 토큰으로 고정)는 그대로다(`mcp_server.py` main 미변경) |
| `7651dff` | `/demo/run` 응답에 `trace` 필드 추가(`demo.py:298-328, 356`): ir_hash, S3 PAY·MSG 승인, 레코드별 seq·tool·transition_id·verdict·reason·marking·record_hash·**args_hash** | **기능은 계약대로 동작한다.** 평문·토큰·비밀·L3 원문은 없다(재현: '병원 예약'·`value_hash` 미포함). 단 서버 비밀에서 파생된 HMAC 값을 공개 응답에 새로 실었다(A.3-2). 감사 체인과 audit_root를 바꾸지 않는 것은 확인했다(S1·S3 root가 2절과 같음) |

**N-1(비밀 의존 재현성)은 해결되지 않았고 오히려 넓어졌다.**
- 비밀 없이는 이제 서버가 아예 기동하지 않는다.
- 다른 비밀로 HEAD 전체 스위트를 돌리면 **197건 중 43건 실패**다(2b0a460에서는 145건 중 23건). 새 `test_demo_trace` 3건, `test_demo_isolation` 2건, `test_mutations` 5건, `test_s3_properties` 25건 등이다.
- 같은 비밀이면 197/197 통과다.
- 심사위원·CI가 재현하려면 운영 비밀을 받아야 하므로, 사실상 비밀이 공개 값이 된다.
- `scripts/docker_local_check.sh:48`은 여전히 `GATEWAY_SERVER_SECRET`을 넘기지 않는다. HEAD 코드로는 컨테이너가 기동을 거부해야 한다. 그러므로 `docs/evidence/docker-check.log`의 성공 기록은 HEAD로는 재현될 수 없다(컨테이너는 실행하지 않음).

### A.1 입력 검증 — **통과** (잔여 낮음 1)

- 검증 위치: `api.py:40-48`(객체인지, scenario가 str인지), `demo.py:333-336`(`scenario in SCENARIOS`, `type(seed) is int and seed == 42`). 그 뒤 `run(scenario, seed, demo_mode=True)`(`api.py:52`)만 호출한다. 본문의 다른 필드는 읽지 않는다.
- 재현(`input_attack.py`):
  - S4, `s1`, `" S1"`, scenario 배열·객체(`{"$ne":1}`) → 400.
  - seed 43, 42.0, "42", true, 없음, 2^70, NaN, Infinity, 10만 자리 정수 → 400.
  - 추가 필드 `ir`·`approval`·`owner`·`demo_mode:false`·`sqlite_path`·`run_id`·`fixtures`를 넣어도 200이고, 결과(audit_root)는 공식 S3와 같다. 무시된다.
  - 중첩 필드는 무시된다. 중복 키(`"S9"` 다음 `"S1"`)는 마지막 값 S1로 처리돼 정상 런이 된다.
  - `text/plain`·UTF-16 본문도 정상 런이다(우회 아님).
  - 헤더 주입(`Authorization`, `X-Demo-Mode: 0`, `X-Gateway-Owner`, `Host`, `charset=utf-7`)은 영향 없음.
  - GET·PUT·DELETE·OPTIONS → 405. `/docs`·`/openapi.json`·`/redoc`·`/mcp` → 404.
- 실제 커넥터 여부: `gateway/` 안에 `httpx`·`requests`·`urllib`·`socket`·`subprocess` import가 없다. `Connectors()`·`MockBrowserPort`만 쓴다.
- 결론: 사용자 지정 IR·승인·owner·비데모 경로·실제 커넥터에 닿는 입력은 찾지 못했다.
- 잔여(낮음, A-L1): 깊은 중첩 JSON(`[`×100000)은 `RecursionError`가 `ValueError`로 잡히지 않아 **HTTP 500**이 난다(`api.py:41-43`). 본문은 `Internal Server Error`(text/plain, 21B)로 정보 누출은 없다. 연결이 끊긴 본문(`ClientDisconnect`)도 잡히지 않아 uvicorn 로그에 traceback이 남는다(비밀·경로 없음 확인). 수정: `except Exception`으로 400을 반환하고, 본문 크기 상한(A.4)을 둔다.

### A.2 격리 — **통과** (배포 조건부, 잔여는 기존 N-5·N-4)

재현(`isolation.py`, `load.py`):
- **런 간 상태:**
  - 요청마다 `Gateway(...)`를 새로 만든다. 감사 로그·메모리·커넥터·`IdempotencyStore(":memory:")`가 각각 새 객체다(`enforce.py:134-143`). DEMO에서는 `GATEWAY_SQLITE_PATH`를 무시한다(`enforce.py:139`).
  - 연속 두 런의 저장소 객체는 분리돼 있고, 새 런의 nonce 수는 그 런의 2건뿐이다.
- **비데모 저장소 영향:**
  - 같은 프로세스에서 `GATEWAY_SQLITE_PATH=<임시 파일>`로 비데모 Gateway를 만들고 `/demo/run`을 S1·S2·S3로 호출했다. 그 파일의 `idempotency_results`·`used_approval_nonces`는 **0행 그대로**였다.
  - 데모 런의 멱등 기록·nonce가 비데모 판정을 바꾸는 경로는 없다. run_id는 둘 다 결정적 기본값이라 같지만(N-4), 저장소가 달라 교차하지 않는다.
- **동시성:**
  - 동시 50·200 연결로 1,300건을 보냈다. 시나리오별 audit_root는 각각 1종이고 전부 `pass:true`였다.
  - `api.py:50`의 `_lock`을 우회해 `run()`을 30스레드에서 동시 호출해도 시나리오별 root는 1종이다. 공유 상태 오염이나 run_id 충돌로 인한 판정 변화는 없다.
- **전역 키 레지스트리(N-5):**
  - `/demo/run`은 매번 `configure_key_registry(demo_mode=True)`(`enforce.py:132`)를 호출한다. 같은 프로세스에 비데모 Gateway가 있으면 레지스트리가 데모 키 신뢰로 바뀐다(재현: `_demo_mode_keys` False → True).
  - 현재 배포(Dockerfile CMD는 `gateway.api:app`만, DEMO_MODE=1 고정)에서는 그 프로세스에 비데모 Gateway가 없고, MCP는 별도 프로세스라 **실해는 없다**.
  - 다만 `/demo/run`과 비데모 경로를 한 프로세스에 합치는 순간 N-5가 원격·무인증으로 유발된다. N-5 수정(인스턴스별 레지스트리)이 이 엔드포인트를 공개하기 위한 전제 조건이다.
- **공유 상태 하나:** `_last_state`(`api.py:31,53`)를 통해 `GET /demo/state`가 다른 요청자의 직전 런 state를 보여준다. 결정적 데모 값이고 비밀이 없어 허용 범위다.

### A.3 비밀 노출 — **통과** (잔여 낮음 1)

- 응답 본문·헤더·에러·400 메시지에 서버 비밀·토큰 값·개인키·비밀 디렉터리 경로·`Traceback`이 **0건**이다. 모든 정상·오류 케이스의 본문을 비밀 값과 대조했다. uvicorn stderr(70줄)에도 0건.
- 400 메시지는 고정 문자열이고 입력을 되비추지 않는다(`demo.py:334,336`). 응답 헤더는 `content-length`·`content-type`뿐이다.
- 비밀 없음: `3eb0777` 이후 서버가 기동하지 않는다. 기동 뒤 런타임에 비밀이 사라지면 500이고 본문은 `Internal Server Error`(text/plain)뿐이다. 스택트레이스는 응답에 없고 서버 로그에만 남는다.
- 비밀 파생 값(A-L2, 낮음):
  - 무엇이 나오나: `7651dff`의 `trace.records[].args_hash`는 `hmac-sha256(서버 비밀, 인자)`다(S1 응답 12개, S3 7개). 인자는 공개 IR·픽스처에서 정해지므로 공격자는 **(알려진 평문, HMAC) 쌍**을 무인증으로 얻는다. `audit_root`·`record_hash`·`approval_action_hash`도 이 값에서 파생된다.
  - 선택 평문 오라클은 아니다: 입력이 S1·S2·S3와 seed 42로 고정되고 공격자가 인자를 고를 수 없다.
  - 위조 경로도 없다: 이 값을 알아도 멱등 기본 키(HMAC 재계산 필요)나 승인(오너 서명 필요)은 위조할 수 없다. 응답으로 오프라인 사전 대입 표적이 생길 뿐이다.
  - 강한 비밀(현재 파일)이면 실익이 없다. 그러나 기동 검사가 1글자 비밀도 받으므로, 약한 비밀로 배포하면 응답 하나로 비밀이 복원되고 L3 값 사전 대입 방어(M-1)도 함께 무너진다.
  - 수정: trace에서 `args_hash`를 빼거나, 데모 전용 공개 소금으로 계산한 별도 해시를 싣는다(N-1 수정과 같은 방향). 기동 시 비밀 최소 길이(32바이트 이상)를 검사한다.

### A.4 자원 고갈 — **발견 (중간, A-M1)**

로컬 측정(`load.out`, uvicorn 1 워커, 이 박스 기준):

| 측정 | 결과 |
| --- | --- |
| 요청당 시간 / CPU | S1 27.1ms / 26.3ms, S2 8.5ms / 8.0ms, S3 17.8ms / 17.0ms. 응답 7.4KB / 4.6KB / 6.2KB |
| 순차 1,500회 | 27.6s(**54 req/s**), CPU 26.6s(한 코어 포화). RSS 72MB → 73MB(누적 증가 없음) |
| 동시 50, 300건 | 49 req/s, p50 836ms, p99 862ms. 그동안 `GET /demo/health` 최대 **4.8s** |
| 동시 200, 1,000건 | 52 req/s, p50 3.57s, p99 3.72s. `GET /demo/health` 최대 **17.9s** |
| 본문 100MB(패딩 문자열) | 200, 559ms. RSS 79 → **260MB** |
| 본문 9MB(빈 배열 300만 개) | 200, 381ms. RSS 98 → **308MB**(약 23배 증폭) |
| 느린 본문(Content-Length 1000, 일부만 전송) | 11초 뒤에도 연결 유지(서버 측 본문 타임아웃 없음). 다른 요청은 영향 없음(32ms) |
| 메모리·SQLite·감사 로그 누적 | 없음. 런마다 `:memory:`이고, 요청이 끝나면 GC된다. 디스크 기록 없음 |

- 원인:
  - `api.py:38`의 `async def demo_run`이 동기 CPU 작업 `run()`을 **이벤트 루프 스레드에서 `threading.Lock`을 잡은 채** 실행한다(`api.py:50-53`). 런 하나가 도는 동안 같은 프로세스의 모든 요청(헬스체크 포함)이 멈춘다.
  - 앱·uvicorn 어디에도 속도 제한, 동시성 상한(`limit_concurrency`), 본문 크기 상한, 요청 타임아웃이 없다. `request.json()`(`api.py:41`)은 본문 전체를 메모리에 올린 뒤 이벤트 루프에서 파싱한다.
- 영향:
  - 무인증 요청 약 50건/초면 한 코어가 포화되고 헬스체크가 수 초~수십 초 지연된다. 오케스트레이터가 컨테이너를 재시작하거나 데모가 응답하지 않는다.
  - 수백 MB 본문 몇 개를 동시에 보내면 컨테이너 메모리 한도(OOM)에 닿는다(100MB 1건 = +181MB. 동시 다발은 박스 보호를 위해 측정하지 않았고, 이 값에서 추정했다).
  - 기밀성·무결성 영향은 없고 가용성만 해당한다. 그래서 중간으로 판정했다.
- 수정:
  1. `def demo_run`(동기)로 바꾸거나 `await anyio.to_thread.run_sync(...)`로 넘겨 이벤트 루프를 막지 않는다.
  2. 락 대기 대신 `_lock.acquire(blocking=False)`가 실패하면 429/503을 바로 반환한다.
  3. 본문 상한을 1KB로 둔다(정상 본문은 30바이트 내외). `Content-Length`를 먼저 검사하고 스트림을 상한까지만 읽는다.
  4. 응답 캐시: 입력 공간이 3개이고 결과가 결정적이므로, 기동 시 세 시나리오를 한 번 계산해 캐시하면 요청당 CPU가 사실상 0이 된다. "요청마다 새 런"을 꼭 보여야 하면 캐시를 쓰지 않고 1~3번과 속도 제한으로 대신한다.
  5. uvicorn `--limit-concurrency`, `--timeout-keep-alive`, 앞단 프록시의 요청·본문 타임아웃.

### A.5 다른 엔드포인트·MCP 성질 — **통과** (조건부)

- FastAPI 앱의 다른 경로는 `GET /demo/state`·`GET /demo/health`뿐이다. 둘 다 원래 무인증이고, 토큰으로 보호되는 경로는 이 앱에 없다. `/demo/run`은 연결 토큰을 받거나 돌려주지 않는다.
- MCP(`adapters/mcp_server.py`, stdio와 `--http` 127.0.0.1:8765)는 별도 프로세스다. `/demo/run`과 공유하는 것은 서버 비밀과 결정적 run_id 규칙뿐이다.
  - `trace.approvals[].approval_action_hash`는 DEMO_MODE=1 MCP S3 게이트웨이의 action_hash와 같은 값이다. 하지만 같은 값이 이미 공개 픽스처(`fixtures/approvals/s3-*.json`)에 서명과 함께 있다. 새로 약해지는 성질은 없다(이 픽스처 승인이 DEMO MCP에서 통하는 것 자체가 H-5/N-4 문제).
  - `args_hash` 노출은 MCP 멱등 기본 키를 계산하게 해 주지 않는다(서버 비밀 HMAC). 계산하더라도 레인 검사가 먼저다(H-1).
- 약해지는 조건:
  - (a) 같은 호스트·CPU를 MCP와 나눠 쓰면 A.4의 CPU 포화가 MCP 지연으로 번진다.
  - (b) 같은 프로세스에 비데모 경로를 합치면 N-5.
  - (c) 약한 서버 비밀이면 A.3의 HMAC 쌍으로 비밀이 복원되고, 같은 비밀을 쓰는 MCP의 감사 해시 비공개성이 사라진다.

### A.6 배포 권고 (DEMO_MODE=1 공개)

1. **속도 제한·동시성:**
   - 앞단(리버스 프록시) 기준 IP당 1–2 req/s, 버스트 5.
   - 앱은 `run()`을 스레드로 넘기고, 락이 이미 잡혀 있으면 즉시 429를 반환한다.
   - uvicorn `--limit-concurrency 32`.
2. **본문 크기:** 1KB 상한(프록시 `client_max_body_size 1k` + 앱 `Content-Length` 검사). JSON 파싱 오류는 전부 400.
3. **타임아웃:** 프록시의 본문·헤더 수신 10초, 요청 전체 5초.
4. **데모 저장소·키 분리:**
   - 데모 앱은 별도 프로세스·컨테이너로 두고, 비데모 Gateway·MCP와 합치지 않는다(N-5 수정 전까지 필수).
   - **데모 전용 서버 비밀을 운영 비밀과 분리**한다. 데모 비밀은 재현용으로 공개해도 되는 값으로 두고, 운영 HMAC과는 절대 공유하지 않는다. N-1의 실질적 완화책이기도 하다.
   - `GATEWAY_SQLITE_PATH`는 데모 컨테이너에 주지 않는다(현재 코드도 무시함).
5. **응답 필드 최소화:**
   - 계약 합격 비교에 필요한 `verdicts`·`steps_*`·`audit_root`·`pass`만 기본으로 싣는다.
   - `trace`는 `args_hash`를 빼거나 공개 소금 해시로 바꾸고, 쿼리 옵션으로만 반환한다.
   - `state.memory`의 진단 불리언은 유지해도 된다.
6. **기동 검사:**
   - 서버 비밀 최소 길이, 옛 토큰 차단 목록(N-7).
   - `docker_local_check.sh`가 비밀 파일을 `--env-file`로 넘기도록 수정하고, 증거 로그에 커밋 해시를 남긴다(N-8).
7. **바인딩:** Dockerfile은 `0.0.0.0:8000`이다. 공개는 프록시 뒤에서만 하고, 컨테이너 포트는 프록시 네트워크에만 연다.

### A.7 요약

| 항목 | 결과 |
| --- | --- |
| (1) 입력 검증 | 통과. 우회 입력 없음. 깊은 중첩 JSON이 500(A-L1, 낮음) |
| (2) 격리 | 통과. 런·저장소·nonce·감사 분리, 동시 1,300건에서 오염 없음. 전역 레지스트리(N-5)는 프로세스를 합칠 때만 위험 |
| (3) 비밀 노출 | 통과. 값·경로·traceback 0건. trace의 HMAC 평문 쌍 노출(A-L2, 낮음, 약한 비밀 허용과 결합 시 위험) |
| (4) 자원 고갈 | **발견 A-M1(중간)**: 이벤트 루프 차단 + 제한 없음 → 약 52 req/s에서 포화, 헬스체크 17.9s 지연, 9MB 본문이 RSS +210MB |
| (5) 다른 경로·MCP | 통과(조건부). 같은 프로세스·호스트 공유와 약한 비밀이 아니면 약해지지 않음 |
| 높음 이상 | 이 절에서 새로 찾은 것은 없음. 기존 **N-1(높음)**은 `3eb0777`·`7651dff` 후에도 남아 있고 범위가 넓어짐(43/197 실패) |
