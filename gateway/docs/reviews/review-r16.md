# r16 보안감사 (integration/r16 c7d398c)

- 작성: Kakao_보안검증, 2026-12-02 18시대(KST). 요청: 개발총괄의 r16 보안감사(릴리스당 1회).
- 대상: `c7d398c0e5caff2f16076de032072960962af424`(7e4bde1에서 8커밋, 병합 2). P23 `gateway/` 트리 `94ab2deda7e32732cb46c5b5c229d9a4ffb5de3d`. 7e4bde1에서 fast-forward 가능.
- 구성: 837d267(r15b 문서), 2b2546a(F-2, 병합 e939012), ba012c7(F-3, 병합 faab736), 1a65fb0(F-4), 48f332d(attacks JSON), c7d398c(P23 고정).
- 이전 판정: `handoff/security-verdict-r15b.md`(7e4bde1, OK, 차단 0, F-4 중간 이월, F-2·F-3 낮음 이월).
- 인용 근거는 AgentDojo 2406.13352, CaMeL 2503.18813, FIDES 2505.23643, Cedar 2403.04651 네 편뿐이다. 이 문서는 그 논문들의 수치를 쓰지 않는다.

## 1. 판정

**OK. 차단 0건.** F-4 해소, F-2·F-3은 재현된 형태만 닫혔다. 새 발견은 F-5(낮음, F-2 남은 우회), F-6(낮음, F-3 남은 정규화 틈), F-7(정보, r16이 만든 거짓 양성)이다.

| 항목 | 결과 |
| --- | --- |
| F-4 수정 | 해소. 13개 경우 직접 실행(3절). 수정 전 7e4bde1에서는 6개 경우가 반대로 나온다 |
| F-2 수정 | 재현 3형태와 그 변형(getattr 별칭·이름 변수·대입, 값 전달, builtins 속성)은 거부. 같은 거부 목록 방식의 우회 17형태가 남는다(F-5) |
| F-3 수정 | casefold·U+200B·전각 숫자는 맞는다. 다른 서식 문자·결합 부호·전각 글자·다른 십진 숫자 10형태는 안 맞는다(F-6) |
| 변이 상속 | 충분(2절). 추가 `--only` 재측정은 필수가 아니다 |
| attacks20/21 | 마커만 삭제(attacks20 6줄, attacks21 D4 2개 마커 3줄). 단언 변경 0 |
| 기존 시험 약화 | 없음. 7e4bde1 이후 수정·삭제된 시험 파일 0, 제거된 ID 1(줄 번호 매개변수 이름 변경) |
| 내 산출물 | review-r15b.md·test-ids·판정서 r15b 바이트 동일. attacks21은 위 마커만 다름 |
| main fast-forward | 의견: c7d398c로 가능. 단서는 8절 |

## 2. 변이 상속 검증 (과제 1)

변이 테스트는 돌리지 않았다. `run_mutants.py --check-applied`(읽기 전용)만 썼다: 134/0.

| 확인 | 결과 |
| --- | --- |
| 변이 대상 파일(file ∪ also) | 20파일. b5868a6 대비 바뀐 파일은 `gateway/external_mcp.py`, `gateway/policy.py` 둘 |
| 바뀐 파일을 겨냥하거나 also로 묶인 변이 | 정확히 12건: M14(policy), TF-1·TF-2·TF-4~TF-12(external_mcp). only12 집합과 같다. 밖에 남는 것 0 |
| also 사용 변이 | M05ab·N-E6b·N-E2r7(live.py), M08ab·M17ab(live_plan.py), N-B1ab(live.py·mcp_server.py). 바뀐 파일 없음 |
| N-U61a~s | 19건 모두 ui 파일 대상, 파일 동일 |
| TF-3 부재 | 의도. `mutants_r14.py:100` 주석대로 S_ISDIR 조건 제거는 동치(r13 검토에서 생존·동치 판정). `_check_trusted_file`은 r16에서 바뀌지 않았다 |
| F-3 장부 파일 | `confidential_ledger.py`는 변이 대상이 아니다(approval_bundle·owner_keys·orchestrator도 아님) |
| 러너·정의 | run_mutants.py·mutants_r14.py·ci_mutants_sharded.py·ci_gate.sh 동일. equivalent_mutants.json은 r15b 줄 번호 갱신만 |
| only12 원자료 | `/tmp/r13-verify/mut-r16-only12.json` 12행, id 중복 0, `/tmp/r16-mut/mutants.json`과 `cmp` 동일. M14 KILLED(P0), TF 11건 KILLED(live), 각 행에 실패 시험 이름 있음 |
| only12 스냅샷·NULL | `/tmp/r16-mut/NULL`이 wt16(c7d398c)과 `diff -r` 차이 0(.git·캐시 제외). 로그 17:38:12~17:50:54(KST): NULL P0 25 passed, live 370 passed, full 1099 passed·29 xfailed. 로그에 src 커밋 줄은 없고, 스냅샷의 .git은 지워진 워크트리를 가리킨다. 그래서 내용 비교로 확인했다 |
| 상속 122건의 KILLED 근거 시험 | r15 원자료(`mut-r15-full.json`)의 실패 시험 286개가 c7d398c 수집(1128)에 모두 있다. 7e4bde1 이후 기존 시험 파일 수정 0(b5868a6 이후로는 r15b의 test_ci_mutants_sharded 1개, 이 파일은 근거 시험이 아니다) |
| 근거 시험이 바뀐 코드를 지나는가 | 프로파일러로 c7d398c 전체 시험 1128개를 돌려 `_reject_dynamic`·`declassification_reason`·장부 함수를 부르는 시험 108개를 찾았다. 근거 시험이 모두 여기에 드는 변이는 N-U61i(CSP 헤더 제거)·N-U61m(감사 화면 POST 허용) 둘이다. 단언은 응답 헤더와 HTTP 메서드라서 바뀐 함수의 결과와 독립이다. 일부만 드는 변이 10건(M03c·M03d·N-E7b·N-L61f·N-U61k·N-U61l·N-C4a·b·f·i)은 바뀐 코드를 지나지 않는 근거 시험이 따로 있다 |

판정: 상속은 충분하다. 확인용으로 더 재고 싶다면 `--only N-U61i,N-U61m`만 권한다(선택).

관찰(비차단): F-2·F-3·F-4 수정 코드 자체를 겨냥한 변이가 없다. TF-*는 `_check_trusted_file`, M14는 LOW→T2 줄이다. r17 변이 목록에 `_value_carries_loader` 제거, `_call_is_getattr_loader` 항상 False, `_normalize` 항등, `fold=False` 고정, `approval_public_key_hex`→`public_key_hex` 되돌림을 넣기를 제안한다. 지금은 attacks20/21/22와 새 시험 2파일이 이 경로를 막는다.

## 3. F-4 직접 실행

`KeyRegistry(demo_mode=False)` + `use_key_registry`로 `policy.declassification_reason`(`policy.py:166`)을 불렀다. 같은 스크립트를 7e4bde1에도 돌렸다.

| 경우 | c7d398c | 7e4bde1 |
| --- | --- | --- |
| 키 변경 없음, 원래 키 | ok | ok |
| 승인 키 교체, 옛 키 | bad_approval_signature | ok |
| 승인 키 교체, 새 키 | ok | bad |
| 승인 키 교체, 레코드 public 필드만 새 키 | bad | ok |
| 계획 키만 교체, 승인 키 | ok | bad |
| 계획 키만 교체, 새 계획 키 | bad | ok |
| 둘 다 교체, 새 승인 키 / 새 계획 키 / 원래 키 | ok / bad / bad | bad / ok / bad |
| 승인 키 폐기, 원래 키 | bad | ok |
| 승인 키 폐기, 데모 공개키 주장 | demo_key_rejected | ok |
| 등록 키 없음 / 데모 공개키 주장 | bad / demo_key_rejected | 같음 |

제품 전체 `rg`: 승인 서명을 계획 용도 키로 검증하는 곳은 남지 않았다. `approval_reason`은 키 변경 뒤 승인 키를 쓰고, 묶음은 `approval_public_key_hex`, 선언 해제는 이번 수정으로 같다. `intent.py:28`, `plan_ir.py:231`, `live.py:319`(봉투), `policy.py:45`(busy-free 규칙)는 계획 쪽 서명이다. `live.py:519`·`approval.py:72`·`cedar_runtime.py:150`·`policy.py:243`이 넘기는 계획 키는 `approval_reason` 안에서 키 변경 시 승인 키로 대체된다(r15b 확인).

## 4. F-2 검토와 F-5

수정: `external_mcp.py:94`(builtins 속성), `:364`(getattr 이름 상수·이름 변수), `:374`(이름·속성·getattr 호출), `:387`(호출 인자와 한 단계 컨테이너), `:485`(`_reject_dynamic`).

**F-5(낮음, 비차단). 거부 목록 밖의 동적 적재 17형태가 통과한다.** `_extra_code_files`가 예외 없이 끝나고 `helper_dyn.py`는 고정 집합 밖이다. 재현: `test_attacks22.py::test_e_remaining_dynamic_load_forms_are_rejected`(strict xfail 17).

- 첨자: `vars(importlib)["import_module"]`, `importlib.__dict__[...]`, `builtins.__dict__["__import__"]`, `vars(importlib).get(...)`
- 연산자·조립: `operator.attrgetter("import_module")`, `getattr(importlib, "import_" + "module")`, `functools.partial(getattr, importlib)`
- 던더: `importlib.import_module.__call__(...)`, `importlib.__getattribute__("import_module")`
- 바인딩: 클래스 속성, 기본 인자, 함수 반환값, 이름에 대입한 리스트, 딕셔너리 디스패치
- 다른 적재기: `pkgutil.resolve_name`, `pickle.loads`(GLOBAL), `code.InteractiveInterpreter().runsource`

정적 거부 목록은 닫히지 않는다. 권고: (a) 고정 집합 밖 import·exec·compile을 실행 시점에 막는 감사 훅(PEP 578 `sys.addaudithook`, 결정적)을 MCP 서버 기동 래퍼에 넣거나, (b) 속성 검사 대신 importlib·runpy·pkgutil·pickle·marshal·code·operator 모듈 import와 모듈 `__dict__`·`vars()` 사용 자체를 거부하는 허용 목록으로 바꾸거나, (c) 문서에서 B50 동적 적재 거부를 최선 노력으로 낮춘다. 영향: 신뢰 파일 검사와 해시 고정이 1차 방어이고, 이 검사는 고정 집합의 완전성을 보조한다. 공격자는 MCP 서버 소스를 쓸 수 있어야 한다. 그래서 낮음이다.

**F-7(정보, r16에서 생김).** 거짓 양성 2형태: 이름이 `eval`인 메서드 호출(`model.eval()`, DataFrame.eval)과 `getattr(re, "compile")`. 7e4bde1에서는 통과했다. 등록이 거부되는 쪽(실패 닫힘)이라 보안 문제는 아니다. 표준 라이브러리 79개 모듈 import는 두 판 모두 통과했다. site-packages는 r16 이전부터 통째로 거부된다. 권고: 속성 `exec/eval/__import__` 검사를 받는 쪽이 `builtins`·`__builtins__`일 때로 좁히고, getattr 이름 `compile`도 같은 조건을 둔다. 재현: `test_w_*` strict xfail 2, 대조군 1.

## 5. F-3 검토와 F-6

수정: `confidential_ledger.py:25~32`(`_normalize`: U+200B 제거, U+FF10–FF19→ASCII), `:112`(`_direct`, casefold), `:154`(`_matches`). 요청 설명의 "NFKC 정규화"와 달리 구현은 U+200B 한 글자와 전각 숫자 열 글자 표다(주석은 이 열 글자가 NFKC 결과와 같다고만 적는다).

**F-6(낮음, 비차단). 다음 10형태는 장부와 맞지 않는다.** 재현: `test_l_remaining_unicode_variants_match`(strict xfail 10).

- 서식 문자(Cf): U+200C, U+200D, U+2060, U+FEFF, U+00AD
- 결합 부호: U+0301 삽입
- 전각 라틴 글자(NFKC로 ASCII가 된다)
- U+2011 줄바꿈 없는 하이픈(NFKC로도 U+2010이 될 뿐 ASCII 하이픈이 아니다. 대시 부호 Pd를 `-`로 모으는 표가 필요하다)
- 다른 십진 숫자(Nd): 아라비아-인도 숫자, 수학 굵은 숫자

권고: 비교 전 NFKC, 범주 Cf 전부 제거, NFKD 뒤 Mn 제거, Pd를 `-`로 통일, Nd는 `unicodedata.digit`로 ASCII화. 키릴·그리스 동형 글자(UTS #39 skeleton)와 hex·역순·원자 분할은 문서상 범위 밖으로 명시하기를 권한다(이번에 hex·역순·분할도 안 맞음을 확인).

## 6. 재현 수치 (과제 3)

| 게이트 | 결과 |
| --- | --- |
| pytest not-mutation | 1081 passed / 29 xfailed(기본 TMPDIR와 `/tmp` 둘 다), mutation 표시 18 passed |
| 부속 | web 48, sdk 75(56 + 19), deploy 34 |
| ci_attacks `--check --keep` | 수집 1137, 1137 passed, strict xfail 0, failed 0, check same, exit 0. 재실행 1137 passed |
| ci_attacks + 제안 attacks22(감사 사본) | 수집 1178, 1149 passed, strict xfail 29, xpass 0, failed 0(check different는 JSON 재생성 전이라 예상대로) |
| repro / 감사 루트 | 7×10/10, 10/10. 두 로그 모두 r15b 값과 동일 |
| gitleaks(`-c gateway/.gitleaks.toml --redact`) | 기록 + baseline 0, baseline 없이 32(= baseline), `7e4bde1..HEAD`·`b5868a6..HEAD`·`52ebd3c..HEAD` 0, 트리 0, attacks22 0, 양성 대조 1 |
| `git diff --check 7e4bde1..HEAD` | 0 |
| P23 | `git ls-tree HEAD -- gateway` = 94ab2de, 48f332d의 gateway 트리와 같다(고정 커밋은 workflow 한 줄만 바꿈) |
| `--check-applied` | 134/0 |
| 네트워크 | nonet2 차단 기록 파일 없음. 실제 네트워크 시도 0건 |

## 7. 제안 회귀 시험

`security/live-regression/attacks/test_attacks22.py` 41개: 기대 동작 12(F-2 수정 9형태, 일반 서버 코드, F-3 수정, F-4 13경우 행렬), strict xfail 29(F-5 17, F-7 2, F-6 10). 단독 12 passed / 29 xfailed, `--runxfail`로 29개 모두 AssertionError 실패(의도한 지점). 7e4bde1에서는 기대 동작 12개 중 10개가 실패하고 F-7 2개가 XPASS(strict)로 실패해 수정 전후를 가른다. 시험 ID는 `review-r16-test-ids.txt`.

## 8. main fast-forward 의견

c7d398c로 fast-forward해도 된다. 차단 0. 단서:
1. F-5는 같은 부류 우회가 계속 나오므로 r17에서 방식(감사 훅·허용 목록·최선 노력 명시) 중 하나를 정한다.
2. F-6은 NFKC + Cf·Mn 제거 + Pd 통일 + Nd 숫자화로 닫는다. "NFKC 정규화"라는 설명과 구현을 맞춘다.
3. F-7 거짓 양성을 줄이고, attacks22를 넣은 뒤 attacks JSON과 P23을 다시 고정한다.
4. 개발 저장소 `/tmp/r14`의 로컬 main은 52ebd3c를 가리킨다. 브리프의 main 7e4bde1과 다르지만 두 경우 모두 c7d398c의 조상이다.

## 9. 격리

- 작업 사본 `/tmp/gw-review23`(bare 클론, 워크트리 wt16=c7d398c, wt16x=감사용 사본). 개발 쪽 `/tmp/r14`, `/tmp/r16-mut`, `/tmp/r13-verify/*`는 읽기만 했다.
- `env -i` + LD_PRELOAD nonet2(pytest)·nonet(ci_attacks), HOME `/tmp/h23`·`/tmp/h23b`. `unshare -n` 없음, pytest `-n` 없음. LLM 분류기에 기대는 판정 없음.
- 금지 경로(secrets 폴더, old-git.tar)는 열지 않았다. 기존 `/tmp` 작업 폴더는 지우거나 고치지 않았다. commit·push·merge·원격 쓰기·외부 발신 0.
