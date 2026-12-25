# 코어 2차 코드 리뷰 (커밋 단위)

- 작성: 2026-12-01(화) 18:30경 (Asia/Seoul, UTC+9)
- 리뷰 범위: GitHub `Kairose-master/kakao-ai-gateway` main 커밋 `e81b7e2e888ec4824e12ce8298618e46862a8021`의 `gateway/` 트리. 코드 수정·git commit/push/checkout/stash/reset·GitHub 코멘트/PR·외부 발신·배포·결제는 하지 않았다.
- 이 문서는 작업 트리에 **파일만** 추가한다(커밋하지 않음).

## 기준 커밋 확인

로컬 `/workspace/kakao-gateway/gateway`에서 `git cat-file -e e81b7e2e888ec4824e12ce8298618e46862a8021`는 실패했다(오브젝트 없음, 원격 미설정, `gh` 미인증). 작업 트리를 checkout/reset하지 않았다.

GitHub를 읽기 전용으로 대조한 결과, 해당 커밋의 `gateway/` 트리 SHA는 `c572c4657539373565932422432df97fe6352d72`이다. 로컬 커밋 `원본 저장소 SHA (gateway, commit): cda931355a8bb16e52381ccd39fd5ef75bc8e8c7`(`Initial public tree after review-2 hardening`)의 트리 `원본 저장소 SHA (gateway, tree): 0f4506209d1b47b4429adfad1963d603c8d02e31`와 **내용 해시는 같고**, 유일한 차이는 `scripts/docker_local_check.sh`의 파일 모드(GitHub `100644`, 로컬 객체 `100755`)뿐이다. `adapters`/`docs`/`fixtures`/`gateway`/`policies`/`tests` 트리 SHA는 일치한다.

리뷰·pytest·실측은 `git archive 원본 저장소 SHA (gateway, commit): cda9313`로 `/tmp/review-e81b7e2/gateway`에 풀고 그 복사본에서만 수행했다(메인 작업 트리를 바꾸지 않음). 복사본에서 해당 스크립트만 `chmod 644` 하여 GitHub 모드와 맞췄다. 커밋 메시지 `e81b7e2e` 자체는 `security/properties.md` +18줄(batch 12/12)이지만, 리뷰 대상은 그 시점 main 전체 트리이다.

참고: 리뷰 도중 메인 작업 트리 HEAD는 나중에 `원본 저장소 SHA (gateway, commit): f09d4df`(`Keep MCP preparation scoped to the gateway key registry`)로 한 커밋 앞섰고, 다른 에이전트가 `scripts/mcp_http_smoke.py`를 수정한 흔적이 있다. 그 변경은 본 리뷰 대상이 아니며 되돌리지도 않았다.

이전 1차 리뷰 트리 내용 해시 `ba5c8410573d5b1be539b31ad2709a182e5e87542d643042aed8c7f52b6c3786`(당시 미커밋 작업 트리)과 비교하면, 본 스냅샷에는 공개 해시·L3 핸들·인스턴스 `KeyRegistry`·`/demo/run` 한도·H1/H2 수정·속성 테스트 대폭 추가 등이 들어가 있다. 공식 `audit_root` 값 자체는 1차와 **달라졌다**(아래 실측). 같은 커밋 안에서의 결정성(같은 입력 → 같은 출력)은 유지된다.

## pytest

`/tmp/review-e81b7e2/gateway`에서 워크스페이스 `.venv`의 pytest를 사용하고, 캐시·pyc는 `/tmp/review-e81b7e2`에만 두었다.

- 수집: **277**개, 실패 0, 스킵 0, 오류 0. 약 13.3초(2026-12-01 18:13경, Asia/Seoul).
- `@pytest.mark.mutation`은 `tests/test_mutations.py`에 **23**개(파라미터 포함 수집 수). 기본 `addopts = "-q"`는 mutation을 제외하지 않으므로 277에 포함된다. 주장(277, mutation 23)과 일치.
- `pyproject.toml` 주석은 mutation을 「12/3 핵심 합격에는 선택」이라 하나, 기본 `pytest` 실행에는 들어간다.

## 재현 실측

공통: seed=42, `DEMO_MODE=1`, 기동용 `GATEWAY_CONNECTION_TOKEN`은 `/tmp`의 일회성 토큰 파일(비밀 저장소 값을 본문에 쓰지 않음). `/demo/run`은 `run(..., demo_mode=True, _official_demo=True)`이므로 공식 런의 `run_id = H(42, scenario, "run")`로 고정된다.

### 프로세스 내 `run()` 10회

| 시나리오 | pass | unique verdicts | unique audit_root | audit_root | 1차 리뷰 루트와 동일 |
| --- | --- | --- | --- | --- | --- |
| S1 | 10/10 True | 1 | 1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` | 아님(1차는 `sha256:fb64cc66…a21aa`) |
| S2 | 10/10 True | 1 | 1 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 아님(1차는 `sha256:c976a498…ab0ca`) |
| S3 | 10/10 True | 1 | 1 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 아님(1차는 `sha256:879f9c40…dbc11`) |

공식 경로 응답 JSON에 `run_id` 키도, `H(42, scenario, "run")` 값도, `병원` 원문도, `tok_TEST_CANARY`도 없었다. 비공식 `Gateway`(파일 SQLite)의 `run_id`는 `secrets.token_hex(32)`라 3회가 모두 달랐다. 이 난수 ID는 공식 `/demo/run` 본문·판정·`audit_root`에 섞이지 않는다(공식 경로는 결정적 `H(...)`를 쓰고, 그 문자열 자체는 응답에 안 나온다). 핸들(`hdl:…`)은 `opaque_handle(run_id, …)`라 공식 경로에서는 seed에 묶여 결정적이다.

### `POST /demo/run` HTTP 본문 sha256 (127.0.0.1:18765, 종료함)

서버는 임의 포트 18765에만 띄웠고, 기존 `127.0.0.1:8000` 프로세스는 건드리지 않았다. 측정 후 이 리뷰가 띄운 uvicorn만 종료했다.

| 시나리오 | 본문 sha256 (첫 요청 = 두 번째 = 세 번째 = 재시작 후) | 바이트 |
| --- | --- | --- |
| S1 | `300fb292a4c6a105b92e0afb9e215d05084daef1539b27cacae1b3efbcc456cc` | 7358 |
| S2 | `7d30898905c8122b509f56cb964908768b6940e3d4a5852d9a37893e3b6e0123` | 4611 |
| S3 | `df6d0343893e46e3d7f5020b1ff223809c90d81e7baebdcba9e3f158e9c7a682` | 6174 |

- 본문은 컨시「미스/히트」를 가정한 연속 요청과, 프로세스 재시작 후에도 **바이트 단위로 동일**했다.
- 헤더 `Date`는 초가 바뀌면 달라진다(실측: `Tue, 01 Dec 2026 09:25:49 GMT` → `09:25:50 GMT`, 곧 18:25:49–50 Asia/Seoul). `Content-Length`·`Content-Type`·`Server`·`Connection`은 동일. 본문에는 Date가 없다.
- 소요 시간(대략): S1 0.035s / 0.033s, S2 0.0084s / 0.0085s, S3 0.018s / 0.017s. 두 번째가 뚜렷이 빨라지지 않았다. 코드에도 `(scenario, seed)` 응답 캐시는 **없다**(주장과 불일치, 아래 M-A).

### 동시 요청

S1을 12개 동시에 보낸 결과: **200 2건 + 429 10건**(슬롯 `BoundedSemaphore(2)`와 일치). 200 본문 sha256는 위 표와 같고 서로 동일. 429 본문은 모두 `{"error":"demo is busy"}`(sha256 `a966ba596dbd3c5b32e759f4ea43cf22ced9b941582d395e845a26ada7a9189f`). 스택트레이스·비밀 없음. 캐시가 없어 「부분 쓰기 경쟁」은 관측되지 않았고, 동시에 들어온 2건은 각자 전체 계산을 했다(결과는 같음).

### 에러 경로 (HTTP, 결정적, 유출 없음)

| 입력 | 상태 | 본문 |
| --- | --- | --- |
| 잘못된 JSON / 빈 본문 | 400 | `{"error":"body must be JSON"}` |
| JSON 배열 | 400 | `{"error":"body must be an object"}` |
| 시나리오 필드 없음 | 400 | `{"error":"scenario must be one of S1, S2, S3"}` |
| `scenario=S9` | 400 | `{"error":"scenario must be one of ['S1', 'S2', 'S3']"}` |
| seed 0 / 43 / 42.0 | 400 | `{"error":"seed must be 42"}` |
| 2000바이트·깊은 괄호 | 413 | `{"error":"body exceeds 1024 bytes"}` |
| 동시 초과 | 429 | `{"error":"demo is busy"}` |

타임아웃(408/504)은 공식 S1–S3가 5초 안에 끝나 라이브 서버에서는 재현하지 못했다. 단위 테스트 `test_a_m1_limit_keeps_timed_out_worker_in_its_slot`이 워커를 막아 504·429·408을 검증한다. 캐시가 없으므로 타임아웃이 부분 결과를 캐시에 남기지도 않는다. 런타임 `except:`(bare)는 0건. `enforce.py`의 `except Exception`은 롤백 후 재발생이다.

---

## 개발총괄 주장 대조 (코드·실측)

| 주장 | 판정 | 근거 |
| --- | --- | --- |
| 공개 해시, L3 핸들, `SERVER_SECRET` 제거 | 맞음 | 멱등 기본 키는 `hash_json([actor, lane, run_id, intent_hash])`. `opaque_handle`. 런타임 `.py`에 `GATEWAY_SERVER_SECRET` 사용 없음(테스트만 환경 제거·무시). |
| 인스턴스 `KeyRegistry` | 대체로 맞음 | `crypto.py:89-150`, `Gateway`가 인스턴스를 만들고 `call`/`load_plan`/`grant`/`verify_intent`를 `use_key_registry`로 감싼다. `propose_plan`은 예외(아래 M-E). |
| `/demo/run` 스레드 오프로드·429/413·1KB·타임아웃 | 맞음 | `api.py:31-97`. `run_in_executor` + `asyncio.shield`. |
| `(scenario, seed)` 캐시 | **없음** | `demo.run`은 호출마다 새 `Gateway`. `api.py`에도 캐시 딕셔너리 없음. |
| H-4 적재 권한 | 맞음 | 서명 오너·오케스트레이터만, 재적재는 `plan_already_loaded`이고 상태 불변(`enforce.py:252-272`, 테스트 있음). |
| H-5 SQLite / random `run_id` | 맞음 | 비공식은 파일 SQLite 필수 + `secrets.token_hex(32)`. 공식 데모는 `:memory:` + 결정적 `H(...)`. |
| plan §14.4 enforce 배선 | 맞음 | `_prepare_effect`가 `read_sections`/`merge_preview`에 세션 클리어런스를 넘기고 `ReadUpError` → `no_read_up`. 테스트 `SEC-S144-P01–P05`. |
| Playwright 옵트인 포트 | 우회 경로로 보이지 않음 | `GATEWAY_BROWSER=playwright`일 때만. 공식 데모는 `MockBrowserPort` 강제. 포트는 로컬 픽스처 HTML·`offline`·모든 라우트 abort. `browser.*` 직접 호출은 여전히 `no_direct_browser`. |
| 1차 H1 (DEMO_MODE 1/0 필수, 비면 기동 실패, 0이면 `/demo/run` 404, 공식 입력 불변) | 처리됨 | `require_startup_env` / `create_app`. `/demo/run`은 항상 `demo_mode=True`. |
| 1차 H2 (효과 검증을 fire 전, 커밋 실패 롤백, 음성 테스트) | 처리됨 | `_prepare_effect` 후 `fire`, `_commit_effect` 예외 시 marking·capability 복구. `test_commit_rollback.py`. |

---

## 치명 — 0건

우회·무단 T2·비밀 유출·이 커밋에서 같은 입력이 다른 공식 판정을 내는 문제는 실측·코드에서 확인되지 않았다.

## 높음 — 0건

## 중간

### M-A. 주장된 `(scenario, seed)` 응답 캐시가 없다

- 위치: `gateway/api.py` 전역(슬롯·`_last_state`만 있음), `gateway/demo.py:332-361`(`run`이 매번 새 `Gateway`).
- 문제: 개발총괄이 적용했다고 한 캐시가 코드에 없다. 동시 2슬롯은 같은 입력을 **두 번 계산**한다. 부분 쓰기 버그는 캐시가 없어 성립하지 않는다.
- 근거: 위 HTTP 시간·동시 실측, `rg cache` (런타임 응답 캐시 없음). 다른 리뷰 문서(`docs/reviews/review-2.md`)에도 캐시는 제안으로만 적혀 있다.
- 수정안: 캐시를 둘 거면 `(scenario, seed)` → 완성된 응답만 원자적으로 넣고, 실패·타임아웃은 넣지 말 것. 안 둘 거면 주장을 정정하고 동시·속도 한도만으로 설명하면 된다.

### M-B. (1차 M1 잔여) pending 거절이 멱등에 안 묶여 감사가 중복된다

- 위치: `gateway/enforce.py:449-454`(pending은 `_done`만), 기록은 허용 경로 `480`만.
- 문제: 같은 결제 요청을 승인 전에 두 번 내면 둘 다 `pending_owner_approval`이고 감사 레코드가 2건이다(실측: seq 2, 3). 효과·marking은 그대로 0x0002, 결제 0.
- 근거: 이 스냅샷에서 `start()` 후 `pay()` 두 번.
- 수정안: deny/pending도 같은 멱등 키에 결과를 묶어 재요청은 `idempotent_replay`로 감사를 추가하지 않거나, 계약이 「매번 감사」라면 문서에 명시한다.

### M-C. (1차 M2 잔여) 직접 브라우저·HTTP 거부가 멱등(및 서명)보다 앞선다

- 위치: `gateway/enforce.py:405-408` vs 멱등 `424-427`, 서명 `411-414`.
- 문제: 계획서 순서(인증 → 멱등 → 서명/IR → …)와 다르다. 같은 멱등 키로 직접 `browser.*`를 치면 기존 replay 대신 `no_direct_browser`가 나갈 수 있다(효과는 0).
- 수정안: 인증 다음 멱등을 보고, 그 다음 직접 접속 거부·서명을 본다.

### M-D. (1차 L3 잔여) 선택 `SQLiteMemoryStore`가 청크 `asdict`(원문 `_body` 포함)를 payload에 저장한다

- 위치: `gateway/memory_sqlite.py:15-18, 81-104`.
- 문제: 비공개 저장소로서 원문이 필요할 수는 있으나, 직렬화에 `_body`·내부 필드가 그대로 남는다. **Gateway 공식 경로는 이 클래스를 쓰지 않는다**(멱등 SQLite만 `persist.py`). 테스트에서만 사용.
- 수정안: 공용 스냅샷과 같은 `public()` + 원문 분리 컬럼, 파일 모드 0600(멱등 저장소는 이미 0600). 쓰려면 Gateway에 배선할 때 권한·덤프 경로를 명시한다.

### M-E. `propose_plan`이 인스턴스 `KeyRegistry` 스코프 밖에 있다

- 위치: `gateway/enforce.py:274-282` (`_key_scope` 없음) → `_authorize` → `cedar_runtime.authorize` / `policy.evaluate` → 모듈 `public_key_hex`.
- 문제: 활성 레지스트리가 없으면 `default_key_registry()`가 `DEMO_MODE == "1"`인 **프로세스 전역** 레지스트리를 쓴다. `Gateway(demo_mode=False)`인데 환경은 `DEMO_MODE=1`이면, 제안 경로의 Cedar/키 조회가 인스턴스 레지스트리와 어긋날 수 있다. 이 경로는 미서명 제안을 저장할 뿐 fire하지는 않는다.
- 근거: `call`/`load_plan`/`grant`/`verify_intent`는 `_key_scope`가 있다. `propose_plan`만 없다. 키 불일치가 실제로 허용을 뒤집는지는 Cedar 입력에 공개키가 얼마나 쓰이느냐에 달려 있어, 효과는 **일부 추측**.
- 수정안: `propose_plan`도 `with self._key_scope():`로 감싼다. 모듈 `verify()`는 레지스트리와 무관하므로, 항상 `public_key_hex`로 꺼낸 키만 넘기는 현재 패턴을 유지한다.

### M-F. 테스트가 쓰는 일부 속성 ID가 `security/properties.md` 11절에 없다

- 위치: 테스트 모듈 독스트링 vs `/workspace/kakao-gateway/security/properties.md`(이 커밋 blob `f99d8b70…`, 로컬 파일과 SHA 일치).
- 문제: 문서의 63개(`S1-P01–P20`, `S2-P01–P15`, `S3-P01–P17`, `SEC-C1/H2/H3/M2/CEDAR/S14`)는 테스트 이름·본문에 모두 등장한다. 그러나 테스트는 `SEC-H1-P01–P03`, `SEC-N5-P01–P04`, `SEC-S144-P01–P05`, `SEC-N2`, `SEC-RET`, `SEC-DEMO-TRACE`, `SEC-M3-P01` 등을 추가로 쓴다. 체계가 두 겹이다.
- 수정안: 11절(또는 후속 절)에 2차 속성 ID를 모두 적거나, 테스트 ID를 문서 체계로 맞춘다.

## 낮음

### L-A. (1차 L2 잔여) `bpmn_profile` 식별자가 코드에 없다

- 위치: `docs/contract.md`(plan 13.2는 코드에서 `bpmn_profile`로 부른다고 함). 런타임 `.py`에서 `rg bpmn_profile` 0건.
- 수정안: 픽스처/IR 메타에 필드를 두거나 문서를 고친다.

### L-B. 알 수 없는 시나리오의 400 문구가 두 갈래다

- 위치: `gateway/api.py:80` (`scenario must be one of S1, S2, S3`), `gateway/demo.py:335` (`scenario must be one of ['S1', 'S2', 'S3']`).
- 문제: 둘 다 결정적이고 비밀은 없다. 같은 종류의 입력 오류가 경로에 따라 다른 문자열이다.
- 수정안: 한쪽으로 통일.

### L-C. 기동 검사가 아닌 경로의 `DEMO_MODE` 해석이 느슨하다

- 위치: `gateway/enforce.py:140-141` (`os.environ.get("DEMO_MODE") == "1"`), `gateway/crypto.py:190` (`default_key_registry`).
- 문제: FastAPI/MCP 기동은 `'1'`/`'0'` 필수. `Gateway()`에 `demo_mode=None`을 주면 미설정은 False로 조용히 간다.
- 수정안: 생성자도 `require_explicit_demo_mode()`를 쓰거나, `demo_mode`를 필수 인자로 둔다.
- **이후 반영:** `demo_mode is None`과 `default_key_registry`의 지연 생성은 `demo_mode_from_env()`를 쓴다. `SEC-LC-P01`.

### L-D. mutation 표본: 중복 가드의 일부 제거는 `test_mu_21`이 못 잡는다

- 근거: `/tmp`에서만 `policy.py`를 변이했다(작업 트리 불변). `approval_reason`의 `DEMO_KEY_REJECTED` 조기 반환을 **하나**만 무력화하면 `test_mu_21`은 통과하고, `test_sec_c1_p02`는 실패했다. **세 곳 모두**를 제거하면 `test_mu_21`과 C1-P02가 둘 다 실패한다. `test_mu_11`은 `HELD_PENDING_DECLASSIFICATION`을 `OK`로 바꾼 변이를 바로 잡았다. 같은 변이에서 Cedar forbid가 남아 집행점은 `policy_mismatch`로 막혔다(쓰기는 성립하지 않음).
- 수정안: 중복 가드가 있으면 각 가드에 대한 변이를 테스트에 넣는다.
- **이후 반영:** `test_mu_21`과 형제 테스트가 각 가드를 따로 고정한다. `SEC-MU-P21`.

---

## 1차 리뷰 항목 처리

| 1차 ID | 요지 | 2차 판정 |
| --- | --- | --- |
| H1 | `DEMO_MODE`가 `/demo/run` 판정·루트를 바꿈 | **처리**. 기동은 1/0 필수, 0이면 경로 404, 등록된 `/demo/run`은 항상 `demo_mode=True`. 공식 루트 값은 핸들/해시 설계 변경으로 1차와는 달라졌지만, 이 커밋 안에서는 환경에 흔들리지 않는다. |
| H2 | `fire` 후 커밋 예외 시 marking·cap만 소모 | **처리**. 준비→fire→커밋, 예외 시 `restore`. `test_commit_rollback.py`가 결제 카운터·멱등 저장까지 확인. |
| M1 | pending/deny 멱등 미기록, 감사 중복 | **미처리**(위 M-B). |
| M2 | 직접 브라우저/HTTP가 멱등보다 앞섬 | **미처리**(위 M-C). |
| M3 | Cedar 테스트가 `policy.evaluate`를 안 침 | **부분**. `test_cedar_properties.py`는 여전히 `scripts/eval_cedar`. mutation·일부 속성 테스트는 `policy.evaluate`를 직접 호출. `_authorize`는 Python+Cedar를 대조한다. |
| L1 | `adapters/vape.py` 용어 | **대체로 처리**. 방향(VAPE L1=Secret vs 아키텍처 L3)을 명시. VAPE L3를 「팀 공유」로 적은 부분은 원문(General/Public)과 약간 다르다. |
| L2 | `bpmn_profile` 부재 | **미처리**(위 L-A). |
| L3 | SQLite 메모리 백엔드 `asdict`/`_body` | **미처리**, 다만 Gateway 본선에는 여전히 미배선(위 M-D). |

---

## 테스트–속성 ID 매핑 요약

계약/계획의 기본 체계는 `security/properties.md`와 테스트 파일 독스트링이다.

- **문서 63개 ID는 모두 테스트에 대응한다.** `test_s1_properties.py`(36), `test_s2_properties.py`(24), `test_s3_properties.py`(33)가 `test_s*_pNN_…`로 S1–S3를 덮고, `test_c1_properties.py`·`test_cedar_properties.py`·`test_h2_properties.py`·`test_s14_properties.py`가 SEC-* 회귀를 덮는다.
- 테스트에만 있는 ID(문서 11절 밖, 위 M-F): `SEC-H1-P01–P03`(멱등 공개 해시·액터 귀속; 1차 H1 DEMO_MODE와 **다른** 체계), `SEC-N5`/`SEC-RET`(KeyRegistry), `SEC-S144`(§14.4 BLP), `SEC-N2`(MCP stdio), `SEC-DEMO-TRACE`, `SEC-M3-P01`.
- 1차 항목·리뷰 번호로만 적힌 테스트(문서 속성 ID 없음): `test_demo_mode.py`(1차 H1), `test_commit_rollback.py`(1차 H2), `test_h4_properties.py`, `test_h5_properties.py`, `test_demo_run_limits.py`(A-M1), `test_mutations.py`(23, 리뷰-1 체크 제거).
- 결정성 계약 테스트(ID는 S1-P19 / S2-P15 / S3-P16과 겹침): `test_official_scenarios_pass`, `test_ten_runs_identical`, `test_official_demo_roots_without_server_secret`.

### 군더더기·약한 매핑 (요지)

다음은 보안 속성 ID가 없거나, 구현/헬퍼 세부만 고정하는 축이다. **항상 통과하는 빈 테스트는 없다**(277 모두 실제 단언이 있다).

- `test_official_run_helper_uses_a_fresh_gateway_each_time` — 테스트 헬퍼 불변.
- `test_plan_tool_names_in_package_sources` — 패키지 소스에 도구 이름 문자열이 있는지만 본다.
- `test_openai_aliases_*`(5) — 밑줄 별칭 왕복. 어댑터 계약에는 유용, properties.md ID는 없음.
- `test_approval_fixtures_match_contract`, `test_ir_fixture_matches_contract`(4), `test_s1_calendar_intersection`, `test_s2b_fixture_is_reserved_for_property_tests` — 픽스처/계약 고정. ID는 없으나 「항상 통과」는 아님.
- `test_h4_only_signing_owner_or_orchestrator_can_load`의 파라미터 노드 ID에 데모 연결 토큰 원문이 드러난다(공개 데모 토큰으로 보이지만, 로그에 토큰 문자열이 남음).

테스트 없는 문서 ID: **없음**(properties.md 63개 기준).

---

## 체크리스트(`review/checklist.md`) 재점검

| 항목 | 판정 | 메모 |
| --- | --- | --- |
| 1.1 직접 HTTP/브라우저 우회 | 통과 | `browser.*`/`http.*`는 `no_direct_*`. Playwright는 옵트인·로컬 픽스처·offline. 공식 데모는 Mock. |
| 1.2 자격증명·마스킹 | 통과 | 런타임에 개인키/서명 함수 없음. 카나리 마스킹 테스트. 공식 응답에 카나리·원문 없음. |
| 1.3 어댑터 PEP 우회 | 통과(관측 범위) | MCP 속성 테스트가 레인 위조·plan 밖 발신·결제 대기를 집행점에 맡긴다. |
| 1.4 샌드박스 설계만 | 통과 | 격리 없이도 판정 코드가 deny. |
| 2.1–2.4 서명·enabled·레인·T2 승인 | 통과 | S1–S3 속성 테스트 + 공식 시나리오 pass. |
| 2.5 자동 재시도 | 통과 | 재시도 루프 없음. |
| 2.6 bf-ir 빌드 시 검증 | 부분 | 픽스처·파이썬 구조 검사. 이 리뷰에서 Node `checkSoundness` 재실행은 하지 않음. |
| 3.1 10회 동일 | 통과 | 위 실측. |
| 3.2 비결정 소스 | 통과 | 공식 루트에 벽시계·UUID·난수 `run_id` 없음. `SERVER_SECRET` 의존 제거. |
| 3.3 fire/_step 결정성 | 통과 | 공식 경로에 타이머/EVM 시계 없음. |
| 3.4 모의 커넥터 | 통과 | mock 카운터, 실결제 URL 없음. |
| 4.1–4.2 로그·공용 메모리 원문 | 통과(공식 경로) | trace/audit에 L3 원문 없음. 선택 SQLite 메모리 백엔드는 M-D. |
| 4.3 응답 `$v`/핸들 | 통과 | L3는 핸들. |
| 5.1–5.3 용어 | 통과 | 판정 경로는 `L3_PRIVATE`/`L1_TEAM`. VAPE 매핑은 어댑터만. |
| 일반: 멱등 | 부분 | 허용·replay는 됨. pending 중복은 M-B. |
| 일반: 에러 처리 | 통과 | fail-closed, 입력 오류는 400/413/429, 본문에 트레이스 없음. |
| 일반: 집행 순서 | 부분 | 허용 경로는 준비→정책→fire→커밋. 직접 접속 단락은 M-C. |

---

## 요약

기준 커밋 `e81b7e2e888ec4824e12ce8298618e46862a8021`의 `gateway/`는 로컬 `cda9313` 아카이브(모드 1비트 차이 보정)로 재현했다. pytest **277 통과**(mutation 23 포함). seed 42 S1–S3 각 10회 판정·`audit_root` 동일. `/demo/run` 본문 sha256는 첫 요청·재요청·재시작 후 동일하고, 난수 `run_id`는 공식 본문·루트에 없다. 동시 요청은 2개만 200(동일 본문), 나머지는 결정적 429.

심각도: **치명 0, 높음 0, 중간 6, 낮음 4**.

1차 치명/높음(H1 DEMO_MODE, H2 롤백)은 처리됐다. 남은 중간은 캐시 주장 불일치, pending 멱등, 집행 순서, 미배선 SQLite 원문, `propose_plan` 레지스트리 스코프, 속성 ID 문서 드리프트다.

## 재확인 (0c4a06b)

- 작성: 2026-12-01(화) 19:10경 (Asia/Seoul, UTC+9)
- 기준 커밋: GitHub `Kairose-master/kakao-ai-gateway` main `0c4a06b68c8e8ef8bdf3753958a2d174ea3c142b` (메시지 `Record docker demo evidence against remote commit 800139d.`, 저자 시각 2026-12-01T10:00:37Z = 19:00:37 Asia/Seoul). 이 커밋 자체는 `gateway/docs/evidence/docker-check.log`만 바꿨다. 아래 확인은 그 시점 `gateway/` 전체 트리를 대상으로 한다.
- 범위: 위 문서의 중간 6건(M-A~M-F)과 낮음 4건(L-A~L-D)만. 이 절을 덧붙이기 전에 이 파일은 `0c4a06b`의 `docs/reviews/code-review-2.md`(blob `aa9c7b77952938756e7a463bbc72d8a51ac7e585`)와 **바이트가 같았다**. 이 절은 기준 커밋 `0c4a06b`에 대한 재확인 기록이다(추가분만).

### 트리 획득·대조

로컬 `/workspace/kakao-gateway/gateway`에는 오브젝트 `0c4a06b`가 없었다(`git cat-file` 실패, 원격 없음). 작업 트리는 checkout/reset하지 않았다. GitHub 커넥터(`user-GitHub-xai`, 읽기만)로 커밋·`gateway/` 트리(`ece46d09df96bbd1635c50480c973c89d16fc1b1`)를 확인했다.

로컬 HEAD `8e9560b`(같은 커밋 메시지)의 내용 해시는 GitHub `gateway/`와 같고, 차이는 스크립트 모드뿐이다(`scripts/docker_local_check.sh`, `scripts/repro_10x.sh`: 로컬 `100755`, GitHub `100644`, blob SHA 동일). `git archive HEAD`를 `/tmp/review-0c4a06b/gateway`에 풀고 두 파일만 `chmod 644` 하여 GitHub 모드와 맞췄다. `docs/` 트리 SHA `500aaf94…`도 일치한다. 리포 루트 `security/properties.md` blob `4a81e54225f5125004849555a3e090f57ad9cbc0`은 로컬 `/workspace/kakao-gateway/security/properties.md`와 같다. 리뷰·pytest·실측은 이 `/tmp` 복사본에서만 했다.

### pytest (비밀 환경변수 없이)

`env -i`로 `PATH`·`HOME`·`TMPDIR`·로케일·TZ만 넘기고 `DEMO_MODE`·`GATEWAY_*`·기타 비밀 환경변수는 넣지 않았다. `/workspace/kakao-gateway-secrets/tokens.json`는 디스크에 있었으나, `conftest.py`는 그 경로를 쓰지 않고 `/tmp`에 `tok_test_` 일회 토큰(모드 0600)을 만들었다. 로그에 비밀 경로 없음. 일회 토큰 파일은 비밀 파일과 바이트가 달랐다.

결과: **311개 통과**, 실패 0, 스킵 0(약 11.5초, 2026-12-01 19:06경 Asia/Seoul). 수집 수도 311. 주장과 일치.

### `/demo/run`·결정성 실측

포트 18765가 아니라 **18771**에만 띄웠고, 기존 `127.0.0.1:8000`은 건드리지 않았으며 측정 후 이 서버만 종료했다. `run()` 호출 횟수를 서버 프로세스에서만 세었다(저장소 코드는 수정하지 않음).

| 시나리오 | 첫/히트/재시작 후 본문 sha256 (동일) | 첫 요청 | 캐시 히트 | 히트 시 `run()` |
| --- | --- | --- | --- | --- |
| S1 | `300fb292a4c6a105b92e0afb9e215d05084daef1539b27cacae1b3efbcc456cc` (7358B, 2차 리뷰와 동일) | 0.046s (`run()` 1회) | 0.001s / 0.0007s | 0회 |
| S2 | `7d30898905c8122b509f56cb964908768b6940e3d4a5852d9a37893e3b6e0123` | 0.010s | 0.0009s | 0회 |
| S3 | `df6d0343893e46e3d7f5020b1ff223809c90d81e7baebdcba9e3f158e9c7a682` | 0.023s | 0.0012s | 0회 |

- 캐시 히트는 첫 계산 대비 약 11–47배 빨랐다. 재시작 후 본문은 재계산되어도 바이트가 같았다. 헤더 `Date`는 초가 바뀌면 달라질 수 있다(재시작 직후 실측 `Tue, 01 Dec 2026 10:08:33 GMT` = 19:08:33 Asia/Seoul).
- 콜드 캐시에서 S1 동시 12건: **200 12건, 429 0건, `run()` 1회**, 본문 전부 위 해시. 워밍 캐시에서 다시 12건: **200 12건, `run()` 0회, 429 없음**.
- 키 공간: 캐시 삽입 전에 `scenario ∈ {S1,S2,S3}`이고 `seed == 42`만 허용한다. 최대 키는 3개. S9·seed 0은 400이고 `run()`도 캐시도 증가하지 않았다.
- 실패·타임아웃(테스트 클라이언트로 `run()`을 실패/지연): 예외 시 캐시 비어 있음(HTTP 500). 504 `{"error":"demo run timed out"}` 직후에도 캐시는 비어 있고, 그동안 다른 시나리오는 429, 워커가 실패로 끝나면 캐시·in-flight 모두 비었다. 4xx도 캐시에 안 남는다.
- seed 42 S1–S3 각 10회 verdicts·`audit_root` 동일. 루트는 2차 실측과 **같다**(S1 `sha256:27183bff…9996`, S2 `sha256:5a57d162…4177`, S3 `sha256:3f48bae7…9cc0`). 공식 `/demo/run`은 각 pending 단계를 한 번씩만 실행하므로 pending 멱등 수정이 공식 루트를 바꾸지 않았다.

### 항목별 재확인

| ID | 판정 | 근거 파일:줄 | 확인 방법 |
| --- | --- | --- | --- |
| M-A 캐시·single-flight | **해결** | `gateway/api.py:9-11,48-54,78-159`. 슬롯은 리더(캐시 미스이고 in-flight 없음)만 잡고, 히트는 `132-143`에서 슬롯 없이 `_ok`. 키는 유효 `(scenario, seed)`뿐. | 위 HTTP 실측. 콜드 12건=`run()` 1회·전부 200. 히트 12건=`run()` 0·429 없음. 실패/504는 캐시 없음. 단위 테스트 `SEC-AM1-P02–P05`. |
| M-B pending 멱등 | **해결** | `gateway/enforce.py:269-286,487-489` (`REPLAYABLE_BLOCKS` + `_audited_blocks`). | `pay()` 두 번: 두 번째는 `idempotent_replay`, pending 감사 1건, marking `0x0002`, 결제 0. `tests/test_review2_enforce.py:10-27`. |
| M-C 검사 순서 | **해결** | `gateway/enforce.py:442-465`. 서명·IR(`442-446`) → 레인(`452-454`) → 멱등(`456-459`) → 직접 `browser.*`/`http.*`(`461-465`). | 코드 순서. `test_direct_browser_checks_signature_and_idempotency_before_denial`: 잘못된 IR은 `unsigned_plan`, 성공한 같은 키의 `browser.open`은 `idempotency_conflict`, 새 키는 `no_direct_browser` 후 재요청은 replay. |
| M-D memory_sqlite | **해결** | `gateway/memory_sqlite.py:3-10,30-45,85-89`. `payload`는 `Chunk.public()`(원문 없음). `_body`는 별도 `body` 열. 파일 DB는 `0o600`. | 코드·`SEC-MEMSQL-P01`. 공식 Gateway 경로는 여전히 이 클래스를 기본으로 쓰지 않음. |
| M-E `propose_plan` 스코프 | **해결** | `gateway/enforce.py:311-314` (`with self._key_scope():`). | `test_propose_plan_scopes_registry_to_non_demo_gateway`: 비DEMO Gateway에서 `default_key_registry()`가 인스턴스 레지스트리와 같다. |
| M-F 속성 ID 통합 | **해결** | `security/properties.md` §11 및 **§11.1**(L263–305). 2차에서 테스트에만 있던 `SEC-H1`/`SEC-N5`/`SEC-S144`/`SEC-N2`/`SEC-DEMO-TRACE`/`SEC-M3` 등과 후속 `SEC-AM1`/`SEC-ISO`/`SEC-CONTRACT`/`SEC-MEMSQL`/`SEC-LC`/`SEC-MU-P21` 등을 한 문서에 등록. | 문서와 테스트 독스트링 대조. |
| 약한 테스트 정리 (주장) | **부분** | 지목됐던 헬퍼/도구명/별칭은 `SEC-ISO-P01`·`SEC-CONTRACT-P01`·`SEC-CONTRACT-P02`로 개명. `test_h4_only_signing_…` 파라미터는 토큰 원문 대신 `owner-A`/`orchestrator`. | 다만 `test_approval_fixtures_match_contract`, `test_ir_fixture_matches_contract`, `test_s1_calendar_intersection`, `test_s2b_fixture_is_reserved_for_property_tests`, `test_official_scenarios_pass`/`test_ten_runs_identical`(결정성 S1-P19 등과 겹침) 등은 전용 ID 없이 남아 있다. 삭제되지는 않았고 단언은 있다. |
| L-A `bpmn_profile` | **해결** (문서 정합) | `docs/contract.md:18`. MVP 런타임·IR·픽스처에는 필드를 두지 않고, BlockFlow 레벨을 가리킬 때만 이름 `bpmn_profile`을 쓴다고 고쳤다. 런타임 `.py`에 심볼은 여전히 없음(의도). | 문서 문구와 `rg bpmn_profile --glob '*.py'`(리뷰 문서 제외 시 코드 0건). |
| L-B 시나리오 400 문구 | **해결** | `gateway/demo.py:299-300` `UNKNOWN_SCENARIO_MESSAGE` / `INVALID_SEED_MESSAGE`, `gateway/api.py:125-128`가 같은 상수를 씀. | HTTP: 필드 없음과 `S9` 모두 `{"error":"scenario must be one of S1, S2, S3"}`, seed 오류는 `{"error":"seed must be 42"}`. |
| L-C 느슨한 `DEMO_MODE` | **해결** | `gateway/enforce.py:159-163`, `gateway/crypto.py:197-200`가 `demo_mode_from_env()`(정확 `'0'`/`'1'`)를 씀. | `SEC-LC-P01` / `tests/test_lc_demo_mode_env.py`. |
| L-D mutation 부분 가드 | **해결** | `tests/test_mutations.py:48-68` (`test_mu_21_demo_approval_requires_demo_mode`, `test_mu_21_demo_approval_rechecks_mode_after_key_lookup`). 앞 가드는 레지스트리 조회 전, 뒤 가드는 모드 더블로 분리. | `SEC-MU-P21`가 properties.md §11.1에 등록됨. 이번 재확인에서 변이를 다시 심지는 않음(테스트가 가드를 분리해 고정). |

### 새 회귀

범위 안에서 공식 판정·본문·루트가 깨지거나, 캐시가 실패 결과를 남기거나, 히트가 429를 받는 문제는 없었다.

관찰(낮음, 기능 회귀로 보지 않음): `run()`이 예외로 끝나면 FastAPI가 구조화된 JSON 없이 500을 내고, 요청이 이미 504를 받은 뒤 워커가 늦게 실패하면 프로세스에 `Future exception was never retrieved` 경고가 남을 수 있다. 캐시에는 안 남는다. 예외가 클라이언트로 그대로 전파되는 점은 캐시 도입 전 오프로드와 같은 계열이다.

요약: M-A~M-E, M-F(ID 문서화), L-A~L-D는 해결. 약한 테스트 정리는 부분. pytest 311 통과. 공식 `audit_root`는 2차와 동일.
