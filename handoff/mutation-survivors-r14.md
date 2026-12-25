# r14 변이 재측정: 생존분과 보강 시험

작성: 개발총괄 작업 사본(integration/r14). 근거: V-M1 수정(`c06b7c4`, `60cdad7`) 뒤 `--only` 재측정 1차(소스 `60cdad7`, mutlock2).

## 1차 결과 (34건: V-M1 영향 24건 + N-C4a–j)

널 대조(변이 없음): P0 25 passed, live 291 passed, full 941 passed / 29 xfailed. 통과했으므로 이후 판정을 쓴다.

| 구분 | 건수 | ID |
| --- | --- | --- |
| KILLED(full) | 12 | N-U61a, c, d, f, h, i, l, m, p, q, r, s |
| KILLED(live) / KILLED(P0) | 9 / 1 | N-C4a–i (live), N-C4j (P0, `test_p07_undeclared_extra_arg_denied`) |
| SURVIVED | 12 | N-E2, N-E8c, N-U61b, N-U61e, N-U61g, N-U61j, N-U61k, N-U61n, N-U61o, TF-1, TF-5, TF-6 |

기존 보고(120/120 KILLED)의 KILLED(full) 24건 가운데 12건만 실제로 죽었다. 나머지 12건이 시험 공백이었다.

## 생존 변이와 보강

| ID | 속성 | 변이 | 처리 | 추가한 시험 |
| --- | --- | --- | --- | --- |
| N-U61b | UI-P02 | `ui_review._check_plan_text`의 인쇄 가능 ASCII 검사 생략 | 시험 추가 | `test_ui_display_allowlists.py::test_ui_p02_plan_summary_rejects_unsafe_run_id`, `::test_ui_p02_plan_view_rejects_unsafe_text` |
| N-U61e | UI-P01 | 공용 청크 표시가 body를 content_hash보다 먼저 읽음 | 시험 추가 | `::test_ui_p01_session_chunk_shows_content_hash_not_body` |
| N-U61g | UI-P01 | 감사 원본 필드 허용 목록을 레코드 키 전체로 변경 | 시험 추가 | `::test_ui_p01_audit_raw_fields_use_the_nine_key_allowlist` |
| N-U61n | UI-P01 | `ui_api.demo_run` 시나리오 허용 목록 검사 생략 | 시험 추가 | `::test_ui_p01_demo_run_rejects_unknown_scenario_before_request` |
| N-U61o | UI-P03 | `approval_pending` constants 허용 키 제거 | 시험 추가 | `::test_ui_p03_approval_pending_constants_hold_amount_and_currency_only` |
| N-U61j | UI-P01 | 글꼴 응답 nosniff 헤더 제거 | 시험 추가 | `test_ui_response_headers.py::test_ui_p01_font_assets_are_nosniff` |
| N-U61k | UI-P01 | HTML 응답 `Cache-Control: no-store` 제거 | 시험 추가 | `test_ui_response_headers.py::test_ui_p01_html_pages_are_not_cached` |
| TF-1, TF-5, TF-6 | LIVE-P58 | 신뢰 파일 검사의 링크 대상 strict 처리 | 시험 추가(공격 시험 T 묶음 사례를 `gateway/tests/live`로 가져옴. 러너가 attacks를 돌리지 않음) | `tests/live/test_p58_trusted_file_symlink.py` 3건 |
| N-E2 | LIVE-P10, LIVE-P40 | `_policy` 보증 경로의 `call.owner != call.actor` 검사 제거 | 동등에 가까움. 직접 시험으로 방어 층을 고정 | `tests/live/test_p10_endorsement_guards.py` |
| N-E8c | LIVE-P10 | 보증 라벨 conf를 `label.conf` 대신 L1로 고정 | **동등 변이** (아래) | 없음 |

### N-E2 근거

`LiveGateway._check_resolved_args`(`live.py:445-459`)는 `call.owner == call.actor`일 때만 `call.endorsement`를 채운다. `call.owner`는 노드 role에서 정해진다. 보증 경로(`live.py:500-511`)는 `call.endorsement`가 비어 있지 않아야 들어가므로, 정상 호출에서는 오너 불일치 호출이 이 경로에 오지 못한다. 두 검사가 겹친다. 변이가 입력으로 만들 수 있는 차이는 `_policy`를 직접 부를 때뿐이다. 직접 시험은 호출자 owner-A, 노드 오너 owner-B, 보증 값 채움, 무결성 HIGH 세션 조건에서 판정이 `LOW_INTEGRITY_T2`이고 `pending_owner_approval`이 아님을 확인한다. 변이를 적용하면 이 시험이 실패한다.

### N-E8c 근거 (동등, 보안검증 판단 요청)

보증 경로의 `label`은 `_args_label(call)`이다. 이 값의 conf는 (1) 인자 안 저장소 참조 라벨과 (2) IR 변수 라벨의 join이다.
- (1) 결제 노드 인자 키는 `live_plan.py:96`에서 `{amount, currency, payee}`로 고정된다. `REF_KEYS`(`ref`, `value_ref`, `body_ref`)·`REFS_KEYS`가 없어 참조 라벨이 붙지 않는다.
- (2) `variable_labels`의 쓰기는 `enforce.py:1240`의 `gw.browser.act` 하나이고 값은 `EXTERNAL_LOW`(conf L1_TEAM)다. `_endorsement_values`는 이 값과 다른 라벨의 변수에서 보증을 만들지 않는다(`live.py:475`).
(3) 호출자가 결제 호출에 참조 키를 얹을 수도 없다. 호출 키 집합 일치 검사(`live.py:358`)가 `_policy`(`enforce.py:789`, 호출처 하나)보다 먼저 돌아서, 계획에 없는 키가 붙은 호출은 `args_not_in_plan`으로 거절된다(보안검증 r14b 탐침: 참조 키 7종 모두 거절).
그래서 보증이 성립하는 모든 호출에서 `label.conf == L1_TEAM`이다. 변이 후의 `Label(L1_TEAM, …)`과 같다. 실측: `test_live_endorse`, `test_c4_session_split`, `test_live_review2`, `test_run_supervisor`(121건)에서 보증 경로 진입 40회가 전부 L1_TEAM이었다. 결제 인자가 참조 키를 갖게 되거나 변수 라벨 쓰기가 늘면 동등이 깨진다. 그 변경 때 이 변이를 다시 본다.

## 2차 재측정


소스 커밋 `f03fae2`, mutlock2, 생존 12건만 `--only`. 널 대조: P0 25 passed, live 295 passed, full 964 passed / 29 xfailed.

| ID | 판정 |
| --- | --- |
| N-E2 | KILLED(live) |
| N-U61b, e, g, j, k, n, o | KILLED(full) |
| TF-1, TF-5, TF-6 | KILLED(live) |
| N-E8c | SURVIVED. 동등 변이로 목록에서 제외(근거는 위 절) |

최종: 재측정한 34건(V-M1 영향 24건 + N-C4a–j 10건) 중 N-E8c 1건을 동등 변이로 제외하고 나머지 33건은 KILLED다. 그 밖의 96건은 V-M1과 무관하게 P0·live 단계에서 죽은 기록이며 이번에 다시 돌리지 않았다. N-E8c 판단은 보안검증이 한다.
