# 보안 판정 r17 (integration/r17 1bc492a)

- 작성: Kakao_보안검증, 2026-12-02 22시대(KST)
- 대상: `1bc492aa59d091fe1380a1cc88b318d2846afc40`(c7d398c에서 fast-forward 가능, 11커밋·병합 3). P23 `7ed0bf25daec9377c7262259a7def05c7bfaf8b8` 일치.
- 이전 판정: `handoff/security-verdict-r16.md`(c7d398c, OK, 차단 0)
- 상세: `gateway/docs/reviews/review-r17.md`, 시험 ID `gateway/docs/reviews/review-r17-test-ids.txt`, 제안 회귀 시험 `security/live-regression/attacks/test_attacks23.py`

## 판정

**OK. 차단 0건.** F-7 해소. F-5·F-6은 r16 재현 형태가 모두 닫혔다. 새 발견 F-8(낮음), F-9(낮음), F-10(정보). 모두 비차단 이월.

## 요약

| 항목 | 결과 |
| --- | --- |
| attacks22 | strict xfail 29건 마커만 삭제, 단언 변경 0, 29건 통과. 내 r16 산출물 바이트 동일 |
| F-8 | 허용 목록 아래 우회 12형태. 그중 4형태(`sys.modules["importlib"]`, `getattr(sys.modules["builtins"], "exec")`, `__spec__.loader`, `sys.meta_path` 파인더)는 r16이 막던 것(회귀). 정적 검사는 문서상 최선 노력 |
| F-9 | NFKC가 먼저 합성해 라틴 소문자 25/26자가 결합 부호 한 글자로 Mn 제거를 피함. 악센트 치환, 한글 채움 글자 U+3164·U+FFA0·U+115F, Me U+20DD도 안 맞음 |
| F-10 | `os.path`·`collections.abc`(r16부터), `contextvars`·`codecs` 등 표준 import 등록 거부(실패 닫힘) |
| 결합 부호 권고 | 악센트 접기(NFKD → Cf·Mn·Me·Default_Ignorable 삭제 → Pd·Nd 통일 → NFC → casefold). 목적이 유출 방지이고 오탐은 `NO_WRITE_DOWN` 실패 닫힘이라 우회 방지가 우선. `test_live_p97_mn_order_nfkc_composes_first`는 뒤집어야 함 |
| ca03314 | 약화 아님. 지운 두 단언은 틈의 기록이었고 지금은 반대 방향으로 단언됨. 오탐 방지 단언은 유지 |
| 새 변이 32건 | 원자료 확인: 32행 KILLED(live 16, full 16), NULL 1191 passed·29 xfailed, 스냅샷 = 4543a43, 수정 코드 겨눔, ERROR(collect) 0. NULL_FAILED는 q434 사본의 attacks JSON 다이제스트 불일치(P76)로 확인 |
| 기존 134건 상속 | 가능. 바뀐 대상은 external_mcp.py의 TF 11건뿐이고 대상 함수 본문 동일, 근거 시험 무수정·메시지 고정. 엄격 기준이면 `--only` TF 11건(선택). equivalent_mutants.json 동일, 인용 행 유효, 문턱 163 |

## 재현 수치

- pytest not-mutation 1173 passed / 29 xfailed(기본 TMPDIR와 `/tmp`), mutation 표시 18 passed
- web 48, sdk 75(56 + 19), deploy 34
- ci_attacks 1178/1178, strict xfail 0, check same, exit 0. attacks23을 더하면 1214 / 1189 passed / strict xfail 25 / xpass 0
- repro 7×10/10, 감사 루트 10/10(r16과 같은 값)
- gitleaks: 기록 + baseline(32) 0, baseline 없이 32 = baseline, `c7d398c..HEAD` 0, 트리 0, 양성 대조 1
- `git diff --check` 0, `--check-applied` 164/0, P23 일치, 실제 네트워크 시도 0

## main fast-forward

의견: 1bc492a로 가능. 권고: F-8 회귀 4형태를 속성 이름 거부와 `sys.modules`·`__spec__`·`sys.meta_path` 읽기 거부로 닫기, F-9 악센트 접기, deploy.md 149행 문구를 "신뢰 파일 검사와 해시 고정"으로 바로잡기, q434-report.md 결과 파일 서술 정정, attacks23 반영 뒤 attacks JSON·P23 재고정.

## 규칙 준수

읽기 전용. 리뷰·시험 파일만 작성. commit·push·merge·원격 쓰기·외부 발신 0. 변이 실행 0(`--check-applied`만). secrets 폴더·old-git.tar 접근 0. 기존 /tmp 작업 폴더 삭제·수정 0. pytest `-n` 없음, nonet2 격리, `unshare -n` 없음. LLM 분류기 의존 판정 없음.
