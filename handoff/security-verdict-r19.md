# 보안 판정 r19 (integration/r19 39e6118)

- 작성: Kakao_보안검증, 2026-12-03 05시대(KST)
- 대상: `39e611832c5579d02549d7c1ef39a91913f519fc`(origin/main 7257f74에서 fast-forward 가능, 10커밋·병합 3). P23 `f513b780d56ae68a3fc614d3e79522c48f422567` 일치.
- 이전 판정: `handoff/security-verdict-r18.md`(7257f74, OK, 차단 0)
- 상세: `gateway/docs/reviews/review-r19.md`, 시험 ID `gateway/docs/reviews/review-r19-test-ids.txt`, 제안 회귀 시험 `security/live-regression/attacks/test_attacks25.py`

## 판정

**OK. 차단 0건.** F-11 해소, F-12의 r18 13형태가 모두 막힘, F-13 문서 기록 적절. 새 발견은 F-14(낮음), F-15(정보)와 F-13 문구 정보 2건. 모두 비차단 이월.

## 요약

| 항목 | 결과 |
| --- | --- |
| 2c4a069 | r18 판정서·review·test-ids가 내 산출물과 바이트 동일. attacks24는 2c4a069에서 바이트 동일 |
| attacks24 | HEAD에서 strict xfail 16건의 마커만 삭제(2개 표식, 5줄). 단언·본문 변경 0. 16건 통과 |
| F-11 | perl unicore(15.0) `\p{Default_Ignorable_Code_Point}` 전수 17구간 4,174자 = 시험 하드코딩 구간. 정규화 생존 0, 비밀값 삽입 장부 회피 0. 한글 복원·오탐 방지 유지. 미래 판 취약성: Cn·부분집합 단언은 크게 깨지나(좋음) 하드코딩 구간은 새 DI 칸을 조용히 놓침 → `unidata_version == "15.1.0"` 단언 권고 |
| F-12 | r18 13형태 + `reduce(getattr, ["__self__", ...])`·`sys.__breakpointhook__` 거부. `__builtins__`·`vars`/`globals`/`locals`·`__getattribute__`·`super`·sys.modules·importlib.resources·pkgutil·runpy·ctypes·code/codeop·timeit·pdb/cProfile/profile/trace·codecs 등록·copyreg/pickle은 거부 또는 허용 목록 밖 |
| F-14(낮음, 신규) | 정적 검사 아래 남은 우회 12형태: 상수가 아닌 getattr/attrgetter/methodcaller 이름(문자열 조립 4종·dir 훑기), `inspect.getmembers`, `string.Formatter().get_field`, `tb_frame.f_locals["__builtins__"]`, `__subclasses__`→SourceFileLoader.get_code+FunctionType, `warnings._processoptions`. nonet2 아래 실제 실행 확인(무해한 표지). 12형태 모두 7257f74에도 있음(회귀 아님). 최선 노력 기준 낮음 |
| F-13 | deploy.md 149행 서술 적절. 정보: `modules` 서술이 실제보다 넓음(속성 읽기는 sys 수신자만 거부), 목록이 전부가 아님 |
| F-15(정보, 신규) | `run_mutants.py:361` `-rf` 탓에 ERROR 시험 이름이 기록되지 않음(N-F9g full "3 errors"). 판정은 실패 13건 기반이라 유효. `-rfE` 권고 |
| JSON 1655749 | attacks JSON 갱신, ci_attacks `check same` |
| 변이 57건 | 원자료 확인: 57 = 새 27(N-F12 22, N-F11 5) + r18 권고 17 전부 + old 갱신 2(N-F8t·N-F9g, 약화 없음) + TF 11. KILLED live 45·full 12, SURVIVED·ERROR(collect)·NOT_APPLIED 0. N-F2c 7 failed·N-F2h 1 failed 정상 판정(가림 없음). NULL 정상, 스냅샷 = 39e6118 트리, desc attacks 인용 0. check-applied 231/0 |
| 상속 | 나머지 174건 모두 상속 가능: 127건 파일 무변경, 바뀐 파일 47건(외부 MCP 32, 장부 15)은 새 검사가 죽이는 시험 스크립트를 가릴 수 없음(새 거부 이름 검색 0). 47건 재측정은 선택. equivalent_mutants.json 불변(N-E8c), 문턱 230 |
| 빌더 배포 맞춤 | 범위에 변경 없음 → **이월**(r17→r18→r19). 마감 전 감사 필수 |

## 재현 수치

- pytest not-mutation 1367 passed / 29 xfailed(기본 TMPDIR와 `/tmp`), mutation 표시 18 passed, 수집 1414
- web 48, sdk 75(56 + conformance 19), deploy 34
- ci_attacks 1302/1302, strict xfail 0, xpass 0, check same, exit 0, 재실행 1302 passed. attacks25를 더하면 1374 / 1362 passed / strict xfail 12
- repro 7×10/10, 감사 루트 10/10(r18과 같은 값, 표 바이트 동일)
- gitleaks: 기록 + baseline(32) 0, baseline 없이 32 = baseline, `7257f74..HEAD` 0, 트리 0, 양성 대조 2/2 검출
- `git diff --check` 0(`7257f74..HEAD`, `c7d398c..HEAD`), `--check-applied` 231/0, P23 일치, nonet2 격리
- attacks25 72건: r19 60 passed / 12 xfailed, 7257f74 대조 28 failed / 32 passed / 12 xfailed

## main fast-forward

의견: 39e6118로 가능. 권고(비차단): F-14 상수 아닌 이름 인자 거부와 `getmembers`·`get_field`·`f_locals`·`__subclasses__`·`get_code`·`source_to_code`·`_processoptions` 거부, 또는 PEP 578 감사 훅, 또는 deploy.md에 알려진 우회 명시 후 정적 검사 확대 중단. F-11 판 고정 단언. deploy.md `modules` 문구 좁히기. `-rfE`. attacks25 반영 뒤 attacks JSON·P23 재고정.

## 이월 항목

1. 빌더 배포 맞춤(r17→r18→r19): 12/11 15:00 KST 마감 전 필수, 늦어도 12/8~12/9 전용 감사 1회(노출 리스너 `0.0.0.0:8765`·인증, 비밀 주입, 외부 MCP 실행 경계, 데모·심사 모드 상태 변경) 후 12/10 수정 여유. 제출 뒤 수정 불가.
2. F-14(낮음), 3. F-13 문구(정보), 4. F-15(정보), 5. F-11 판 고정 단언.

## 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더·개발총괄 파일 삭제·수정 0. 내가 띄운 첫 파이프라인 프로세스만 종료. pytest `-n` 최대 4, nonet2 격리, `env -i`, HOME /tmp/h26. 인용은 AgentDojo·CaMeL·FIDES·Cedar만. LLM 분류기 의존 판정 없음.
