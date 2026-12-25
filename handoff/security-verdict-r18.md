# 보안 판정 r18 (integration/r18 7257f74)

- 작성: Kakao_보안검증, 2026-12-03 02시대(KST)
- 대상: `7257f74413179d7135d6910cdf881dde43fe961f`(origin/main 1bc492a에서 fast-forward 가능, 10커밋·병합 3). P23 `fa369e6fdf929b65c42131f6533ad6136dbfeb4c` 일치.
- 이전 판정: `handoff/security-verdict-r17.md`(1bc492a, OK, 차단 0)
- 상세: `gateway/docs/reviews/review-r18.md`, 시험 ID `gateway/docs/reviews/review-r18-test-ids.txt`, 제안 회귀 시험 `security/live-regression/attacks/test_attacks24.py`

## 판정

**OK. 차단 0건.** F-9·F-10 해소, F-8 r17 12형태 모두 닫힘. 새 발견 F-11(낮음), F-12(낮음), F-13(정보). 모두 비차단 이월.

## 요약

| 항목 | 결과 |
| --- | --- |
| attacks23 | strict xfail 25건 마커만 삭제, 단언 변경 0, 25건 통과. 내 r17 산출물 바이트 동일 |
| F-9 | r17 형태 전부 맞음. CGJ·이체 선택자·태그·몽골 FVS·크메르·E0000대 미할당도 맞음. 한글 음절 복원, 오탐 방지 단언 유지, `..._mn_order_nfkc_composes_first` → `..._accent_folded_nfkd_first`로 뒤집힘. fold_ref.py와 결과 동일 |
| F-11 | Default_Ignorable 중 범주 Cn인 U+2065·U+FFF0–U+FFF8 삽입이 장부 대조를 피함(내 r17 fold_ref도 빠뜨림). 혼동자(키릴·그리스·ı)는 문서화된 범위 밖 |
| F-8 | r17 12형태 + `__subclasses__` 경로 거부 |
| F-10 | 14모듈 평범한 사용 통과. codecs.open·zipfile/tarfile 추출은 `open`과 같은 파일 쓰기, codecs 이름 검색은 encodings 패키지 안, atexit·contextvars에 eval 넘기기와 ast+compile은 거부, configparser·mimetypes·selectors는 코드 경로 없음 → 새 적재 경로 없음 |
| F-12 | 정적 검사 아래 우회 13형태: 내장 함수 `__self__`(= builtins 모듈) 경유 eval/exec/`__import__`, getattr·methodcaller·reduce·getattr_static, `__globals__["__builtins__"]`, `f_builtins`, `help("mod")`, `PYTHONBREAKPOINT`+`breakpoint()`, `warnings._setoption`·`_getcategory`. 12형태는 r17에도 있음. 최선 노력 기준 낮음 |
| F-13 | 실패 닫힘 오탐 확대(get_type_hints, singledispatch, ForwardRef, `.find_spec()`·`.import_module()` 메서드). 의도 기록됨 |
| deploy.md 149행 | r17 권고대로 "신뢰 파일 검사와 해시 고정" |
| 변이 60건 | 원자료 확인: 60 = 새 40 + 재작성 9 + TF 11, 모두 KILLED(live 46, full 14), NULL 1306 passed·29 xfailed, 스냅샷 = 7257f74 트리, ERROR(collect) 0, 재작성 약화 없음, 새 40 중 35건 수정 줄·5건 계약 줄 겨눔. desc attacks 인용 0, q434-report 정정 확인 |
| 상속 | 127건 가능(파일 무변경). 바뀐 파일 미측정 17건(N-F2 11, N-F3 6): N-F3 6건은 근거상 가능, N-F2 6건은 q437 단일 시험 근거, 5건 근거 약함 → 엄격 기준 `--only` 17건 재측정 권고(최소 N-F2c·h). equivalent_mutants.json 불변, 문턱 203 |
| 빌더 배포 맞춤 | 범위에 변경 없음 → **이월** |

## 재현 수치

- pytest not-mutation 1288 passed / 29 xfailed(기본 TMPDIR와 `/tmp`), mutation 표시 18 passed, 수집 1335
- web 48, sdk 75(56 + 19), deploy 34
- ci_attacks 1214/1214, strict xfail 0, xpass 0, check same, exit 0. attacks24를 더하면 1302 / 1286 passed / strict xfail 16
- repro 7×10/10, 감사 루트 10/10(r17과 같은 값)
- gitleaks: 기록 + baseline(32) 0, baseline 없이 32 = baseline, `1bc492a..HEAD` 0, 트리 0, 양성 대조 2/2 검출
- `git diff --check` 0(`1bc492a..HEAD`, `c7d398c..HEAD`), `--check-applied` 204/0, P23 일치, nonet2 격리

## main fast-forward

의견: 7257f74로 가능. 권고: F-11 보충 집합 추가, F-12 `help`·`breakpoint` 허용 제외와 `__self__`·`__globals__`·`f_builtins`·`_getframe`·`getattr_static`·`_setoption`·`_getcategory` 속성 거부(중기 PEP 578 감사 훅), 변이 17건 `--only` 재측정, attacks24 반영 뒤 attacks JSON·P23 재고정, 빌더 배포 맞춤을 r19 요청에 명시.

## 이월 항목

빌더 배포 맞춤(r17→r18→r19), F-11, F-12, F-13, 변이 17건 재측정.

## 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더·개발총괄 파일 삭제·수정 0. pytest `-n` 최대 4, nonet2 격리, `env -i`. LLM 분류기 의존 판정 없음.
