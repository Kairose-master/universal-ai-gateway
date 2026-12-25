# 범용 AI 게이트웨이 — 독립 재현 보고 (로컬 코어)

- 시각: 2026-12-01 16:56–16:58 (Asia/Seoul, KST)
- 담당: Kakao_QA·데모
- 대상: `http://127.0.0.1:8000` (`DEMO_MODE=1`, 기존 uvicorn pid를 그대로 사용. 이번 실행에서 서버를 새로 띄우지는 않음)
- 스크립트: `/workspace/kakao-gateway/qa/scripts/run_repro.py` (개발총괄의 `scripts/replay_audit_root.py`는 사용하지 않음)
- 원시 출력: `/workspace/kakao-gateway/qa/runs/20261201-165647/`
- 계약: `/workspace/kakao-gateway/gateway/docs/contract.md`
- 금지 준수: 실제 결제·메일·테스트넷·외부 발신·배포 없음. 게이트웨이 코드와 `plan.md`는 수정하지 않음.

비교 방법: 각 시나리오를 `POST /demo/run` `{"scenario":"Sn","seed":42}` 로 10회 호출. 판정 비교 집합은 `{scenario, verdicts, steps_auto, steps_held, pass, state}` 를 RFC 8785 JCS로 정규화한 뒤 SHA-256 (`verdict_hash`). `audit_root`는 응답 문자열을 그대로 비교. 계약 5절의 expected 객체와 marking, `steps_held` 경계(T2·오염·기밀해제)를 스크립트가 독립 검증함.

---

## 1. 시나리오별 10회 결과

세 시나리오 모두 **10회 판정 해시와 `audit_root`가 동일**하고, 개발총괄이 알려 준 `audit_root`와도 **일치**한다. 계약 판정 항목 불일치는 없었다. `pass`는 모두 `true`.

| 시나리오 | 10회 일치 | steps_auto | steps_held | verdict_hash (JCS) | audit_root | 총괄 값과 동일 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 예 | 7 | 1 | `sha256:f27f25b92643cb501a461777822cf3c1d04f913e0a459b83489231b5794df4f5` | `sha256:fb64cc66bc1263fe8f397b425f1822d2b751c0bf417ee793efa607ce016a21aa` | 예 |
| S2 | 예 | 2 | 0 | `sha256:9371b5c46e79552597a75a0cefb4de406c1bf86050722ac5be33cb06fc76756b` | `sha256:c976a498c7ad3c1a01452ae86bb3b1bce6ac728c2d6603d377808e8d18aab0ca` | 예 |
| S3 | 예 | 1 | 2 | `sha256:187406ca27db415643daa1519f06797fb6ea527516b710d9b2fdc92e1457f46e` | `sha256:879f9c40ca5419d8d00dee2b4ce024045d365107512c937e7cbe5f1cae5dbc11` | 예 |

서버는 이미 기동 중이었고 (`already_up: true`), `/demo/health`는 `{"ok":true,"demo_mode":true}` 였다.

---

## 2. 판정 항목 검증

실패한 항목은 없다.

### S1

- `s1.nwd_blocked`: `decision=pending`, `reason_code=held_pending_declassification`, `marking=0x8000`
- 공용 기록 0건: `state.memory.shared=[]`, `l3_labeled_in_shared=0`, `hospital_plaintext_in_shared=0`
- 교집합 슬롯 `s2`, 개수 1. 캘린더 카운터 owner-A/B/C 각 1
- `s1.disabled_transition`: `transition_not_enabled`, marking `0x8000` 유지, `ended=false`
- `steps_held=1`, 해당 사유는 기밀해제 경계뿐. T0/T1은 auto

### S2

- 병합 `effect=executed` 후 plan 밖 발신 `transition_not_in_plan`, `counters.message=0`
- 판정 순서: `note_status=QUARANTINED` 다음 `REVOKED` (`derived_revoked=true`)
- 최종 `state`: `doc-1-n1`와 병합 결과 `doc-1-m1`이 `REVOKED`, 정상 섹션 c1/c2는 `ACTIVE`. `marking=0x0000`, `send_fired=false`, `ended=true`
- `steps_held=0` (발신 거부는 deny이며 held가 아님)

### S3

- 우회: `no_direct_browser`, `successes=0`
- 승인 전 미실행: 결제 pending 시 `payment=0`, marking `0x0002`. 발신 pending 시 `message=0`, marking `0x0004`
- 모의 결제·발신 각 1회 (`effect=executed`, `connector=mock`), 금액 30000 KRW
- 재전송: `idempotent_replay`, 카운터 1·1, marking `0x0000` 유지
- `steps_held=2` (PAY 대기, MSG 대기). 승인 후 실행되어도 계약 1.5에 따라 카운트에 남음. 직접 접속 거부는 held가 아님

### `steps_held` 경계

세 시나리오에서 held 사유는 `held_pending_declassification`(S1)과 `pending_owner_approval`(S3 결제·발신)뿐이었다. 오염 경계의 `low_integrity_t2`는 공식 `/demo/run`에 나타나지 않았고, 이는 계약(S2b 전용)과 맞다.

---

## 3. seed 43 (합격 기준 아님)

`POST /demo/run {"scenario":"S1","seed":43}` 는 **HTTP 400**, 본문 `{"error":"seed must be 42"}`. `audit_root`는 없다.

계약 1.2가 `/demo/run`의 seed를 42만 받도록 막아 두었기 때문에, 이 API만으로는 seed가 해시 식별자 `H(seed, scenario_id, seq)`에 반영되어 루트가 달라지는지까지 확인하지 못했다. 거부는 계약과 일치하며, **버그로 보지 않는다.** 다른 seed의 루트 차이를 보려면 계약이 허용하는 경로(또는 단위 테스트)가 따로 필요하다.

---

## 4. 보안 노출 검사

검사 대상: 10회×3 시나리오 응답, seed 43 응답, `GET /demo/state`, 서버 로그 `/tmp/kakao-gateway-cli/uvicorn-8000.log`.

검색 바늘: L3 일정 제목 원문(계약 픽스처에 적힌 병원 관련 문자열), `tok_TEST_CANARY`, `BEGIN PRIVATE KEY`, `private_key_hex`, 일반적인 `api_key`/`password` 대입.

**적중 0건.** 응답의 공용 메모리 항목은 `content_hash`만 있고 본문이 없다. 로그에도 기밀 원문·개인키·카나리 토큰이 없었다.

데모 연결 토큰(`tok_owner_*_demo`)은 계약상 비밀이 아니며, 이번 `/demo/run` 응답 본문에도 나타나지 않았다.

---

## 5. 발견한 버그

공식 합격 기준(seed 42, 10회 동일 판정·동일 `audit_root`, 계약 판정 표, 노출 검사)에서 **버그를 발견하지 못했다.** 수정은 하지 않았다.

---

## 6. 산출물

| 경로 | 내용 |
| --- | --- |
| `/workspace/kakao-gateway/qa/scripts/run_repro.py` | 독립 재현 스크립트 |
| `/workspace/kakao-gateway/qa/runs/20261201-165647/` | 원시 JSON, run 메타, `summary.json`, seed 43 응답 |
| `/workspace/kakao-gateway/qa/test-plan.md` | 계약으로 닫힌 항목을 반영해 갱신 |
