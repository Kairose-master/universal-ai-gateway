# r18 보안감사 (integration/r18 7257f74)

- 작성: Kakao_보안검증, 2026-12-03 02시대(KST). 요청: 개발총괄의 r18 보안감사. 빌더 배포 맞춤은 범위에 변경이 없어 이월(7절).
- 대상: `7257f74413179d7135d6910cdf881dde43fe961f`(1bc492a에서 10커밋, 병합 3). P23 `gateway/` 트리 `fa369e6fdf929b65c42131f6533ad6136dbfeb4c` 일치. origin/main 1bc492a에서 fast-forward 가능.
- 구성: e7ac7d2(r17 판정서·review·attacks23), 6af982d·52bfa9d(attacks JSON), f9d04de(F-9, 병합 7cec777), b856b55(F-8·F-10, 병합 d90852d), d753f65(변이 40건·재작성 9건, 병합 55a3170), 7257f74(P23 고정).
- 이전 판정: `handoff/security-verdict-r17.md`(1bc492a, OK, 차단 0, F-8·F-9 낮음, F-10 정보).
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK. 차단 0건.** F-9·F-10 해소, F-8은 r17 재현 12형태가 모두 닫혔다. 새 발견은 F-11(낮음, Default_Ignorable 미할당 칸 U+2065·U+FFF0–FFF8 삽입으로 장부 대조 회피), F-12(낮음, 정적 검사 아래 남은 우회 13형태, 12형태는 r17에도 있던 것), F-13(정보, 실패 닫힘 오탐 확대)이다.

| 항목 | 결과 |
| --- | --- |
| attacks23 | strict xfail 25건의 마커(데코레이터 3개, reason 포함 8줄)만 삭제. 단언·본문 변경 0. 25건 통과 |
| 내 r17 산출물 | review-r17.md·test-ids·판정서 바이트 동일. attacks23은 위 마커만 다름 |
| F-9 | r17 형태 전부 맞음(25자 결합 부호, 미리 합성 é, café 장부값, U+3164·U+FFA0·U+115F·U+1160, U+20DD). 남은 틈 F-11 |
| F-8 | r17 12형태 + `__subclasses__` 경로 거부. 새 우회 13형태(F-12), 그중 12형태는 r17에서도 통과 |
| F-10 | 14모듈 평범한 사용 통과. 새 모듈이 여는 동적 적재 경로 없음(4절) |
| deploy.md 149행 | r17 권고대로 "해시 범위 무결성은 신뢰 파일 검사와 해시 고정이 지킨다"로 바뀜. `external_mcp.py:1~6`, `_reject_dynamic` docstring도 같은 문구 |
| 변이 60건 | 원자료로 확인: 60행 = 새 40 + 재작성 9 + TF 11, 모두 KILLED, NULL 정상, 스냅샷 = 7257f74 트리, 재작성 약화 없음(5절) |
| 나머지 144건 상속 | 127건 가능(대상 파일 무변경). 바뀐 파일의 미측정 17건은 근거상 유지 가능하나 엄격 기준이면 `--only` 재측정 권고(6절) |
| main fast-forward | 의견: 7257f74로 가능. 단서는 9절 |

## 2. 게이트 재현

같은 규칙: `env -i`, nonet2 LD_PRELOAD(루프백·AF_UNIX만), 짧은 basetemp·HOME(/tmp/h25), `-n` 최대 4(본 게이트는 `-n` 없음).

| 게이트 | 개발총괄 주장 | 재현 |
| --- | --- | --- |
| pytest not-mutation | 1288 passed, 29 xfailed (두 TMPDIR) | 기본 TMPDIR 1288/29, `GW_TMPDIR=/tmp` 1288/29. mutation 표시 18 passed |
| web | 48 | 48 |
| sdk | 75 | 56 + conformance 19 = 75. deploy 34 |
| ci_attacks | 1214/1214, strict xfail 0 | collected 1214, passed 1214, xfail_strict 0, xpass 0, `check same`, exit 0. 재실행 1214 passed |
| repro | 7×10 | W1–W3·S1–S3·X1 모두 10/10, r17과 같은 해시 |
| roots | 10/10 | S1–S3·LIVE 4종 10/10, r17과 같은 값 |
| gitleaks | 0, baseline 32 | 전체 기록 + baseline 0, baseline 없이 32(= baseline 32), `1bc492a..HEAD` 0, 트리 0, 양성 대조(합성 키 2개) 2 검출 |
| diff --check | 통과 | `1bc492a..HEAD` 0, `c7d398c..HEAD` 0 |
| check-applied | 204/0 | `CHECK total=204 not_applied=0` |
| P23 | fa369e6 | `git ls-tree 7257f74 gateway` = fa369e6f…, workflow 20행 일치 |

## 3. F-9 악센트 접기 (f9d04de, 병합 7cec777)

구현(`confidential_ledger.py:31~87`): ASCII 빠른 경로 → NFKD → `_CHAR_MAP` 한 번(Cf·Mn·Me·`_IGNORABLE_EXTRA` 삭제, Pd→'-', Nd→ASCII) → ASCII면 반환, 아니면 NFC. casefold는 `_direct`·`_prepare`가 한다. 개발총괄 설명과 같다.

프로브(`/tmp/gw-review25/probe_f9.py`, r18 결과와 `/tmp/gw-review24/fold_ref.py` 결과를 나란히):

| 형태 | r18 | fold_ref |
| --- | --- | --- |
| r17 F-9: e+U+0301, 미리 합성 é, café 장부값/평문 문서, U+3164·U+FFA0·U+115F·U+1160, U+20DD | 맞음 | 같음 |
| 비밀값 안 합성 가능한 라틴 글자 12종 각각 + 결합 부호 | 12/12 맞음 | 같음 |
| U+034F CGJ, U+FE00·FE0F, U+E0100·E01EF, 태그 U+E0001·E0041·E007F, U+E0080·E0FFF(미할당), U+17B4·17B5, U+180B·180E·180F, U+1BCA0, U+1D173, U+061C, U+FFF9 | 맞음 | 같음 |
| 한글 NFD, 자모+U+200B, 자모+U+3164, 호환 자모 ㄱㅏ → 가 | 맞음(음절 복원) | 같음 |
| ß↔ss, ﬁ 합자, 터키 İ | 맞음 | 같음 |
| **U+2065, U+FFF0, U+FFF8** (Default_Ignorable, 범주 Cn) | **안 맞음** | 같음(fold_ref도 빠뜨림) |
| Mc U+0903·U+1D165, U+2800 점자 공백, U+200A(Zs) | 안 맞음 | 같음. 보이는 글자이거나 공백류라 구분자 삽입과 같은 범위 밖 |
| 키릴 а, 그리스 ο, 점 없는 ı | 안 맞음 | 같음. 범위 밖으로 문서화(`confidential_ledger.py:11`, 시험 `test_live_p97_homoglyph_not_widened`에 "알려진 틈" 문구) |

**F-11(낮음).** Unicode 15.1 Default_Ignorable_Code_Point 중 범주로 빠지지 않는 칸은 U+115F·U+1160·U+3164·U+FFA0(처리됨), U+E0000–E0FFF 미할당(처리됨), 그리고 **U+2065와 U+FFF0–U+FFF8(미처리)** 이다. 이 칸들은 미할당이지만 Default_Ignorable 성질 때문에 지원하지 않는 렌더러가 보이지 않게 그리도록 정해져 있어, 제안 원자에 끼우면 화면상 같은 값이 대조를 피한다. 내 r17 `fold_ref.py`의 보충 집합도 같은 칸을 빠뜨렸으므로 r17 권고의 결함이기도 하다. 고침: `_IGNORABLE_EXTRA`에 `0x2065`와 `range(0xFFF0, 0xFFF9)`를 넣고, 시험 `_DI_EXTRA`에도 넣는다. 오탐 영향 없음(미할당 칸). 재현: `test_attacks24.py::test_l_unassigned_default_ignorable_insertion_matches`(strict xfail 3).

시험 판단:

- `test_live_p97_mn_order_nfkc_composes_first`는 삭제되고 `test_live_p97_accent_folded_nfkd_first`로 뒤집혔다: `_normalize("cafe\u0301") == _normalize("café") == "cafe"`, 장부·문서 양방향, `t+U+0323 → t`.
- 오탐 방지 단언 유지: 짧은 값 독립 토큰 규칙(`..._short_value_rule_kept_after_normalization`, 새 `..._after_accent_folding`), 자릿수 순서·`[73]` 대 `17\u200b39`, base64 대소, 번역, 호모글리프. `test_confidential_ledger.py`의 호모글리프 단언은 그대로이고 메시지만 붙었다.
- 한글 복원: `test_live_p97_hangul_restored_after_nfkd` 4형태와 전체 코드포인트 참조 대조·멱등 시험이 있다.
- 정보: 짧은 값 길이를 정규화 전에 재므로 장부값 `"o\u0301ak"`(원문 4자)는 부분 문자열로 맞고 `"óak"`(3자)는 맞지 않는다. 시험이 이 동작을 고정했다. 실패 닫힘 오탐 방향이라 보안 영향 없다.
- 정보: `_CHAR_MAP`·`_IGNORABLE_EXTRA`가 실행 중인 `unicodedata` 판에 묶인다. docstring에 15.1.0으로 검증했다고 적었다.

## 4. F-8·F-10 (b856b55, 병합 d90852d)

### 4.1 F-8 해소 확인

`/tmp/gw-review25/probe_f8.py`(r18과 1bc492a 대조). r17 F-8 12형태(`sys.modules["importlib"]`, `getattr(sys.modules["builtins"], "exec")`, 클래스 속성·기본 인자·반환값·딕셔너리·리스트 eval, `__spec__.loader`, `logging.config.dictConfig`, `typing.get_type_hints`, `inspect.get_annotations(eval_str=True)`, `sys.meta_path` 파인더)와 `functools.partial(getattr, sys.modules["builtins"])`, `operator.attrgetter("exec")`, `().__class__.__base__.__subclasses__()` → BuiltinImporter가 모두 거부된다. r16 5형태도 계속 거부. F-7 해소 형태(`obj.eval()`, `getattr(re, "compile")`)는 계속 통과.

### 4.2 새로 허용된 14모듈

| 모듈·경로 | 판단 |
| --- | --- |
| `codecs.open` | 파일 쓰기. 이미 허용된 `open`과 같은 능력. 새 경로 아님 |
| `codecs.lookup`/`decode`의 인코딩 이름 | 검색 함수가 `encodings` 패키지 안에서만 찾는다. 현재 디렉터리 `helper_dyn.py`로 `codecs.lookup("helper_dyn")`·`"..helper_dyn"`·`"x.helper_dyn"` 모두 LookupError(nonet2 아래 실측) |
| `zipfile`·`tarfile` 추출 | 파일 쓰기만. 3.13 `tarfile` 기본 필터는 경고와 함께 fully_trusted라 경로 밖 쓰기가 가능하지만 프로세스 권한 안의 쓰기이고 `open`과 같은 능력. zip을 `sys.path`에 넣고 import하면 정적 import가 해석되지 않아 거부(`python module is not resolvable`). `zipimport`는 로더 모듈이라 거부 |
| `zipfile.PyZipFile.writepy` | py_compile로 바이트코드를 쓰지만 실행하지 않는다 |
| `atexit.register` | `atexit.register(eval, ...)`, `register(*[exec, ...])`는 값 위치 eval로 거부. 단 `f = len.__self__.exec` 뒤 `register(f, ...)`는 통과(F-12의 `__self__` 뿌리) |
| `ast` + `compile` | `compile`이 금지 내장이라 거부. `ast.literal_eval`·`ast.parse`는 통과(코드 실행 없음) |
| `configparser` 보간 | Basic·Extended 모두 문자열 치환뿐 |
| `mimetypes.init(files)` | 파일 읽기뿐 |
| `selectors`, `difflib`, `binascii`, `contextvars`, `tomllib`, `os.path`, `collections.abc` | 코드 실행·적재 경로 없음. `contextvars.copy_context().run(eval, ...)`은 거부 |

새 모듈 자체가 여는 동적 적재·코드 실행 경로는 찾지 못했다. 파일 쓰기는 기존 `open`과 같은 능력이며 경계는 프로세스 격리다.

### 4.3 F-12(낮음): 남은 우회 13형태

모두 `_extra_code_files`가 helper_dyn.py를 고정 집합에 넣지 않고 통과한다. `help`·`breakpoint`·`warnings` 셋은 nonet2 아래 실제로 helper_dyn을 import함을 확인했다.

| 형태 | r17 |
| --- | --- |
| `len.__self__.eval(...)`, `print.__self__.__import__(...)` (내장 함수의 `__self__`는 builtins 모듈) | 통과 |
| `getattr(len.__self__, "exec")` (수신자가 builtins 이름이 아니라 상수 검사 비적용) | 통과 |
| `operator.methodcaller("exec", src)(len.__self__)` | 통과 |
| `functools.reduce(getattr, ["exec"], len.__self__)` | 통과 |
| `inspect.getattr_static(len.__self__, "exec")` | 통과 |
| `(lambda: 0).__globals__["__builtins__"]["exec"]` | 통과 |
| `sys._getframe().f_builtins["exec"]` | 통과 |
| `help("helper_dyn")` (pydoc이 이름으로 import) | 통과 |
| `os.environ["PYTHONBREAKPOINT"] = "helper_dyn.make"; breakpoint()` | 통과 |
| `warnings._setoption("ignore::helper_dyn.W")`, `warnings._getcategory("helper_dyn.W")` | 통과 |
| `atexit.register(len.__self__.exec 별칭, src)` | 거부(atexit가 허용 목록 밖이었기 때문) |

정적 검사는 문서상 최선 노력이고 실제 경계는 프로세스 격리·신뢰 파일 검사·해시 고정이라 낮음이다. `subprocess`·`os.system`·`os.execv`·`sqlite3.load_extension`도 여전히 정적으로 막히지 않는다(r17과 같음). 권고(값싼 순):
1. `_ALLOWED_BUILTIN_CALLS`에서 `help`·`breakpoint`(서버 용도 없음, 그 밖에 `input`·`copyright`·`credits`·`license`·`exit`·`quit`도 후보) 제외.
2. 속성 이름 거부에 `__self__`·`__globals__`·`f_builtins`·`f_globals`·`_getframe`·`getattr_static`·`_setoption`·`_getcategory` 추가. `methodcaller` 인자도 `attrgetter`와 같은 문자열 검사.
3. 근본책: 서버 런처에서 PEP 578 감사 훅(`import`·`exec`·`compile` 이벤트)으로 고정 집합 밖 적재를 실행 시점에 거부. 정적 검사의 숨바꼭질을 끝낸다.

재현: `test_attacks24.py::test_e_remaining_dynamic_load_forms_are_rejected`(strict xfail 13).

### 4.4 F-13(정보): 실패 닫힘 오탐 확대

r17에서 통과하던 평범한 코드가 거부된다: `typing.get_type_hints(f)`(문자열 주석 없이도), `@functools.singledispatch`, `isinstance(x, typing.ForwardRef)`, 지역 클래스의 `.find_spec()`·`.import_module()` 메서드, `getattr(obj, "modules")`. 코드 주석(`external_mcp.py:124~143`)과 뒤집힌 시험 `test_local_method_named_import_module_is_rejected`로 의도가 기록돼 있고 실패 닫힘이라 정보다. 운영 문서에 거부 이름 목록을 적어 두면 등록 실패 진단이 쉬워진다.

### 4.5 deploy.md 149행

`해시 범위 무결성은 신뢰 파일 검사와 해시 고정이 지킨다. 정적 검사는 보조 수단으로 가능한 한 많이 거른다. 정적 검사 통과가 서버 코드의 안전을 보증하지 않는다.` r17 권고와 같다.

## 5. 변이 검증 (원자료)

변이 테스트는 돌리지 않았다. `run_mutants.py --check-applied`(읽기 전용)만 썼다.

| 확인 | 결과 |
| --- | --- |
| `/tmp/r13-verify/mut-r18-only.json` | 60행, id 중복 0, 명단 `mut-r18-ids.txt`와 일치. KILLED(live) 46, KILLED(full) 14. SURVIVED·ERROR(collect)·NOT_APPLIED 0 |
| 구성 | 새 40(N-F8a–v 22, N-F10a–f 6, N-F9a–l 12) + 재작성 9(N-F2i·k·l·m·p, N-F3a·b·h·i) + TF 11(TF-1·2·4–12, TF-3은 동등으로 제외 유지) = 60 |
| NULL | A·B 로그 모두 P0 25 passed, live 449 passed, full 1306 passed·29 xfailed(= not-mutation 1288 + mutation 18) |
| 스냅샷 | `/tmp/r18-snap`의 gateway·security·scripts가 7257f74 `git archive`와 `diff -r` 차이 0(55a3170→7257f74는 workflow 한 줄) |
| full 단계 KILLED | 14행 모두 full_rc 1, 꼬리 "k failed, 1306−k passed, 29 xfailed" 꼴의 정상 실행. 실패 시험 이름이 있다 |
| live 단계 KILLED | live_rc 1, 꼬리 "k failed, 449−k passed". 수집 오류 없음 |
| 재작성 9건 | 이전 정의와 diff: N-F2k·l은 인자 `builtins_names`→`scan` 서명 변경만. N-F2i·m·p, N-F3a·b·h·i는 같은 술어·범주·단계를 새 코드 모양에서 지운다(예: N-F3h NFKC→NFC가 NFKD→NFC로). 약화 없음 |
| 수정 줄 겨눔 | 새 40 중 35건의 `old`가 1bc492a..HEAD 추가 줄 안. 나머지 5건(N-F8k `__builtins__` 시드, N-F9i ASCII 빠른 경로, N-F9j·k·l casefold 지점)은 변경 없는 줄이지만 F-8·F-9 계약(5단계 중 casefold, base64 대소 유지)을 지키는 줄이다. TF 11건은 변경 없는 `_check_trusted_file`을 회귀 확인으로 재측정 |
| desc·q434 정정 | mutants_r14.py에 attacks 인용 0. q434-report.md 121행이 "q434 측정은 NULL_FAILED, 32건 측정은 통합자 4543a43 스냅샷, 결과 mut-r17-only.json"으로 정정됨 |
| 정보 | N-F9j·k는 live에서 죽어 desc 시험(단위 시험, full 단계)이 원자료에 나타나지 않는다. q437 보고서는 단일 시험 실패로 확인했다고 적었다. N-F8a live 실패 목록에 무관한 `test_p61_session_scope_survives_f5_lock_release`가 섞였다(부하 중 시간 의존 흔들림으로 보임, 본 게이트 두 번은 통과) |
| equivalent_mutants.json | 범위에서 변경 없음. N-E8c 1건, 재확인 조건(live.py·enforce.py 쪽)은 범위에 해당 없음. 문턱은 ci_mutants_sharded가 총수−동등 = 203으로 계산 |

## 6. 나머지 144건 상속 판단

| 묶음 | 건수 | 판단 |
| --- | --- | --- |
| 대상 파일이 범위에서 바뀌지 않음 | 127 | 상속 가능 |
| confidential_ledger.py, N-F3c·d·e·f·g·j | 6 | 상속 가능(근거). 대상 줄(`_build_char_map`의 삭제·Pd·Nd 분기, `_CHAR_MAP` 생성, `_pure_digits(_normalize(secret))`) 무변경. 죽이는 시험(U+200B·U+180E, U+2010·U+2011, 아랍-인도 숫자, 장부쪽 Nd)의 글자는 NFKD가 분해하지 않거나 같은 범주로 분해하므로 r17과 같은 경로로 글자 표에 닿는다 |
| external_mcp.py, N-F2a·c·f·g·j·n | 6 | 상속 가능(보조 근거). q437이 52bfa9d(r18 코드) 위 임시 사본에서 desc 시험이 실패함을 단일 시험으로 확인했다고 보고. N-F2c는 원래 죽이던 `importlib.import_module` 형태가 새 속성 이름 거부에 가려져 새 시험 `[importlib-read]`로 desc를 바꿨다. 가림이 실제로 생겼다는 뜻이므로 이 묶음은 공식 측정이 낫다 |
| external_mcp.py, N-F2b·d·e·h·o | 5 | 판단 근거 약함. d·e는 json·len 제거라 넓게 죽을 것이고 b(imp)·o(`__dict__`, 611행 단독 경로)는 경로 무변경. h(별표 import의 읽힌 최상위 수집)는 새 검사가 가릴 수 있는지 정적으로 단정하지 못했다 |

결론: 비차단. 엄격 기준(바뀐 대상 파일의 변이는 재측정)으로는 external_mcp.py 11건과 장부 6건, 합 17건을 `--only`로 재측정하기를 권한다(약 20분, 샤드 2). 최소한 N-F2c·h는 재측정 권고.

## 7. 빌더 배포 맞춤

`1bc492a..7257f74` 변경 파일 13개에 빌더·배포 맞춤 관련 변경이 없다(deploy.md는 149행 문구 1줄뿐). **이월.** r17에서 r18로 넘긴 항목이 이번 요청에도 빠졌으므로 r19 요청에 명시하기를 권한다.

## 8. 제안 회귀 시험 `security/live-regression/attacks/test_attacks24.py`

88건. r18에서 72 passed, strict xfail 16(F-11 3, F-12 13), xpass 0. 대조로 1bc492a에서 돌리면 F-9·F-8·F-10 기대 시험 43건이 실패하고(r18 수정의 효과), F-12 xfail 13건 중 12건은 r17에서도 xfail로 남는다(기존 틈). 나머지 1건(atexit)은 r17에서 atexit import 자체가 거부돼 XPASS(strict)로 실패한다. 실제 네트워크 0(autouse 가드), 서버 스크립트는 정적 검사에만 넘긴다. ci_attacks에 더하면 1302 수집 / 1286 passed / strict xfail 16.

## 9. main fast-forward와 권고

의견: 7257f74로 fast-forward 가능(origin/main 1bc492a가 조상). 권고(모두 비차단):
1. F-11: `_IGNORABLE_EXTRA`에 U+2065, U+FFF0–U+FFF8 추가와 시험.
2. F-12: `help`·`breakpoint` 허용 제외, `__self__`·`__globals__`·`f_builtins`·`_getframe`·`getattr_static`·`_setoption`·`_getcategory` 속성 거부, `methodcaller` 문자열 검사. 중기적으로 PEP 578 감사 훅.
3. 변이 17건(최소 N-F2c·h) `--only` 재측정.
4. attacks24 반영 뒤 attacks JSON·P23 재고정.
5. 빌더 배포 맞춤을 r19 요청에 명시.

## 10. 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더·개발총괄 파일 삭제·수정 0(읽기만). 작업은 `/tmp/gw-review25`(bare clone + worktree `wt`=7257f74, `wt-base`=1bc492a). pytest `-n` 최대 4(attacks24 대조만 `-n 4`), nonet2 격리, `env -i`. LLM 분류기 의존 판정 없음.
