# r15 보안 감사 검토 (integration/r15 b5868a6)

- 작성: Kakao_보안검증, 2026-12-02 16시대(KST). 요청: 릴리스당 1회 r15 보안 감사.
- 대상: `b5868a6b6388f5c820794f9e1445e7c01d663c54`(main `4bca259`에서 fast-forward 가능, 비병합 30커밋·병합 22, 59파일 +5564/−121). P23 `gateway/` 트리 `4d2a3ce904b5f3154d41a66bb1766693cbefbe6f`.
- 이전 판정: `handoff/security-verdict-r14b.md`(4bca259, OK, 차단 0, V-B1·L-6 낮음 이월).
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.
- 변이 134건 전체 실행 원자료는 이 문서 작성 시점에 아직 없다. 판정은 "변이 전체 원자료 대기"를 조건으로 단다(9절).

## 1. 판정

**조건부. 차단 1건(F-1).** 그리고 변이 전체 실행 원자료 대기.

| 항목 | 결과 |
| --- | --- |
| F-1 묶음 승인 키 용도 | **차단(중간).** 묶음 서명을 계획 용도 키로 검증한다. 승인 키를 교체해도 옛 키 묶음이 T2 결제를 승인하고 실제 결제 1회가 나간다 |
| F-2 V-B1 수정 범위 | 낮음. 이름 바인딩은 막혔고, getattr·값 전달·`builtins.__import__`가 남았다 |
| F-3 LIVE-P97 장부 대조 | 낮음. 대소문자·폭 없는 공백·전각 숫자 변형이 대조를 비껴간다 |
| V-B1 / L-6 | 수정 확인(r14b 재현 시험이 단언 변경 없이 통과) |
| attacks19 strict xfail 3건 | 마커 3줄만 지웠다. 단언 변경 0 |
| q427 N-E8c 계약 시험 | 불변식 다섯 조건 중 넷을 직접 잡는다. `_policy` 호출처는 enforce.py만 센다(attacks20 N으로 보강). 근거 줄 번호는 낡았다 |
| q428 변이 게이트 | 코드와 스텁 13경우로 확인. 설계대로 분류한다 |
| q429 N-C4k~n | 의미 있는 C2·C3 단독 지점. 4건 단독 실행(개발총괄 /tmp/r15-mut, 16:05~16:09 KST)에서 모두 KILLED(live) |
| main을 b5868a6으로 fast-forward | 의견: 지금은 보류. F-1 수정과 변이 원자료 조건 충족 뒤 가능(10절) |

## 2. 격리와 방법

- 작업 사본: `/tmp/gw-review22`(bare `--no-local` 클론 `base.git`, 워크트리 `wt`=b5868a6, `wt-old`=4bca259). 개발총괄 저장소(`/tmp/r14`)는 읽기만 했다.
- 실행은 `env -i` + LD_PRELOAD다. pytest는 nonet2(AF_UNIX·loopback만 허용, 그 밖은 차단·기록), ci_attacks는 nonet(AF_UNIX만). `unshare -n`은 쓰지 않았다. pytest `-n`은 쓰지 않았다(단일 프로세스).
- 차단 기록: nonet2 `attempts2.log`·nonet `attempts.log` 모두 0줄(또는 파일 없음). **실제 네트워크 시도 0건.**
- 금지 경로(`/workspace/kakao-gateway-secrets/`, old-git.tar)는 열지 않았다. `/tmp/gw-review10~21`, `q94-verification`, `q96`, `r12c`, `r13b`, `r14-mutsrc`, `q357`은 수정하지 않았다. 개발총괄의 `/tmp/r14`, `/tmp/r15-mut*`, `/tmp/r15-mutsrc-b5868a6`, `/tmp/r13-verify/mut-r15-full*`은 읽기만 했다.
- **변이 테스트는 한 건도 돌리지 않았고 `mutlock2.sh`도 쓰지 않았다.** q428은 변이를 적용하지 않는 스텁 러너로 `ci_mutants_sharded.py`의 분류만 확인했다(6절). `run_mutants.py --check-applied`(파일 읽기만, 시험 실행 없음)로 134건 적용 가능 여부를 셌다.
- 판정은 결정적 코드 경로만 본다. LLM 분류기에 기대는 통과는 없다.

## 3. 게이트 재현 (b5868a6에서 직접)

| 항목 | 개발총괄 보고 | 내 재현 |
| --- | --- | --- |
| pytest `-m "not mutation"`, 기본 TMPDIR | 1046 passed / 29 xfail | 1046 passed, 18 deselected, 29 xfailed (71.6s) |
| 같은 시험, `TMPDIR=/tmp` | 1046 / 29 | 1046 passed, 29 xfailed (68.1s) |
| mutation 표시 시험 | — | 18 passed (수집 1093 = 1046 + 29 + 18) |
| web/chat | 48 | 48 passed |
| sdk | 75 | tests 56 + conformance 19 = 75 passed |
| deploy | — | 34 passed |
| ci_attacks `--check` | 1103/1103, strict xfail 0 | collected 1103, passed 1103, xfail_strict 0, failed 0, **check same**, exit 0 (HOME=/tmp/h22) |
| ci_attacks 재실행(보존 사본, tests/live attacks만) | — | 1103 passed |
| repro 7종 | 7×10/10 | W1·W2·W3·S1·S2·S3·X1 모두 10/10, exit 0 |
| 감사 루트 | 10/10 | 10/10, exit 0 |
| gitleaks 기록(`--redact` + baseline) | 통과 | 0 (281 커밋) |
| gitleaks 기록(baseline 없음) | — | 32 = baseline 32건과 Fingerprint 집합이 같다 |
| gitleaks `4bca259..HEAD` | 통과 | 0 (30 커밋) |
| gitleaks `52ebd3c..HEAD` | — | 0 (120 커밋) |
| gitleaks 트리 / 감사 산출물 | — | 0 / 0 |
| gitleaks 양성 대조 | — | 가짜 Slack 토큰 파일에서 `slack-bot-token` 1건(같은 config) |
| P23 | 4d2a3ce9 | `git ls-tree HEAD -- gateway` = `4d2a3ce904b5f3154d41a66bb1766693cbefbe6f`, `live-p23.yml:20`과 같다 |
| `git diff --check 4bca259..HEAD` | 통과 | 0 |
| `run_mutants.py --check-applied` | — | CHECK total=134 not_applied=0 |

- 시험 수 +100(993→1093)은 새 108건에서 줄 번호만 바뀐 `test_env_vars_doc_complete` 8건을 뺀 값이다. 목록은 `review-r15-test-ids.txt`.
- gitleaks는 `gateway/.gitleaks.toml`을 써야 사용자 규칙(`gateway-connection-token`)이 켜진다. baseline은 `--redact`로 만든 것이라 기록 스캔도 `--redact`를 줘야 0이 된다(ci_gate.sh:230과 같다). 처음 설정 없이 돌린 결과는 버렸다.
- 개발총괄 변이 원본 `/tmp/r15-mutsrc-b5868a6`은 내 `wt`와 `diff -r`(.git·캐시 제외) 차이 0이다.

## 4. `4bca259..b5868a6` diff 검토

### 4.1 묶음 승인(b15/q418)과 UI(q425)

| 질문 | 판정 | 근거 |
| --- | --- | --- |
| T2 오너 승인 범위가 넓어지는가 | **넓어진다(F-1)** | `approval_bundle.py:77`이 `crypto.public_key_hex`(계획 용도 키)와 비교한다. 단일 승인은 키 변경 뒤 승인 용도 키(`policy.py:118~122`)를 쓴다 |
| 혼동 대리(confused deputy) | 막힘 | 제출 연결 신원이 자원 오너여야 한다(`approval.py` verify_approval 앞단). 묶음 레코드의 owner_id·scenario_id·action_hash가 호출과 같아야 한다(`approval_bundle.py:167~170`) |
| 서명·Intent 결속 | 맞음 | 서명 대상은 페이로드 JCS 전체(domain·owner·scenario·run·nonce·action_hashes·expires_at·count). 항목은 action_hash 정확 일치로만 효력. action_hash는 tool·transition·ir_hash·idem_key·args_hash를 담는다 |
| 재사용·재생 | 막힘 | 항목 nonce = hash(묶음 nonce, action_hash)(`approval_bundle.py:139~140`), `ApprovalService.claim`이 run_id 일치와 일회 nonce를 본다(`approval.py:287·289`). attacks20 `test_b_bundle_item_is_single_use` |
| run 결속 | 맞음 | 서명 run_id는 레코드와 일치 검사 뒤 claim에서 현재 run과 비교. attacks20 `test_b_bundle_for_other_run_has_no_effect` |
| args_hash 결속 | 맞음 | action_hash 정확 일치. 목록 밖 해시는 LIVE-P82 시험과 같다 |
| 상한 | 맞음 | 항목 3·TTL 900초는 서명 검증 뒤(`approval_bundle.py:104~110`). attacks20 `test_b_bundle_caps_apply_after_signature` |
| 상태 변경 GET | 없음 | `approval_bundle_view.py`, `demo_approval.render_bundle_section`, `web/chat/view.py render_bundle_card`는 문자열만 만든다. 입력 요소 0, 모든 값 escape. attacks20 `test_b_bundle_card_is_readonly_and_escaped` |

정보 항목: 카드가 action_hash와 대기 여부만 보여 주고 도구·금액·수취인은 보여 주지 않는다(I-1). 저장소에 오너 쪽 묶음 서명 도구는 없다. 묶음 만료는 게이트웨이 시계(`LiveGateway._now`)가 아니라 `time.time()`을 쓴다(`approval_bundle.py:85`, I-2). 속도 제한 기록은 프로세스 전역이다(I-3, 서명 검증 뒤에만 세므로 오너 자신만 소진할 수 있다).

### 4.2 C16 장부 대조·가용성·확인 영속(b47/b48/q421)과 데모(q426)

- submit은 제안자만(`orchestrator.py:268`), 장부 대조가 맞으면 `no_write_down`(`orchestrator.py:281`). confirm은 actor = owner-{lane}, 봉투가 틀(run_id·ir_hash·summary_hash)에 묶이고 봉투·ir_hash 서명을 모두 검증한다. release는 오너만, `load_live_plan`이 만료·nonce를 다시 본다. 제안자의 call·grant·load는 `orchestrator_no_exec`.
- 확인 저장소: 디렉터리 0700·파일 0600, `O_NOFOLLOW`, uid 검사, flock, 원자적 교체, 비밀 필드 거부(`orchestrator_confirm_store.py`).
- 복원 무결성: 복원 때 각 확인을 현재 계획 키로 다시 검증한다(`orchestrator.py:114~135·216`). 위조·변조 확인은 버려진다. attacks20 R 3경우(not_after 변조, 남의 키 위조, 다른 해시의 core 서명) 모두 해당 레인 미복원, release `unsigned_plan`, 실행 0.
- 정보: 저장된 `integ`는 서명되지 않는다(`orchestrator.py:195~219`). 쓰임은 재제출 때 LOW 유지(`orchestrator.py:288~290`)와 검토 데이터뿐이고 같은 uid 파일 쓰기가 전제다(I-4). `_load_confirm_state`는 `__init__`에서 `_key_scope()` 밖에서 돈다. release 경로는 키 범위 안에서 다시 검증하므로 닫힌 쪽으로 실패한다. 여러 프로세스가 같은 디렉터리를 쓰면 마지막 쓰기만 남는다(닫힌 쪽 실패).
- 장부 대조(F-3): 직접·부분 문자열(4자 이상)·전체 base64·한 원자 안의 자릿수 조각만 본다(`confidential_ledger.py:90~126`). 대소문자, 폭 없는 공백 삽입, 전각 숫자가 비껴간다. 문서는 번역·의역을 범위 밖이라 적지만 이 셋은 base64와 같은 기계적 변형이다. C16은 오너 확인을 따로 요구하므로 낮음.

### 4.3 enforce_types(b38)

`git show 4bca259:gateway/gateway/enforce.py`의 `class AuthenticationError`부터 `_ExternalEffectDenied` 앞까지와 `enforce_types.py`의 같은 구간을 비교했다. 차이는 `owner_of_role` 안의 지연 import 2줄과 주석 1줄뿐이다(`enforce_types.py:29~30`). `GATEWAY_LANE`은 여전히 enforce.py에 있고 호출마다 읽는다. **의미 변경 없음.**

### 4.4 Gemini 어댑터와 예제(q407)

- 예외는 except 블록 밖에서 새로 던져 `__cause__`·`__context__`가 없다(`gemini_adapter.py:17~27·29~34·57~63`). attacks20 G가 traceback 문자열에 키가 0건임을 확인한다.
- 도구 호출은 `BaseAdapter.handle` → 세션 → 게이트웨이로만 간다. 첫 후보만 읽는다(`gemini_adapter.py:36~43`). 둘째 후보의 결제 functionCall은 제출되지 않는다(attacks20 G).
- 게이트웨이 우회 경로 없음. 예제는 FakeTransport만 쓴다.

### 4.5 배포 환경·기동 검사와 builder 문서(q412)

- `deploy/env_check.py:26~29`가 DEMO_MODE=1과 비어 있지 않은 토큰을 요구한다. 출력은 설정 이름뿐이다(`env_check.py:51`). 값은 찍지 않는다.
- `deploy/startup_check.py:55`는 포트 확인용으로 127.0.0.1에만 bind한다.
- 정보: 토큰 강도(길이·엔트로피)는 보지 않는다. `GATEWAY_MCP_HTTP_HOST`는 제한하지 않으며 Dockerfile의 0.0.0.0은 문서에 적힌 설계다(I-8).

### 4.6 읽기 전용 요약 도구(q413/q414)

`demo/trace_summary.py`와 `qa/scripts/repro_summary.py`는 게이트웨이 도구가 아니라 오프라인 스크립트다. 파일 읽기와 stdout 출력뿐이고 쓰기·네트워크·subprocess가 없다. 게이트웨이 라벨·taint 경로를 거치지 않으므로 No Write Down과 무관하다. repro_summary는 셀을 escape하고, trace_summary는 하지 않는다(입력은 저장소 고정 trace, 정보).

## 5. 수정 확인

- **V-B1**: `external_mcp.py:347~382 _dynamic_bound_names`가 from-import 별칭, 절대 별표 import, 대입·주석 대입·바다코끼리 대입의 사슬을 추적하고 `_reject_dynamic`이 그 이름의 호출을 거부한다(`external_mcp.py:395`). attacks19의 두 재현이 통과하고 attacks20 D 4경우(별칭·별표·대입 사슬·바다코끼리)도 거부된다. 남은 형태는 F-2.
- **L-6**: 효과 뒤 멱등 기록과 pending 완료를 먼저 하고, `_rewind_audit` 실패(OSError·RuntimeError)는 `_EffectAuditUnavailable("audit_unavailable")`로 바꾼다(`enforce.py:872~881`). attacks19 L이 통과한다.
- **attacks19 전환**: `test_attacks19.py` diff는 `@pytest.mark.xfail(...)` 3줄 삭제뿐이다. 단언·본문 변경 0.

## 6. q427·q428·q429

### 6.1 q427 `test_p10_ne8c_invariant.py`(10건)

| equivalent_mutants.json `recheck_if` | 잡는 시험 | 판단 |
| --- | --- | --- |
| 변수 라벨 기록자 추가 | `..._variable_label_writer_records_external_low` | 잡는다. 다만 줄 정규식이라 별칭(`d = self.variable_labels; d[k] = v`)·`setattr`·`operator.setitem`은 못 잡고, 범위가 `gateway/gateway`뿐이다(adapters 제외) |
| 결제 인자 키 확장 | `..._payment_argument_keys_fixed` | 잡는다 |
| 호출 키 일치 제거 | `..._reference_key_rejected` 7건(행동 시험) | 잡는다 |
| `_policy` 호출처 추가 | `..._enforce_policy_call_site_is_one` | **부분.** enforce.py 안만 센다. live.py·orchestrator.py 등에 호출처가 생기면 못 잡는다. attacks20 `test_n_policy_call_sites_across_product`가 제품 전체(정의 안 super() 위임 제외)에서 1곳임을 단언한다 |
| live.py 보증 LOW 조건 제거 | 기존 `test_p40…[L3-LOW-EXTERNAL]`에 위임 | 잡는다 |

r15 코드에서 N-E8c 근거 세 고리(S1~S3)를 다시 읽었다. 기록자는 `enforce.py:1240` 하나, `EXTERNAL_LOW`는 `live.py:57`, 호출 키 일치는 `live.py:358`이 `_policy`(`enforce.py:789`, 호출처 하나)보다 먼저 돈다. **N-E8c 동등은 r15에서도 성립한다.**

근거 줄 번호는 r14 기준으로 낡았다. 개발총괄이 적은 "enforce.py 573·620·1288 근처"도 실제와 다르다.

| basis 표기 | r15 실제 |
| --- | --- |
| `live.py:506` (label.conf) | `live.py:530` |
| `enforce.py:1296` (기록자) | `enforce.py:1240` |
| `live.py:56·360-363` | `live.py:57·384-387` |
| `enforce.py:1310-1313` | `enforce.py:1254-1257` |
| `live_plan.py:63·96` | 같다 |
| `live.py:336` (호출 키 일치) | `live.py:358` |
| `enforce.py:849` (`_policy` 호출) | `enforce.py:789` |
| `live.py:451` (LOW 보증 조건) | `live.py:475` |

### 6.2 q428 변이 게이트

코드(`scripts/ci_mutants_sharded.py:100~166·191`, `ci_gate.sh:156~180`): 기본 문턱 = 전체 − 동등 목록 수(134 − 1 = 133). SURVIVED(목록 밖), ERROR(collect), NOT_APPLIED, UNDETECTED(샤드 실패·NULL_FAILED 포함), 그 밖의 상태는 모두 실패다. 동등 목록 파일이 없거나 형식이 틀리면 `load_failed`로 실패한다.

스텁 러너(`MUTANTS` 4건, 변이 미적용, 상태만 보고)로 13경우를 돌렸다.

| 경우 | 결과 |
| --- | --- |
| N-E8c만 SURVIVED | exit 0, killed 3/3 |
| 목록 밖 SURVIVED | exit 1 `survived_outside` |
| ERROR(collect) 1 | exit 1 |
| NOT_APPLIED 1 | exit 1 |
| 러너 exit 1(NULL_FAILED 모사) | exit 1 `undetected=4` |
| 모르는 상태(TIMEOUT) | exit 1 `other=` |
| 전부 KILLED | exit 0, `equivalent_killed=N-E8c` 보고만 |
| `--min-killed 0` + 목록 밖 SURVIVED | exit 1(문턱을 낮춰도 실패) |
| 동등 파일 형식 오류 / 없음 | exit 1 `load_failed` |
| 동등 목록에 3건 추가 + 그 3건 SURVIVED | **exit 0, 문턱 1** |
| 문턱 5 > 전체 4 | exit 1 |

마지막에서 둘째 경우가 정보 항목 I-5다. 동등 목록이 생존 허용과 문턱 계산을 함께 정하므로, 목록 한 줄 추가가 곧 게이트 완화다. `accepted_by`는 자유 문자열이고 판정 문서 존재를 확인하지 않는다.

### 6.3 q429 N-C4k~n

- N-C4k: 쓰기 T2 대기 블록의 `read_session_integ`를 HIGH로 고정(C2).
- N-C4l: `call()` 진입의 세션 범위 누수 검사 생략(C3).
- N-C4m: `owner_approve` t2 검토의 읽기 세션 무결성 줄 생략(C2).
- N-C4n: 범위 없는 `taint()`의 분리 세션 합산 생략(C3). N-C4b(블록 전체 제거)와 다른 단독 지점이다.

r14b 판정 N-3이 요구한 단독 지점에 맞는다. 4건 단독 실행 기록(`/tmp/r15-mut/mutants.json`, NULL P0·live·full 통과)에서 모두 KILLED(live).

## 7. 새 발견

| ID | 심각도 | 내용 | 위치 | 재현 |
| --- | --- | --- | --- | --- |
| F-1 | **중간, 차단** | 묶음 서명 검증이 계획 용도 키와 비교한다. 승인 용도 키만 교체하면 (a) 옛 키(=계획 키) 묶음이 grant되고 결제가 실제로 1회 나간다, (b) 승인 키를 폐기해 활성 승인 키가 없어도 계획 키 묶음이 통과한다, (c) 새 승인 키 묶음은 거부된다. C8 용도 분리와 LIVE-P73(교체·폐기 키 효력 상실)이 묶음 경로에서 깨진다 | `approval_bundle.py:69~81`(특히 77), 대조 `policy.py:118~122` | attacks20 K strict xfail 3, 대조군 2 |
| F-2 | 낮음 | V-B1 수정 뒤에도 `getattr(importlib, "import_module")(...)`, `map(import_module, [...])`, `builtins.__import__(...)`가 거부되지 않고 대상 모듈은 고정 집합 밖이다. 거부 목록 방식의 같은 부류다 | `external_mcp.py:88~92·385~398` | attacks20 D strict xfail 3 |
| F-3 | 낮음 | LIVE-P97 장부 대조가 대소문자 변경, U+200B 삽입, 전각 숫자를 놓친다 | `confidential_ledger.py:45~126` | attacks20 P strict xfail 3 |
| I-1 | 정보 | 묶음 카드에 도구·금액·수취인이 없다. 오너 서명 도구가 생기면 그 화면에 대기 레코드의 내용을 함께 보여야 한다 | `approval_bundle_view.py`, `demo_approval.py:38~70` | — |
| I-2 | 정보 | 묶음 만료가 게이트웨이 시계 대신 `time.time()` | `approval_bundle.py:85` | — |
| I-3 | 정보 | 묶음 속도 기록이 프로세스 전역 | `approval_bundle.py` `_bundle_hits` | — |
| I-4 | 정보 | C16 저장 `integ` 무서명, 복원이 키 범위 밖, 다중 프로세스 마지막 쓰기 | `orchestrator.py:107·195~219` | — |
| I-5 | 정보 | 동등 목록이 생존 허용과 문턱을 함께 정한다. `accepted_by` 미검증 | `ci_mutants_sharded.py:100~120·189~191` | 스텁 6.2 |
| I-6 | 정보 | N-E8c basis 줄 번호가 r14 기준 | `equivalent_mutants.json` | 6.1 표 |
| I-7 | 정보 | q427 S1은 줄 정규식, 범위 `gateway/gateway`. `_policy` 수는 enforce.py만 | `test_p10_ne8c_invariant.py` | attacks20 N 보강 |
| I-8 | 정보 | 토큰 강도 미검사, HTTP 호스트 미제한(문서화된 설계), trace_summary 미이스케이프 | `deploy/env_check.py:28`, `demo/trace_summary.py:17` | — |
| I-9 | 정보 | r15 새 보안 코드(`approval_bundle.py`, `owner_keys.py`, `orchestrator.py`, `confidential_ledger.py`)를 겨냥한 변이가 0건이다 | `security/live-regression/mutants/` | — |

F-1 수정 제안: `_signature_valid`의 기대 키를 단일 승인과 같은 규칙으로 정한다. 키 변경이 없으면 두 용도 키가 같으므로 항상 `registry.approval_public_key_hex(owner)`를 쓰고 `KeyError`면 거부하는 한 줄 변경으로 충분하다. 수정 뒤 attacks20 K의 strict xfail 3건이 XPASS로 실패하므로 마커만 지운다(단언은 그대로).

## 8. 감사 회귀 시험 `security/live-regression/attacks/test_attacks20.py`

- 26건 = 기대 17 + strict xfail 9(F-1 3, F-2 3, F-3 3). xfail은 모두 `strict=True, raises=AssertionError`이고 `--runxfail`로 실패 지점이 의도한 단언임을 확인했다(F-1 (a)의 메시지: "교체된 옛 승인 키의 묶음이 ok였고 결제 1회").
- 단독(사본 `gateway/tests/live/`): 17 passed, 9 xfailed. ci_attacks 사본 실행: collected 1129, passed 1120, xfail_strict 9, failed 0, xpass 0, exit 0.
- 네트워크 0회를 autouse 픽스처가 단언한다. 묶음 속도 기록은 시험마다 비운다.
- 이 파일이 들어가면 `gateway/docs/live-regression-attacks.json`을 다시 만들어야 `ci_attacks --check`가 same이 된다. 감사는 그 파일을 고치지 않았다.

## 9. 변이 원자료 조건

작성 시점(16:3x KST)에 개발총괄의 134건 전체 실행(`/tmp/r15-mut-full-run.sh`, 16:22 시작, 3샤드, 원본 b5868a6)은 NULL 대조 단계였고 결과 행은 0이었다. 판정은 아래가 모두 맞을 때 이 조건을 닫는다.

1. `/tmp/r13-verify/mut-r15-full.json`(또는 `/tmp/r15-mut-full/mutants.json`)이 134행이고 각 샤드 로그에 NULL P0·live·full 통과가 있다.
2. `ci_mutants_sharded.py` 출력이 `exit 0: pass`이고 killed ≥ 133, survived는 N-E8c만(또는 없음), not_applied 0, error_collect 0, undetected 0, other 0이다.
3. N-C4k~n이 전체 실행에서도 KILLED다.
4. 실행 원본이 b5868a6과 같다(16:3x KST에 `diff -r` 차이 0을 확인했다).
5. F-1 수정 커밋이 `approval_bundle.py`와 시험·마커만 바꾸면 변이 재실행은 요구하지 않는다(그 파일을 겨냥한 변이가 없다). 대신 `--check-applied` 134/0과 pytest·ci_attacks 게이트를 다시 확인한다. 변이 대상 파일(`policy.py` 등)을 건드리면 해당 변이를 다시 돌린다.

## 10. fast-forward 의견

지금 main을 b5868a6으로 fast-forward하는 것은 **보류**를 권한다. F-1은 새로 합친 코드가 C8에서 오너가 교체해 내보낸 키에 T2 승인 권한을 남기는 문제이고, 수정은 작다. F-1 수정(+attacks20 K 마커 제거, attacks JSON 재생성)과 9절 조건이 맞으면 그 커밋으로 fast-forward해도 된다고 본다. F-2·F-3은 낮음으로 이월해도 된다.
