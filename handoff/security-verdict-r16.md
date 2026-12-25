# 보안 판정 r16 (integration/r16 c7d398c)

- 작성: Kakao_보안검증, 2026-12-02 18시대(KST)
- 대상: `c7d398c0e5caff2f16076de032072960962af424`(7e4bde1에서 fast-forward 가능, 8커밋·병합 2). P23 `94ab2deda7e32732cb46c5b5c229d9a4ffb5de3d` 일치.
- 이전 판정: `handoff/security-verdict-r15b.md`(7e4bde1, OK, 차단 0, F-4 중간 이월)
- 상세: `gateway/docs/reviews/review-r16.md`, 시험 ID `gateway/docs/reviews/review-r16-test-ids.txt`, 제안 회귀 시험 `security/live-regression/attacks/test_attacks22.py`

## 판정

**OK. 차단 0건.** F-4 해소. 새 발견 F-5(낮음), F-6(낮음), F-7(정보). 모두 비차단 이월.

## 요약

| 항목 | 결과 |
| --- | --- |
| F-4 | 해소. 교체·폐기·키 없음·새 키·계획만 교체·둘 다 교체·데모 키 13경우가 승인 용도 키 기준으로 판정. 7e4bde1에서는 6경우가 반대. 계획 키로 승인을 검증하는 곳은 제품에 남지 않음 |
| F-2 | 재현 3형태와 변형 9형태 거부. 첨자·attrgetter·문자열 조립·`__call__`·클래스 속성·기본 인자·반환값·대입 컨테이너·pkgutil·pickle·code 등 17형태는 통과(F-5) |
| F-3 | casefold·U+200B·전각 숫자 맞음. U+200C/200D/2060/FEFF/00AD, 결합 부호, 전각 글자, U+2011, 다른 Nd 숫자 10형태는 안 맞음(F-6). 구현은 NFKC가 아니라 열 글자 표 |
| F-7 | r16이 만든 거짓 양성: `obj.eval()` 메서드, `getattr(re, "compile")`가 등록 거부(실패 닫힘) |
| 변이 상속 | 충분. 바뀐 대상 파일 2개(external_mcp·policy)의 변이 12건 = only12, 스냅샷 = c7d398c, NULL 통과, 12건 KILLED. 나머지 122건은 대상 파일·러너 동일, 근거 시험 286개 모두 존재·무수정. 선택 확인: `--only N-U61i,N-U61m` |
| attacks20/21 | 마커만 삭제, 단언 변경 0. 내 r15b 산출물 바이트 동일 |
| 기존 시험 | 수정·삭제 0, 제거 ID 1(줄 번호 매개변수 이름만 바뀜) |

## 재현 수치

- pytest not-mutation 1081 passed / 29 xfailed(기본 TMPDIR와 `/tmp`), mutation 표시 18 passed
- web 48, sdk 75(56 + 19), deploy 34
- ci_attacks 수집 1137, 1137 passed, strict xfail 0, check same, exit 0. attacks22를 더하면 1178 / 1149 passed / strict xfail 29 / xpass 0
- repro 7×10/10, 감사 루트 10/10(r15b와 같은 값)
- gitleaks: 기록 + baseline 0, baseline 없이 32 = baseline, `7e4bde1..HEAD`·`b5868a6..HEAD`·`52ebd3c..HEAD` 0, 트리 0, 양성 대조 1
- `git diff --check` 0, `--check-applied` 134/0, P23 일치, 실제 네트워크 시도 0

## main fast-forward

의견: c7d398c로 가능. r17 권고: F-5 방식 결정(PEP 578 감사 훅, 허용 목록, 최선 노력 명시 중 하나), F-6을 NFKC + Cf·Mn 제거 + Pd 통일 + Nd 숫자화로 닫기, F-7 범위 좁히기, 수정 코드 겨냥 변이 추가, attacks22 반영 뒤 attacks JSON·P23 재고정.

## 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 테스트 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더 삭제·수정 0. pytest `-n` 없음, nonet2 격리, `unshare -n` 없음. LLM 분류기 의존 판정 없음.
