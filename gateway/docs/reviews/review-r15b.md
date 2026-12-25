# r15 조건 닫기 검토 (integration/r15 7e4bde1)

- 작성: Kakao_보안검증, 2026-12-02 17시대(KST). 요청: 개발총괄의 r15 조건 닫기.
- 대상: `7e4bde17bf995ff99af4d082e20284a70f6dd0f1`(b5868a6에서 4커밋, 병합 0). P23 `gateway/` 트리 `99c6f1a161e6e03b48d21a75a7dbfaef7d0f3d17`. main(4bca259)에서 fast-forward 가능.
- 이전 판정: `handoff/security-verdict-r15.md`(b5868a6, 조건부, 차단 1건 F-1, 변이 원자료 대기). 이 문서는 그 조건을 닫는다.
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK. 차단 0건.** 새 발견 F-4(중간, 비차단 이월)와 낮음 이월 F-2·F-3이 남는다.

| 조건 | 결과 |
| --- | --- |
| F-1 수정 | 해소. 네 경우(교체·폐기·키 없음·새 키)와 계획만 교체·둘 다 교체를 직접 돌렸고 단일 승인과 판정이 같다 |
| 변이 134건 원자료 | 충족. 134행, id 중복 0, NULL 3샤드 통과, exit 0, killed 133, 생존 N-E8c 하나, NOT_APPLIED·ERROR·UNDETECTED 0, N-C4k~n KILLED(live) |
| 변이 결과 상속 | 가능. 변이 대상 20파일이 b5868a6과 바이트 동일, 변이 정의·러너 동일 |
| 제품 코드 변경 | `gateway/gateway/approval_bundle.py` 한 파일, 4줄 |
| attacks20 K | 마커 3줄만 지웠다. 단언 변경 0 |
| 내 산출물(attacks20 외 3개) | 판정서·review-r15.md·test-ids는 바이트 동일. attacks20은 위 마커 3줄(+ xfail reason 줄)만 다르다 |
| 기존 시험 약화 | 없음. 제거된 시험 ID 0. 수정된 시험은 `test_ci_mutants_sharded` 1개(5절) |
| main을 7e4bde1로 fast-forward | 의견: 가능. 단서는 9절 |

## 2. 격리와 방법

- 작업 사본 `/tmp/gw-review23`(bare `--no-local` 클론, 워크트리 `wt`=7e4bde1, `wt-old`=b5868a6, `wt-main`=4bca259). 개발총괄 저장소 `/tmp/r14`, `/tmp/r15-mut-full`, `/tmp/r15-mutsrc-b5868a6`, `/tmp/r13-verify/mut-r15-full*`는 읽기만 했다.
- `env -i` + LD_PRELOAD. pytest는 nonet2, ci_attacks는 nonet. `unshare -n` 없음, pytest `-n` 없음. 차단 기록 `attempts*.log` 파일 없음(0줄). **실제 네트워크 시도 0건.**
- 금지 경로(secrets 폴더, old-git.tar)는 열지 않았다. 기존 `/tmp/gw-review10~22`, `q94-verification`, `q96`, `r12c`, `r13b`, `r14-mutsrc`, `q357`은 수정하지 않았다.
- **변이 테스트는 돌리지 않았고 `mutlock2.sh`도 쓰지 않았다.** `run_mutants.py --check-applied`(읽기 전용)만 썼다.

## 3. 변이 원자료 (조건 1)

원본: `/tmp/r13-verify/mut-r15-full.json`(127640바이트, 17:02 KST). `/tmp/r15-mut-full/mutants.json`과 `cmp` 동일. 로그 `mut-r15-full.log`·`-outer.log`: `start 16:22:39 src=b5868a6`, `ci_mutants_sharded rc=0 17:02:25`.

| 확인 | 결과 |
| --- | --- |
| 행 수 / id 중복 | 134 / 0 |
| 상태 분포 | KILLED(P0) 18, KILLED(live) 96, KILLED(full) 19, SURVIVED 1 |
| 생존 | N-E8c 하나. P0 25 passed, live 356 passed, full 1064 passed·29 xfailed(세 단계 rc 0) |
| NOT_APPLIED / ERROR(collect) / UNDETECTED / 그 밖의 상태 | 0 / 0 / 0 / 0 |
| N-C4k·l·m·n | 모두 KILLED(live) |
| 러너 요약 | `MUTANTS killed=133 total=134 not_applied=0 survived=N-E8c error_collect=0 equivalent_survived=N-E8c equivalent_killed= min_killed=133` / `exit 0: pass killed=133 min_killed=133 disallowed=0` |
| NULL 대조 | 샤드 1·2·3 로그 모두 `NULL P0 passed 25`, `NULL live passed 356`, `NULL full passed 1064 passed, 29 xfailed` |
| 스냅샷 | `/tmp/r15-mutsrc-b5868a6` HEAD = `b5868a6b6388f5c820794f9e1445e7c01d663c54`, `git status` 깨끗. 7e4bde1 워크트리와의 `diff -r`은 개발총괄 커밋 파일 목록과 정확히 같다(approval_bundle.py, test_ci_mutants_sharded.py, equivalent_mutants.json, live-p23.yml, attacks JSON, handoff·review 문서, test_attacks20.py) |
| 행 내용 | 죽은 133행 모두 해당 단계의 실패 시험 이름이 비어 있지 않고, P0 실패는 `p0_rc≠0`, live 킬은 `p0_rc=0`, full 킬은 `p0_rc=0·live_rc=0`이다. 실패 시험 301종 중 7e4bde1 수집에 없는 것은 0(한 건은 로그가 한글 매개변수 id를 잘라 적은 것이고 수집에 있다) |

N-E8c 생존은 `equivalent_mutants.json`에 있는 구조적 동등 변이이며 r15 코드에서도 성립함을 r15 판정에서 확인했다. 이번에 basis의 줄 번호가 갱신됐다(5절).

## 4. `b5868a6..7e4bde1` diff 전수

| 파일 | 내용 |
| --- | --- |
| `gateway/gateway/approval_bundle.py` | `crypto.public_key_hex` → `crypto.approval_public_key_hex`(76~79줄). 키가 없으면 `KeyError`로 거부 |
| `gateway/tests/test_ci_mutants_sharded.py` | N-E8c basis·recheck_if의 기대 문구를 r15 줄 번호로 바꾸고, 판정서 대조용 `VERDICT_PHRASES`·`VERDICT_RECHECK_IF`로 r14b 원문 줄 번호를 따로 유지 |
| `security/live-regression/mutants/equivalent_mutants.json` | basis 줄 번호와 recheck_if 마지막 항목(`live.py:451`→`475`)만 변경. 키·`accepted_by`·나머지 항목 동일 |
| `handoff/mutation-survivors-r14.md` | N-E2·N-E8c 근거의 줄 번호만 갱신 |
| `security/live-regression/attacks/test_attacks20.py` | 감사 파일 추가(내 파일에서 마커 3줄과 reason 줄만 삭제) |
| `gateway/docs/live-regression-attacks.json` | attacks20 항목 추가, `source_commit`=96d0a6b, totals 1129/1123/xfail_strict 6 |
| `gateway/docs/reviews/review-r15.md`, `review-r15-test-ids.txt`, `handoff/security-verdict-r15.md` | 내 r15 산출물을 그대로 커밋(바이트 동일) |
| `.github/workflows/live-p23.yml` | `expected_tree` 99c6f1a1 |

- 제품 코드는 `gateway/gateway`·adapters·scripts·web·sdk·demo·deploy 어디에서도 approval_bundle.py 외 변경이 없다(`git diff --name-only` 필터 결과 1건).
- **변이 대상 파일 20개**(`live.py`, `enforce.py`, `policy.py`, `external_mcp.py`, `live_plan.py`, `adapters/mcp_tools.py` 등 `MUTANTS`의 `file`·`also` 합집합)는 b5868a6과 `git show` 바이트 비교가 모두 동일하다. `run_mutants.py`, `mutants_r14.py`, `ci_mutants_sharded.py`, `ci_gate.sh`도 동일하다. approval_bundle.py를 겨냥한 변이는 없다(r15 I-9).
- **상속 판단: 상속한다.** 변이 판정은 변이 파일 바이트와 시험이 정한다. 파일은 같고, 시험은 제거 0·변경 1(시험 파일의 기대 문구)이다. 7e4bde1에서 변이 없이 전체 시험이 통과하고(NULL 대조와 같은 조건), 킬 근거 시험 301종이 모두 남아 있다. 남는 이론상 틈은 "킬이 묵은 묶음 서명 동작에 의존한 경우"뿐인데, 변이 대상 20파일 어디도 묶음 경로를 부르지 않는다.
- attacks20 K: `test_k_rotated_old_approval_key_bundle_is_rejected`, `test_k_bundle_after_approval_key_revocation_is_rejected`, `test_k_bundle_signed_with_new_approval_key_grants`에서 `@pytest.mark.xfail(...)`만 지웠다. 본문·단언 변경 0. 같은 파일의 F-2(D 3)·F-3(P 3) strict xfail 6건은 그대로 있다(ci_attacks `xfail_strict=6`).
- 시험 수: 수집 1093 → 1099(+6, 제거 0). 늘어난 6건은 review-r15.md를 `test_reviews_dir_format`이 수집한 것이다(`review-r15-test-ids`와 같은 목록). 목록 `review-r15b-test-ids.txt`.

## 5. 기존 시험이 약해졌는가

- `test_ci_mutants_sharded.test_r1_equivalent_file_matches_verdict_n_e8c`: 동등 파일은 r15 줄 번호 문구(`BASIS_PHRASES`)와 정확히 같아야 하고(`entry["basis"] == " ".join(BASIS_PHRASES)`, `recheck_if == RECHECK_IF`), 판정서(r14b)는 원래 줄 번호 문구를 모두 포함해야 한다. 단언 수는 줄지 않았고 대상이 둘로 나뉘었다. 약화 없음.
- 새 줄 번호를 7e4bde1 소스에서 대조했다: `live.py:530`(label.conf), `live.py:57`, `live.py:384-387`, `live.py:358`, `live.py:475`, `enforce.py:1240`, `enforce.py:1254-1257`, `enforce.py:789`가 모두 해당 문장이다. 정보: `mutation-survivors-r14.md`의 N-E2 줄 번호(`live.py:445-459`, `500-511`)는 함수 시작과 끝에 대체로 맞다.
- 이 게이트에서 pytest 통과가 1046 → 1052이고 실패·xfail 변화는 없다(xfail 29 유지).

## 6. F-1 수정 확인 (조건 3)

수정 후 코드(`approval_bundle.py:76~82`): `expected = crypto.approval_public_key_hex(owner)`와 같을 때만 서명 검증. `KeyError`·`ValueError`·`TypeError`는 거부. 데모 키 표시와 데모 공개키는 여전히 앞에서 거른다.

다른 호출처: `verify_bundle`은 `bundle_item_reason` 한 곳에서만 부르고, 그 호출처는 `approval.py` verify_approval과 정책 훅 `_approval_reason_with_bundle`이다. 둘 다 묶음 종류일 때만 이 길로 온다. 제품에서 `approval_public_key_hex`를 쓰는 곳은 `policy.py:120`과 이 줄뿐이다.

직접 돌린 경우(attacks20 K, attacks21 K2). 같은 시험을 b5868a6 사본에서도 돌려 수정 전 실패를 확인했다(K2 4건 실패, 7e4bde1 통과).

| 경우 | 7e4bde1 결과 | 단일 승인과 |
| --- | --- | --- |
| 승인 키 교체, 옛 키 묶음 | `bad_approval_signature`, 결제 0회 | 같음 |
| 승인 키 폐기, 계획 키 묶음 | `bad_approval_signature` | 같음 |
| 키 없는 오너(서명은 맞음) | `bad_approval_signature` | KeyError 거부 |
| 새 승인 키 묶음 | `ok`(grant) | 같음 |
| 키 변경 없음(계획 키 = 승인 키) | `ok`, 결제 1회 | 같음 |
| 계획 키만 교체 | 옛 키 묶음 `ok`, 새 계획 키 묶음 거부 | 같음(승인 키는 그대로) |
| 두 용도 모두 교체 | 옛 키 거부, 새 키 `ok` | 같음 |
| 데모 표시·미등록 키 | 거부 | 같음 |

계획 키와 승인 키가 같은 경우는 정상 경로이고, 키 변경이 없으면 `_keys["plan"]`과 `_keys["approval"]`이 같은 값이다. 우회로는 찾지 못했다.

## 7. 새 발견

| ID | 심각도 | 내용 | 위치 | 재현 |
| --- | --- | --- | --- | --- |
| F-4 | 중간, 비차단 이월 | 선언 해제(declassify) 승인 검증이 계획 용도 키(`public_key_hex`)를 쓴다. 승인 키를 교체한 뒤에도 옛 키가 선언 해제를 승인하고 새 승인 키는 거부된다. F-1과 같은 종류이며 단일 T2 승인(`policy.py:118~122`)과 묶음(수정 뒤)은 승인 용도 키를 쓴다 | `policy.py:157~167`(특히 164) | attacks21 D4 strict xfail 2, 대조군 1 |
| I-1 | 정보 | 오너 키 관리자(`LiveGateway.owner_key_manager`)는 라이브러리 API다. 저장소의 CLI·MCP 도구·HTTP 경로 어디도 이것을 부르지 않는다(`rg`로 확인, 호출은 시험뿐). 그래서 F-1·F-4는 관리자를 직접 쓰는 내장 사용자에게만 닿는다. r15 판정서의 F-1에는 이 도달성 설명이 빠져 있었다. 수정은 옳다 | `live.py:172` | — |
| I-2 | 정보 | `Intent.verify`(`intent.py:28`)와 계획 서명 검증은 계획 용도 키를 쓴다. Intent는 용도 구분이 없으므로 현재 규칙에 맞다 | — | — |
| I-3 | 정보 | 개발총괄이 r15 문서를 그대로 커밋해서 판정서의 "관측"이 7e4bde1 기준으로는 한 단계 옛 것이다(예: b5868a6 수치). 이 문서가 덮어쓴다 | — | — |

F-4는 b5868a6에도 있었고(C8 ccc7977) 4bca259..7e4bde1에서 처음 main에 들어오는 코드다. 7e4bde1이 만든 것이 아니다. 차단으로 올리지 않은 이유: (1) 관리자가 운영 표면에 연결돼 있지 않다(I-1), (2) 옛 승인 키는 여전히 같은 오너의 활성 계획 키라서 키 소유자는 이미 오너 권한의 일부(계획 서명)를 갖는다, (3) 선언 해제는 라벨 격하이고 승인 대기 항목과 run·nonce 결속은 그대로다. 관리자를 운영 표면에 연결하기 전에 고쳐야 한다. 수정은 F-1과 같은 모양이다: `declassification_reason`이 키 변경이 있으면 `registry.approval_public_key_hex`를 기대 키로 쓴다. `policy.py`는 변이 대상 파일이다(134건 중 M14 한 건, KILLED(P0)). 그 수정은 M14와 policy.py를 건드리는 변이를 다시 돌려야 한다.

낮음 이월: F-2(동적 적재 우회 3경우), F-3(장부 대조 변형 3경우)은 attacks20에 strict xfail로 남아 있다. 이번 대상이 아니다.

## 8. 게이트 재현 (7e4bde1에서 직접)

| 항목 | 개발총괄 보고 | 내 재현 |
| --- | --- | --- |
| pytest `-m "not mutation"`, 기본 TMPDIR | 1052 passed / 29 xfail | 1052 passed, 18 deselected, 29 xfailed (67.4s) |
| 같은 시험 `TMPDIR=/tmp` | — | 1052 passed, 29 xfailed (66.0s) |
| mutation 표시 시험 | — | 18 passed (수집 1099 = 1052 + 29 + 18) |
| web/chat | 48 | 48 passed |
| sdk | 75 | tests 56 + conformance 19 = 75 passed |
| deploy | — | 34 passed |
| ci_attacks `--check` | 1129 수집, 1123 passed, strict xfail 6 | collected 1129, passed 1123, xfail_strict 6, failed 0, xpass 0, **check same**, exit 0 (HOME=/tmp/h23) |
| ci_attacks 재실행(보존 사본) | — | 1123 passed, 6 xfailed |
| repro 7종 | 7×10/10 | W1·W2·W3·S1·S2·S3·X1 모두 10/10, exit 0. r15 때 값과 줄 단위 동일 |
| 감사 루트 | 10/10 | 10/10, exit 0. r15 때 `roots.log`와 동일 |
| gitleaks 기록(`--redact` + baseline, 287 커밋) | 통과 | 0 |
| gitleaks 기록(baseline 없음) | — | 32 = baseline 32건과 Fingerprint 집합이 같다 |
| gitleaks `b5868a6..HEAD` / `4bca259..HEAD` / `52ebd3c..HEAD` | 통과 | 0 (4 커밋) / 0 (34 커밋) / 0 (124 커밋) |
| gitleaks 트리 | — | 0 |
| gitleaks 양성 대조 | — | 가짜 Slack 토큰 파일에서 `slack-bot-token` 1건(같은 config) |
| P23 | 99c6f1a1 | `git ls-tree HEAD -- gateway` = `99c6f1a161e6e03b48d21a75a7dbfaef7d0f3d17`, `live-p23.yml:20`과 같다 |
| `git diff --check` | 통과 | `b5868a6..HEAD` 0, `4bca259..HEAD` 0 |
| `run_mutants.py --check-applied` | — | CHECK total=134 not_applied=0 |

attacks21(제안)을 넣은 사본에서 ci_attacks를 돌린 결과: collected 1137, passed 1129, xfail_strict 8, failed 0, xpass 0, exit 0.

## 9. fast-forward 의견

**가능.** 4bca259는 7e4bde1의 조상이고 병합 0·비병합 34(r15 감사 대상 30 + 개발총괄 4)다. main 로컬 ref가 `/tmp/r14`에서 `52ebd3c`를 가리키는 경우도 같은 방향으로 fast-forward된다(52ebd3c → 4bca259는 r14·r14b로 이미 판정했다). 단서:

1. P23 핀이 99c6f1a1이다. fast-forward 뒤 `live-p23.yml`의 원본 URL·트리 검사가 그대로 통과해야 한다.
2. F-4는 비차단 이월이다. 다음 브랜치(r16)에서 F-2·F-3과 함께 고치고, 오너 키 관리자를 운영 표면에 연결하는 변경이 들어오기 전에는 반드시 닫는다.
3. F-4를 고치면 `policy.py`를 겨냥한 변이(M14)를 다시 돌린다. 그 밖에 `--check-applied` 134/0과 attacks 전체를 다시 본다.
4. attacks21(8건, strict xfail 2)을 저장소에 넣을 때는 `live-regression-attacks.json`을 다시 만든다.
