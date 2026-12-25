# 범용 AI 게이트웨이 — 3차 보안 확인 (review-3)

- 확인 시각: 2026-12-01 18:16–18:40 KST
- **기준: GitHub `Kairose-master/kakao-ai-gateway` main `e81b7e2`.** 인용은 모두 `파일:줄 @e81b7e2`이고, 경로는 저장소 루트 기준이다(게이트웨이 코드는 `gateway/` 아래).
- **로컬과 원격은 SHA가 다르다.**
  - 로컬 `/workspace/kakao-gateway/gateway`: HEAD `원본 저장소 SHA (gateway, commit): cda9313`(루트 커밋 1개, `git remote` 없음).
  - 원격 main: 커밋 83개 히스토리 위의 `e81b7e2`.
  - 트리 해시를 대조했다. 원격 `gateway/` 트리 `c572c46`의 모든 blob은 로컬 `원본 저장소 SHA (gateway, commit): cda9313`과 같다. 다른 점은 `scripts/docker_local_check.sh` 모드 하나뿐이다(로컬 100755, 원격 100644).
  - 원격 루트의 `plan.md`·`docs/`·`proposal/`·`security/properties.md`·`review/checklist.md`·`qa/repro-report*.md`도 로컬 파일과 blob이 같다. `qa/test-plan.md`·`qa/video-storyboard.md`는 다르다(원격본은 앞 20KB만 받아 스캔).
- **확보 방법:**
  - 저장소가 비공개라 익명 `git clone`은 인증 요구로 실패했고, `github.com` 페이지도 익명으로는 404다.
  - 그래서 GitHub API(읽기 전용)로 트리·커밋·파일을 읽었다. 그다음 blob이 일치하는 로컬 객체로 `/tmp/gw-v3`를 재구성했고, 재구성한 `gateway/` 트리 해시가 원격 `c572c46`과 같음을 확인했다.
  - push·쓰기는 하지 않았다.
- **실행 환경 두 가지:**
  - "비밀 없음": `unshare`로 `/workspace/kakao-gateway-secrets/`를 빈 tmpfs로 가리고, 환경 변수를 비우고, `/tmp`도 격리했다. 새 클론을 받은 심사위원·CI와 같은 조건이다.
  - "서명키만": 비밀 디렉터리는 보이되 `GATEWAY_SERVER_SECRET` 등 환경 변수가 없는 상태다.
  - 비밀값은 이 문서·출력에 적지 않았다(경로만).
- 스크립트·출력은 `/tmp/gw-review4/`에 있다. `/tmp/gw-review*/` 이전 폴더는 건드리지 않았다.

---

## 1. 요약

| 항목 | 판정 | 한 줄 근거 |
| --- | --- | --- |
| N-1 비밀 의존 재현성 | **부분 해결** | `/demo/run`은 비밀 없이 S1·S2·S3 각 10회 pass이고 audit_root가 §18 v3 값과 일치한다. 서버 비밀·HMAC도 제거됐다. 그러나 **새 클론(비밀 디렉터리 없음)에서 테스트는 277개 중 60개 실패**한다(테스트가 저장소 밖 서명키를 읽음) |
| H-1 멱등 | 해결 (잔여 낮음) | 교차 재생은 `lane_mismatch`. 공개 기본키는 run_id를 알면 예측·선점할 수 있지만, run_id가 비노출이라 현재는 불가(R3-5) |
| H-2 | 해결 | 재검증 `args_not_in_plan`. 변이 2건 검출 |
| H-4 적재 권한 | 해결 (잔여 낮음) | 서명 레인 오너·오케스트레이터만 적재하고, 실패한 적재는 계획 상태를 바꾸지 않으며, A의 replay도 유지된다. 시나리오 바인딩은 없다(R3-6) |
| H-5 승인·SQLite | 해결 | 공식 런만 `:memory:`. 그 밖에는 `GATEWAY_SQLITE_PATH`가 없거나 `:memory:`면 기동 거부. run_id 무작위, 파일 0600, 다른 런·nonce 재사용 거부 |
| §14.4 | 해결(plan §18 기준) | 읽은 섹션 전부의 join, 안 읽은 섹션 거부, no read up. 세션의 다른 오염은 라벨에 반영되지 않는다(설계, 낮음) |
| N-2 stdio 토큰 | 해결 | `GATEWAY_STDIO_TOKEN`이 토큰 표에 있어야 기동. 핸드셰이크 테스트가 있고 변이 6건 검출 |
| N-5 키 레지스트리 | 해결 | 인스턴스별 `KeyRegistry`와 컨텍스트 범위. 전역 demo 설정 뒤에도 비DEMO는 `bad_signature`. 알려진 잔여(`mcp_server.py:92`)는 실해 없음 |
| A-M1 자원 | **부분 해결** | 1KB 본문 상한(413), 동시 2슬롯(429), 408/504 타임아웃이 동작한다. 그러나 동시 200에서 `/demo/health`가 7.8초까지 지연되고, 캐시는 없다 |
| A-L1 중첩 JSON | 해결 | 10만 깊이 → 413, 파싱 실패 → 400 |
| SEC-DEMO-TRACE-P02 | 해결 | trace의 L3 참조는 `hdl:` 핸들. 변이 3건 검출 |
| retired.py | 해결 (잔여 낮음) | 해시만 있다. 원격 히스토리의 옛 공개키 5/5와 옛 토큰 5/5가 목록과 일치하고, 토큰 적재·레지스트리·검증 세 곳에서 거부한다. 실제 목록을 고정하는 테스트는 없다 |
| 원격 히스토리(C-1 후속) | **미해결 — 높음** | GitHub main 히스토리에 옛 개인키 5개와 옛 토큰이 올라가 있다(R3-1) |
| docker 스크립트 | 해결(정적) | 서버 비밀 없이 토큰 표를 0600 env-file로 넘긴다. 실행은 못 함(docker 소켓 권한 없음) |

새 발견: 높음 1(R3-1), 중간 3(R3-2·R3-3·R3-4), 낮음 다수(§4).

---

## 2. 테스트·재현 결과

| 실행 | 결과 |
| --- | --- |
| **비밀 없음**, 전체 스위트 10회 | **10회 모두 277 tests / 60 failures**, 같은 실패 집합 |
| 서명키만(서버 비밀·환경 변수 없음), 10회 | **10회 모두 277 passed / 0 failed** — 개발총괄의 "277 passed"는 이 조건이다 |
| 비밀 없음, `/demo/run` S1·S2·S3 각 10회(새로 만든 임의 토큰 표) | 전부 pass. 시나리오별 root 1종이고 응답 바이트도 동일 |
| audit_root vs plan.md §18 v3 | S1 `27183bff…5e5a9996` ✔ / S2 `5a57d162…8fee15d4177` ✔ / S3 `3f48bae7…570579cc0` ✔. steps 7/1, 2/0, 1/2 ✔ |

비밀 없음 조건의 실패 60건:
- 59건은 `FileNotFoundError: /workspace/kakao-gateway-secrets/keys/demo-approver.json`이다. 원인은 `gateway/tests/sign_helpers.py` → `gateway/scripts/resign_fixtures.py:14-15 @e81b7e2`의 기본 비밀 경로다. 서명 승인·Intent를 그때그때 만드는 S1·S3·H-1·H-4·H-5·변이 테스트가 해당한다.
- 1건은 `gateway/tests/test_c1_properties.py:109 @e81b7e2`가 비밀 경로를 하드코딩해서 생긴 `JSONDecodeError`다.

회귀 공격(`/tmp/gw-review4/regress.py`, 서명키만 조건, 55항목) 요약:

```
H1.a/b B·오케스트레이터가 A PAY 재생             => lane_mismatch, data {}
H1.e 노드 없는 도구에 A의 사용 키 / 미사용 키       => idempotency_conflict / args_not_in_plan   (오라클 잔존)
H1.f S1 B 자기 레인에 A의 키                      => idempotency_conflict                    (오라클 잔존)
H1.g/j run_id 무작위 64hex, 감사·Outcome에 run_id 노출 => 없음
H1.k (화이트박스: run_id를 알 때) B가 A의 예측 기본키로 자기 QB 선점 → A의 QA => idempotency_conflict
H4.a B 재적재 후 A replay                         => plan_already_loaded / idempotent_replay ✔
H4.b 오케스트레이터 무서명 선적재 → A 서명 적재       => unsigned_plan / ok ✔
H4.c B가 s3-payment-ext 선적재                    => lane_mismatch ✔
H4.d S3 게이트웨이에 B가 S1 IR(자기 레인 포함) 선적재 => ok, 이후 A의 S3 적재 plan_already_loaded
H4.f 거부된 적재: marking 불변, 감사 seq 0→1(거부 감사 1건)
H5.a/b 비공식 경로 sqlite ':memory:' / 환경 변수 없음 => RuntimeError ✔
H5.c SQLite 파일 모드(umask 022)                   => 0600 ✔
H5.e 픽스처 승인(결정적 run_id) → 무작위 run_id 런  => approval_action_hash_mismatch ✔
H5.f 같은 파일·같은 run_id 두 인스턴스             => 두 번째는 replay·nonce 거부, 결제 1회 ✔
H5.g 다른 파일·같은 명시 run_id                    => 결제 2회(단일 인스턴스 전제 밖)
H5.h/i nonce 변조 / 같은 승인 재제출               => bad_approval_signature / approval_action_hash_mismatch ✔
C1.a 옛 유도키 서명 승인                           => bad_approval_signature, 옛 공개키는 차단 목록에 있음 ✔
C1.c 옛 공개키를 GATEWAY_OWNER_PUBKEYS로           => RuntimeError(retired) ✔
N5.a 비DEMO GW 뒤 DEMO GW + 전역 demo 설정         => 비DEMO 적재 bad_signature ✔
H2.a A가 B의 ref로 WD                              => args_not_in_plan ✔
S14.a/c 런의 감사·상태·pending·/demo/run 응답에서 L3 원문·L3 해시 => 0건 ✔ (value_hash = hdl:…)
S14.d fixtures에 '병원 예약' 원문과 그 SHA-256      => 있음(fixtures/cal/s1.json의 데모 오너 저장소, 설계상)
S14.e 픽스처 value_hash = opaque_handle(H(42,S1,run), 0, "calendar:owner-A:s1") 재계산 성공(내용이 아니라 슬롯 메타데이터)
S144.a doc 전체(n1 포함) 읽고 c1,c2만 병합         => LOW ✔
S144.b 안 읽은 n1 병합                             => args_not_in_plan ✔
S144.c 다른 곳에서 LOW 오염된 세션이 읽은 HIGH 섹션 병합 => HIGH (설계: 읽은 섹션 join)
M3 B가 유발한 철회                                 => transition_not_in_plan, 철회 없음 ✔
L1/M7 추가 인자·Intent 없는 CA => ok / L3 대문자 접두 => transition_not_in_plan / L4 owner-Z vs owner-A => args_not_in_plan vs no_read_up
```

`/demo/run` 입력 공격(`input_attack.py`)과 부하(`load.py`, 127.0.0.1 임시 포트 uvicorn 1워커):
- 입력: 3차와 같다(우회 없음). 그 밖의 결과:
  - 10만 깊이 중첩과 10만 자리 정수 → 413.
  - 1KB 초과(고정 길이·chunked) → 413.
  - `Content-Length: -1` → 400.
  - 1KB 안의 500 깊이 중첩 → 200 정상.
  - 응답·헤더에 비밀·토큰·경로 0건, `hmac-sha256` 0건.
- 부하:

| 측정 | 2차(7651dff) | 3차(e81b7e2) |
| --- | --- | --- |
| 요청당 CPU S1/S2/S3 | 26/8/17ms | 28/8/18ms |
| 순차 1,500회 | 54 req/s, RSS 72→73MB | 54–56 req/s, RSS 74→74MB |
| 동시 50, 300건 | 모두 200, p99 862ms, health 최대 4.8s | 200 47건 / **429 253건**, p99 571ms, health 최대 **0.29s** |
| 동시 200, 1,000건 | p99 3.7s, health 최대 17.9s | 200 284건 / 429 716건, p99 **7.6s**, health 최대 **7.8s** |
| 본문 100MB / 빈 배열 9MB | 200, RSS +181MB / +210MB | **413**, RSS 변화 없음 |
| 느린 본문 | 11초 넘게 유지 | **408 Request Timeout**(5초) |

---

## 3. 항목별 diff·테스트·변이

**변이 방법:** `/tmp/gw-review4/mutate.py`가 원본 사본에 문자열 치환 1–2개를 넣고, 서명키만 조건에서 전체 스위트를 돌린다.

| 항목 | 코드(@e81b7e2) | 변이(체크 끄기) → 실패 테스트 수 |
| --- | --- | --- |
| H-4 적재 권한 | `gateway/gateway/enforce.py:261-263` | 권한 검사 제거 → 2 |
| H-4 실패 시 상태 불변 | `enforce.py:264-267` | 실패해도 plan 저장 → 10 |
| H-5 SQLite 필수 | `enforce.py:129-136` | `:memory:`로 대체 → 8 |
| H-5 run_id 무작위 | `enforce.py:139` | 결정적 run_id → 5 |
| H-5 0600 | `gateway/gateway/persist.py:20-28` | 0644 → 1 |
| H-5 nonce / run_id 바인딩 | `gateway/gateway/approval.py:203-206` | 각각 제거 → 1 / 1 |
| §14.4 라벨 = 읽은 섹션 join | `gateway/gateway/memory.py:170-195` | 고른 섹션만 join → 18 |
| §14.4 안 읽은 섹션 거부 | `memory.py:188-190` | 제거 → 1 |
| §14.4 no read up | `gateway/gateway/labels.py:58-62` | 제거 → 9 |
| N-2 stdio 토큰 검사 | `gateway/adapters/mcp_server.py:165-177` | 표 멤버십 검사 제거 → 6 |
| N-5 인스턴스 범위 | `enforce.py:143`, `_key_scope` | 범위 제거(전역 사용) → 3 |
| N-5 비DEMO 데모키 거부 | `gateway/gateway/crypto.py:89-136` | 데모키도 신뢰 → 2 |
| N-1 핸들 → 내용 해시 | `enforce.py:521-534, 583-586, 647-650` | value_hash를 content_hash로 → 6 |
| N-1 감사 args 원문 해시 | `enforce.py:393-395` | → 3 |
| H-2 오너 범위 조회 | `memory.py:136-137` | 전 오너 검색 → 2 |
| M-3 행위자 읽기 이력 | `enforce.py:801-809` | 인자 ref 포함 → 2 |
| H-1 레인 검사 선행 | `enforce.py:415-417` | 레인 거부 제거 → 4 |
| A-M1 본문 1KB | `gateway/gateway/api.py:31` | 10^9 → 1 |
| A-M1 슬롯 2 / 타임아웃 5초 | `api.py:32-33` | 10^6 → **0 / 0** (테스트가 상수를 monkeypatch함) |
| A-L1 RecursionError | `api.py:74` | 제거 → **0** (1KB 상한 아래 깊이로는 재귀 한계에 닿지 않아 실해 없음) |
| 차단 목록 판정 함수 | `gateway/gateway/retired.py:34-39` | 토큰 / 공개키 항상 False → 2 / 3 |
| 차단 목록 **실제 값** | `retired.py:12-27` | 두 목록 비움 → **0** (테스트는 합성 값만 씀. 실제 값과 히스토리의 일치는 이 리뷰에서 직접 확인) |

**diff 요지**(7651dff → e81b7e2, 로컬 히스토리가 재작성되어 커밋 단위 diff 대신 트리 diff로 확인):
- `approval.py:27-32`: `server_hmac`을 제거하고 `opaque_handle`과 공개 `hash_json`을 쓴다.
- `enforce.py:128-153`: `_official_demo`, SQLite 필수, `KeyRegistry`.
- `enforce.py:393-401`: L3 ref 결속과 공개 기본키 `hash_json([actor, lane, run_id, intent_hash])`.
- `api.py:31-97`: 스트림 본문 상한, 세마포어, executor, 타임아웃.
- `crypto.py:89-205`: `KeyRegistry`, `use_key_registry`, 차단 키.
- `types.py:38-40`: 옛 토큰 거부.
- `mcp_server.py:165-177`: stdio 토큰.
- `memory.py:163-215` / `labels.py:58-70`: BLP.
- `persist.py:20-28`: 0600·O_NOFOLLOW.

---

## 4. 새 발견

### 높음

**R3-1. GitHub main 히스토리에 옛 개인키 5개와 옛 연결 토큰이 올라가 있다**
- 근거(원격 API로 확인, 값은 기록하지 않음):
  - `eac79cb`("Add S3 IR fixtures and published demo Ed25519 keys")와 `2b559be`("Add owner demo Ed25519 keys…")가 `gateway/fixtures/keys/*.json`에 `private_key_hex`를 **추가**한다(5개).
  - `2ea78a2`(batch 15/30)와 `c0cb2a7`(batch 16/30)이 이를 제거한다.
  - `gateway/gateway/types.py`의 첫 원격 버전(`429680b`)에는 옛 데모 토큰 문자열 5개(카나리 포함)가 있다.
  - main 히스토리는 83커밋이고, 로컬은 재작성(`cda9313` 1커밋)됐지만 원격은 그렇지 않다.
- 플랜 위반: plan.md §18 C-1("GitHub에 올릴 때는 … 현재 파일만 올린다. 개인키가 들어간 … 히스토리는 올리지 않는다")과 2차 권고(§6)에 어긋난다.
- 완화 요소:
  - 현재 저장소는 비공개다(익명 404).
  - 히스토리의 옛 공개키 5개는 모두 `retired.py` 목록과 일치하고, 레지스트리·검증·환경 변수 경로에서 거부된다(C1.a/C1.c). 옛 토큰 5개도 목록과 일치해 기동이 거부된다.
  - 현재 트리에 남은 옛 토큰 문자열은 마스킹용 카나리뿐이다(자격 증명 아님).
- 위험:
  - 제출을 위해 공개하거나 심사위원을 협업자로 넣는 순간, 누구나 옛 커밋을 체크아웃해 "서명이 유효한" 승인·IR을 만들 수 있다(그 커밋의 코드는 옛 키를 신뢰한다).
  - 비밀 스캐너 경보, 포크·캐시로 회수할 수 없게 되는 문제도 생긴다.
  - **`gitleaks 8.28` 기본 규칙은 이 형식(`private_key_hex` 64-hex)을 못 잡는다.** 키가 든 커밋 패치 4개를 넣어도 "no leaks found"였다. "push 전 gitleaks 통과"는 근거가 되지 않는다.
- 권고(제출 전 1순위, 사용자 결정 필요):
  1. 원격을 현재 트리 하나짜리 히스토리로 교체한다. 새 비공개 저장소를 만들어 orphan 커밋 하나를 올리는 것이 가장 안전하다. 같은 저장소에 force-push하는 경우에는 열린 PR·포크·태그 ref를 먼저 확인한다.
  2. 공개 전에는 GitHub에 캐시된 커밋 뷰 정리를 요청할지 결정한다.
  3. gitleaks에 커스텀 규칙(`private_key_hex"\s*:\s*"[0-9a-f]{64}"`, `tok_[A-Za-z0-9_]{12,}`)을 추가하고 원격 전체 히스토리로 다시 스캔한다.

### 중간

**R3-2. 새 클론에서 테스트를 재현할 수 없다(서명키 의존). 개발총괄의 "비밀 없이 277 passed"는 사실과 다르다**
- 근거:
  - 비밀 디렉터리가 없으면 10회 모두 60/277 실패한다(§2).
  - `gateway/scripts/resign_fixtures.py:14-15`가 기본으로 `/workspace/kakao-gateway-secrets/keys`를 읽고, `gateway/tests/sign_helpers.py`가 이를 쓴다.
  - `gateway/tests/conftest.py:13-16`과 `gateway/tests/test_c1_properties.py:109`는 비밀 경로를 하드코딩한다.
- 정확한 사실: "서버 비밀 없이(서명키는 있음) 277 passed"이고, 이는 확인했다. `/demo/run` 재현(10회, §18 값)은 비밀 없이도 성립한다.
- 수정:
  - 테스트 세션 시작 시 임시 Ed25519 키 쌍을 만들어 `GATEWAY_SECRETS_DIR`(tmp)와 테스트용 레지스트리(`extra_pubkeys`)에 넣는다.
  - 커밋된 픽스처 승인은 "다시 만들어 바이트 비교"가 아니라 "공개키로 검증"하는 테스트로 바꾼다.
  - 하드코딩 경로를 제거한다.
  - 목표: 새 클론 + `DEMO_MODE=1`과 임의 토큰 표만으로 277 통과.

**R3-3. 실제 연결 토큰이 테스트 ID에 그대로 들어간다**
- 근거:
  - `gateway/tests/test_h4_properties.py:33`이 `@pytest.mark.parametrize("loader", [A, DEMO_TOKENS["orchestrator"]])`로 토큰 값을 파라미터로 쓴다.
  - pytest가 이 값을 테스트 ID(`…can_load[<토큰>]`)로 만든다. 그래서 `pytest -v`, `--junitxml`, CI 로그와 아티팩트, 실패 보고에 **로컬 토큰 표의 실제 값**이 남는다.
  - 이 리뷰의 junit·변이 출력에서 재현했다. 해당 산출물(`/tmp/gw-review4/` 36개 파일)은 즉시 가렸다(redact).
- 수정: `ids=["owner-A", "orchestrator"]`로 바꾸거나 행위자 이름을 파라미터로 받는다. 이미 생성된 CI 로그가 있으면 토큰을 교체한다.

**R3-4. A-M1 부분 해결 — 동시 요청이 몰리면 이벤트 루프가 여전히 밀린다**
- 근거:
  - 동시 200 연결, 1,000건에서 `/demo/health`가 최대 7.8초, 200 응답의 p99가 7.6초였다(429는 716건).
  - 실행 슬롯이 2개여도 GIL을 잡는 CPU 작업 2개와 연결 200개 처리가 한 프로세스에서 경쟁한다.
  - plan이 언급한 `(scenario, seed)` 캐시는 구현되지 않았다(`api.py`·`demo.py`에 캐시 없음).
  - 슬롯·타임아웃 상수를 바꿔도 실패하는 테스트가 없다(§3).
- 수정:
  - 결과 캐시를 둔다(응답 바이트 동일성은 이미 10회로 확인됨).
  - 앞단에서 IP당 속도 제한을 건다(`docs/deployment.md`에 기재됨). 헬스체크는 별도 프로세스나 앞단에서 처리한다.
  - 슬롯 수·타임아웃 기본값을 고정하는 테스트를 추가한다.

### 낮음

| ID | 내용 | 근거(@e81b7e2) | 제안 |
| --- | --- | --- | --- |
| R3-5 | 공개 기본 멱등키가 예측 가능하고, 멱등 저장소 PK가 `(run_id, client_key)`로 행위자 간 공유된다 → run_id를 알면 B가 A의 다음 기본키를 자기 레인에서 먼저 써서 A의 정상 호출을 `idempotency_conflict`로 만든다(H1.k). 명시 키 존재 오라클도 남아 있다(H1.e/f). 현재 run_id는 무작위이고 응답·감사에 나오지 않아 실해는 없다. 단 **MCP 승인 흐름을 위해 run_id를 공개하면 중간**이 된다 | `gateway/gateway/enforce.py:398-401, 422`, `gateway/gateway/persist.py:38, 52-60` | PK를 `(run_id, actor, client_key)`로 바꾸거나, 클라이언트 키를 서버에서 `hash(actor, lane, key)`로 네임스페이스화 |
| R3-6 | `load_plan`이 시나리오를 바인딩하지 않는다. S3 게이트웨이에 B가 서명된 S1 IR을 먼저 적재하면 `ok`이고, 이후 A의 S3 적재가 막힌다(H4.d). MCP는 기동 시 적재하고 API에는 적재 경로가 없어 현재 창은 없다 | `enforce.py:252-270` | `plan.scenario == self.scenario_id` 검사, 또는 적재를 생성자에 묶기 |
| R3-7 | MCP 경로의 run_id는 무작위인데 외부에 알릴 수단이 없다. 그래서 오너가 MCP 런용 승인을 만들 수 없고, 픽스처 승인은 결정적 run_id에 묶여 `approval_action_hash_mismatch`다. 결국 MCP로는 S3 결제를 끝낼 수 없다(기능 공백). R3-5와 함께 설계해야 한다 | `gateway/adapters/mcp_server.py:80-98`, `enforce.py:139` | run_id를 pending 응답에 넣기 전에 R3-5부터 수정 |
| R3-8 | 공개 SHA-256 `args_hash`는 L3가 아닌 인자(L2 수신자·금액·메시지)에 대해 사전 대입이 가능하고, `/demo/run` trace와 감사에 노출된다. 데모 값은 공개 픽스처라 실해는 없다 | `gateway/gateway/approval.py:31-32`, `gateway/gateway/demo.py` trace | 운영 경로에서는 L2 이상 인자도 핸들로 바꾸기 |
| R3-9 | 핸들 입력이 공개이고 엔트로피가 낮다. 공식 런의 핸들은 `(H(42,S,run), seq, slot)`을 열거하면 어느 오너·슬롯인지 드러난다(S14.e). 내용은 드러나지 않는다 | `approval.py:27-28` | 허용. 비공식 런은 무작위 run_id라 연결 불가 |
| R3-10 | §14.4 병합 라벨은 다른 곳에서 생긴 세션 오염(LOW)을 반영하지 않는다(S144.c HIGH). plan §18 정의대로이고, 병합 내용이 섹션 원문뿐이라면 데이터 흐름상 맞다 | `memory.py:170-195` | 문서에 한계 명시 |
| R3-11 | 차단 목록 실제 값을 고정하는 테스트가 없다(목록을 비워도 0건 실패) | `gateway/tests/test_key_registry_properties.py` | 옛 공개키·토큰의 **해시**만으로 목록 크기·포함을 고정하는 테스트 |
| R3-12 | `conftest`가 고정 경로 `/tmp/gw-test-tokens.json`을 쓴다(공유 `/tmp`에서 선점·심볼릭 링크 가능) | `gateway/tests/conftest.py:18-25` | `tmp_path_factory` 사용 |
| R3-13 | docker 증거 로그의 커밋 `60572d4`는 원격 83커밋에도, 로컬에도 없다(재작성 전 커밋). 원격의 스크립트 모드는 644 | `gateway/docs/evidence/docker-check.log:2`, `gateway/scripts/docker_local_check.sh` | 제출 SHA로 다시 실행해 교체, `chmod +x` 커밋 |

---

## 5. 그대로 남은 항목(1·2차)

| 항목 | 상태 | 근거 |
| --- | --- | --- |
| M-3 | 해결 | 재현 시 철회 없음, 변이 2건 검출 |
| M-4 절대 seq 만료 | 미해결 | `enforce.py:629` |
| M-5 오너 일괄 L3 clearance | 미해결(명시화) | `enforce.py:171-172` |
| M-7 Intent 비집행 / L-1 추가 인자 | 미해결 | 재현 `ok` |
| L-2 S1 slot 상수 | 미해결 | `gateway/fixtures/ir/s1-meeting.json:255/275/295` |
| L-3 접두 대소문자 / L-4 존재 오라클 | 미해결(fail-closed) | 재현 |
| L-6 SQLite 평문 | 미해결 | `gateway/gateway/memory_sqlite.py:15-18` |
| S3-P03 실제 이그레스 통제 | 약함 유지 | `gateway/tests/test_s3_properties.py:147` |

---

## 6. 비밀 스캔

- 대상:
  - 재구성 원격 트리 전체(152개 파일; `gateway/`·`plan.md`·`docs/`·`proposal/`·blob이 같은 `security/`·`review/`·`qa/` 파일 + 원격 `qa` 2개 파일의 앞 20KB).
  - 원격 히스토리 중 키 파일을 건드린 커밋 4개의 패치, 첫 `types.py`.
  - 로컬 `cda9313`.
- 도구: `gitleaks 8.28`(redact) + 자체 패턴(PEM 개인키, `private_key_hex`+64hex, GitHub/AWS/Slack/OpenAI형, 현재 비밀 파일 값 일치, 히스토리 옛 개인키 일치). 출력은 위치·개수뿐이다.
- 결과:
  - **현재 트리**: 현재 비밀(토큰·서명키·옛 서버 비밀) 0건, 옛 개인키 0건, gitleaks 0건.
  - **원격 히스토리**: 옛 개인키 5개(R3-1). gitleaks는 0건으로 **미검출**.
- 범위 한계: 원격 83커밋 전체 패치는 받지 않았다. 키·토큰 경로를 건드린 커밋만 경로 필터로 찾아 확인했다. 전체 히스토리 스캔은 히스토리 교체 뒤 새 저장소에서 커스텀 규칙으로 하기를 권한다. `old-git.tar`는 열지 않았다.

---

## 7. 제출(12/11) 전 권고 순위

1. **원격 히스토리 교체(R3-1)**: 현재 트리 하나짜리 새 히스토리로 바꾸고, 커스텀 규칙 gitleaks로 재스캔한다. 공개·심사 공유 전에 반드시 해야 한다.
2. **테스트 재현성(R3-2)**: 임시 테스트 키와 검증 방식 픽스처 테스트로 바꾸고 하드코딩 경로를 제거한다. "새 클론 + DEMO_MODE·토큰만 → 277 통과"를 CI로 고정한다.
3. **토큰이 든 테스트 ID 제거(R3-3)**, 그리고 이미 생긴 로그가 있으면 토큰을 교체한다.
4. **A-M1 마무리(R3-4)**: 결과 캐시, 앞단 속도 제한, 헬스체크 분리, 슬롯·타임아웃 고정 테스트.
5. run_id를 공개하기 전에 멱등 PK에 행위자를 넣고(R3-5) `load_plan`에 시나리오를 바인딩한다(R3-6).
6. docker 증거를 제출 SHA로 다시 만들고(R3-13), 차단 목록 고정 테스트를 넣는다(R3-11).
7. 남은 M-4·M-5·M-7·L-1·L-6은 심사 문서에 "알려진 한계"로 적는다.

---

## 3차 보완 확인 (0c4a06b)

- 확인 시각: 2026-12-01 19:04–19:30 KST
- 범위: R3-2, R3-3, R3-4, 지난번에 못 잡은 변이 4개. R3-1은 사용자 결정을 기다리는 중이라 판정만 **보류**로 둔다.
- **기준: GitHub main `0c4a06b`.** 인용은 `gateway/` 기준 `파일:줄 @0c4a06b`이다.
- **원격과 로컬의 관계:**
  - 원격 `gateway/` 트리 `ece46d0`의 blob은 로컬 커밋 `8e9560b`와 모두 같다. 모드 2개만 다르다(`scripts/docker_local_check.sh`·`scripts/repro_10x.sh`가 로컬은 755, 원격은 644).
  - 원격 `plan.md`도 로컬과 같다(blob `f5897e0`).
  - 이 내용으로 `/tmp/gw-v3b`를 다시 만들었고, 트리 해시가 `ece46d0`으로 일치했다.
  - 확인 시점의 로컬 HEAD는 그 뒤의 `4eea1e3`(19:08 KST, 원격에 없음)이고, 작업 트리에는 개발 측의 미커밋 변경 3개가 있었다. 이 리뷰의 대상이 아니다.
  - push는 하지 않았다.
- 작업 파일은 `/tmp/gw-review5/`에 있다.
- 격리 환경:
  - `unshare`로 `/workspace/kakao-gateway-secrets`와 `/home/box`를 빈 tmpfs로 가렸다.
  - `/tmp`는 격리 폴더로 바꿨다. 환경 변수는 `env -i`로 비우고 `HOME=/nohome`으로 두었다.
  - 별도 사용자 계정은 쓰지 않았다(사용자 네임스페이스에서는 uid 전환이 불가해 경로를 가리는 방식을 썼다).
  - 안에서 `ls`로 두 디렉터리가 비어 있음을 확인했다.

### 요약

| 항목 | 판정 | 한 줄 근거 |
| --- | --- | --- |
| R3-1 원격 히스토리 | **보류(사용자 결정 대기)**, 존재 증거 확정 | 새 커스텀 규칙이 히스토리의 옛 개인키 5개를 잡는다. 추가 커밋 2개와 삭제 커밋 2개가 모두 `0c4a06b`에서 도달 가능하다 |
| R3-2 테스트 재현성 | **해결** | 격리 환경에서 10회 모두 311 passed. 임시 키는 테스트 전용이고 audit_root에 섞이지 않는다 |
| R3-3 토큰이 든 테스트 ID | **해결** (잔여 낮음 2) | `-vv`·junit 21개에서 실제 토큰·키 0건. ids는 행위자 이름. 교체된 운영 토큰은 저장소에 없음 |
| R3-4 A-M1 | **해결** (잔여: 단일 워커 HTTP 계층 한계) | 캐시·single-flight·슬롯 우회가 동작한다. 동시 200의 꼬리 지연은 `/demo/health`만 보낼 때와 같아, 데모 실행 때문이 아니다 |
| 변이 4개 | **해결** | 4개 모두 해당 테스트가 실패한다. 다만 새로 넣은 토큰 해시 4개를 지우는 변이는 통과한다(낮음) |
| `.gitleaks.toml` | **부분** — 새 발견 R3b-1(중간) | 키 규칙은 히스토리를 잡는다. 하지만 토큰 규칙의 허용 목록이 히스토리의 옛 토큰 4개를 그대로 허용하고, 설정 파일이 기본 규칙(PEM·GitHub 토큰 등)을 끈다 |
| docker 증거 | **해결(정적)** | 로그가 원격 `800139d`를 가리키고 그 커밋은 main에 있다. `0c4a06b`는 로그 파일 하나만 바꿨다. 로그의 root 3개는 §18과 일치한다 |

### 1. R3-2 — 격리 환경 10회 실행

| 실행 | 결과 |
| --- | --- |
| 전체 스위트 10회(격리) | **10회 모두 311 passed / 0 failed** (10.1–10.6초) |
| 공식 `run()` S1·S2·S3, 새 프로세스 10회 | 30/30 pass, audit_root가 §18 v3와 일치, steps 7/1, 2/0, 1/2 |
| conftest의 임시 키 준비 **뒤** 같은 프로세스에서 공식 `run()` 10회 | 30/30 일치 — 임시 키·재서명 픽스처가 결정적 root에 섞이지 않는다 |
| API(TestClient) 3회씩 × 10프로세스 | 모두 200, 바이트 동일, §18 일치 |

- **임시 키 경로:**
  - 테스트 전용이다. `tests/sign_helpers.py:34-88 @0c4a06b`이 공식 픽스처를 tmp로 복사해 세션 키를 만들고(`:46`) 그 사본만 다시 서명한다.
  - `tests/conftest.py:38-58`은 `_official_demo`가 아니고 `fixtures` 인자를 주지 않은 Gateway만 사본을 쓰도록 `Gateway.__init__`을 감싼다.
  - 공식 데모는 `gateway/demo.py:343-344`(`_official_demo=True`)로 패키지 픽스처를 그대로 쓴다.
- **런타임 서명 경로는 부활하지 않았다:**
  - `gateway/`·`adapters/`에 `Ed25519PrivateKey`·`sign(`·`resign`·`GATEWAY_TEST_*` 참조가 없다(rg). 주석과 `demo.py:385`의 `SystemExit` 안내만 있다.
  - 공개키 파일에 `private_key_hex`가 있으면 적재를 거부한다(`gateway/crypto.py:43-44`).
  - Docker 이미지는 `tests/`·`scripts/`를 복사하지 않는다(`Dockerfile:23-26`).
- **설계 변화(낮음):**
  - `gateway/enforce.py:166`이 이제 `KeyRegistry(fixture_keys=self.fixtures / "keys")`다. DEMO_MODE에서는 Gateway에 넘긴 픽스처 디렉터리의 공개키를 신뢰한다는 뜻이다.
  - 운영 경로(`api.py`·`mcp_server.py`)는 `fixtures` 인자를 넘기지 않는다. 비DEMO에서는 데모 키를 걸러낸다(`crypto.py:118-120`). 그래서 실해는 없다.
- **공식 서명 픽스처 검증:** 다른 테스트는 모두 재서명 사본을 쓴다. 커밋된 공식 서명은 SEC-C1-P05(`tests/test_retired_and_official_keys.py:23-36`)와 공식 데모 root 테스트만 지킨다. 공식 서명을 1바이트 바꾸는 변이는 SEC-C1-P05가 잡았다(§4).
- 잔여(낮음): 테스트가 끝나도 `/tmp/gw-test-fixtures-<pid>/.signing-keys`(0700/0600, 테스트 키)와 `/tmp/gw-test-tokens-<pid>.json`이 지워지지 않는다. 11번 실행에 32개·22개가 쌓였다. `tmp_path_factory`를 쓰거나 세션 종료 때 지우기를 권한다.

### 2. R3-3 — 테스트 출력의 토큰·키

- **스캔 결과:**
  - 격리 환경의 `pytest -vv` 로그와 junit XML 21개(10회 + `-vv` 1회)를 rg와 값 대조로 훑었다. 현재 운영 토큰·서명 개인키·서버 비밀 값은 **0건**이다.
  - `tok_` 12자 이상 리터럴과 `private_key_hex` + 64hex도 0건이다.
  - H-4 테스트 ID는 `[owner-A]`·`[orchestrator]`이다(`tests/test_h4_properties.py:33`).
- **토큰표:** 테스트 토큰표는 세션마다 `tok_test_<랜덤>`으로 만든다(`tests/conftest.py:21-35`).
- **retired.py:**
  - `gateway/retired.py:12-22`의 토큰 해시가 5개에서 9개가 됐다. 모두 64-hex이고 원문은 없다.
  - 5개는 히스토리의 옛 토큰 5개와 일치하고, 4개는 새로 들어간 것이다.
  - 현재 비밀 디렉터리의 토큰 4개는 목록에 **없다**(교체 뒤 값). `tokens.json`의 수정 시각은 18:44 KST로 교체 주장과 맞는다.
  - 새 해시 4개가 교체 전 값의 해시인지는 옛 원문을 남겨 두지 않아 대조하지 못했다.
  - 공개키 해시 5개는 히스토리의 옛 개인키 5개에서 유도한 공개키와 모두 일치한다.
- **저장소 스캔:** `/tmp/gw-v3b` 전체에서 현재 운영 토큰·서명 개인키·서버 비밀 값 0건.
- **같은 조건 재현:**
  - 실제 비밀 디렉터리가 보이는 상태에서 `GATEWAY_CONNECTION_TOKEN=<비밀 디렉터리>/tokens.json`(정확한 경로)으로 돌렸다. conftest가 합성 표로 바꿔 넣고, 출력·junit 노출은 0건이었다.
- **잔여(낮음) R3b-2:**
  - conftest는 정확히 같은 경로 문자열일 때만 운영 토큰표를 거부한다(`tests/conftest.py:31-35`).
  - `<비밀 디렉터리>/keys/../tokens.json`처럼 다른 경로 표기를 쓰거나, CI가 운영 토큰표를 다른 경로로 넘기면 테스트가 **운영 토큰으로** 돈다. 재현 결과 `DEMO_TOKENS`가 운영 표와 같았다.
  - 통과할 때 출력 노출은 0건이었다. 하지만 실패 메시지와 assert 내부 표시에는 값이 찍힐 수 있다.
  - 권고: 환경 변수와 상관없이 테스트에서는 항상 합성 표를 쓴다.

### 3. R3-4 — 동시 200 재측정과 캐시 점검

- **측정 조건:**
  - 127.0.0.1 임의 포트에서 uvicorn 1워커, 합성 토큰을 썼다. 외부 대상은 없다.
  - 부하 클라이언트(httpx async)가 같은 8코어 박스에 있다.
  - 스크립트는 `/tmp/gw-review5/load5.py`·`load5b.py`다.

| 측정 | p50 | p99 | 상태 코드 | `/demo/health` 지연(부하 중) |
| --- | --- | --- | --- | --- |
| 콜드(빈 캐시), 동시 200, 1,000건 | 422ms | 5.5s | 200 973 / 429 27 | p50 63ms, 최대 2.2s |
| 웜, 동시 200, 1,000건 | 363–403ms | 5.4s | 200 1,000 | p50 2–3ms, 최대 3.5–4.8s |
| 웜·혼합(유효 / 2KB / 잘못된 시나리오 / seed 43) | 374ms | 5.5s | 200 250 / 413 250 / 400 500 | p50 2ms, 최대 4.2s |
| 2KB 본문만, 동시 200, 400건 | 769ms | 4.4s | 413 400 | 최대 1.9s |
| **기준선: `/demo/health`만**, 동시 200, 1,000건 | 392–416ms | 5.3–5.5s | — | (요청 자체) |
| 콜드 3키 동시(슬롯 2) × 5회 | ~33ms | — | 매번 200 2 / **429 1** | 최대 10ms |
| 웜 순차 300건 | 1ms | 2ms | 200 300 | 3ms |

- **판단:**
  - 3차 측정(health 최대 7.8초, `/demo/run` p99 7.6초)보다 나아졌다.
  - 무엇보다 `/demo/run`의 꼬리 지연이 **`/demo/health`만 보낼 때와 같다**(p99 ≈ 5.4초). 데모 실행이 이벤트 루프를 막아서가 아니다. 1워커가 200개 동시 연결을 받는 HTTP·연결 수립 처리량(약 160 req/s, 같은 박스 클라이언트 포함)의 한계다.
  - health는 `async`이고 데모 작업을 기다리지 않는다(`gateway/api.py:165-167`).
  - 남은 꼬리 지연은 배포 쪽 과제다. 앞단 프록시의 연결 수·속도 제한이나 워커 증설로 다룬다(`docs/deployment.md`).
- **캐시 구현(`gateway/api.py:47-95, 128-150 @0c4a06b`):**
  - 키는 검증을 통과한 `(scenario, seed)`이고 seed는 42만 허용한다. 그래서 키가 3개를 넘을 수 없다.
  - 히트는 슬롯을 잡지 않는다(`:131-147`). 같은 키의 첫 계산은 `_in_flight` Future를 함께 기다린다. 성공한 본문만 넣는다(`:91`).
- **키 혼동(인프로세스 점검, `cache_check.py`):**
  - S1/42를 캐시한 뒤 들어온 `seed: true`, `42.0`, `"42"`, `43`, `"s1"`, `"S1 "`, 중복 키 `{"seed":42,"seed":43}`은 모두 400이다.
  - 중복 키 `{"seed":43,"seed":42}`와 여분 필드는 마지막 값 기준 S1/42로 200이 되고, 같은 S1 root를 돌려준다. JSON의 마지막 값 우선이라 키 혼동은 아니다.
  - 캐시 키는 `('S1',42)`·`('S2',42)`뿐이었다.
  - 캐시 키를 scenario와 무관하게 바꾸는 변이는 15개 테스트가 잡았다.
- **오염과 에러 캐시:**
  - `run()`이 처음에 예외를 내면 500이 나가고, 캐시·`_in_flight`는 비고 슬롯은 2로 돌아온다. 재시도하면 200을 계산해 캐시한다(SEC-AM1-P05와 일치).
  - 4xx는 캐시 경로에 닿지 않는다.
  - 참고(낮음): 200이지만 `pass: false`인 본문도 캐시된다. 공식 런은 결정적이라 실해가 없다.
- **고유값 재사용(H-1·H-5 가정):**
  - `/demo/run` 응답에는 `run_id`·nonce·시각·멱등키 필드가 없다(응답 필드 전수 확인).
  - 공식 런은 원래 결정적 run_id와 `:memory:`를 쓰는 격리 런이라 캐시해도 결과가 같다.
  - 캐시는 응답 바이트와 state 사본만 보관한다. Gateway 객체·멱등 저장소·승인 nonce는 공유하지 않는다.
  - 비공식 Gateway(MCP·SQLite)는 캐시를 거치지 않고, 인스턴스마다 run_id가 다르다(확인).
  - 그래서 캐시가 H-1·H-5 가정을 깨지 않는다.

### 4. 변이 — 격리 환경, 전체 스위트

| 변이 | 위치 @0c4a06b | 실패 테스트 |
| --- | --- | --- |
| AL1: `except (ValueError, RecursionError)` → `except ValueError` | `gateway/api.py:120` | **SEC-AM1-P07** (`test_am1_p07…`) |
| AM1 슬롯 2 → 10^6 / 2 → 3 | `api.py:45` | **SEC-AM1-P06** / SEC-AM1-P06 |
| AM1 타임아웃 5 → 10^6 / 5 → 6 | `api.py:44` | **SEC-AM1-P06** / SEC-AM1-P06 |
| RET 두 목록 비우기 | `gateway/retired.py:12-31` | **SEC-RET-P03** |
| RET 공개키 해시 1개 삭제(고정되지 않은 것) | `retired.py:27` | SEC-RET-P03(개수 `== 5`) |
| RET **새 토큰 해시 4개 삭제** | `retired.py:12-22` | **없음(311 통과)** — 토큰 목록은 `>= 5`와 옛 해시 1개만 고정(`tests/test_retired_and_official_keys.py:16-19`) |
| 공식 서명 픽스처 1바이트 변조 | `fixtures/sigs/s2b-document-send.sig.json` | **SEC-C1-P05** |
| 캐시 키 혼동 `key = ("S", seed)` | `api.py:129` | 15개(데모 root·trace·AM1-P02/P03/P04) |
| 캐시 끄기 | `api.py:91` | SEC-AM1-P02, P03 |

- 지난번 못 잡던 변이 4개(AL1-recursion, AM1-slots, AM1-timeout, RET-lists-empty)는 이제 모두 잡힌다.
- 잔여(낮음) R3b-3: 교체된 운영 토큰 해시 4개는 어떤 테스트도 고정하지 않는다. 다시 지워져도 테스트가 통과한다. 토큰 목록도 `== 9`와 해시별 포함 검사로 고정하기를 권한다.

### 5. `.gitleaks.toml`과 히스토리

- **도구와 대상:**
  - `gitleaks 8.28`에 `--config gateway/.gitleaks.toml --redact`를 썼다.
  - 히스토리 자료는 읽기 전용 API로 받은 원격 커밋 4개의 패치와 `429680b`의 `types.py`다.
  - 합성 샘플은 랜덤 값으로 만들었다. 옛 토큰 원문은 쓰지 않았다.
- **결과:**

| 대상 | 결과 |
| --- | --- |
| 합성: JSON `private_key_hex` 64-hex(들여쓰기·압축) | 검출 2/2 |
| 합성: 대문자 hex, Python 상수(`PRIVATE_KEY_HEX = '…'`, `bytes.fromhex('…')`) | **미검출** |
| 합성: `tok_` 형식 토큰(긴 랜덤·env 줄·옛 형식 모양) | 검출 5/5. `tok_short_xx` 같은 짧은 값은 규칙상 미검출 |
| 합성: PEM 개인키, GitHub PAT | **커스텀 설정으로는 미검출**, 기본 규칙으로는 둘 다 검출 |
| **원격 히스토리 개인키** | **검출 10건 = 옛 개인키 5개.** 추가 `2b559be`(3)·`eac79cb`(2), 삭제 `2ea78a2`(4)·`c0cb2a7`(1) |
| **원격 히스토리 옛 토큰**(`429680b` `gateway/gateway/types.py`) | **미검출 0/5.** 4개는 allowlist 정규식(`.gitleaks.toml:20-21`)과 정확히 일치해 허용되고, 카나리는 12자 미만 |
| 현재 트리 `ece46d0` | 0건 |

- **R3-1 존재 증거:**
  - 키 commit `2b559be`·`eac79cb`·`2ea78a2`·`c0cb2a7`과 토큰 commit `429680b`가 `0c4a06b`의 조상 목록(모두 99커밋)에 있다. 즉 main에서 도달 가능하다.
  - 키 규칙이 그 개인키 5개를 잡는다.
  - 옛 키·토큰은 모두 retired 목록과 일치하고 v3 코드는 이를 거부한다. 판정은 보류(사용자 결정)로 둔다.
- **새 발견 R3b-1 (중간): 비밀 스캔 게이트가 약하다**
  1. allowlist의 3·4번째 정규식(`.gitleaks.toml:20-21`, 값은 여기 옮기지 않음)이 히스토리에 남은 옛 연결 토큰 4개와 정확히 일치한다. 그래서 히스토리를 교체했는지 검증할 때 그 토큰은 스캐너에 보이지 않는다. 정규식 자체가 옛 값을 다시 드러내는 셈이기도 하다(옛 값이고 차단된 값이라 실해는 낮다).
  2. 설정에 `[extend] useDefault = true`가 없다. 그래서 `--config .gitleaks.toml`로 돌리면 기본 규칙(PEM·클라우드·GitHub 토큰 등)이 꺼진다.
  3. 키 규칙은 소문자 JSON 필드만 잡는다.
- 권고:
  - `[extend] useDefault = true`를 추가한다.
  - 옛 토큰 allowlist를 지우고, 대신 경로 allowlist(`retired` 테스트 픽스처 등)를 쓴다.
  - 키 규칙을 대소문자 무시와 `[0-9a-fA-F]{64}` 일반형으로 넓힌다. 오탐은 path allowlist로 막는다.
  - 히스토리를 교체한 뒤 이 설정으로 `gitleaks git`을 다시 돌려 0건을 확인한다.

### 6. docker 증거(정적)

- 로그 위치는 `docs/evidence/docker-check.log:1-2 @0c4a06b`다.
  - `2026-12-01T10:00:16Z`(19:00:16 KST)
  - `commit 800139d (tracked files modified: 0)`
  - health 정상, S1·S2·S3 root 3개가 §18 v3와 일치(`:52-55`)
- `800139d`(19:00:08 KST)는 원격 main에 있고 `0c4a06b`의 부모다.
- `0c4a06b`는 `gateway/docs/evidence/docker-check.log` 하나만 바꿨다(+19/−18). 따라서 증거 실행 때와 코드가 같다.
- 스크립트는 `git -C <root> rev-parse HEAD`와 `status --porcelain --untracked-files=no`로 커밋을 기록한다(`scripts/docker_local_check.sh:57-60`).
  - untracked 파일은 '수정 0'에 반영되지 않는다(낮음).
  - 빌드 컨텍스트는 `.dockerignore` 화이트리스트(`pyproject.toml`·`gateway/`·`adapters/`·`fixtures/`·`policies/`)로 제한된다.
- docker 소켓 권한이 없어 직접 실행은 하지 않았다.

### 7. 새 발견과 권고(이번 범위)

| ID | 심각도 | 내용 | 권고 |
| --- | --- | --- | --- |
| R3b-1 | **중간** | `.gitleaks.toml`이 옛 토큰 4개를 허용하고 기본 규칙을 끈다. 키 규칙은 소문자 JSON만 잡는다 | §5 권고. R3-1 처리 뒤 재스캔의 전제 |
| R3b-2 | 낮음 | conftest가 운영 토큰표를 경로 문자열로만 막는다 | 테스트는 무조건 합성 표 |
| R3b-3 | 낮음 | 새 retired 토큰 해시 4개가 테스트로 고정되지 않는다 | 개수·포함 고정 |
| R3b-4 | 낮음 | 테스트 임시 키·토큰 파일이 `/tmp`에 남는다 | 세션 종료 시 삭제 |
| R3b-5 | 낮음 | DEMO 레지스트리가 Gateway의 `fixtures/keys`를 신뢰한다(테스트 주입용) | 운영 생성자에서 `fixtures` 인자 제한, 또는 공개키 디렉터리를 별도 인자로 분리 |
| (R3-4 잔여) | 정보 | 1워커 HTTP 계층 꼬리 지연(동시 200에서 p99 ≈ 5.4초, health만 보낼 때와 같음) | 앞단 연결·속도 제한 |

제출(12/11) 전 순서:
1. R3-1 히스토리 교체(사용자 결정).
2. 그 전에 R3b-1을 고친 설정으로 교체 뒤 원격 전체를 다시 스캔한다.
3. 그다음 R3b-2·R3b-3을 처리한다.

## R3-1 결정 (2026-12-01)

사용자가 기존 저장소 `main` 기록을 깨끗한 커밋 하나로 덮어쓰기로 했다. 교체 전 검증·근거는 저장소 루트 `security/history-replacement.md`에 있다.
