# r14 릴리스 후보 보안 감사 (integration/r14 8b4b24f)

- 작성: Kakao_보안검증, 2026-12-02 13:2x KST. 읽기 전용 감사. 커밋·push·병합·원격 쓰기 없음. 실제 네트워크 호출 0회(아래 2절).
- 대상: integration/r14 `8b4b24f0f58f7078fb17d4652ca6445a951dab2f`. 기준 main `52ebd3cd3fa8e280ac368cc5e0e7d327d48570c3`. 52ebd3c..8b4b24f는 비병합 84커밋(병합 51, first-parent 70).
- 게이트 기준 7d0c4e4 뒤로는 91bc529(attacks JSON `source_commit` 1줄)와 8b4b24f(P23 `expected_tree` 1줄)뿐이다(`git diff 7d0c4e4 8b4b24f`: 2파일 2줄).
- 작업 위치: `/tmp/gw-review20`. bare clone `base.git`(원본 `/tmp/r14`, 읽기만), worktree `wt`=8b4b24f, `wt-main`=52ebd3c.
- 산출물: 이 문서, `handoff/security-verdict-r14.md`, `security/live-regression/attacks/test_attacks19.py`, 시험 ID 차이 `review-r14-test-ids.txt`.
- 범위 밖: feature/c8-c16-r14, r15 브랜치.
- 인용 범위: AgentDojo(arXiv 2406.13352), CaMeL(2503.18813), FIDES(2505.23643), Cedar(2403.04651).

## 1. 판정 요약

조건부. 차단 1건(V-M1, 변이 증거). 제품 코드에서 차단할 결함은 찾지 못했다.

- 제품 코드: r13 낮음 6건(V-S1, V-T1, V-T2, V-U1, L-4, L-5)과 B44는 고쳐졌다. attacks18의 strict xfail 4건은 단언을 바꾸지 않고 기대 시험으로 바뀌었다. 새 발견은 낮음 2건(V-B1, L-6)과 정보 10건이다.
- 변이 증거: "120/120 KILLED, 생존 0"은 원자료로 뒷받침되지 않는다. 120건 중 24건(N-U61 19건 전부, TF-1·TF-5·TF-6, N-E2, N-E8c)은 KILLED(full)로 적혀 있다. 그런데 러너의 full 단계는 변이가 없어도 실패한다. 변이 사본에는 `gateway/`만 있어서 저장소 루트를 읽는 시험이 수집 오류를 내기 때문이다(3.2절). 그래서 이 24건은 죽었는지 확인되지 않은 상태다.
- C4 공식 판정: 조건부. C1~C4는 충족한다. C5는 충족하지 못한다(N-C4 변이체가 공용 러너에 없고, V-M1도 겹친다).

## 2. 격리 방법

- pytest·ci_attacks·repro·q94 루트는 `env -i` + `LD_PRELOAD`로 돌렸다. `unshare -n`은 쓰지 않았다(r13과 같은 이유: `/`가 uid 65534로 보여 신뢰 경로 검사가 오탐한다).
  - 1판 `nonet/nonet.so`(r13과 같은 소스)는 AF_UNIX 밖의 `socket()`을 막는다.
    - 양성 대조: `1.1.1.1:80` 연결이 차단되고 1건 기록됐다. 기록은 확인 뒤 지웠다.
    - 1판 아래 gateway pytest에서는 1 failed(`test_record_demo_offline.py::test_s3_p03_chk_egress_record_demo_offline_connect`)가 나왔고, 소켓 생성 시도 16건이 기록됐다. 이 시험은 자기 connect 가드를 보이려고 AF_INET 소켓을 직접 만든다. 그래서 이 실패는 격리 방식이 만든 산물이다.
  - 2판 `nonet/nonet2.so`(이번에 추가)는 AF_INET 소켓 생성을 허용한다. 대신 `connect`·`sendto`·`sendmsg`는 127/8·::1·AF_UNIX만 통과시키고, `getaddrinfo`는 localhost와 숫자 주소만 통과시킨다. 그 밖은 모두 막고 기록한다.
    - 양성 대조 4종이 모두 차단되고 기록됐다(1.1.1.1:80, 203.0.113.5:443, example.com DNS, 8.8.8.8:53 UDP). loopback 연결은 성공했다. 대조 기록은 지웠다.
    - 그 뒤 gateway pytest 2회, web/chat·sdk·deploy 시험, ci_attacks(attacks19 포함), attacks19 단독·수정 모양 실행 동안 차단 기록은 0건이다(`nonet/attempts2.log`이 생기지 않음).
- gitleaks(정적 바이너리라 LD_PRELOAD가 듣지 않는다)는 r13처럼 `unshare -n --map-current-user` 안에서 돌렸다. pytest가 아니라서 신뢰 경로 오탐과 관계없다.
- ci_attacks 첫 실행(`--no-netns --check --keep`)에서는 4 failed가 나왔다. 기본 작업 경로가 AF_UNIX 경로 한도를 넘어서 생기는 실패로, r13과 같은 환경 산물이다. 남긴 작업 사본을 `--basetemp=/tmp/gw-review20/bt`로 다시 돌려 수치를 냈다.
- 변이 테스트는 실행하지 않았다. 3.2절의 null 대조(변이를 적용하지 않은 사본에서 일반 pytest 1회)는 변이 실행이 아니다.

## 3. 게이트 재현

| 항목 | 개발 보고 | 8b4b24f 재현 | 근거 |
| --- | --- | --- | --- |
| pytest `-m "not mutation"` 기본 | 912 passed / 29 xfail | 912 passed, 29 xfailed, 0 failed(nonet2) | `pt2-default.log` |
| 같은 것, TMPDIR=/tmp | 같음 | 912 passed, 29 xfailed, 0 failed(nonet2) | `pt2-tmp.log` |
| mutation 표시 시험 | — | 18 passed. 수집 959 = 912 + 29 + 18 | `pt-mutmarker.log` |
| ci_attacks 16파일 | 1086/1086, strict xfail 0 | 1086 passed, xfail 0, failed 0(짧은 basetemp) | `ciatk-rerun.log` |
| repro W1 W2 W3 S1 S2 S3 X1 | 각 10/10 | 각 10/10, exit 0 | `repro.log` |
| q94 루트 9개 | 각 10/10 | 9개 각 10/10, 값마다 1종. r13 값과 같다 | `roots.log` |
| gitleaks | 0 | 기록(baseline) 0, 트리 0, 52ebd3c..8b4b24f 0. 양성 대조 검출 | 3.1 |
| P23 | fbbbf5eb | `git rev-parse 8b4b24f:gateway` = fbbbf5eb8c7fe6bf212bf1bce236cbb44faa0601. 워크플로 핀과 같고 core·.gitmodules가 없다 | |
| diff --check | 통과 | HEAD 0, 52ebd3c..8b4b24f 0, 7d0c4e4..8b4b24f 0 | |
| web/chat · sdk · sdk/conformance · deploy | (게이트 밖) | 46 / 44 / 16 / 17 passed(nonet2) | `pt-extra2.log`, I-8 |

q94 루트(r13과 같은 값):

| 루트 | 값 |
| --- | --- |
| S1 / S2 / S3 | 27183bff…9996 / 5a57d162…4177 / 3f48bae7…9cc0 |
| LIVE default | 6db22b5d…6374, flow de13882d…d225 |
| LIVE endorse | 559f7888…0006, flow 2771a152…f2ee |
| LIVE pay-ext | 7039bee4…e7b0 |
| LIVE split | 1f4c271d…e66e2 |

L-4 수정은 내부 도구의 시도 줄을 되감고 같은 seq에 ok를 쓴다. 그래서 루트가 바뀌지 않는다(4.5절).

### 3.0 남은 xfail 29건의 실제 사유

- 29건 전부 `tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[...]`이다. 이 시험은 `KNOWN_MISSING` 고정 목록(29줄)에만 `xfail(strict=True, raises=AssertionError)`을 단다. 목록에 없는 SHA는 실패하고, 목록의 SHA가 조회되면 XPASS로 실패한다.
- 대상은 옛 리뷰 문서 4개(review-1.md 3줄, review-2.md 17줄, review-3.md 4줄, code-review-2.md 5줄)의 머리말 SHA 22종이다. `base.git`, `/workspace/kakao-gateway/{gateway,remote-push,Baton-readonly,BlockFlow-readonly,vape-demo-readonly}` 어디에서도 `git cat-file -e`가 실패한다.
- 이 SHA들은 이력 덮어쓰기 전의 커밋으로 보인다. old-git.tar는 열지 않았다. 개발 보고("리뷰 문서 SHA, 로컬 체크아웃 없음")와 맞다. 보안 시험을 가리는 xfail은 없다.

### 3.1 gitleaks

- 기록: `gitleaks git --config gateway/.gitleaks.toml --baseline-path security/gitleaks-baseline.json` 0건.
- 같은 스캔을 baseline 없이 돌리면 32건이다. 지문 집합이 baseline 32건과 정확히 같다(남는 것 0, 빠진 것 0). 모두 074eb22의 공개 카나리다.
- `.gitleaks.toml`과 baseline은 52ebd3c 대비 바뀌지 않았다.
- 범위 `--log-opts=52ebd3c..8b4b24f`: 0. 트리 `gitleaks dir`(baseline 없이): 0.
- 양성 대조 1: 8b4b24f 트리 사본에 `web/chat/zz-pos1.json`(연결 토큰 형식)과 `sdk/zz-pos2.py`(`private_key_hex` 64자)를 넣으면 2건 모두 검출된다(새 영역 web·sdk 확인).
- 양성 대조 2: `/tmp/gw-review15/pos`에서 slack-bot-token이 검출된다.

### 3.2 변이 원자료 확인 (변이 재실행 없음)

원자료는 `/tmp/r14-mutwork/mutants.json`(12:56 KST, 120건)과 `shard-1..3.log`다. 소스 `/tmp/r14-mutsrc`는 HEAD 8b4b24f이고 작업 트리는 깨끗하다(무시 파일 `__pycache__`만 있다).

- 대상 파일 동일성: 변이 대상 20파일과 러너 3개(`mutants_r14.py`, `run_mutants.py`, `scripts/ci_mutants_sharded.py`)가 내 8b4b24f worktree와 `cmp`로 같다.
- 적용 가능성: 러너의 `_matches`로 `old` 출현 횟수만 정적으로 셌다. total 120, 중복 id 0, NOT_APPLIED 0이고, id 집합이 mutants.json과 같다. 개발 보고 `--check-applied 120/0`과 맞다.
- 분포: KILLED(live) 79, KILLED(P0) 17, KILLED(full) 24, SURVIVED 0. N-U61은 19건, TF는 11건(TF-3 없음, r13에서 동치로 본 것)이다.
- TF-4·TF-8·TF-9: 포함됐고 KILLED(live)다. 죽인 시험은 새 `tests/live/test_trusted_file_modes.py`이다(`test_t_root_world_writable_ancestor_needs_sticky`, `test_t_foreign_owner_rejected[*]`, `test_t_regular_file_required`). r13 권고(gateway/tests로 이동)가 반영됐다.
- N-C4: 없다. 120건 중 C4 세션 분리(`_session_of`, `taint()` 범위, `_check_sessions`, 등급 규칙, `_TASK_FIELDS`, `finally`, `actor_taint` 합산, `_NODE_KEYS`)를 겨냥한 변이가 0건이다. 이름에 '세션'이 들어간 N-U61c·d·l은 데모 UI 세션 화면을 겨냥한 변이다.

V-M1 (차단, 증거): KILLED(full) 24건이 무효다.

- 러너 동작(`run_mutants.py:429-436`): `--src`(게이트에서는 `<repo>/gateway`)만 `<work>/<ID>/`로 복사한다. 그다음 P0와 tests/live를 돌리고, 둘 다 통과하면 `pytest tests` 전체를 돌린다. 반환 코드가 0이 아니면 KILLED(full)로 적는다. 실패한 시험 이름은 기록하지 않는다.
- null 대조: `/tmp/r14-mutsrc/gateway`를 그대로 `/tmp/gw-review20/nullmut/shard-1/NULL`에 복사했다. 변이는 적용하지 않았다. 러너와 같은 조건(DEMO_MODE=1, GATEWAY_* 없음)에서 돌린 결과는 다음과 같다.
  - `pytest tests`: `2 errors during collection`, exit 2. 오류는 `test_docs_property_ids_defined.py`(FileNotFoundError)와 `test_env_vars_doc_complete.py`.
  - `pytest tests/live`: 291 passed, exit 0. 그래서 KILLED(live)·KILLED(P0) 96건은 유효하다.
  - 수집 오류를 무시하고 tests/live 밖을 돌리면 12 failed와 19 errors가 나온다. 모두 저장소 루트 의존 시험이다(test_reviews_dir_format, test_builder_preflight, test_qa_run_repro_static, test_c11_leak_bits, test_proposal_toc_links, test_demo_seven_scenarios, test_ci_gate_only_names 등).
- 결론: tests/live를 통과한 변이는 무엇이든 KILLED(full)이 된다. 24건(N-E2, N-E8c, N-U61a~s, TF-1, TF-5, TF-6)은 죽었는지 확인되지 않았다.
  - TF-1·TF-5·TF-6은 심볼릭 링크 분기다. gateway/tests에는 `_check_trusted_file`의 심볼릭 링크 시험이 없다(링크를 쓰는 시험은 attacks18 T뿐이고 러너 범위 밖이다). 그래서 실제로는 생존했을 가능성이 높다(정적 판단).
  - N-U61은 tests/live 밖의 `tests/test_ui_*.py`에서 죽을 수 있지만 확인되지 않았다.
- r13 정정: r13 사본(`/tmp/r13-mutsrc3/gateway`)에서도 같은 null 대조가 1 failed(`test_c11_leak_bits.py::test_p76_leak_bits`)다. r13 판정문의 "90/90(full 2)" 중 N-E2·N-E8c는 같은 이유로 확인되지 않은 것이다. 원래 동치 생존 후보로 보던 두 건이다.
- 재현 시험: attacks19 `test_m_full_stage_passes_in_mutant_layout`(strict xfail). 변이 없는 사본에서 `pytest tests --ignore=tests/live -x`를 돈다.
- 수정 방향: 둘 중 하나를 고르고, 러너 시작 때 null 대조(P0·live·full)를 한 번 돌려 실패하면 중단하게 한다.
  - 러너가 저장소 전체를 복사하고 `gateway/`에서 시험을 돈다.
  - 저장소 루트 의존 시험을 full 단계에서 뺀다.
  - 그 뒤 `--only`로 24건만 다시 잰다(개발총괄 조율 사항, 이번 감사에서는 실행하지 않음).

## 4. 중점 항목

### 4.1 q356 external_mcp.py +466 (B50 해시 고정 범위)

- 구조: `_extra_code_files`(external_mcp.py:482)가 등록 명령을 풀어 고정할 코드 파일을 정한다.
  - 해석 대상: python 이름 실행 파일의 `-c`/`-m`/스크립트, 셔뱅 스크립트, 그리고 지역 import 폐포(`_closure`).
  - stdlib는 인터프리터 고정에 맡기고, site-packages 코드와 확장 모듈(.so)은 거부한다.
  - 해석하지 못하는 옵션·상대 import·문법 오류는 `external MCP hash scope` ValueError다(실패 폐쇄).
  - 실행 직전(701줄)에 폐포를 다시 계산한다. 등록 때 집합에 없던 새 파일이 생기면 `EXTERNAL_MCP_DEFINITION_CHANGED`다. 그래서 스크립트 디렉터리에 stdlib 이름을 가리는 파일을 나중에 넣는 경우도 잡힌다.
  - 자식 환경은 `get_default_environment()`(621줄)라서 PYTHONPATH가 전달되지 않는다.
- 시험: `test_external_mcp_hash_scope.py` 13건, attacks19 B 대조군(정적 지역 import 고정)이 통과한다.
- V-B1(낮음): "dynamic loaders are rejected"(시험 머리말) 주장에 구멍이 있다.
  - `_reject_dynamic`(320-333)은 이름 호출 `exec/eval/compile/__import__`(88줄)와 속성 호출 `import_module/run_path/...`만 본다.
  - 그래서 `from importlib import import_module; import_module("helper")`와 `from runpy import run_path; run_path("helper.py")`는 통과한다. 대상 파일은 고정되지 않는다. 고정되지 않은 파일은 `_check_trusted_file` 권한 검사도 받지 않는다.
  - 재현: attacks19 `test_b_from_import_module_is_rejected`, `test_b_from_runpy_run_path_is_rejected`(strict xfail). 같은 방식으로 `getattr(builtins, "exec")`, `pkgutil.resolve_name`, `sys.path.insert` 뒤 import도 통과하는 것을 프로브로 확인했다(`scratch/b50`).
  - 정적 AST 검사로는 완전할 수 없다. 운영자가 등록한 코드가 이런 형태를 쓸 때만 문제가 되므로 낮음으로 둔다.
  - 수정 방향: 이름 호출 목록에 `import_module`·`run_path`·`run_module`을 더한다(수정 모양에서 XPASS 확인). 근본적으로는 자식 실행에 `sys.addaudithook` 런처를 두어 `import`/`compile`/`exec` 이벤트의 소스 경로가 고정 집합 밖이면 중단하게 하거나, 문서에 "최선 노력" 범위로 적는다.
- I-2(정보): 해시 범위 밖으로 남는 시작 코드가 있다.
  - venv site-packages의 `.pth`와 `sitecustomize`는 `-S`가 없으면 시작 때 실행된다.
  - venv가 아닌 python에서는 user site의 `usercustomize`도 실행된다.
  - stdlib 소스는 해시 대상이 아니다(인터프리터 바이너리 해시만 있다).
  - 해시 재검사와 exec 사이의 TOCTOU 창(r13 4.2)은 그대로다.
  - 모두 실행 사용자·root 쓰기 권한이 있어야 생기는 일이다.

### 4.2 q371 V-S1 (enforce.py)

- `_calendar_read`(1316-1345)의 관측이 `self.session_taint(call.actor, self._scope[1] if self._scope else None)`(1344)로 바뀌었다. 범위가 없으면 기본 객체 `taints[actor]`에 쓴다. `_joined_actor_taint`가 이 기본 객체를 합산하므로 관측이 사라지지 않는다.
- attacks18 `test_s_offplan_l3_read_after_split_session_is_kept`는 xfail이 빠지고 단언은 그대로인 채로 통과한다.
- 다른 관측 지점을 확인했다: `_raise_external_taint` 674, `_commit_effect` 1247 이하, `_effect_taint` 1234. 이들은 계획 노드 호출이다. 분리 IR은 세션 키 전부-또는-전무 규칙 때문에 계획 노드에 늘 범위가 있다. 분리 런에서 범위 없이 관측하는 경로는 off-plan 달력 읽기뿐이다.
- I-7(정보): `taint()`(280-286)는 여전히 범위 없는 호출에 합산 사본을 준다. 고친 곳이 이 한 지점뿐이므로, 앞으로 off-plan 관측 지점을 더하면 `session_taint(actor, None)`을 써야 한다. 구조적 수정(관측용 접근자를 따로 두기)을 권한다.

### 4.3 q372 V-T1·V-T2 (`_check_trusted_file`, external_mcp.py:38-81)

- V-T1: `checked`가 `dict[Path, bool]`(43줄)이 됐다. 같은 경로를 엄격 규칙으로 다시 방문하면 다시 검사한다. `/tmp/<개인>/abs.py -> /tmp/x.py`는 거부된다.
- V-T2: 링크 구성요소마다 `os.lstat(entry).st_uid in (0, euid)`(60줄)를 본다.
- attacks18 `test_t_absolute_symlink_to_direct_sticky_child_rejected`와 `test_t_symlink_component_owned_by_other_user_rejected`는 xfail이 빠지고 단언은 그대로인 채로 통과한다. 끈끈이 예외 기대 시험(LIVE-P58 3건 포함)도 통과한다.
- I-10(정보): 새 줄(lstat 소유자, 엄격 재방문)과 링크 분기(TF-1·5·6)를 gateway/tests에서 시험하지 않는다. TF-13(lstat 검사 제거), TF-14(`checked`를 경로 전용으로 되돌림)를 공용 러너에 넣고, attacks18 T의 링크 시험을 `tests/live/test_trusted_file_modes.py`로 옮기는 것을 권한다.

### 4.4 q374 V-U1·L-5 (demo_views.py)

- V-U1: `DEMO_CSP`에 `script-src 'none'`(20줄)이 들어갔다. attacks18 `test_u6_ui_csp_forbids_scripts`는 단언 그대로 통과한다. 화면 HTML 8경로는 `DEMO_HTML_HEADERS`를 쓴다(N-U61i의 헤더 위치와 같다).
- L-5: `_public_command`(97-99, 137)가 명령을 `[실행 파일 이름, 인자 개수]`만 남긴다. `test_demo_ui_mcp_paths.py`가 HOME 아래 등록에서 HTML·JSON 모두 HOME 문자열 0건, 인자·로그 파일 이름 0건을 단언한다. 통과.
- r13 I-2(첫 GET이 예시 레지스트리 임시 디렉터리를 만듦), I-4(호출처 없는 `register_demo_views`, 144줄)는 바뀌지 않았다.

### 4.5 q375 L-4 (enforce.py:873-970)

- 감사 싱크가 켜져 있으면 모든 효과 도구가 효과 전에 `effect_attempt`를 남긴다. 내부 도구는 효과가 성공하면 `_rewind_audit`(946)로 그 줄을 메모리와 파일(flock, 크기·inode 확인, `ftruncate`, fsync)에서 걷어 내고, 효과 뒤에 같은 seq로 `ok`를 쓴다. 실패하면 `effect_failed`가 붙는다.
- `test_internal_tool_two_phase_audit.py` 2건이 통과한다(효과 시점 ok 0건, 성공 뒤 ok 1건, 체인 검증). 루트가 바뀌지 않는다.
- L-6(낮음): 되감기가 실패하면 효과 뒤에 원시 예외가 나간다.
  - `_rewind_audit` 호출(934줄)이 try 밖, 효과 커밋 뒤에 있다. 다른 쓰기 주체가 싱크 파일에 덧붙이는 등으로 되감기가 OSError/RuntimeError를 내면 다음 상태가 된다.
    - OSError가 `call()` 밖으로 나간다.
    - 효과(`availability` 기록)와 marking 진행(0x000e→0x001c)은 남는다.
    - SQLite 트랜잭션은 롤백되어 멱등 기록이 없다.
    - 싱크에는 `effect_attempt`만 있다.
    - 이어진 같은 호출은 AUDIT_SINK_FAILED다.
  - 발송 경로의 효과 뒤 감사 실패 계약(`_EffectAuditUnavailable`, 멱등 기록을 커밋하고 AUDIT_SINK_FAILED)과 다르다.
  - 시도 줄이 남으므로 은폐는 아니다. 감사 파일을 건드리는 경쟁 쓰기가 전제라서 낮음으로 둔다.
  - 재현: attacks19 `test_l_rewind_failure_after_internal_effect_is_audit_sink_failed`(strict xfail). 수정 모양(멱등 기록 뒤 되감기, 실패 시 `_EffectAuditUnavailable`)에서 XPASS하고, 두 기존 시험도 통과한다.
- 설계 메모: 되감기는 감사 파일을 잘라 낸다(추가 전용 성질 예외). 효과와 truncate 사이에 프로세스가 죽으면 `effect_attempt`가 남아 안전하다. truncate·fsync 뒤 ok 쓰기 전에 죽으면 내부 효과의 기록이 0건이 될 수 있다(좁은 창, 메모리 내부 효과는 함께 사라진다). 문서화를 권한다.

### 4.6 q380 args_hash 표시

- `ui_api.approval_pending`(85줄)은 보류 레코드의 `args_hash`를 그대로 옮긴다. `ui_review.render_pending_t2`(373)는 `code()`로 이스케이프해 보인다. `ui_session._pending_args_digest`(335)는 `verdict == "pending"` 행에만 보인다.
- 비밀 참조가 없는 호출의 레코드 `args_hash`는 `action_hash`에 묶이는 `ah_args`와 같다(enforce.py:780-796). 비밀 참조가 있으면 opaque handle이다. 화면은 다시 계산하지 않으므로 표시값과 서명 대상이 어긋날 여지가 없다.
- attacks19 `test_a_pending_args_digest_is_escaped_and_pending_only`: 통과.

### 4.7 B44 채팅 L3 본문 가림 (web/chat/view.py)

- 화면 값(`run`, 카드, 보류 행, 감사 행, 행위자, marking, 단계 문장)이 `project_for_clearance(..., L1_TEAM)`을 거친다. 메모리 패널은 L1 청크의 id·status만 보인다.
- attacks_ui_sdk `test_b33_5_chat_omits_l3_verdict_body`는 xfail이 빠진 채로 통과한다(xfail_strict 1→0).
- attacks19 C 4건(판정 결과, 승인 목록, L3 공용 메모리 id, L1 청크의 body 필드에 주입)이 S1·S3에서 모두 가려진다.
- I-4(정보): 투영은 값 자체의 라벨로만 가린다. 행의 `labels`가 L3여도 같은 행의 다른 필드(예: 주입한 `args`)는 남는다. 실제 감사 행에는 평문 필드가 없어 현재 노출은 없다.
- I-3(정보): `stream.response_chunks`의 L3 원문 부분 문자열 검사는 서버에 연결되지 않았다. 라벨이 아니라 문자열 대조라서 인코딩만 바꿔도 우회된다. 연결한다면 라벨 투영을 기준으로 해야 한다.

### 4.8 대화 UI·SDK 어댑터

- 토큰 비기록:
  - OpenAI·Anthropic `run()`은 전송 예외를 except 밖에서 새 RuntimeError로 바꾼다(Anthropic은 `from None`). 그래서 `__context__`·`__cause__`에 원 예외가 남지 않는다.
  - `read_api_key`는 값을 출력하지 않는다.
  - sdk/tests의 `test_openai_token_log.py`·`test_anthropic_token_log.py`가 로그·stdout·stderr·예외 문자열 4면에서 키·Bearer 0건을 단언한다(44 passed).
  - 게이트웨이 감사는 토큰이 아니라 행위자 id만 쓴다. `LiveGatewayPort`는 토큰을 `submit_intent`에만 넘긴다.
- 웹훅(`webhook_adapter.py`):
  - 원본 바이트의 HMAC-SHA256과 SHA-256 헤더를 대소문자 무시로 각각 정확히 하나만 받고, `compare_digest`로 비교한다(43-51, 70-75).
  - 변조 본문, 다른 키, 중복 헤더, 다이제스트 누락, 대문자 16진수가 모두 거부되고 제출 0건이다(attacks19 W).
  - 본문의 owner·actor·lane 주장은 오너를 바꾸지 않는다.
  - SSRF: 웹훅은 들어오는 방향 전용이고 나가는 URL이 없다. SDK 전송은 주입된 `Transport` 객체뿐이다.
- I-1(정보): 웹훅에 신선도(시각·nonce)가 없다. 같은 서명 본문은 언제든 다시 처리된다. 재실행 방지는 게이트웨이 멱등성에 기댄다(intent_id가 도구·인자·전이·오너·ir_hash에서 결정되어 기본 멱등 키에 들어간다). 시각 헤더를 서명 범위에 넣고 허용 창을 두는 것을 권한다.
- 대화 서버(`web/chat/server.py`):
  - 127.0.0.1에만 바인딩한다.
  - GET은 상태를 바꾸지 않는다. 다만 `/api/sessions/W*` 첫 GET은 실행기 하위 프로세스를 한 번 돌리고 결과를 캐시한다.
  - POST는 `/api/conversations`(메모리 예시 생성)와 `/api/messages`(로컬 예시 어댑터 응답)뿐이고, 게이트웨이 호출·서명·승인 경로가 없다(attacks_ui_sdk B33-4).
  - I-5(정보): POST에 Origin·Content-Type 검사가 없다. 다른 사이트의 단순 POST(text/plain JSON)가 받아들여진다. `_examples`(219줄)는 상한이 없다. CSP에 `frame-ancestors`가 없다. DNS 재바인딩을 막는 Host 검사도 없다. 공개 데모 데이터만 다루므로 정보로 둔다.

### 4.9 C4 예비 조건 공식 판정

| 조건 | r14 판정 | 근거 |
| --- | --- | --- |
| C1 서명 HTML의 세션 표시·완화 경고 | 충족 | live_summary_view.py:86-99, 151-153(52ebd3c 이후 변경 없음) |
| C2 T2 대기 블록의 읽기 세션 무결성·노드 | 충족 | live.py:526, mcp_tools.py:360-361, owner_approve.py:279 |
| C3 `taint()`·`_session_of` 실패 폐쇄 | 충족 | `_session_of` 알 수 없는 값 ValueError(live.py:91-98), 진입 범위 누수 RuntimeError, V-S1 해소(enforce.py:1344). 잔여는 I-7 |
| C4 기밀 축 사례 | 충족 | `test_p62_confidential_ref_blocked_in_write_session`(test_c4_session_split.py:314) |
| C5 변이 N-C4 | 미충족 | 공용 러너 120건에 N-C4a~j 0건. KILLED(full)도 V-M1로 무효 |

C4 설계 승인은 조건부로 유지한다. C5는 N-C4a~j(review-c4-session-split.md 9.3)를 `run_mutants.py`/`mutants_r14.py`에 넣고, V-M1을 고친 러너로 KILLED를 확인하면 충족된다.

### 4.10 test_attacks18 strict xfail 4건

V-S1, V-T1, V-T2, V-U1 4건 모두 데코레이터만 빠졌다. 단언 본문은 r13 판과 같고, 바뀐 것은 docstring과 머리말 문구뿐이다. 4건 모두 기대 시험으로 통과한다. ci_attacks의 strict xfail은 0이다(ui_sdk B33-5도 B44로 해소).

### 4.11 84커밋 전체

- 바뀐 제품 코드는 external_mcp.py, enforce.py, demo_views.py, ui_api/ui_review/ui_session.py, file_transport.py(신규), web/chat 6모듈, sdk 어댑터 4개다. 나머지는 문서·시험·스크립트다.
- file_transport.py: 상대 경로만 받는다(절대 경로·`..` 거부). 디렉터리를 `O_DIRECTORY|O_NOFOLLOW` dir_fd로 한 칸씩 연다. 쓰기는 `O_EXCL` 임시 파일과 `os.replace`, 읽기는 `O_NOFOLLOW` 뒤 `S_ISREG`와 해시 확인이다. 심볼릭 링크 교체·경로 탈출 경로를 찾지 못했다.
- builder_preflight.py는 정적 분석만 한다(네트워크 없음). qa/scripts/repro_http.py는 로컬 QA 도구이고 토큰 값을 기록하지 않는다(경로만 넘긴다).
- openai_tools.json의 `additionalProperties: true`는 모델용 스키마 선언이다. 서버의 인자 키 정확 일치 검사(P07, M07a·b KILLED)는 그대로다.
- 시험 리팩터(공통 `_live_env` conftest, `frozen_state`, lc_demo_mode 매개변수화)는 같은 단언을 유지한다. 제거된 ID 12개는 같은 12조합으로 다시 생겼다(`review-r14-test-ids.txt`).
- 새로 생긴 우회·인젝션·메모리 오염·자격증명 유출·혼동된 대리인 경로 가운데 차단할 것은 찾지 못했다. 신뢰 경계가 바뀐 곳(웹훅 진입, 외부 MCP 해시 범위, 감사 되감기)의 발견은 위 V-B1, L-6, I-1이다.
- I-6(정보): 낡은 문구가 남아 있다. live-p23.yml 주석 "gateway/ tree for integration/r13"과 release-notes/r14.md의 "통합 후보는 524221c"다.
- I-8(정보): web/chat·sdk·deploy 시험 123건이 게이트 pytest 단계(`cd gateway && pytest`) 밖에 있다. B44·웹훅·토큰 비기록 시험이 여기에 있다. 912 증가분 385 ID 중 약 300은 문서 형식 시험이다(test_reviews_dir_format 132, test_docs_property_ids_defined 89 등).
- I-9(정보): r13 판정의 변이 "90/90"을 정정한다(3.2절).

## 5. 발견 목록

| ID | 등급 | 위치 | 내용 | 재현 | 수정 방향 |
| --- | --- | --- | --- | --- | --- |
| V-M1 | 차단(증거) | run_mutants.py:429-436, 게이트 `--src <repo>/gateway` | 변이 사본에 저장소 루트가 없어 full 단계가 늘 실패한다. KILLED(full) 24건이 무효다 | null 대조, attacks19 `test_m_full_stage_passes_in_mutant_layout`(strict xfail) | 러너 배치 수정과 null 대조 단계, 24건 `--only` 재측정 |
| V-B1 | 낮음 | external_mcp.py:88, 320-333 | 이름으로 가져온 `import_module`·`run_path` 등이 동적 적재 거부를 피하고, 대상이 고정·권한 검사 밖에 남는다 | attacks19 B(strict xfail 2) | 목록 확장, 감사 훅 런처 또는 최선 노력으로 문서화 |
| L-6 | 낮음 | enforce.py:932-936, 946-970 | 되감기 실패 시 효과 뒤 원시 OSError가 나가고 멱등 기록은 롤백된다 | attacks19 `test_l_rewind_failure_after_internal_effect_is_audit_sink_failed`(strict xfail) | 멱등 기록 뒤 되감기, 실패는 `_EffectAuditUnavailable` |
| I-1 | 정보 | webhook_adapter.py:43-55 | 신선도(시각·nonce) 없음. 재실행 방지는 게이트웨이 멱등성에 기댄다 | 코드 검사 | 시각 헤더 서명과 허용 창 |
| I-2 | 정보 | external_mcp.py:161-177, 701 | `.pth`·sitecustomize·stdlib 비고정, 해시 재검사와 exec 사이 TOCTOU | 코드 검사 | `-S`/`-I` 권고, 문서화 |
| I-3 | 정보 | web/chat/stream.py | L3 문자열 대조가 서버에 연결되지 않았고 라벨 기반이 아니다 | 코드 검사 | 연결한다면 라벨 투영 기준 |
| I-4 | 정보 | web/chat/view.py `_project_row` | 행 `labels`가 형제 필드를 가리지 않는다(실제 필드 노출 없음) | 프로브 | 행 라벨이 L3면 행 전체를 가림 |
| I-5 | 정보 | web/chat/server.py:283-312, 349 | POST에 Origin 검사 없음, `_examples` 상한 없음, `frame-ancestors`·Host 검사 없음 | 코드 검사 | Origin·Host 검사, 상한 |
| I-6 | 정보 | live-p23.yml:19, docs/release-notes/r14.md:5 | 낡은 문구 | | 문구 수정 |
| I-7 | 정보 | enforce.py:280-286 | 범위 없는 `taint()`가 여전히 사본이다(지점별 수정) | 코드 검사 | 관측용 접근자 분리 |
| I-8 | 정보 | scripts/ci_gate.sh:129-131 | web/chat·sdk·deploy 시험 123건이 게이트 밖이다 | | 게이트 단계 추가 |
| I-9 | 정보 | security-verdict-r13.md | r13 변이 90/90 중 full 2건(N-E2, N-E8c)은 미확인 | r13 null 대조 1 failed | 정정 기록 |
| I-10 | 정보 | external_mcp.py:43-63 | 새 링크 검사 줄과 TF-1·5·6이 gateway/tests에서 시험되지 않는다 | 정적 | TF-13·TF-14, attacks18 T 이동 |

r13 정보 항목: I-1(실패 감사의 상향 전 `session_taint`)과 I-2·I-4(데모 화면)는 그대로다. I-3(userns에서 LIVE-P58 skip)은 이번 실행에서 skip 0이다.

## 6. test_attacks19.py

17 시험(기대 13, strict xfail 4).

- 8b4b24f 사본: 13 passed, 4 xfailed. ci_attacks 작업 사본에 넣어 16+1파일을 돌리면 1099 passed, 4 xfailed다.
- 수정 모양 사본(`scratch/fix19`: 러너 배치 대신 conftest 수집 제외, `_DYNAMIC_CALLS` 확장, 되감기 순서·예외 변환): 4건 모두 XPASS(strict)이고, `test_internal_tool_two_phase_audit.py`·`test_external_mcp_hash_scope.py`는 통과한다.
- 저장소에 넣으면 ci_attacks의 strict xfail이 4건이 된다.
- M 묶음의 하위 pytest는 변이 없는 사본에서만 돈다.

## 7. 재현 명령

```sh
G=/tmp/gw-review20
git -C $G/base.git rev-list --count --no-merges 52ebd3c..8b4b24f        # 84
git -C $G/base.git rev-parse 8b4b24f:gateway                            # fbbbf5eb…
cd $G/wt/gateway && $G/runnonet2.sh /tmp/q110-venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -m "not mutation"
$G/ciatk-rerun.sh $G/hf/ci-attacks-sk5deje9 <로그>
$G/roots.sh $G/wt/gateway $G/roots ; $G/repro.sh $G/wt $G/repro.log
# 변이 null 대조(변이 적용 없음)
cd $G/nullmut/shard-1/NULL && $G/runnonet.sh DEMO_MODE=1 /tmp/q110-venv/bin/python -m pytest -p no:cacheprovider -o addopts= -q tests
```
