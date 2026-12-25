# r19 보안감사 (integration/r19 39e6118)

- 작성: Kakao_보안검증, 2026-12-03 05시대(KST). 요청: 개발총괄의 r19 보안감사. 빌더 배포 맞춤은 범위에 변경이 없어 이월(7절).
- 대상: `39e611832c5579d02549d7c1ef39a91913f519fc`(7257f74에서 10커밋, 병합 3). P23 `gateway/` 트리 `f513b780d56ae68a3fc614d3e79522c48f422567` 일치. origin/main 7257f74에서 fast-forward 가능.
- 구성: 2c4a069(r18 판정서·review·attacks24), 280a667·1655749(attacks JSON), 8a95903(F-11, 병합 b39f53e), 4fcfdec(F-12·F-13 문서, 병합 8c84f6f), 0855235(변이 27건·old 갱신 2건, 병합 93cbaf7), 39e6118(P23 고정).
- 이전 판정: `handoff/security-verdict-r18.md`(7257f74, OK, 차단 0, F-11·F-12 낮음, F-13 정보).
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK. 차단 0건.** F-11 해소(Default_Ignorable 전수 0). F-12는 r18 13형태가 모두 막혔다. F-13 문서 기록은 적절하나 한 구절이 실제보다 넓다(정보). 새 발견은 F-14(낮음, 정적 검사 아래 남은 우회 12형태, 모두 r18에도 있던 것)와 F-15(정보, 변이 러너가 ERROR 시험 이름을 남기지 않음)다.

| 항목 | 결과 |
| --- | --- |
| 2c4a069 | review-r18.md·test-ids·판정서가 내 산출물과 바이트 동일. attacks24는 2c4a069에서 바이트 동일, HEAD에서는 xfail 마커 2개(5줄)만 삭제 |
| attacks24 | strict xfail 16건의 마커만 삭제. 단언·본문 변경 0. 16건 통과 |
| F-11 | 전수 프로브 생존 0, 장부 삽입 회피 0(3절) |
| F-12 | r18 13형태 + `sys.__breakpointhook__`·`reduce(getattr, ["__self__", ...])` 거부. 새 우회 12형태(F-14) |
| F-13 | deploy.md 149행에 실패 닫힘 이름 목록 기록. `.modules` 서술만 실제보다 넓음(4.4절) |
| 변이 57건 | 원자료로 확인: 57 = 새 27 + r18 권고 17 + old 갱신 2 + TF 11, 모두 KILLED, NULL 정상, 스냅샷 = 39e6118 트리, old 갱신 약화 없음(5절) |
| 나머지 174건 상속 | 127건 가능(파일 무변경). 바뀐 파일의 미측정 47건도 근거상 가능(6절) |
| main fast-forward | 의견: 39e6118로 가능 |

## 2. 게이트 재현

같은 규칙: `env -i`, nonet2 LD_PRELOAD(루프백·AF_UNIX만), 짧은 basetemp·HOME(/tmp/h26), `-n` 최대 4(본 게이트는 `-n` 없음). 첫 실행은 내 작업 사본에 HOME 디렉터리를 만들지 않아 외부 MCP 픽스처가 실패했다(14 failed, 28 errors, 환경 원인). 디렉터리를 만든 뒤 처음부터 다시 돌린 결과만 적는다.

| 게이트 | 개발총괄 주장 | 재현 |
| --- | --- | --- |
| pytest not-mutation | 1367 passed, 29 xfailed (두 TMPDIR) | 기본 TMPDIR 1367/29, `GW_TMPDIR=/tmp` 1367/29. mutation 표시 18 passed. 수집 1414 |
| web | 48 | 48 |
| sdk | 75 | 56 + conformance 19 = 75. deploy 34 |
| ci_attacks | 1302/1302, strict xfail 0 | collected 1302, passed 1302, xfail_strict 0, xpass 0, `check same`, exit 0. 재실행 1302 passed(172.83s), exit 0 |
| repro | 7×10 | W1·W2·W3·S1·S2·S3·X1 모두 10/10, exit 0. 해시 표가 r18(/tmp/gw-review25/logs/repro.log)과 바이트 동일 |
| roots | 10/10 | S1–S3 각 1 distinct/10회, LIVE default·endorse·pay-ext·split 각 10회 동일 root, exit 0. r18 값과 동일 |
| gitleaks | 0, baseline 32 | 전체 기록 + baseline 0, baseline 없이 32(= baseline 32), `7257f74..HEAD` 0, 트리 0, 양성 대조 2/2 검출 |
| diff --check | 통과 | `7257f74..HEAD` 0, `c7d398c..HEAD` 0 |
| check-applied | 231/0 | `CHECK total=231 not_applied=0` |
| P23 | f513b780 | `git ls-tree 39e6118 gateway` = f513b780…, workflow 20행 일치 |

## 3. F-11 (8a95903, 병합 b39f53e)

구현: `_IGNORABLE_EXTRA`의 후보에 U+2065와 U+FFF0–U+FFF8을 더하고 범주 Cf·Mn·Me가 아닌 칸만 남긴다. 오탐 영향 없음(미할당 칸).

전수 프로브(`/tmp/gw-review26/probe_f11.py`):

- 기준 표: 이 파이썬(3.13.5)의 `unicodedata`는 15.1.0이고 DerivedCoreProperties를 노출하지 않는다. 상자에 txt 사본도 없다. 대신 perl 5.40 unicore(Unicode 15.0)의 `\p{Default_Ignorable_Code_Point}`로 U+0000–U+10FFFF를 훑어 17구간 4,174자를 얻었다. 시험의 하드코딩 구간 `_DEFAULT_IGNORABLE_RANGES`와 정확히 같다. 15.0→15.1 사이 Default_Ignorable 변경은 없다(두 표 일치로도 확인).
- 결과: 4,174자 모두 `_normalize("a"+c+"b") == "ab"`. 비밀값 중간 삽입 4,174자 모두 장부와 맞음. 생존 0.
- 범위 밖 확인: U+2800(So), U+3000·U+00A0·U+200A(Zs), U+1D159(So), U+FFFC(So)는 Default_Ignorable이 아니고 대조되지 않는다. 구분자·보이는 기호 삽입과 같은 범위 밖이다. 반대로 U+FFF9·U+FFFB·U+13430·U+0600·U+110BD 같은 Default_Ignorable 아닌 Cf도 범주로 빠진다.
- 한글·오탐: 자모 사이 U+FFF0 삽입 뒤 음절 복원, `[73]` 대 `17\u200b39`, 번역, 짧은 값 규칙 유지.

미래 판 취약성(의견):

- 큰 소리로 깨지는 쪽(좋음): `test_live_p97_unassigned_default_ignorable_insertion_matches`가 `category == "Cn"`을 단언하고, `..._without_duplicates`가 `set(_DI_UNASSIGNED_F11) <= _IGNORABLE_EXTRA`를 단언한다. 새 판에서 그 칸이 Cf로 할당되면 정규화는 범주로 계속 빼지만 이 두 단언은 실패한다. 동작은 안전하고 시험만 깨지므로 판 올림 때 손볼 지점이 드러난다.
- 조용히 놓치는 쪽(약점): `_DEFAULT_IGNORABLE_RANGES`가 15.1 구간을 하드코딩하므로 새 판이 Default_Ignorable 구간을 늘리면 `test_live_p97_no_default_ignorable_survives_normalization`은 계속 통과하면서 새 칸을 보지 않는다. 또 새 칸이 Lo 같은 범주로 할당되면 정규화도 빼지 않는다.
- 권고: 시험 머리에 `assert unicodedata.unidata_version == "15.1.0"`(또는 판이 다르면 실패하는 별도 시험)을 두어 판이 바뀌면 구간 재생성을 강제한다. CI는 python 3.13(15.1.0)으로 고정돼 있어 지금은 영향 없다.

## 4. F-12·F-13 (4fcfdec, 병합 8c84f6f)

### 4.1 r18 형태

`/tmp/gw-review26/probe_f12.py`(r19와 7257f74 대조). r18 F-12 13형태가 모두 `dynamic code load is rejected`다. 추가로 `functools.reduce(getattr, ["__self__", "exec"], len)`, `sys.__breakpointhook__`도 거부된다. 새로 거부된 이름: `__self__`·`__globals__`·`f_builtins`·`f_globals`·`_getframe`·`getattr_static`·`_setoption`·`_getcategory`·`breakpointhook`·`__breakpointhook__`(속성·getattr·attrgetter·methodcaller 상수·from-import), 내장 `help`·`breakpoint`.

### 4.2 요청된 경로 점검

| 경로 | r19 |
| --- | --- |
| `__builtins__` 직접 이름 | 거부 |
| `vars()`·`globals()`·`locals()` | 거부(금지 내장). `dir`은 이름 문자열만 주므로 단독으로는 무해, 아래 dir 훑기와 결합하면 F-14 |
| `object.__getattribute__`, `super().__getattribute__` | 거부(`__getattribute__` 속성) |
| `__class__.__mro__`·`__subclasses__()` 체인 | 체인 자체는 통과. BuiltinImporter.load_module은 거부되나 SourceFileLoader.get_code + types.FunctionType은 통과(F-14) |
| `__func__`·`__closure__`·`gi_frame`·`cr_frame`·`f_back` | 통과. 단 그 자체로 builtins·로더에 닿지 않는다. 닿으려면 `f_builtins`/`f_globals`(거부) 또는 `f_locals`(통과, F-14)가 필요 |
| `tb_frame.f_locals["__builtins__"]` | 통과(F-14). 진입 스크립트가 `__main__`이면 모듈 프레임의 `f_locals`가 전역이고 `__builtins__`가 builtins 모듈이다 |
| 문자열 조립(연결·join·format·f-string·chr)으로 만든 속성 이름 | 통과(F-14). getattr·attrgetter·methodcaller 검사는 상수와 상수에 묶인 이름만 본다 |
| `type.__call__` | 통과, 무해 |
| `__reduce_ex__`·`copyreg`·`pickle`·`marshal`·`shelve` | copyreg·pickle·marshal·shelve는 허용 목록 밖이라 거부. 내장 함수의 `__reduce_ex__`는 이름 문자열을 줄 뿐 |
| `sys.modules`, `getattr(sys, "mod"+"ules")` | 둘 다 거부(sys 수신자의 `modules` 속성 읽기와 getattr 문자열 닫기) |
| `codecs.register` | 통과, 호출 객체 등록뿐. 이름 검색은 encodings 패키지 안(r18 실측) |
| importlib.resources, pkgutil, runpy, ctypes, code, codeop, timeit, pdb, cProfile, profile, trace, pydoc, zipimport, imp, site, sysconfig, dis, linecache, tokenize | 모두 허용 목록 밖, 읽으면 거부. inspect만 허용 |
| `sqlite3` `create_function` | 호출 객체를 넘길 뿐. 금지 내장을 넘기면 값 위치로 거부 |
| `f.__code__ = f.__code__.replace(co_code=파일 바이트)` | 통과(r17부터). 바이트코드를 직접 짜야 하는 고비용 경로라 별도 항목으로 적지 않는다 |

### 4.3 F-14(낮음): 남은 우회 12형태

아래는 모두 `_extra_code_files`가 helper_dyn.py를 고정 집합에 넣지 않고 통과하며, nonet2 아래 실제 실행에서 helper_dyn 코드를 실행함을 확인했다(무해한 표지 출력). 12형태 모두 7257f74에서도 통과한다(회귀 아님).

| 형태 | 뿌리 |
| --- | --- |
| `getattr(len, "__se" + "lf__")`, `"".join([...])`, `"__{}__".format("self")`, `map(chr, ...)` | 상수가 아닌 이름 인자 |
| `[getattr(len, n) for n in dir(len) if n.endswith("elf__")]` | dir 훑기 |
| `dict(inspect.getmembers(len))["__self__"].exec(...)` | 이름 문자열로 속성을 주는 허용 API |
| `string.Formatter().get_field("0.__self__.exec", [len], {})[0](...)` | 점 경로 문자열로 getattr하는 허용 API |
| `operator.attrgetter("__se" + "lf__.exec")`, `operator.methodcaller("ex" + "ec", ...)` | 상수가 아닌 문자열 |
| `e.__traceback__.tb_frame.f_locals["__builtins__"].exec(...)` | `f_locals` |
| `object.__subclasses__()` → SourceFileLoader(...).get_code() → `types.FunctionType(code, {})()` | 로더 클래스의 컴파일 메서드와 함수 생성자 |
| `warnings._processoptions(["ignore::helper_dyn.W"])` | `_setoption`의 내부 호출자 |

판단: 정적 검사는 문서상 최선 노력이고 해시 범위 무결성은 신뢰 파일 검사·해시 고정, 실제 경계는 프로세스 격리이므로 낮음. 세 라운드(F-5→F-8→F-12→F-14) 동안 이름 거부를 늘릴 때마다 같은 수의 새 형태가 나왔다. 이름 목록으로는 닫히지 않는다는 근거로 본다. 권고:
1. 이번에 값싸게 닫을 수 있는 것: getattr·attrgetter·methodcaller의 이름 인자가 상수가 아니면 거부(실패 닫힘, 서버 코드의 동적 getattr 오탐이 늘어남), `getmembers`·`getmembers_static`·`get_field`·`f_locals`·`__subclasses__`·`get_code`·`source_to_code`·`_processoptions` 이름 거부.
2. 근본책(r18부터 권고): 서버 런처에서 PEP 578 감사 훅으로 `import`·`exec`·`compile` 이벤트의 고정 집합 밖 대상을 실행 시점에 거부. 이름 숨바꼭질이 끝난다.
3. 정적 검사 확대를 멈추고 문서(deploy.md)에 "알려진 우회가 있다"고 명시하는 선택도 정당하다. 경계가 프로세스 격리라는 서술과 맞다.

재현: `test_attacks25.py::test_e_remaining_dynamic_load_forms_are_rejected`(strict xfail 12).

### 4.4 F-13 문서(deploy.md 149행)

실패 닫힘이라 평범한 코드도 거부할 수 있다는 서술, 이름 목록, 우회 방법(다른 형태 또는 별도 프로세스) 안내는 적절하다. 실측과 대조:

- 맞음: `getattr(obj, "modules")` 거부, 지역 `.find_spec()` 거부, 지역 `.help()` 메서드 통과(문서가 "내장 help"로 한정), `dictConfig`·`_evaluate` 지역 이름도 거부.
- 넓음(정보): "속성 이름 `modules`(`getattr(obj, "modules")` 포함)"는 모든 `.modules` 읽기를 거부하는 것처럼 읽히지만, 속성 읽기는 `sys`와 그 별칭 수신자만 거부한다(`C.modules`는 통과). "sys 모듈의 `modules` 속성, 그리고 모든 수신자의 `getattr(obj, "modules")`"로 고치기를 권한다.
- 빠짐(정보): `dictConfig`·`fileConfig`·`_eval_type`·`_evaluate`, `eval_str`가 `False` 상수가 아닌 `inspect.get_annotations`/`signature`, `logging.config` import, `__getattribute__`·`__dict__`·`__builtins__` 속성이 목록에 없다. 목록이 전부가 아니면 "주요 이름"이라고 적거나 `external_mcp.py` 주석을 가리키기를 권한다.

## 5. 변이 검증 (원자료)

변이 테스트는 돌리지 않았다. `run_mutants.py --check-applied`(읽기 전용)만 썼다.

| 확인 | 결과 |
| --- | --- |
| `/tmp/r13-verify/mut-r19-only.json` | 57행, id 중복 0, 명단 `mut-r19-ids.txt`와 일치. KILLED(live) 45, KILLED(full) 12. SURVIVED·ERROR(collect)·NOT_APPLIED 0 |
| 구성 | 새 27(N-F12a–v 22, N-F11a–e 5) + r18 권고 17(N-F2a·b·c·d·e·f·g·h·j·n·o, N-F3c·d·e·f·g·j) + old 갱신 2(N-F8t, N-F9g) + TF 11 = 57. r18이 권한 17건이 모두 들어 있다 |
| NULL | A·B 로그 모두 P0 25 passed, live 501 passed, full 1385 passed·29 xfailed(= not-mutation 1367 + mutation 18) |
| 스냅샷 | `/tmp/r19-snap`의 gateway·security·scripts가 39e6118 `git archive`와 `diff -r` 차이 0 |
| N-F2c | KILLED(live), 7 failed / 494 passed. desc 시험 `[importlib-read]`와 함께 from-import·별표·별칭·map 시험 6개가 실패. 가림 없음 |
| N-F2h | KILLED(live), 1 failed / 500 passed. `test_star_import_import_module_is_rejected` 단독 실패. 정상 판정. r18에서 걱정한 새 검사에 의한 가림은 실제로 없었다 |
| N-F2d | live 꼬리 "4 failed, 469 passed, 28 errors". 수집 501개가 모두 돌았고(4+469+28) 오류는 json을 허용 목록에서 뺀 탓에 MCP 픽스처 등록이 setup에서 거부된 것(r17과 같은 꼴). 실패 4건 기반 KILLED(live), ERROR(collect) 아님 |
| full 단계 KILLED | 12행 모두 full_rc 1, 꼬리 "k failed, …, 29 xfailed" 꼴의 정상 실행 |
| old 갱신 2건 | N-F8t: 이전은 operator from-import 순회를 `if True: continue`로 건너뛰어 attrgetter 시드를 비움, 지금은 리팩터된 `_attrgetter_seed`가 `set()`을 반환. 같은 효과이고 methodcaller·reduce 시드는 건드리지 않음. N-F9g: 보충 범위를 빼고 채움 글자만 남기는 같은 변이를 새 후보 식(U+2065·FFF0–FFF8 포함)에 맞춘 것. 약화 없음 |
| 수정 줄 겨눔 | 새 27 중 24건과 old 갱신 2건이 7257f74..HEAD 추가 줄 안. N-F12t·u(getattr·attrgetter 문자열 검사에서 `__self__` 제외)와 N-F11e(보충 집합 범주 필터 뒤집기)는 변경 없는 줄이지만 F-12·F-11 계약을 지키는 줄이다 |
| desc | 모든 desc가 gateway 시험을 인용, attacks 인용 0 |
| F-15(정보) | N-F9g full 꼬리가 "13 failed, 1369 passed, 29 xfailed, **3 errors**"인데 `full_failed`에는 13개만 있다. `run_mutants.py:361`이 `-rf`로 돌려 ERROR 줄이 출력되지 않으므로 `^ERROR` 정규식이 잡지 못한다. 판정은 실패 13건(모두 F-11 관련 시험) 기반이라 유효하지만 3개 오류의 정체가 기록되지 않는다. `-rfE`로 바꾸기를 권한다 |
| equivalent_mutants.json | 범위에서 변경 없음(N-E8c 1건). 문턱은 총수−동등 = 230 |

## 6. 나머지 174건 상속 판단

| 묶음 | 건수 | 판단 |
| --- | --- | --- |
| 대상 파일이 범위에서 바뀌지 않음 | 127 | 상속 가능 |
| confidential_ledger.py, N-F3a·b·h·i, N-F9a–f·h–l | 15 | 상속 가능. F-11 변경은 `_IGNORABLE_EXTRA` 후보 식에 칸을 더한 것뿐이고 이 변이들의 대상 줄(범주 집합, NFKD·NFC, 채움 글자, 빠른 경로, casefold, base64)과 죽이는 시험은 그대로다 |
| external_mcp.py, N-F2i·k·l·m·p, N-F8a–s·u·v, N-F10a–f | 32 | 상속 가능(근거). r18 측정에서 이들을 죽인 시험 스크립트(`_UNLISTED_*`, `_F8_VALUE_LOADS`, single-branch, F-10 표)에는 F-12가 새로 거부하는 이름(`__self__`·`__globals__`·`f_builtins`·`f_globals`·`_getframe`·`getattr_static`·`_setoption`·`_getcategory`·`help(`·`breakpoint`)과 methodcaller·reduce가 하나도 없다(검색 0). 새 검사가 다른 경로로 같은 스크립트를 거부해 변이를 가릴 수 없다. check-applied로 old 문자열도 모두 적용된다 |

결론: 상속 가능. 엄격 기준(바뀐 파일의 변이는 재측정)을 고집하면 47건 `--only`(약 35분, 샤드 2)이지만, r18의 17건과 달리 가림 가능성이 구조적으로 없어서 필수로 보지 않는다.

## 7. 빌더 배포 맞춤

`7257f74..39e6118` 변경 파일 12개에 빌더·배포 맞춤 변경이 없다(deploy.md는 149행 문구 1줄). **이월**(r17→r18→r19). `handoff/r19-progress.md`도 "12/4 가이드를 읽은 뒤 개발총괄이 범위에 넣는다"고 적었다.

의견: 컨테스트 마감(12/11 15:00 KST) 전에 반드시 감사해야 한다. 근거: (1) plan.md상 빌더 배포와 운영 엔드포인트가 필수 제출물이고 심사위원이 그 주소로 직접 실행한다. (2) 제출한 에이전트는 결과 발표(12/21)까지 수정할 수 없어 마감 뒤 보안 수정이 막힌다. (3) 이 감사들이 보아 온 경계(프로세스 격리, 루프백 바인딩, 환경 변수, 승인 키)가 빌더 컨테이너에서는 달라진다. 이미 알려진 대목으로 `deploy/Dockerfile`의 `0.0.0.0:8765` 리스너, 빌더 전용 환경 변수·헬스체크 사전 점검(q388, q412)이 있다. 일정 제안: 12/4 가이드 반영 → 늦어도 12/8~12/9에 빌더 배포 전용 감사 1회(배포 설정, 노출 리스너·인증, 비밀 주입 방식, 외부 MCP 실행 경계, 데모·심사 모드 상태 변경 여부) → 12/10 수정·재확인 여유.

## 8. 제안 회귀 시험 `security/live-regression/attacks/test_attacks25.py`

72건. r19에서 60 passed, strict xfail 12(F-14), xpass 0. 대조로 7257f74에서 돌리면 F-11·F-12 기대 시험 28건이 실패하고(r19 수정의 효과), F-14 xfail 12건은 7257f74에서도 xfail로 남는다(기존 틈). Default_Ignorable 전 구간 삽입 시험(17구간)을 포함한다. 실제 네트워크 0(autouse 가드), 서버 스크립트는 정적 검사에만 넘긴다. ci_attacks에 더하면 1374 수집 / 1362 passed / strict xfail 12.

## 9. 권고 (모두 비차단)

1. 빌더 배포 맞춤 감사를 12/11 마감 전(늦어도 12/9)에 범위에 넣기.
2. F-14: 상수가 아닌 getattr·attrgetter·methodcaller 이름 거부와 `getmembers`·`get_field`·`f_locals`·`__subclasses__`·`get_code`·`source_to_code`·`_processoptions` 이름 거부, 또는 PEP 578 감사 훅, 또는 deploy.md에 알려진 우회 명시 후 정적 검사 확대 중단.
3. F-11 시험에 `unidata_version` 고정 단언.
4. deploy.md 149행 `modules` 서술 좁히기와 목록 범위 명시.
5. F-15: `run_mutants.py` `-rf` → `-rfE`.
6. attacks25 반영 뒤 attacks JSON·P23 재고정.

## 10. 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더·개발총괄 파일 삭제·수정 0(읽기만). 작업은 `/tmp/gw-review26`(bare clone + worktree `wt`=39e6118, `wt-base`=7257f74). 첫 게이트 실행을 멈출 때 내가 띄운 프로세스(pipeline.sh·ci_attacks·roots.sh, cwd로 소유 확인)만 종료했다. pytest `-n` 최대 4, nonet2 격리, `env -i`. LLM 분류기 의존 판정 없음.
