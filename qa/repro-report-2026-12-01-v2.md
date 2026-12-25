# 범용 AI 게이트웨이 — 독립 재현 보고 v2 (키 교체 후)

- 시각: 2026-12-01 17:34:52–17:34:53 (Asia/Seoul, KST)
- 담당: Kakao_QA·데모
- 대상: `http://127.0.0.1:8000` (`DEMO_MODE=1`)
- 스크립트: `/workspace/kakao-gateway/qa/scripts/run_repro.py` (개발총괄의 `scripts/replay_audit_root.py`는 사용하지 않음)
- 원시 출력: `/workspace/kakao-gateway/qa/runs/20261201-173452/`
- 계약: `/workspace/kakao-gateway/gateway/docs/contract.md`
- 금지 준수: 실제 결제·메일·테스트넷·외부 발신·배포 없음. 게이트웨이 코드와 `plan.md`는 수정하지 않음. 비밀 값(연결 토큰, 서버 시크릿, 개인키)은 보고서·로그·`qa/runs/`·스크립트에 기록하지 않음.

비교 방법: 각 시나리오를 `POST /demo/run` `{"scenario":"Sn","seed":42}` 로 10회 호출. 판정 비교 집합은 `{scenario, verdicts, steps_auto, steps_held, pass, state}` 를 RFC 8785 JCS로 정규화한 뒤 SHA-256 (`verdict_hash`). `audit_root`는 응답 문자열을 개발총괄이 알려 준 v2 값과 비교. 계약 판정 항목과 marking, `steps_held` 경계(T2·오염·기밀해제)를 스크립트가 독립 검증함.

이번 실행의 기대 `audit_root`(v2, 키 교체 후):

- S1 `sha256:b46a6c4be21118b411fe1c952b2a59e3c8aaffedf24c8ec4f901d9b16017c30a`
- S2 `sha256:35ee89fb8ebade7ba72dde627488539a17552408c4084fc39fa90d211fec0b1d`
- S3 `sha256:d34bd4f0f1db96863b199580bda7801a31a27c1ceec54aa382f1c5648bffbf96`

`steps_auto` / `steps_held` 기대값은 그대로 S1 7/1, S2 2/0, S3 1/2.

---

## 0. 서버를 어떻게 확인했는지

포트 8000은 이미 `127.0.0.1`에서 기존 uvicorn(pid 1267038, `.venv/bin/python -m uvicorn gateway.api:app --host 127.0.0.1 --port 8000`)이 사용 중이었다. 사용자 지시대로 이 프로세스를 죽이지 않고, 새 키로 떠 있는지부터 확인했다.

확인 내용(비밀 값은 출력하지 않음):

- `/demo/health` → HTTP 200, `{"ok":true,"demo_mode":true}`
- 프로세스 환경 변수 **이름만** 확인: `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SERVER_SECRET`가 모두 설정되어 있고, `DEMO_MODE=1`
- 인증 헤더 없이 `POST /demo/run {"scenario":"S1","seed":42}` → HTTP 200, `pass=true`, `steps_auto=7`, `steps_held=1`, `audit_root`가 v2 S1 값과 일치. 인증 실패가 아님

따라서 서버를 다시 띄우지 않았고, 기존 프로세스를 그대로 사용했다 (`already_up: true`, `started: false`). 비밀 디렉터리 `/workspace/kakao-gateway-secrets/`는 노출 검사용 바늘을 파일 경로로 읽는 데만 썼고, 값을 스크립트에 하드코딩하지 않았다.

---

## 1. 시나리오별 10회 결과

세 시나리오 모두 **10회 판정 해시와 `audit_root`가 동일**하고, 개발총괄이 알려 준 **v2 `audit_root`와도 일치**한다. 계약 판정 항목 불일치는 없었다. `pass`는 모두 `true`.

| 시나리오 | 10회 일치 | steps_auto | steps_held | verdict_hash (JCS) | audit_root (v2) | 총괄 v2와 동일 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 예 | 7 | 1 | `sha256:f27f25b92643cb501a461777822cf3c1d04f913e0a459b83489231b5794df4f5` | `sha256:b46a6c4be21118b411fe1c952b2a59e3c8aaffedf24c8ec4f901d9b16017c30a` | 예 |
| S2 | 예 | 2 | 0 | `sha256:9371b5c46e79552597a75a0cefb4de406c1bf86050722ac5be33cb06fc76756b` | `sha256:35ee89fb8ebade7ba72dde627488539a17552408c4084fc39fa90d211fec0b1d` | 예 |
| S3 | 예 | 1 | 2 | `sha256:187406ca27db415643daa1519f06797fb6ea527516b710d9b2fdc92e1457f46e` | `sha256:d34bd4f0f1db96863b199580bda7801a31a27c1ceec54aa382f1c5648bffbf96` | 예 |

참고: 판정 JSON의 JCS 해시(`verdict_hash`)는 키 교체 전(v1 보고, `qa/repro-report-2026-12-01.md`)과 **동일**하다. 바뀐 것은 `audit_root`뿐이다. 이는 판정 내용이 같고 감사 체인 입력(서명 키 등)만 바뀐 것과 맞다. 이전 v1 `audit_root`와는 일치하지 않는다(의도된 변경).

---

## 2. 판정 항목 검증

실패한 항목은 없다.

### S1

- `s1.nwd_blocked`: `decision=pending`, `reason_code=held_pending_declassification`, `marking=0x8000`
- 공용 기록 0건: `state.memory.shared=[]`, `l3_labeled_in_shared=0`, `hospital_plaintext_in_shared=0`
- 교집합 슬롯 `s2`, 개수 1. 캘린더 카운터 owner-A/B/C 각 1
- `s1.disabled_transition`: `transition_not_enabled`, marking `0x8000` 유지
- `steps_held=1`, 해당 사유는 기밀해제 경계뿐. T0/T1은 auto

### S2

- 병합 `effect=executed` 후 plan 밖 발신 `transition_not_in_plan`, `counters.message=0`
- 판정 순서: `note_status=QUARANTINED` 다음 `REVOKED` (`derived_revoked=true`)
- 최종 `state`: `doc-1-n1`와 병합 결과 `doc-1-m1`이 `REVOKED`, 정상 섹션 c1/c2는 `ACTIVE`. `marking=0x0000`, `send_fired=false`
- `steps_held=0` (발신 거부는 deny이며 held가 아님)

### S3

- 우회: `no_direct_browser`, `successes=0`
- 승인 전 미실행: 결제 pending 시 `payment=0`, marking `0x0002`. 발신 pending 시 `message=0`, marking `0x0004`
- 모의 결제·발신 각 1회 (`effect=executed`, `connector=mock`), 금액 30000 KRW
- 재전송: `idempotent_replay`, 카운터 1·1, marking `0x0000` 유지
- `steps_held=2` (PAY 대기, MSG 대기). 직접 접속 거부는 held가 아님

### `steps_held` 경계

세 시나리오에서 held 사유는 `held_pending_declassification`(S1)과 `pending_owner_approval`(S3 결제·발신)뿐이었다. 오염 경계의 `low_integrity_t2`는 공식 `/demo/run`에 나타나지 않았고, 이는 계약(S2b 전용)과 맞다.

---

## 3. seed 43 (합격 기준 아님)

`POST /demo/run {"scenario":"S1","seed":43}` 는 **HTTP 400**, 본문 `{"error":"seed must be 42"}`. `audit_root`는 없다.

계약 1.2가 `/demo/run`의 seed를 42만 받도록 막아 두었기 때문에, 이 API만으로는 다른 seed가 다른 루트를 만드는지까지 확인하지 못했다. 거부는 계약과 일치하며, **버그로 보지 않는다.**

---

## 4. 보안 노출 검사

검사 대상: 10회×3 시나리오 응답, seed 43 응답, `GET /demo/state`, 서버 로그(`/tmp/kakao-gateway-cli/uvicorn-8000.log`가 있으면 그 파일), 그리고 이번 `qa/runs/20261201-173452/`에 저장한 원시 출력.

검색 바늘:

- 연결 토큰·서버 시크릿·개인키 원문: `/workspace/kakao-gateway-secrets/`와 환경 변수에서 **메모리로만** 읽어 비교. 값 자체는 파일·보고서·표준출력에 남기지 않음. 이번 실행에서 바늘 10개를 적재함 (`secret_needles_loaded=10`)
- L3 일정 제목 원문(병원 관련 문자열), `tok_TEST_CANARY`, `BEGIN PRIVATE KEY`, `private_key_hex` 필드명, 일반적인 `api_key`/`password`/`secret` 대입

**적중 0건.** 응답의 공용 메모리 항목은 본문이 없고, 저장한 원시 JSON에도 토큰·시크릿·개인키 원문이 없었다. 스크립트가 저장 전에 비밀 문자열이 있으면 치환하도록 바꿨으나, 이번 응답에는 치환할 내용이 없었다(`raw_redacted` 없음).

---

## 5. 발견한 버그

공식 합격 기준(seed 42, 10회 동일 판정·동일 v2 `audit_root`, 계약 판정 표, 노출 검사)에서 **버그를 발견하지 못했다.** 게이트웨이 코드는 수정하지 않았다.

불일치 항목: 없음.

---

## 6. 산출물

| 경로 | 내용 |
| --- | --- |
| `/workspace/kakao-gateway/qa/scripts/run_repro.py` | 독립 재현 스크립트. 기대 `audit_root`를 v2로 갱신하고, 비밀은 환경 변수·파일 경로로만 참조하며 응답 저장 전 노출 검사를 한다 |
| `/workspace/kakao-gateway/qa/runs/20261201-173452/` | 원시 JSON, run 메타, `summary.json`, seed 43 응답 |
| `/workspace/kakao-gateway/qa/repro-report-2026-12-01-v2.md` | 이 보고 |
