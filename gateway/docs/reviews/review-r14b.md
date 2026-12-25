# r14 재판정 검토 (integration/r14 4bca259)

- 작성: Kakao_보안검증, 2026-12-02 15시대(KST). 요청: 개발총괄의 r14 재판정.
- 대상: `4bca259165a4f31c6d01761bfc7e218fff2bf208`(8b4b24f에서 fast-forward, 7커밋, 병합 0). P23 `gateway/` 트리 `4f21ac279eae1cc5a154d447414cc65d221b94ea`.
- 이전 판정: `handoff/security-verdict-r14.md`(8b4b24f, 조건부, 차단 1건 V-M1). 이 문서는 그 조건 세 가지(러너 수정, full 24건 재측정, N-C4 추가)를 다시 본다.
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK(조건 없음에 가까운 승인).** 차단 0건. 남은 것은 낮음 이월 2건(V-B1, L-6)과 정보 항목이다.

| 항목 | 결과 |
| --- | --- |
| V-M1(변이 증거 무효) | 해소. 러너 수정과 null 대조가 코드·원자료로 확인된다 |
| C5(N-C4a~j 변이) | 충족. 10건 전부 KILLED, 대상 파일 바이트 동일 |
| N-E8c | 수용. 구조적 동등 변이다. 개발총괄의 근거는 한 고리가 빠져 있어 아래 7절로 보강한다 |
| C4 공식 판정 | 충족(C1~C5 전부) |
| 제품 코드 변경 | 없음(`8b4b24f..4bca259`의 `gateway/gateway`·web·sdk·demo·deploy 차이 0) |
| main을 4bca259로 fast-forward | 의견: 가능. 단서는 10절 |

차단 0건이라는 말은 V-B1·L-6이 닫혔다는 뜻이 아니다. 둘은 r14 판정에서 낮음으로 분류했고 attacks19에 strict xfail로 남아 있다. 이월이다.

## 2. 격리와 방법

- 작업 사본: `/tmp/gw-review21`(bare `--no-local` 클론 `base.git`, 워크트리 `wt`=4bca259, `wt-old`=8b4b24f). 개발총괄 저장소(`/tmp/r14`)는 읽기만 했다.
- 실행은 `env -i` + LD_PRELOAD다. pytest는 nonet2(AF_UNIX와 loopback 연결만 허용, 그 밖의 connect·sendto·sendmsg·getaddrinfo는 차단하고 기록)로, ci_attacks는 nonet(AF_UNIX만)로 돌렸다. `unshare -n`은 쓰지 않았다. pytest `-n`은 쓰지 않았다(단일 프로세스).
- 차단 기록: nonet2 `attempts2.log` 0줄, nonet `attempts.log` 파일 없음. **실제 네트워크 시도 0건.**
- 금지 경로(`/workspace/kakao-gateway-secrets/`, old-git.tar)는 열지 않았다. `/tmp/gw-review10~20`, `q94-verification`, `q96`, `r12c`, `r13b`, `r14-mutsrc`, `q357`은 수정하지 않았다(`r14-mutsrc`는 바이트 비교로 읽기만 했다).
- 이 감사에서 **변이 테스트는 한 건도 돌리지 않았고 `mutlock2.sh`도 쓰지 않았다.** N-E8c는 원자료와 코드 읽기, 변이 미적용 원본에 대한 탐침 시험으로 판단했다(7절).
- 러너 대조 확인용으로 가짜 pytest(스텁 셸 스크립트)를 쓴 시험이 하나 있다. 변이를 적용하지 않고 `run_mutants._null_control`·`_status`만 호출한다(4절).

## 3. 게이트 재현 (4bca259에서 직접)

| 항목 | 개발총괄 보고(09f0d1e) | 내 재현(4bca259) |
| --- | --- | --- |
| pytest `-m "not mutation"`, 기본 TMPDIR | 946 passed, 29 xfail | 946 passed, 18 deselected, 29 xfailed (63.7s) |
| 같은 시험, `TMPDIR=/tmp` | 946 / 29 | 946 passed, 29 xfailed (60.8s) |
| mutation 표시 시험 | — | 18 passed (수집 993 = 946 + 29 + 18) |
| web/chat | 46 | 46 passed |
| sdk | 60 | tests 44 + conformance 16 = 60 passed |
| deploy | — | 17 passed |
| ci_attacks 16파일 `--check` | 1100 passed, strict xfail 3 | 1103 수집, 1100 passed, strict xfail 3, failed 0, **check same**, exit 0(짧은 HOME `/tmp/h21`) |
| repro 7종 | 7×10/10 | W1·W2·W3·S1·S2·S3·X1 모두 10/10 |
| 감사 루트 q94 | 10/10 | S1·S2·S3 각 10회 동일 값, live 예제 4종(default·endorse·pay-ext·split) 각 10회 동일 값. 출력이 8b4b24f 때 `roots.log`와 줄 단위로 같다 |
| gitleaks 기록(baseline) | — | 0 |
| gitleaks 기록(baseline 없음) | — | 32 = baseline 32건과 Fingerprint 집합이 같다 |
| gitleaks `52ebd3c..HEAD` | 0 | 0 |
| gitleaks `8b4b24f..HEAD` | — | 0 |
| gitleaks 트리 | — | 0 |
| gitleaks 양성 대조 | — | 가짜 Slack 토큰 파일에서 `slack-bot-token` 1건 검출(같은 config) |
| P23 | 4f21ac27 | `git ls-tree HEAD -- gateway` = `4f21ac279eae1cc5a154d447414cc65d221b94ea`, `live-p23.yml:20`과 같다 |
| `git diff --check` | 통과 | `52ebd3c..HEAD` 0, `8b4b24f..HEAD` 0 |

- 시험 수 차이 +34(959→993, 제거 0)의 내역은 새 시험 23건(`test_p10_endorsement_guards` 1, `test_p58_trusted_file_symlink` 3, `test_ui_display_allowlists` 12, `test_ui_response_headers` 7)과 `test_reviews_dir_format`의 review-r14.md 대상 11건(SHA 10 + 머리말 1)이다. xfail은 29로 그대로다. 새 SHA 10건은 모두 해소됐다.
- 첫 ci_attacks 실행(`HOME=/tmp/gw-review21/hf`)은 failed=4, `check different`였다. r14 때와 같이 AF_UNIX 경로 길이 때문으로 보이며, 짧은 HOME으로 같은 명령을 다시 돌리자 0건, `check same`이 나왔다. 그 4건의 이름을 로그에서 확인하지는 못했다(첫 실행 로그에는 이름이 없다). 짧은 basetemp로 tests/live attacks만 다시 돌린 결과(1100 passed, 3 xfailed)도 같다.
- 29 xfail의 실제 원인은 r14 때와 같다. `test_reviews_dir_format`의 `KNOWN_MISSING` 고정 목록(옛 리뷰 4개의 SHA 22종)이고 로컬 저장소에 없는 재작성 전 SHA다.
- 개발총괄은 게이트를 09f0d1e에서 돌렸고, 그 뒤 `079db42`(매니페스트 `source_commit`과 survivors 문구)와 `4bca259`(P23 핀)가 붙었다. 이 두 커밋은 `gateway/docs/live-regression-attacks.json` 1줄, `handoff/mutation-survivors-r14.md` 1줄, `live-p23.yml` 1줄뿐이다. 내 재현은 4bca259 자체에서 했으므로 이 차이를 덮는다.

## 4. `8b4b24f..4bca259` diff 전수 검토

13개 파일, +1125/−24. 병합 커밋 0, 비병합 7개.

| 파일 | 성격 | 판단 |
| --- | --- | --- |
| `.github/workflows/live-p23.yml` | P23 핀 `fbbbf5eb`→`4f21ac27`(1줄) | 맞다. 트리와 일치 |
| `scripts/ci_attacks.py` | 복사 대상에 `security`·`docs` 추가, `.venv` 제외(5줄) | 맞다. test_attacks19 M 시험이 저장소 루트 배치를 찾기 위한 것이고 임시 작업 디렉터리 안 복사다 |
| `gateway/docs/live-regression-attacks.json` | attacks19 항목, 합계 1103/1100/3 | `test_attacks19.py` sha256 `73c25250…1fbc`이 파일과 같고 `check same`이다 |
| `security/live-regression/mutants/run_mutants.py` | V-M1 수정 | 5절 |
| `security/live-regression/mutants/mutants_r14.py` | N-C4a~j 10건 추가 | 6절 |
| `security/live-regression/attacks/test_attacks19.py` | 내가 쓴 시험을 가져가 V-M1 시험만 바꿈 | 아래 |
| `gateway/tests/live/test_p10_endorsement_guards.py` | 신규 | 보증 경로 `_policy`의 오너 검사를 직접 시험(N-E2) |
| `gateway/tests/live/test_p58_trusted_file_symlink.py` | 신규 | 링크 분기(TF-1·5·6) |
| `gateway/tests/test_ui_display_allowlists.py` | 신규 | N-U61b·e·g·n·o |
| `gateway/tests/test_ui_response_headers.py` | 신규 | N-U61j·k |
| `handoff/security-verdict-r14.md`, `gateway/docs/reviews/review-r14.md` | 내 r14 산출물 | 내 `/tmp/gw-review20/docs` 사본과 바이트가 같다(내용 변경 없음) |
| `handoff/mutation-survivors-r14.md` | 재측정 기록 | 3절과 7절 |

- **제품 코드:** `gateway/gateway`, `web`, `sdk`, `demo`, `deploy`에 차이가 없다. 변이 대상 20개 파일의 blob이 8b4b24f·60cdad7·f03fae2·09f0d1e·4bca259에서 모두 같다. 이번 범위에는 새 우회 경로가 생길 제품 코드가 없다.
- **시험 약화:** 기존 시험 파일은 한 줄도 바뀌지 않았다. `gateway/tests`의 변경은 신규 파일 4개(`A`)뿐이다. 삭제·완화·`skip`·`xfail` 추가는 없다. pytest 로그의 skipped 0건이다.
- **attacks19:** 내 파일과 비교하면 M 묶음을 뺀 16건(통과 13, strict xfail 3: B 4건 중 xfail 2, L 1건 xfail, W 6건, A 1건, C 4건 묶음)의 본문·단언은 그대로다. 바뀐 것은 M 묶음 하나다. `test_m_full_stage_passes_in_mutant_layout`(V-M1 strict xfail)은 `test_m_full_stage_layout_copies_repo_and_runs_from_gateway`(기대 시험)로 바뀌었다. V-M1 수정에 따른 정상적인 전환이다. 다만 새 시험의 앞 절반은 러너 소스에서 문자열(`def _copy_repo(`, `COLLECT_RC = {2, 4, 5}` 등)을 찾는 방식이라 구현을 바꾸면 쉽게 깨지고 행동은 보지 않는다. 행동 쪽은 저장소 사본에서 예전에 수집이 깨지던 두 시험(`test_docs_property_ids_defined`, `test_env_vars_doc_complete`)이 통과하는지만 본다. 러너 동작의 증거로는 4절·5절의 원자료와 코드 검토가 더 강하다. 정보로 남긴다(N-1).
  - 남은 strict xfail 3건(V-B1 2건, L-6 1건)은 단언이 같고, 제품 코드가 그대로이므로 xfail로 남는 것이 맞다.
- **Pins:** 29 xfail 목록(`KNOWN_MISSING`)은 바뀌지 않았다.

## 5. 러너 수정(V-M1) 검토

### 5.1 코드(`run_mutants.py`)

| 요구 | 구현 | 판단 |
| --- | --- | --- |
| 복사 범위 | `_layout(src)`가 `--src`로 저장소 루트와 `gateway/`를 정한다. `_copy_repo`가 저장소 루트 전체를 `shutil.copytree(..., symlinks=True)`로 `<work>/<ID>/`에 복사한다. 변이 적용(`_apply`)과 시험 실행은 `_gateway_in`이 돌려주는 `<work>/<ID>/gateway`에서 한다 | 맞다. V-M1의 원인(`gateway/`만 복사해 저장소 루트의 `security/`·`docs/`를 읽는 시험이 깨짐)이 없어졌다. `--src`가 `<repo>/gateway`든 저장소 루트든 처리한다 |
| null 대조 | `_null_control`이 변이 없는 사본에서 P0·`tests/live`·`tests`를 차례로 돌려 하나라도 rc≠0이면 `NULL_FAILED`를 `mutants.json`에 쓰고 `main`이 1을 반환한다. `--only`여도 돈다 | 맞다. 3단계 모두 이후 판정의 전제를 검사한다. `--check-applied`는 대조 없이 정적 검사만 한다 |
| 수집 오류 | `COLLECT_RC = {2, 4, 5}`이면 `_kill_failures`가 빈 목록을 돌려주고 `_status`가 `ERROR(collect)`를 낸다. 합성 항목(`rc=…`)도 킬로 세지 않는다 | 맞다. 예전 러너는 `rc=N: …` 합성 항목을 `FAILED`와 같게 취급해 KILLED로 셌다. 이제는 아니다. KILLED는 실제 `FAILED`·`ERROR` 시험 이름이 있을 때만 나온다 |
| 상태 전이 | P0 killed → live killed → full killed → rc≠0 남음은 `ERROR(collect)` → 아니면 `SURVIVED` | 보수적이다. 판정 불가를 SURVIVED로 두지 않고 킬로도 두지 않는다 |
| full 단계 | P0와 live가 둘 다 rc 0일 때만 `tests` 전체 | 이전과 같다 |

### 5.2 대조군이 실제로 실패를 잡는가

1. **원자료:** 1차(`mut-r14-vm1.log`)와 2차(`mut-r14-vm2.log`) 모두 첫 세 줄이 `NULL P0 passed / NULL live passed / NULL full passed`다. 1차: P0 25, live 291, full 941 passed·29 xfailed. 2차: 25 / 295 / 964·29. 수집 오류나 실패가 있었다면 `NULL … FAILED`와 `NULL control failed; mutation run aborted`가 나왔을 것이다.
2. **옛 배치에서의 실패 재현(r14):** `/tmp/gw-review20/nullmut`(8b4b24f의 `gateway/`만 복사한 사본)에서 수집 오류 2건·exit 2로 full이 실패했다. 이 실패가 새 러너의 null 대조에서는 `NULL_FAILED`로 이어진다는 것을 아래 3번이 보여 준다.
3. **스텁 시험(변이 미적용, 새 러너의 `_null_control`·`_status`를 직접 호출):** 가짜 pytest 스크립트(`/tmp/gw-review21/scratch/ctl/`)로 4개 모드를 돌렸다.

   | 모드 | `_null_control` | `mutants.json` |
   | --- | --- | --- |
   | 모두 통과 | 0 | 없음(런 계속) |
   | live에 FAILED 1건 | 1 | `NULL_FAILED` |
   | full 수집 오류(rc 2) | 1 | `NULL_FAILED` |
   | full 시험 0건(rc 5) | 1 | `NULL_FAILED` |

   `_status` 표: 통과 → SURVIVED, P0·live·full FAILED → 각각 KILLED(P0·live·full), 세 단계의 rc 2·4·5 → ERROR(collect), 이름 없는 rc 1 → ERROR(collect).
4. **원자료에 ERROR(collect)는 없다.** 34건 중 합성 `rc=` 항목 0, ERROR(collect) 0.

### 5.3 남는 약점 (모두 정보 또는 낮음)

- **게이트의 문턱(R-1, 낮음):** `scripts/ci_gate.sh:174`가 `--min-killed ${GATE_MIN_KILLED:-88}`을 넘기고 `scripts/ci_mutants_sharded.py:130`은 `killed < min_killed` 또는 누락(`UNDETECTED`)일 때만 실패한다. SURVIVED와 ERROR(collect)는 그 자체로 게이트를 실패시키지 않는다. 변이 130건에서 88건만 죽어도 통과한다. 이 단계는 수동 `workflow_dispatch`(`gate.yml`의 `mutants` 작업)에서만 돈다. 이월(r13·r14 이전부터 있던 구조)이지만 V-M1 수정으로 증거가 믿을 만해진 지금은 문턱을 130에서 허용 목록(N-E8c)을 뺀 수로 올리거나 SURVIVED·ERROR(collect)를 실패로 세는 편이 맞다. null 대조가 실패하면 샤드가 1로 끝나 `UNDETECTED`가 되므로 그 경우는 게이트가 잡는다.
- **작업 디렉터리 겹침(R-2, 정보):** `_copy_repo`는 `.git`을 포함한 저장소 전체를 변이마다 복사한다. `--work`가 저장소 안이면 복사가 자기 자신을 포함할 수 있다. `ci_gate.sh`는 `mktemp -d`를 쓰므로 기본 경로는 안전하다. `GATE_OUT`을 저장소 안으로 주면 위험하다.
- **ERROR(collect) 집계(R-3, 정보):** `run_mutants.py`의 표준 출력에 요약 줄이 없고 종료 코드는 항상 0이다. 샤드 래퍼의 `MUTANTS killed=…` 줄은 ERROR(collect)를 killed로 세지 않는다. 이 상태가 몇 건인지는 `mutants.json`을 봐야 한다.

## 6. 원자료 확인 (재실행 없음)

### 6.1 34건의 결과와 ID 집합

- `mut-r14-vm1-round1.json`(소스 60cdad7): 34건 = 이전 판정의 KILLED(full) 24건(N-U61a~s 19, TF-1·5·6, N-E2, N-E8c) + N-C4a~j 10건. 이전 `/tmp/r14-mutwork/mutants.json`의 KILLED(full) 24건과 ID 집합이 정확히 같고, 추가 10건은 N-C4a~j뿐이다.
- 1차: KILLED(full) 12, KILLED(live) 9, KILLED(P0) 1, SURVIVED 12. 널 대조 통과 뒤의 값이다. 이전 판정이 말한 대로 KILLED(full) 24건 중 12건은 무효였다(실제로는 살아남음).
  - 1차 KILLED(full) 12: N-U61a·c·d·f·h·i·l·m·p·q·r·s. 모두 `tests/test_ui_*.py`의 시험 이름이 나온다(예: N-U61a는 `test_ui_approval.py::test_ui_p02_approval_reason_is_visible_and_escaped` 외 1건).
  - 1차 SURVIVED 12: N-E2, N-E8c, N-U61b·e·g·j·k·n·o, TF-1·5·6. 이전 판정이 TF-1·5·6을 "링크 분기에 시험이 없어 생존 가능성이 높다"고 한 예측이 맞았다.
- `mut-r14-vm2-round2.json`(소스 f03fae2): 12건 = 1차 SURVIVED 12건과 ID 집합이 같다. KILLED(full) 7(N-U61b·e·g·j·k·n·o), KILLED(live) 4(N-E2, TF-1·5·6), SURVIVED 1(N-E8c).
- 합치면 34건: KILLED(full) 19, KILLED(live) 13, KILLED(P0) 1, SURVIVED 1(N-E8c). 이전 `mutants.json` 120건(live 79, P0 17, full 24)에 합치면 **130건: KILLED(live) 92, KILLED(full) 19, KILLED(P0) 18, SURVIVED 1.** 개발총괄의 "34건 중 33건 KILLED"와 맞다.
- 이전 120건 중 나머지 96건(live 79 + P0 17)은 다시 돌리지 않았다. 이 96건이 유효한 이유: ① 이전 `mutants.json`에 합성 `rc=` 킬이 0건이어서 실제 시험 이름이 있고, ② 그 사본의 tests/live null 대조가 통과(291)했으며, ③ 새 시험은 파일 추가뿐이라 시험 집합은 단조 증가한다.
- 2차에서 새로 죽인 시험들은 4절의 신규 시험 파일에서 나왔다(`test_p10_endorsement_guards`가 N-E2, `test_p58_trusted_file_symlink`가 TF-1·5·6, `test_ui_display_allowlists`·`test_ui_response_headers`가 N-U61b·e·g·j·k·n·o). 변이를 적용했을 때 실패하는 시험이 같은 변이를 위해 새로 쓴 것이므로 "생존 변이를 보고 시험을 맞췄다"는 성격이다. 시험 내용 자체는 4절에서 본 대로 변이와 독립적으로도 의미 있는 속성(응답 헤더, 허용 목록, 링크 거부)을 단언한다.

### 6.2 변이 대상 파일과 러너·정의의 바이트 동일성

- 변이 130건이 건드리는 파일은 20개(`also` 포함)다. 5개 커밋(8b4b24f, 60cdad7, f03fae2, 09f0d1e, 4bca259)에서 blob 해시가 전부 같다. `/tmp/r14-mutsrc/gateway`의 같은 20개 파일과도 바이트가 같다(차이 0).
- `run_mutants.py`·`mutants_r14.py`는 60cdad7 이후 4bca259까지 변하지 않았다(`git diff 60cdad7..HEAD`·`f03fae2..HEAD`의 mutants 디렉터리 차이 없음). 두 라운드를 돌린 러너와 변이 정의가 지금 트리와 같다.
- 정적 적용 검사 `run_mutants.py --check-applied --src gateway`(4bca259): `CHECK total=130 not_applied=0`.
- 측정에 쓴 `/tmp/r14-vm1-src`, `/tmp/r14-vm2-src`는 이미 지워져 있어 사본의 바이트는 직접 비교하지 못했다. 위 blob 동일성(제품 코드는 5개 커밋 모두 같다)과 `git diff`로 대신한다.
- 라운드 소스가 60cdad7·f03fae2이고 최종 트리는 4bca259이지만 그 사이 차이는 시험 파일 추가와 문서뿐이다. 1차 킬(22건)은 시험이 더 적은 트리에서 났으므로 4bca259에서도 유효하다. 2차는 f03fae2 시험 집합이고 4bca259와 `gateway/tests` 차이가 없다.

## 7. N-E8c 동등 주장 검증

### 7.1 변이와 주장

`live.py:506` `call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)`를 `Label(ConfLevel.L1_TEAM, …)`로 바꾼다. 달라지는 것은 `label.conf`가 `L1_TEAM`이 아닐 때뿐이다. `label`은 `live.py:479`의 `self._args_label(call)`이다. 보증 분기(`live.py:480-483`의 조건을 모두 만족)에서 `label.conf`는 아래 두 입력의 join(`enforce.py:1054-1066`)이다.

- (a) 호출 인자 안의 저장소 참조 라벨(`self._refs(call.args)`, 외부 도구면 `ids`).
- (b) 노드 인자가 `{"var": …}`로 가리키는 변수의 라벨(`self.variable_labels`).

### 7.2 기록자가 하나뿐인가 (b)

- 제품 코드에서 `variable_labels`가 나오는 줄은 6곳이다: 초기화 `enforce.py:226`, 읽기 `enforce.py:1064-1065`·`live.py:368`·`live.py:448`, 쓰기 **`enforce.py:1296` 하나**. 쓰기 정규식(`=`, `|=`, `.update`, `.setdefault`, `.pop`, `.clear`)으로 훑으면 `enforce.py:1296`만 나온다(탐침 시험 `test_every_variable_label_write_is_external_low_in_product_code`).
- 우회 경로 확인: 별칭(`x = self.variable_labels`)은 없다(6곳 전부 위에서 확인). `setattr`·`__dict__`·`vars(self)`·`pickle`은 제품 코드 어디에도 `variable_labels`와 함께 나오지 않는다. `deepcopy`는 `args`·`approval`·커넥터 페이로드에만 쓴다. 외부 노출(web, sdk, demo, deploy)에서 `variable_labels`를 참조하는 곳이 없다. `portable.py`의 상태 복원도 이 사전을 만지지 않는다. 하위 클래스는 `LiveGateway`와 시험용 `_FixtureGateway`(`demo.py:43`, `Gateway` 상속)뿐이다.
- 쓰는 값은 `self._external_label(call)`(`enforce.py:1293`)이다. `LiveGateway`는 상수 `EXTERNAL_LOW`(`live.py:56`, conf `L1_TEAM`)를 돌려주고(`live.py:360-363`), 기본 구현도 conf를 `ConfLevel.L1_TEAM`으로 고정한다(`enforce.py:1310-1313`). **어느 쪽이든 쓰는 라벨의 conf는 코드에 `L1_TEAM`으로 박혀 있다.** `Label`은 불변 값이다.
- 방어가 하나 더 있다: `_endorsement_values`는 LOW인 변수 라벨이 `EXTERNAL_LOW`가 아니면 보증을 만들지 않는다(`live.py:451`). 기존 `test_p40_other_low_labels_cannot_be_endorsed[L3-LOW-EXTERNAL]`이 그 행동을 단언한다. HIGH 변수는 건너뛰지만(`live.py:449-450`) HIGH 변수 라벨을 쓰는 코드가 없다. 시험이 `gw.variable_labels[...]`에 직접 넣는 값은 `test_live_review2.py:459-460`(L1 HIGH·LOW)과 `test_live_endorse.py:265`(`test_p40`의 L3-LOW-EXTERNAL, L1-LOW-GATEWAY)뿐이고 제품 입력이 아니다.

### 7.3 참조 라벨이 끼어들 수 있는가 (a) — 개발총괄 근거에서 빠진 고리

- 개발총괄은 "결제 노드 인자 키는 `live_plan.py:96`에서 `{amount, currency, payee}`로 고정되므로 `REF_KEYS`가 없다"고 썼다. `live_plan.py:63`의 `args.keys() != TOOL_ARG_KEYS[tool]`가 **노드**의 인자 키를 적재 시점에 고정하는 것은 맞다. 그런데 `_refs`가 읽는 것은 노드가 아니라 **호출자가 낸 `call.args`**다. 노드 키가 고정돼도 호출자가 `ref` 키를 얹으면 `_refs(call.args)`가 비지 않는다.
- 이 고리를 닫는 것은 `LiveGateway._extra_fire_check`(`live.py:336`)의 `set(call.args) != set(call.node["args"])` → `ARGS_NOT_IN_PLAN`이다. 호출 순서는 `enforce.py:824`(`_extra_fire_check`) → `enforce.py:827`(`check_fire`) → `enforce.py:849`(`_policy`, **제품 코드에서 `_policy`를 부르는 곳은 이 한 군데**)이다. 따라서 `_policy`에 오는 결제 호출은 `call.args` 키 집합이 노드와 같다. 보증 분기에는 `call.endorsement`가 필요하고 그것은 `gw.payment.create`·노드 일치·오너 일치일 때만 채워진다(`live.py:430-434`). `_endorsement_values`(`live.py:438`)는 `_extra_fire_check`보다 앞서 돌지만(`enforce.py:773`) 결과는 `_policy` 도달 전에 위 검사로 걸러진다.
- 이 고리의 시험 근거: `N-C4j`(위 검사 제거)가 KILLED(P0)(`test_p07_undeclared_extra_arg_denied`)이고 live에서도 2건 실패한다. 다만 그 시험은 `gw.browser.act`에서 보므로 결제 호출에서 직접 확인한 것이 아니다. 그래서 변이 미적용 원본에서 결제 호출에 참조 키를 하나씩 얹는 탐침을 돌렸다.
- **탐침 결과**(`/tmp/gw-review21/scratch/ne8c/test_ne8c_probe.py`, 4bca259 원본, 변이 없음): `REF_KEYS` 3개, `REFS_KEYS` 3개, `ids` 각각을 얹은 결제 호출 7건이 모두 `args_not_in_plan`이고 `pending` 없음, 결제 커넥터 호출 0회. 쓰기 정규식 시험 1건 통과. 8 passed.

### 7.4 판정: 수용

N-E8c는 **구조적 동등 변이**로 수용한다. 근거는 시험 40회의 경험치가 아니라 다음 코드 구조다.

| 고리 | 위치 | 확인 |
| --- | --- | --- |
| S1 변수 라벨의 유일한 기록자와 그 conf | `enforce.py:1296`, `live.py:56·360-363`, `enforce.py:1310-1313` | grep + 우회 경로 점검. 쓰는 conf는 `L1_TEAM`으로 박힘 |
| S2 호출 인자에 참조 키가 들어올 수 없음 | `live_plan.py:63·96`(노드 키), `live.py:336`(호출 키 일치), `enforce.py:824→849`(순서, `_policy` 호출처 하나) | 코드 읽기 + 결제 호출 참조 키 7종 탐침 |
| S3 LOW 변수의 conf≠L1 보증 거부 | `live.py:451` | 기존 `test_p40…[L3-LOW-EXTERNAL]` |

세 고리가 모두 성립하면 보증 분기에서 `label.conf == L1_TEAM`이고 변이와 원문이 같은 값을 만든다. 40회 실측은 이것과 모순이 없다는 보조 증거일 뿐이다.

**단서(조건):** 이 동등은 "현재 코드에서 도달 불가"이지 "어떤 입력에서도 같다"가 아니다. 위 `_policy`를 직접 부르고 `call.endorsement`·`variable_labels`를 손으로 채우면 두 값이 달라진다(N-E2를 직접 시험으로 죽인 것과 같은 모양이다). 따라서 다음 중 하나가 바뀌면 이 변이는 다시 봐야 한다: ① `variable_labels` 기록자 추가 또는 값의 conf 변경, ② 결제 노드 인자 키 확장(참조 키 허용), ③ `_extra_fire_check`의 키 일치 제거, ④ `_policy` 호출처 추가, ⑤ `live.py:451` 제거.

**권고(차단 아님, N-2):**
1. `handoff/mutation-survivors-r14.md`의 N-E8c 근거에 S2의 "호출 키 일치"(`live.py:336`) 한 줄을 더한다. 지금 문서만 읽으면 호출자가 참조 키를 얹는 경로가 열려 있는 것처럼 보인다.
2. 불변식 ①~③을 깨는 변경이 시험에서 바로 드러나도록 위 탐침(`test_ne8c_probe.py`의 8건)을 `tests/live`나 attacks에 넣는 것을 권한다. 변이 하나를 예외로 두는 대신 그 전제를 시험으로 고정하는 방식이다.

## 8. N-C4a~j가 C4 불변식을 겨냥하는가

설계서(`review-c4-session-split.md` 9.3)의 표와 `mutants_r14.py`의 10건을 대조했다. ID와 변이가 일치하고, 앵커 원문은 4bca259에서 정확히 1회씩 나온다(`--check-applied` 130/0).

| ID | 겨냥하는 불변식 | 결과 | 죽인 시험 |
| --- | --- | --- | --- |
| a | `_session_of`가 항상 None(세션 분리 전체 무력화) | KILLED(live), 11건 | `test_p61_read_taint_stays_in_read_session` 등 |
| b | `taint()`가 세션 범위를 무시 | KILLED(live), 10건 | 같은 묶음 |
| c | 세션 지정은 전부 또는 전무 | KILLED(live), 1건 | `test_p63_session_key_validation[partial]` |
| d | read는 T0만, write는 T1/T2만 | KILLED(live), 2건 | `[read-t2]`, `[write-t0]` |
| e | `session`이 서명 요약에 들어감 | KILLED(live), 2건 | `test_p63_summary_shows_session`, `test_split_plan_summary_shows_session_badge_and_warning` |
| f | `call()`의 `finally`가 범위를 푼다 | KILLED(live), 12건 | `test_p61_scope_restored_after_connector_exception` 등 |
| g | `actor_taint`가 세션 taint를 합침 | KILLED(live), 3건 | `test_p61_proposal_uses_joined_taint` 등 |
| h | 범위 없는 `_audit`가 합산 taint를 씀 | KILLED(live), 1건 | `test_p61_grant_and_scope_free_audit_use_joined_taint` |
| i | 노드 키에 `session` 허용 | KILLED(live), 15건 | 분리 IR 적재 시험들 |
| j | 인자 키 일치(`_extra_fire_check`) | KILLED(P0) | `test_p07_undeclared_extra_arg_denied` 외 live 2건 |

- 세션 분리의 핵심(읽기 taint가 쓰기로 안 넘어감, a·b·f), 합산 규칙(g·h), 검증 규칙(c·d·i), 서명 요약(e), 인자 키(j)가 모두 한 번씩 겨냥된다. 모두 변이 하나로 시험 하나 이상이 실패하는 의미 있는 변이다(각 변이가 해당 줄의 행동을 바꾼다). 동등 변이로 의심되는 것은 없다.
- 설계서의 "죽이는 시험" 이름과 실제로 죽인 시험은 항목마다 조금 다르다. j는 설계서의 `test_p61_session_is_set_by_signed_node_only`와 P0 시험이 함께 실패한다. f는 12건(`test_p61_scope_restored_after_connector_exception` 포함)이 실패한다.
- **N-1(정보):** c와 h는 시험 한 건에만 기댄다. 그 시험이 바뀌면 킬이 사라지므로 두 번째 시험이 있으면 좋다.
- **N-3(정보, C2·C3 쪽):** C2·C3의 구현 지점 가운데 단독 변이가 없는 곳이 남는다(시험은 있다. 예: `test_p61_unknown_session_value_denied_at_runtime`). 알 수 없는 세션 값의 `ValueError`(`live.py:96-97`)는 N-C4a의 앵커 안에 들어 있어 단독으로는 변이되지 않는다. 범위 누수 `RuntimeError`(`enforce.py:634`, `:681`), T2 대기 블록의 `read_session_integ`·`read_session_nodes`(`live.py:525-532`), V-S1(`enforce.py:1344`)도 단독 변이가 없다. 설계서 9.3의 10건에는 없으므로 C5는 충족한다. N-C4k~n으로 더하는 것을 권한다.

## 9. C1~C5 공식 판정 (C4 설계 승인 조건)

| 조건 | 판정 | 근거 |
| --- | --- | --- |
| C1 서명 HTML의 세션 표시·완화 경고 | 충족 | `live_summary_view.py:86-99, 151-153`. 변경 없음. N-C4e가 `test_p63_summary_shows_session`에 죽는다 |
| C2 T2 대기 블록의 읽기 세션 무결성·노드 | 충족 | `live.py:525-532`, `mcp_tools.py:360-361`, `owner_approve.py:279`. 변경 없음. 개별 변이는 N-3 |
| C3 `taint()`·`_session_of` 실패 폐쇄 | 충족 | `live.py:91-98`(ValueError), `enforce.py:634·681`(범위 누수 RuntimeError), V-S1 `enforce.py:1344`. 잔여 I-7(범위 없는 `taint()`가 사본) |
| C4 기밀 축 사례 | 충족 | `test_p62_confidential_ref_blocked_in_write_session`(`test_c4_session_split.py:314`) |
| C5 변이 N-C4a~j | **충족** | 10건 모두 KILLED(live 9, P0 1). 대조군(P0 25, live 291/295, full 941/964)이 변이 없는 사본에서 통과한 뒤의 판정이다. 대상 파일이 5개 커밋·`r14-mutsrc`와 바이트 동일 |

**C4 공식 판정: 충족.** 조건 C1~C5가 모두 닫혔다. r14에서의 "조건부"를 해제한다.

## 10. 새 발견 (이번 범위)

차단 없음. 제품 코드 변경이 없어 새 보안 결함은 없다.

| ID | 등급 | 위치 | 요지 | 권고 |
| --- | --- | --- | --- | --- |
| R-1 | 낮음(게이트) | `ci_gate.sh:174`, `ci_mutants_sharded.py:130` | 변이 단계가 SURVIVED·ERROR(collect)를 실패로 세지 않고 `--min-killed 88`이다. 130건 중 88건만 죽어도 통과한다. 수동 작업에서만 돈다 | 문턱을 현재 킬 수로 올리거나 SURVIVED(허용 목록 제외)·ERROR(collect)를 실패로 센다 |
| N-2 | 정보 | `mutation-survivors-r14.md` N-E8c 절 | 근거에 호출 키 일치(`live.py:336`)가 빠짐. 탐침 시험으로 고정 권장 | 7.4 권고 1·2 |
| R-2 | 정보 | `run_mutants.py:_copy_repo` | 저장소 전체(.git 포함) 복사, `--work`가 저장소 안이면 자기 복사 | `--work`가 저장소 밖인지 검사 |
| R-3 | 정보 | `run_mutants.py:main` | 요약 줄·종료 코드 없음, ERROR(collect) 건수가 안 보임 | 요약 줄 추가 |
| N-1 | 정보 | `test_attacks19.py` M 시험 | 문자열 앵커 기반 | 행동 시험(스텁 pytest) 추가 |
| N-3 | 정보 | `mutants_r14.py` | C2·C3 지점 단독 변이 없음, c·h는 시험 1건 의존 | N-C4k~n 추가 |
| 이월 V-B1 | 낮음 | `external_mcp.py:88, 320-333` | `from importlib import import_module`·`from runpy import run_path` 우회. 제품 변경 없음, strict xfail 2건 | r14 판정과 동일 |
| 이월 L-6 | 낮음 | `enforce.py:932-936, 946-970` | 되감기 실패 시 효과 뒤 원시 OSError. 제품 변경 없음, strict xfail 1건 | r14 판정과 동일 |
| 해소 | — | — | r14 I-9(r13 full 2건 미확인): N-E2 KILLED(live), N-E8c는 수용된 동등 변이로 정정됨. r14 I-10(TF-1·5·6 시험 공백): TF-1·5·6 KILLED(live). TF-13·TF-14는 아직 없음(정보로 유지) | — |

## 11. main을 4bca259로 fast-forward해도 되는가

**의견: 보안 쪽에서는 가능하다.** 근거: 차단 0건, 제품 코드 변경 없음, 게이트 전부 재현, V-M1 해소와 C5 충족, N-E8c 수용.

단서(전부 차단 아님):
1. `main`이 `52ebd3c`에서 안 움직였는지는 내 로컬 클론에서만 확인했다(`52ebd3c`가 `4bca259`의 조상이라 FF 가능). 원격 `main`이 움직였으면 FF가 안 될 수 있다. 원격은 읽지 않았다.
2. V-B1과 L-6은 이월(낮음)이다. 병합 뒤에도 attacks19의 strict xfail 3건으로 남고, 고치는 커밋이 들어오면 XPASS(strict)로 알려 준다.
3. R-1은 변이 단계가 수동 작업이라 병합을 막지 않는다. 다음 라운드에서 문턱을 올릴 것을 권한다.
4. `feature/c8-c16-r14`와 r15 브랜치는 이번 범위 밖이다.

## 12. 하지 않은 것

- 변이 테스트 실행(`mutlock2.sh` 포함) 0회. 원자료와 코드 읽기, 변이 미적용 탐침·스텁 시험으로 대체했다.
- 개발총괄 측정 사본(`/tmp/r14-vm1-src`, `r14-vm2-src`) 바이트 비교: 사본이 없어 못 했다.
- 원격 저장소, `origin/main` 상태, GitHub Actions 실행 결과 확인: 읽지 않았다.
- 첫 ci_attacks 실행의 4건 실패 이름 확인: 로그에 이름이 없고, 짧은 경로로 다시 돌려 0건이 나온 것으로 대신했다.

## 부록 A. 탐침 시험(요약)

`/tmp/gw-review21/scratch/ne8c/test_ne8c_probe.py`(저장소에는 넣지 않았다). 변이 미적용 4bca259에서 `from tests.live.test_live_endorse import flow`로 결제 흐름을 만들고, 호출 인자에 `REF_KEYS`(ref, value_ref, body_ref)·`REFS_KEYS`(refs, sections, context_refs)·`ids` 중 하나를 얹어 `args_not_in_plan`, `pending` 없음, 결제 호출 0회를 단언한다(7건). 별도로 `gateway/gateway/**/*.py`에서 `variable_labels` 쓰기 줄이 `enforce.py:1296` 하나뿐임을 단언한다(1건). 결과 8 passed.

## 부록 B. 스텁 시험(요약)

`/tmp/gw-review21/scratch/ctl/ctl.py`. 변이 없이 `run_mutants._null_control(py=stub.sh, …)`와 `_status(…)`만 호출한다. 5.2절 표가 결과다.
