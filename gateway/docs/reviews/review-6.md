# review-6 — feature/live-flow review-5 반영본 보안 검증

- 대상: `feature/live-flow` @ `bd93d862e5b13aced27b45b69738571adff7b47f` (개발총괄 보고 head). 기준: `4ee15c4` (review-5 대상).
- 검증 중 원격 head가 `7d406fb67f71b59420327565143531a87dadc65f`(부모 `bd93d86`, 2026-12-02 00:33 KST)로 한 커밋 전진했다. 변경은 `gateway/docs/live-flow.md` +16줄뿐(.py 변경 0)이라 아래 결과는 `7d406fb`에도 그대로 적용된다.
- `main` = `9ff2b6edb20552c7fb2e21bb3f3b9f059d8b9603`.
- 작업 위치: `/tmp/gw-review8/`(clone, 변이 작업, 공격 사본). 원본 저장소·원격에는 쓰지 않았다. 이 파일은 커밋하지 않는다.
- 판정 기준: 직접 재현한 수치만 인정. 개발총괄 보고서(`handoff/live-flow-round3-report.md`, `mutants-round3.txt`)는 참고만 했다. LLM 분류기 기반 통과는 인정하지 않았다(모든 판정은 결정적 코드 검사·테스트).
- 작성: 2026-12-02 00:40 KST.

## 1. 판정

**병합: 가 (차단 사유 없음).** review-5의 차단 2건(B1, B2)과 R5-3~R5-8 6건이 모두 코드와 테스트로 닫혔고, 기존 27개 + 신규 13개 변이 40개가 모두 죽는다. 새로 찾은 문제는 Low 2건과 Info 몇 건이고 결제·발신 우회는 없다.

권장(병합 조건 아님, 제출 전에 처리하면 좋음): L6-1, L6-2.

## 2. 주장 대조

| 주장 | 재현 결과 | 판정 |
|---|---|---|
| head `bd93d86` | 일치. 4ee15c4 이후 커밋 7개(아래). 원격은 문서 커밋 `7d406fb`로 전진 | 일치(+문서 1커밋) |
| B1 `f74bbb3`, B2 `e9d6e9e`, R5-3~8 `980df1b`, 문서 `9506bb4` | 모두 존재. 다만 보고에 없는 `be2d161`(오너 승인 CLI·judge_setup·live_e2e, 23:52 KST)과 병렬 커밋 `0d2735e`(같은 수정의 다른 판, 부모 be2d161)가 있고 `bd93d86`이 둘을 병합 | 구성 보고 불완전(Info) |
| pytest 400 passed, 그중 LIVE 125 | 400 passed / tests/live 125 passed / P0 24 passed | 일치 |
| S1~S3 v3 audit_root 10/10 동일 | S1 `27183bff…`, S2 `5a57d162…`, S3 `3f48bae7…` 각 10회 1종, pass=True. 고정값과 일치 | 일치 |
| 공식 도구 13개 | TOOL_SPECS 15 = 공식 13 + LIVE 전용 2(`gw.plan.load`, `gw.plan.prepare`). `openai_tools.json` 13 | 일치 |
| gitleaks 0 | 저장소 루트에서 `git --all`(20커밋) 0, `dir .` 0, 기본 설정 `git --all` 0. 양성 대조(합성 샘플) 9건 탐지 | 일치 |
| M11d·M11e KILLED | M11d → `test_p11_core_commit_mismatch_rejected`, M11e → `test_p11_forged_envelope_signature_rejected[4종]`로 P0에서 죽음 | 일치 |
| M05b·M08c·M17c 계층별 단위 테스트 커밋 | `test_live_p05c_*`, `test_live_p08e_*`, `test_live_p17d_*`가 각각 해당 변이를 죽임 | 일치 |

커밋(KST, 부모):
```
be2d161 (4ee15c4) 23:52 Add the owner approval CLI, judge setup, and an end-to-end LIVE run over MCP.
0d2735e (be2d161) 00:14 Refuse DEMO_MODE=1 on the generic path, pin envelope signature and core_commit checks, ...
f74bbb3 (be2d161) 00:15 Require owner-only startup mode for LIVE
e9d6e9e (f74bbb3) 00:15 Cover LIVE envelope signature and core binding
980df1b (e9d6e9e) 00:17 Apply LIVE review 5 validation and audit fixes
9506bb4 (980df1b) 00:18 Document round 3 LIVE controls and review evidence
bd93d86 (9506bb4, 0d2735e) 00:20 Reconcile concurrent LIVE round 3 changes
7d406fb (bd93d86) 00:33 Document the live-pay-ext refusal run and the FastAPI/MCP server difference  ← 검증 중 추가, 문서만
```

## 3. 테스트 약화 여부: 없음

`git diff 4ee15c4 bd93d86 -- gateway/tests`: 8파일 +443/−19, 새 테스트 함수 15개, 삭제된 테스트 함수 0, skip/xfail/deselect/addopts 추가 0. 지워진 줄 19줄의 내용:
- `FAR_FUTURE`(2100년) 상수 3곳을 `gw._now()+600` 등으로 교체. 새 900초 상한에 맞추기 위한 변경이고 기대값은 그대로.
- parametrize 목록 4곳: 모두 기존 값을 유지한 채 확장(`" \t\n"`, `" LIVE"`, `"LIVE "`, `"\tLIVE\n"`, `mock://other/quote`, `?extra=1`).
- p34 기대 감사 건수 `n_records` → `n_records + 2`. R5-7(형식 오류 감사) 반영으로 기대가 엄격해진 것(약화 아님).
- 공식 루트 반복 3회 → 10회(강화) + `verify_chain` 추가.
- 코어 `enforce.py`·`policy.py`·`policies/`·`audit.py`·`approval.py`는 4ee15c4 이후 변경 없음. 어댑터 우회 없음(테스트는 `dispatch`/`prepare_unbound_gateway` 경유).
- 참고: 테스트의 `not_after`가 벽시계(`gw._now()+600`)에 기대므로 실행 중 시각이 600초 이상 흐르면 깨질 수 있다(결정성 Info, 보안 영향 없음).

## 4. 변이 시험 (40개, bd93d86)

`security/live-regression/mutants/run_mutants.py`(이번 라운드에 갱신: 후보 old 문자열 목록, rc≠0·ERROR도 죽음으로 집계, tests/live 생존 시 전체 tests/ 재확인). 결과 `security/live-regression/mutants/mutants-round6.json`. NOT_APPLIED 0, SURVIVED 0.

| ID | 속성 | 제거한 검사 | 결과 |
|---|---|---|---|
| M00a | P00 | 범용 경로의 S1~S3 id 거부 | KILLED(P0) |
| M00b | P00 | MCP 목록의 gw.plan.load | KILLED(P0) |
| M05a | P05 | validator result 라벨 키 거부 | KILLED(live) |
| M05b | P05 | 외부 결과 EXTERNAL/LOW 고정 | KILLED(live) ← p05c (review-5 동등 변이 → 해소) |
| M05ab | P05 | 두 겹 모두 | KILLED(P0) |
| M06 | P06 | 커넥터 응답 라벨 신뢰 | KILLED(P0) |
| M07a | P07 | 호출 인자 키 정확일치 | KILLED(P0) |
| M07b | P07 | validator 도구별 인자 계약 | KILLED(live) |
| M08a | P08 | url 단일 키 | KILLED(live) |
| M08ab | P08 | 두 겹 모두 | KILLED(live) |
| M08c | P08 | 포트에 호출 인자 url 전달 | KILLED(live) ← p08e (해소) |
| M08d | P08 | url 허용 검사 제거(이번엔 정확일치 줄) | KILLED(live) |
| M14 | P14 | policy.py LOW→T2 거부 | KILLED(P0) |
| M17a | P17 | LOW 분기 조건 거부 | KILLED(live) |
| M17ab | P17 | 분기 금지까지 | KILLED(live) |
| M17c | P17 | _branch_variables가 LOW 전달 | KILLED(live) ← p17d (해소) |
| M03a~d | P03 | summary_hash 대조 / 봉투 없을 때 코어 적재 / 요약 인자 값 / 요약 tool·tier | 모두 KILLED (a,b,d P0; c live) |
| M11a | P11 | run_id 대조 | KILLED(P0) |
| M11b | P11 | 만료 검사(두 곳) | KILLED(P0) |
| M11c | P11 | nonce 소비 | KILLED(P0) |
| M11d | P11 | core_commit 대조 | KILLED(P0) ← review-5 생존 → 해소 |
| M11e | P11 | 봉투 서명 항상 참 | KILLED(P0) ← review-5 생존 → 해소 |
| M12 | P12 | domain 대조 | KILLED(P0) |
| M15 | P15 | 코어 서명 없음 허용 | KILLED(P0) |
| N-B1a | B1 | prepare_unbound_gateway DEMO_MODE=0 강제 | KILLED(live) |
| N-B1b | B1 | LiveGateway 생성자 demo_mode=False 강제 | KILLED(live) |
| N-B1ab | B1 | 두 곳 + 환경값 전달 | KILLED(live) |
| N-R53a | R5-3 | 수명 상한(트랜잭션 밖) | KILLED(live) |
| N-R53b | R5-3 | 수명 상한(트랜잭션 안) | KILLED(live) |
| N-R53ab | R5-3 | 두 곳 모두 | KILLED(live) |
| N-R53c | R5-3 | 상한 900→901(경계) | KILLED(live) |
| N-R54 | R5-4 | 정확일치 → mock:// 접두 | KILLED(live) |
| N-R55a | R5-5 | 최상위·process 닫힌 키 | KILLED(live) |
| N-R55b | R5-5 | variables/roles/flows 닫힌 키 | KILLED(live) |
| N-R56 | R5-6 | GATEWAY_CORE_COMMIT 덮어쓰기 재도입 | KILLED(live) |
| N-R57 | R5-7 | 형식 오류 감사 제거 | KILLED(live) |
| N-R58 | R5-8 | nonce 소비 전 코어 서명 사전 검사 제거 | KILLED(live) |

참고: 신규 13개는 모두 P0 밖(tests/live의 review 파일)에서 죽는다. P0 최소 세트(24)는 B1·R5-3~8을 직접 다루지 않는다. 병합에는 문제없지만 P0만 돌리는 CI 단계가 있다면 p42·p11 lifetime·p34를 함께 넣는 편이 좋다(Info).

## 5. 수정별 검증 (attacks8, 149 케이스, 결제 0·발신 0)

`security/live-regression/attacks/test_attacks8.py`(사본: `/tmp/gw-review8/test_attacks8.py`, 출력 `/tmp/gw-review8/attacks8.out`). 149 passed. 양성 대조 2건(정상 봉투 적재, 오너 승인 후 결제 1회·같은 키 재시도 idempotent_replay)만 결제 1회.

| 항목 | 시도 | 결과 |
|---|---|---|
| B1 | DEMO_MODE `"1"`, `""`, `"false"`, `"0 "`, `" 0"`, `"TRUE"`, `"true"`, `"01"`, `"0\n"`, 미설정, `" 1"`, 전각 `"０"`, `"no"`, `"off"` | 모두 기동 거부(`"1"` ValueError, 나머지 RuntimeError). `"0"`만 기동, demo_mode=False |
| B1 | `prepare_unbound_gateway(demo_mode=True/1/"1"/"yes")` | 거부. falsy(0, "", [], None)는 False로 기동 |
| B1 | `LiveGateway(demo_mode=True/1/0/"0"/None/"False")` (DEMO_MODE=1) | 모두 ValueError |
| B1 | DEMO_MODE=1에서 `LiveGateway(demo_mode=False)` 직접 생성 후 demo 키 승인 | 생성은 됨(코드 내부 경로), 승인 `demo_key_rejected`, 결제 0 |
| B1 | DEMO_MODE=0 LIVE에서 key_kind demo/operator/owner-demo 승인 | 전부 `demo_key_rejected`, 결제 0 |
| B1 | GATEWAY_SCENARIO `live`, `LIVE `, ` LIVE`, `Live`, `LIVE\n` (DEMO_MODE=1) | 전부 기동 거부 |
| B1 | 공식 S1 게이트웨이에 gw.plan.load | ToolInputError |
| B2 | 위조 서명 4종·core_commit 불일치 | P0 테스트와 M11d/M11e 변이로 확인(§4) |
| R5-3 | not_after = now+0 / +899 / +900 / +901 / −1 / +10¹² | ok / ok / ok / plan_envelope_invalid / plan_expired / invalid |
| R5-3 | not_after 타입: 문자열, float, True, None, 리스트, 2⁶³, 10⁴⁰⁰, inf | 전부 plan_envelope_invalid(서명 검사 전 형식 검사) |
| R5-3 | 첫 검사 1000초, 트랜잭션 안 재확인 2000초(not_after 1500) | plan_expired. 같은 nonce로 재시도 ok(nonce 보존) |
| R5-4 | 22개 URL 변형(대소문자, 끝 슬래시, %2F, %71, ?x=1, #f, mock://evil, 앞뒤 공백, 제로폭, 전각, //, /./, /.., mock:, :80, user@, \t, https) | 전부 거부(args_not_in_plan 또는 schema_violation), 브라우저 호출 0. 정확값만 ok |
| R5-5 | 최상위·process·variables·roles·flows·node에 x_extra/integ/provenance/conf/labels | schema_violation. node.result → label_in_ir, node.args → args_not_in_plan, XOR 분기 항목 → low_integrity_control |
| R5-5 | 봉투에 키 추가(재서명) | plan_envelope_invalid. 봉투 서명에 키 추가 → bad_signature |
| R5-6 | GATEWAY_CORE_COMMIT=`deadbeef`/`""`/`sha256:0…` + 봉투 core_commit 동일값 | gw.core_commit 불변, plan_envelope_invalid |
| R5-7 | plan.load(ir 없음/문자열/실수), browser.act(잘못된 transition_id·args), payment.create(정수 idempotency_key), 모르는 도구, 5000자 도구명, 개행 포함 도구명 | 모두 감사 1건(deny, schema_violation). 미인증은 AuthenticationError·감사 0 |
| R5-8 | 같은 nonce로 실패 적재(다른 키 코어 서명, 코어 서명 없음, 묶음 없음, 다른 키 봉투 서명, validator 실패, summary 불일치, 다른 run) 뒤 정상 적재 | 7종 모두 실패 후 정상 적재 ok(nonce 보존) |
| R5-8 | nonce 형식 | 0자·129자·정수·None 거부, 128자 ok |
| pending | 결제 대기 응답의 `pending` 블록 | 키 8개(action_hash, constants, ir_hash, resource_owner, run_id, scenario_id, tool, transition_id). 토큰·비밀·서명 값 없음 |
| pending | owner-B·orchestrator가 A 레인 결제 호출 | lane_mismatch, pending 블록 없음 |

attacks7 재실행(bd93d86): 66건 중 65 passed. 실패 1건 `test_a11_demo_approval_on_live`는 `LiveGateway(demo_mode=True)` 생성 자체가 ValueError로 막혀서 공격이 시작되지 못한 것(B1 수정의 기대 결과). 결제 0·발신 0 유지.

스크립트 점검: `scripts/judge_setup.py`는 키·토큰 파일을 O_EXCL·0600으로 쓰고 저장소 안이면 git-ignored(`live-judge*/`) 경로만 허용한다. `scripts/owner_approve.py`는 키 파일 권한(group/other 금지)과 공개키 일치를 확인하고, 서명 전에 IR에서 ir_hash·summary_hash·요약·봉투 틀을, T2 승인 전에 action_hash를 로컬에서 다시 계산해 대조한다. `--yes`는 확인 질문을 건너뛴다(Info: 심사 시연용이면 문서에 용도 명시 권장).

## 6. 새 발견

| ID | 심각도 | 내용 | 권장 |
|---|---|---|---|
| L6-1 | Low | 깊이 ~500 이상 중첩 객체를 `gw.plan.prepare`/`gw.plan.load`/`gw.plan.propose`의 `ir`로 넣으면 `RecursionError`가 ToolInputError로 바뀌지 않고 감사 없이 올라간다(상태 불변, 결제 0). MCP 전송은 pydantic JSON 파서(깊이 ~250에서 거부, 측정)를 거치므로 원격에서는 도달하기 어렵고 프로세스 내 호출에서만 재현 | `_live_precheck`에서 RecursionError도 ToolInputError로 바꾸거나 깊이 상한(예: 64) 검사 |
| L6-2 | Low | 형식 오류 감사가 호출자가 보낸 도구 이름을 그대로 남긴다(5000자, 개행·JSON 조각 포함 확인). 해시 체인은 깨지지 않지만 감사 로그 표시·크기를 호출자가 정한다 | TOOL_SPECS에 없으면 `"unknown"` + 길이만 기록, 또는 길이 상한·printable ASCII |
| I6-1 | Info | 봉투 nonce에 NUL·비 ASCII 허용(`"n\x00"`, `"한글nonce"` 적재 ok) | printable ASCII 제한 |
| I6-2 | Info | 코어 서명 묶음(`signatures`)과 그 항목의 모르는 키는 무시하고 적재된다. 라벨 영향 없음(결제는 low_integrity_t2, 0회) | 닫힌 키 목록 |
| I6-3 | Info | `gw.plan.prepare`의 형식 오류(NaN 등)는 구조화된 schema_violation을 돌려주고 감사하지 않는다(읽기 전용, p34와 같은 설계) | 의도라면 문서에 한 줄 |
| I6-4 | Info | 커밋 구성 보고에 `be2d161`·`0d2735e`가 빠졌고 원격은 `7d406fb`로 전진 | 보고에 전체 목록·최종 SHA |
| I6-5 | Info | 신규 13개 변이는 P0 최소 세트(24)로는 잡히지 않는다(§4) | P0 CI 단계에 p42·p11 lifetime·p34 포함 |
| I6-6 | Info | `security/live-threat-model.md`·`security/live-p0-minimal.md`(공격 시나리오 상세)가 제출 저장소에 들어갔다. 비밀값은 없음(gitleaks 0) | 제출물에 넣을지 결정 |

## 7. 제외 범위: 대회 후

- **견적 금액 → 결제 경로(오너 확인으로 LOW 값을 T2에 쓰기)**: 대회 후. 현재는 같은 오너가 외부를 읽은 뒤 결제하면 금액이 견적과 같아도 `low_integrity_t2`로 거부된다(재현: attacks8 r55.wrapper.*.pay, P0 p14).
- **LIVE-P10**: 대회 후.
- 시연 예상값에 미치는 영향: 공식 예시 `docs/examples/live-quote-pay-notify.json`은 견적(A 레인, EXTERNAL/LOW)과 결제(B 레인, 서명된 상수 금액)를 분리하므로 결제·알림까지 끝나야 한다(test_live_judge_flow·test_live_owner_flow 통과). `live-pay-ext`(한 레인이 견적을 읽고 그 값으로 결제)는 시연에서 **거부 예시**로만 쓰이며 기대값은 `low_integrity_t2`, 결제 0이다. `7d406fb`의 문서 추가가 이 내용을 그대로 적고 있고, FastAPI 앱(`gateway/api.py`)에 LIVE 분기가 없다는 문서 주장도 코드로 확인했다(LIVE 참조 0).
- 범위 밖(이번에도 하지 않음): OpenFGA, TEE, AgentDojo 실행, 테스트넷.

## 8. 재현 방법

```
cd /tmp/gw-review8/repo/gateway   # bd93d86
env -u GATEWAY_CONNECTION_TOKEN DEMO_MODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts="" -q            # 400
... -q tests/live                                                                                                      # 125
python security/live-regression/mutants/run_mutants.py --src <repo>/gateway --work <dir> --python <venv python>        # 40/40 KILLED
cp security/live-regression/attacks/test_attacks{7,8}.py <repo 사본>/gateway/tests/live/ && pytest ...                 # 65/66(a11 기대 실패), 149/149
gitleaks git . --config gateway/.gitleaks.toml --log-opts="--all" --redact ; gitleaks dir . --config ...                # 0, 0 (저장소 루트에서)
gitleaks dir /tmp/gw-review5/samples --config gateway/.gitleaks.toml                                                    # 9 (양성 대조)
```

참고 연구: AgentDojo(arXiv 2406.13352), CaMeL(2503.18813), FIDES(2505.23643), Cedar(2403.04651).
