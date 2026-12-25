# r17 보안감사 (integration/r17 1bc492a)

- 작성: Kakao_보안검증, 2026-12-02 22시대(KST). 요청: 개발총괄의 r17 보안감사. 빌더 배포 맞춤은 r18로 넘어가 보지 않았다.
- 대상: `1bc492aa59d091fe1380a1cc88b318d2846afc40`(c7d398c에서 11커밋, 병합 3). P23 `gateway/` 트리 `7ed0bf25daec9377c7262259a7def05c7bfaf8b8` 일치. c7d398c에서 fast-forward 가능.
- 구성: e2bf988(r16 판정서·review·attacks22), aaba898·6e5b98c(attacks JSON), c8b3ec7(F-6, 병합 11b09f9), ca03314(P97 범위 시험 정렬), 24c663b(F-5·F-7, 병합 2a002f9), f94739b(변이 30건, 병합 4543a43), 1bc492a(P23 고정).
- 이전 판정: `handoff/security-verdict-r16.md`(c7d398c, OK, 차단 0, F-5·F-6 낮음, F-7 정보).
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK. 차단 0건.** F-7 해소, F-5·F-6은 r16 재현 형태가 모두 닫혔다. 새 발견은 F-8(낮음, 허용 목록 아래 남은 우회, 그중 4형태는 r16이 막던 것), F-9(낮음, 합성되는 결합 부호·채움 글자로 장부 대조 회피), F-10(정보, 허용 목록 거짓 양성)이다.

| 항목 | 결과 |
| --- | --- |
| attacks22 | strict xfail 29건의 마커(+reason 줄)만 삭제. 단언·본문 변경 0. 29건 모두 통과 |
| 내 r16 산출물 | review-r16.md·test-ids·판정서 바이트 동일. attacks22는 위 마커만 다름 |
| F-5 | r16 17형태 거부. 정적 검사를 문서(`external_mcp.py:1~6`, `:597~633`, `docs/deploy.md:149`)에서 최선 노력으로 낮춤. 새 우회 12형태(F-8) |
| F-7 | 해소. `obj.eval()`, `getattr(re, "compile")` 통과 |
| F-6 | r16 10형태 맞음. 결합 부호는 NFKC 합성 뒤 남는 틈(F-9) |
| ca03314 시험 변경 | 약화 아님(4절) |
| 새 변이 30건 + N-U61i·m | 원자료로 확인: 32행, 모두 KILLED, NULL 정상, 수정 코드를 겨눔(2절) |
| 기존 134건 상속 | 가능. 바뀐 대상 파일은 external_mcp.py 하나, 그 변이 TF 11건의 대상 함수 본문이 c7d398c와 동일(2절) |
| main fast-forward | 의견: 1bc492a로 가능. 단서는 8절 |

## 2. 변이 검증 (원자료)

변이 테스트는 돌리지 않았다. `run_mutants.py --check-applied`(읽기 전용)만 썼다: `CHECK total=164 not_applied=0`.

| 확인 | 결과 |
| --- | --- |
| `/tmp/r13-verify/mut-r17-only.json` | 32행, id 중복 0. N-F2a–p 16건 KILLED(live), N-F3a–j·N-F4a–d·N-U61i·m 16건 KILLED(full). SURVIVED·ERROR(collect)·NOT_APPLIED 0 |
| 출처 | `/tmp/r17-mut-A/mutants.json`(16행)과 `-B/mutants.json`(16행)의 행이 JSON과 완전히 같다. C 샤드(N-F3j·N-F4a–d 중복 측정)는 상태와 실패 시험이 같고 소요 시간만 다르다 |
| NULL | A·B·C 세 로그 모두 P0 25 passed, live 399 passed, full 1191 passed·29 xfailed(= not-mutation 1173 + mutation 18). 세 NULL 사본이 4543a43 워크트리와 `diff -r` 차이 0 |
| 스냅샷 | `/tmp/r17-snap`의 git HEAD 4543a43, 작업 트리 깨끗, 4543a43과 `diff -r` 차이 0. 4543a43→1bc492a는 workflow 한 줄뿐 |
| full 단계 KILLED | N-F3·N-F4·N-U61의 full 꼬리가 "k failed, 1191−k passed, 29 xfailed" 꼴로 정상 실행 결과다. 실패 시험 이름이 행마다 있다 |
| N-F2d live 꼬리 | "4 failed, 367 passed, 28 errors". 수집 399개가 모두 돌았고(4+367+28) 오류는 json을 허용 목록에서 뺀 탓에 MCP 픽스처 등록이 setup에서 거부된 것이다. 판정은 실패 4건 기반 KILLED(live)이고 ERROR(collect) 아님 |
| 변이가 수정 코드를 겨누는가 | N-F2 16건과 N-F3 10건의 `old`는 모두 c7d398c..HEAD 추가 줄 안. N-F4a는 r16 F-4 수정 줄(`policy.py:166`), N-F4b·c·d는 같은 함수의 KeyError·데모 키·소유자 분기(수정 줄 옆, 변경 없는 줄) |
| q434의 NULL_FAILED | 확인. q434 작업 사본 기준(2a002f9·f94739b)에서 `test_attacks22.py` 디스크 sha256은 8eea8cc9…, attacks JSON 기록은 0a458f44…(마커 있던 원본)이라 P76이 `stale`로 실패했다. 6e5b98c에서 JSON이 8eea8cc9…로 갱신됐고 4543a43 스냅샷에서 NULL이 통과한다. 원인 설명이 맞다. 단 q434-report.md는 "복사본 mut-r17-only.json = NULL_FAILED"로 적혀 있어 현재 파일(22:20, A·B 합본)과 다르다. 보고서 정정 권고(정보) |
| 변이 설명 | N-F2·N-F4 desc의 "attacks22 E/K가 잡는다"는 변이 러너가 attacks 묶음을 돌리지 않으므로 근거가 아니다. 실제 실패 시험은 gateway/tests 쪽이다(정보) |
| 겨누지 않은 수정 코드 | `_receiver_is_builtins`, `_builtins_module_names`, `_imported_disallowed_names`, 장부 `_direct`의 casefold(r16), base64 `fold=False`. q434 보고서도 앞의 셋은 시험이 없어 넣지 않았다고 적었다. `__builtins__.exec` 속성 형태 시험 추가를 권한다 |

**기존 134건 상속.** c7d398c 이후 바뀐 변이 대상 파일은 `gateway/external_mcp.py` 하나다(장부 파일은 134건의 대상이 아니다). 그 파일의 변이는 TF-1·TF-2·TF-4~TF-12 11건이고, 대상 함수(`_check_trusted_file`과 안쪽 `check`, `_command_hashes`, `load_external_tools`)의 본문이 AST 단위로 c7d398c와 같다. r16 only12의 TF 근거 시험 15개는 그대로 있고 시험 파일 3개는 무수정이다. 그 시험은 `_check_trusted_file`을 직접 부르거나 `match="unsafe external MCP path"`로 신뢰 파일 오류만 받으므로, 새 정적 검사가 다른 메시지로 먼저 거부해도 가려지지 않는다. 러너·ci_mutants_sharded·ci_gate 동일. `equivalent_mutants.json`은 c7d398c와 같고 N-E8c 근거가 인용하는 live.py·enforce.py·live_plan.py는 바뀌지 않아 행 번호가 유효하다. 문턱은 자동 계산이라 164 − 1 = 163이다.

판정: 상속 가능. r16 기준(대상 파일 바이트 동일)을 문자 그대로 지키려면 `--only TF-1,TF-2,TF-4,TF-5,TF-6,TF-7,TF-8,TF-9,TF-10,TF-11,TF-12`(11건)를 권한다(선택).

## 3. F-5·F-7 검토와 F-8, F-10

수정: 로더 모듈 집합 `external_mcp.py:101`, 금지 내장 호출 `:107`, 허용 표준 모듈 `:117`, 허용 내장 호출 `:134`, 판정 `:513`(`_expr_is_disallowed`), `:597`(`_reject_dynamic`), `:653`(`_queue_resolved`). 속성 이름 검사(import_module·load_module 등)와 getattr 상수 검사는 지웠다.

r16 F-5 17형태는 모두 거부된다(attacks22 E 통과). 여기에 r16에서 통과하던 `__builtins__["exec"](...)`도 이제 거부된다. F-7 두 형태는 통과한다.

**F-8(낮음, 비차단). 허용 목록 아래 12형태가 통과한다.** 재현: `test_attacks23.py::test_e_remaining_dynamic_load_forms_are_rejected`(strict xfail 12).

- **r16이 막던 것(회귀) 4형태:** `sys.modules["importlib"].import_module(...)`, `getattr(sys.modules["builtins"], "exec")(...)`, `__spec__.loader.__class__(...).load_module()`, `sys.meta_path` 파인더의 `loader.load_module(...)`. 지운 속성 이름·getattr 상수 검사가 막던 것이다. c7d398c에서 이 4건은 거부된다(attacks23을 c7d398c에 돌려 XPASS로 확인).
- eval 옮기기: 클래스 속성, 기본 인자, 반환값, 딕셔너리 값. docstring이 인정한 `fns = [eval]`과 같은 부류다.
- `operator.attrgetter("exec")(sys.modules["builtins"])`.
- 허용 모듈 안의 적재: `logging.config.dictConfig`의 `"()"` 팩토리(문자열을 import), `typing.get_type_hints`·`inspect.get_annotations(eval_str=True)`(문자열 주석을 eval).
- 정적 검사 범위 밖(시험 없음): `subprocess`·`os.system`으로 고정 밖 파일 실행, `sqlite3` `load_extension`.

문서가 "실제 경계는 프로세스 격리, 정적 검사는 최선 노력"이라고 명시했으므로 낮음이다. 권고: (1) 비용이 거의 없는 속성 이름 거부(import_module, load_module, exec_module, spec_from_file_location, spec_from_loader, run_path, run_module)와 `sys.modules`·`__spec__`·`__loader__`·`sys.meta_path` 읽기 거부를 다시 넣어 회귀 4형태를 닫는다. (2) `logging.config`는 허용 목록에서 하위 모듈 단위로 뺀다. (3) 문구: 해시 범위의 무결성을 지키는 것은 프로세스 격리가 아니라 신뢰 파일 검사(조상 디렉터리 쓰기 금지)와 해시 고정이다. deploy.md 149행에 그렇게 적기를 권한다.

**F-10(정보).** 등록이 거부되는 흔한 표준 import: `import os.path`, `from collections.abc import ...`("python module is not resolvable", r16부터 있던 것). `contextvars`·`codecs`·`binascii`·`tomllib`·`configparser`·`atexit`·`selectors`·`mimetypes`·`ast`·`unittest`·`multiprocessing`은 r17 허용 목록 밖이라 "dynamic code load is rejected"로 거부된다(c7d398c에서는 통과). 실패 닫힘이라 보안 문제는 아니다. 재현: `test_w_common_stdlib_imports_are_allowed`(strict xfail 4).

## 4. ca03314 시험 변경 판단

`tests/test_confidential_ledger.py:61` `test_live_p97_unrelated_forms_stay_clear`에서 두 단언(전각 "Ｍ"+나머지 → False, U+200C 삽입 → False)을 지우고 키릴 а 치환 → False를 넣었다.

**약화가 아니다.** 지운 두 단언은 비밀 값 자체의 변형이 "맞지 않는다"를 고정하던 것으로, 지키던 성질이 아니라 r16 F-6 틈의 기록이었다. 같은 두 형태는 이제 반대 방향으로 더 강하게 단언된다: `test_confidential_ledger_unicode.py`의 Cf·NFKC 시험과 attacks22 L(`fullwidth-letters`, `zwnj-200C`)이 "맞는다"를 단언하고 통과한다. 이 시험이 지키던 오탐 방지 성질(자릿수 순서, 짧은 값의 포함 `[73]`/`17\u200b39`, base64 대소, 번역)은 같은 함수에 그대로 있고, 새 파일에 짧은 값·빈 정규화·base64 대소 시험이 더 있다. 새 키릴 단언은 문서상 범위 밖(호모글리프)의 틈 기록이다. 성질로 읽히지 않게 "알려진 틈"이라고 적기를 권한다.

## 5. F-6 검토와 F-9, 결합 부호 권고

수정: `confidential_ledger.py:30`(`_build_char_map`: Cf·Mn 삭제, Pd→'-', Nd→ASCII), `:52`(`_normalize`: NFKC → 글자 표 → 필요 시 NFKC), `:190`(`_matches`). r16 F-6 10형태는 모두 맞는다(attacks22 L 통과). CGJ, 이체 선택자, 태그 문자, 위첨자·원 숫자, 한글 NFD도 맞는다.

**F-9(낮음, 비차단). 재현 9형태.** `test_attacks23.py::test_l_remaining_unicode_variants_match`(strict xfail 9).

- 합성되는 결합 부호 삽입: `me\u0301rchant`(→é), `mo\u0308ck`(→ö), `mock\u0301`(→ḱ). U+0300–036F 안에서 라틴 소문자 26자 중 25자(q 제외)가 어떤 결합 부호와 합성된다. 그러므로 라틴 비밀 값은 거의 모두 결합 부호 한 글자로 Mn 제거를 피한다. attacks22의 `combining-acute-0301`이 통과한 것은 `t+U+0301`이 합성되지 않는 쌍이었기 때문이다.
- 미리 합성된 악센트 글자로 치환(`mérchant`), 악센트 있는 장부 값(`café-secret-token`)에 악센트를 뺀 문서.
- 보이지 않는 한글 채움 글자 U+3164, U+FFA0, U+115F(범주 Lo, Default_Ignorable). 둘러싸는 부호 U+20DD(Me).
- 설계 한계(시험 없음): ASCII 공백·마침표·NBSP·U+3000 삽입도 맞지 않는다. 구분자 삽입은 이 대조가 원래 다루지 않으니 문서의 범위 밖 목록에 넣기를 권한다.

**결합 부호 권고: 악센트 접기(NFKD 뒤 Mn 제거)가 맞다.**

1. 목적: LIVE-P97 장부 대조는 LLM 제안 IR에 등록된 L2·L3 값이 들어가는 것을 막는다. 맞으면 제출이 `NO_WRITE_DOWN`이 된다(`orchestrator.py:280`). 오탐은 제안 하나가 거부되는 실패 닫힘이고, 미탐은 비밀 값 유출이다. 비용이 비대칭이니 우회 방지가 우선이다.
2. 현재 순서는 Mn 제거를 사실상 무력화한다. 위와 같이 라틴 25자가 합성되므로 공격자는 늘 합성되는 부호를 고를 수 있다. 장부에 악센트 값이 있으면 악센트를 빼는 것만으로 피한다.
3. 오탐 증가는 작다. 길이 4 이상 장부 값이 악센트만 다른 정상 문자열과 겹칠 때만 생긴다(café=cafe, résumé=resume). casefold를 이미 같은 근거로 받아들였다.
4. 권고 순서: `NFKD` → Cf·Mn·Me와 Default_Ignorable(U+115F, U+1160, U+3164, U+FFA0, U+034F, U+180B–180F, U+FE00–FE0F, U+E0000–E0FFF) 삭제 → Pd→'-', Nd→ASCII → `NFC` → casefold. 짧은 값 기준(정규화 전 길이)은 그대로 둔다. 감사 사본의 참조 구현으로 위 9형태 중 악센트·채움·Me 형태가 모두 맞고, 한글 음절·NFD 한글·서식 문자 사이 자모가 그대로 복원됨을 확인했다(`/tmp/gw-review24/fold_ref.py`). 이때 `test_live_p97_mn_order_nfkc_composes_first`의 `cafe-key is False`와 `ṭ is False` 단언은 틈을 성질처럼 고정하므로 뒤집어야 한다.

참고: 글자 표가 실행 중인 `unicodedata` 판(이 감사 15.1.0)에 따라 달라진다. 인터프리터가 바뀌면 판정이 달라질 수 있으니 판을 기록하기를 권한다(정보).

## 6. 재현 수치

| 게이트 | 결과 |
| --- | --- |
| pytest not-mutation | 1173 passed / 29 xfailed(기본 TMPDIR와 `/tmp` 둘 다), mutation 표시 18 passed. XPASS·FAILED 0. xfail 29는 모두 review-3.md SHA 기록(r16과 같음) |
| 부속 | web 48, sdk 75(56 + 19), deploy 34 |
| ci_attacks `--check --keep` | 수집 1178, 1178 passed, strict xfail 0, failed 0, check same, exit 0. 재실행 1178 passed |
| ci_attacks + attacks23(감사 사본) | 수집 1214, 1189 passed, strict xfail 25, xpass 0, failed 0(check different는 JSON 재생성 전이라 예상대로) |
| repro / 감사 루트 | 7×10/10, 10/10. 두 로그 모두 r16 값과 같다 |
| gitleaks(`-c gateway/.gitleaks.toml --redact`) | 기록 + baseline(32건) 0, baseline 없이 32(= baseline), `c7d398c..HEAD`·`7e4bde1..HEAD`·`52ebd3c..HEAD` 0, 트리 0, 양성 대조 1 |
| `git diff --check c7d398c..HEAD` | 0 |
| P23 | `git ls-tree HEAD -- gateway` = 7ed0bf25, 4543a43의 gateway 트리와 같다 |
| `--check-applied` | 164/0 |
| 시험 ID | 1128 → 1220. 제거 1(줄 번호 매개변수 이름), 추가 93. 수정된 기존 시험 파일은 test_confidential_ledger.py(4절)와 test_s1_properties.py(추가만) |
| 네트워크 | nonet2·nonet 차단 기록 파일 없음. 실제 네트워크 시도 0건 |

## 7. 제안 회귀 시험

`security/live-regression/attacks/test_attacks23.py` 36개: 기대 동작 11(F-6 수정 형태, 오탐 방지, r16 F-5 형태 거부 7, F-7 해소, 일반 import), strict xfail 25(F-9 9, F-8 12, F-10 4). 단독 실행 11 passed / 25 xfailed. `--runxfail`이면 25개 모두 AssertionError로 실패한다. c7d398c에서 돌리면 기대 동작 8개가 실패하고 F-8 4개·F-10 2개가 XPASS(strict)여서 r17 변경과 회귀를 가른다. 시험 ID는 `review-r17-test-ids.txt`.

## 8. main fast-forward 의견

1bc492a로 fast-forward해도 된다. 차단 0. 단서:
1. F-8 회귀 4형태는 속성 이름 거부와 `sys.modules`·`__spec__`·`sys.meta_path` 읽기 거부로 닫기를 권한다. 비용이 작고 문서화된 최선 노력의 범위를 되돌린다.
2. F-9는 5절 순서(NFKD 기반 접기 + Default_Ignorable 삭제)로 닫고 `test_live_p97_mn_order_nfkc_composes_first`를 뒤집는다.
3. 엄격 상속 기준을 원하면 TF 11건을 `--only`로 다시 잰다(선택). q434-report.md의 결과 파일 서술을 정정한다.
4. attacks23 반영 뒤 attacks JSON과 P23을 다시 고정한다.

## 9. 격리

- 작업 사본 `/tmp/gw-review24`(bare 클론, 워크트리 wt=1bc492a, wt-base=c7d398c, wt-4543=4543a43, wtx·wtx16=감사용 사본). 개발 쪽 `/tmp/r14`, `/tmp/r13-verify`, `/tmp/r17-snap`, `/tmp/r17-mut-*`, `/tmp/r16-mut`, `handoff/q434-report.md`는 읽기만 했다.
- `env -i` + LD_PRELOAD nonet2(pytest)·nonet(ci_attacks), HOME `/tmp/gw-review24/home`·`/tmp/h24`·`/tmp/h24b`. `unshare -n` 없음, pytest `-n` 없음. LLM 분류기에 기대는 판정 없음.
- 금지 경로(secrets 폴더, old-git.tar)는 열지 않았다. 기존 `/tmp/gw-review*`, `/tmp/h23b`, wt16x는 지우거나 고치지 않았다. commit·push·merge·원격 쓰기·외부 발신 0.
