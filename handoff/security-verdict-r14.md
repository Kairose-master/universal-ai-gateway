# r14 보안 판정 (integration/r14 8b4b24f)

- 작성: Kakao_보안검증, 2026-12-02 13:2x KST.
- 대상: `8b4b24f0f58f7078fb17d4652ca6445a951dab2f`(P23 fbbbf5eb). 기준 main `52ebd3c`. 비병합 84커밋.
- 상세: `gateway/docs/reviews/review-r14.md`. 시험: `security/live-regression/attacks/test_attacks19.py`.

## 판정

조건부. 차단 1건(V-M1, 변이 증거). 제품 코드 차단은 0건이다.

- r13 낮음 6건(V-S1, V-T1, V-T2, V-U1, L-4, L-5)과 B44는 해소됐다.
- 새 발견은 낮음 2건(V-B1, L-6)과 정보 10건이다.
- C4 공식 판정: 조건부. C1~C4 충족, C5 미충족.

조건(개발총괄 조율 사항):

1. 변이 러너 full 단계를 고친다(V-M1). 고친 뒤 KILLED(full) 24건만 `--only`로 다시 잰다.
2. N-C4a~j를 공용 러너에 넣는다(C5).

변이는 이번 감사에서 실행하지 않았다.

## 게이트 재현 (8b4b24f)

- pytest `-m "not mutation"`: 912 passed, 29 xfailed, 0 failed(기본, TMPDIR=/tmp 각각). mutation 표시 18 passed.
  - 격리는 AF_UNIX·loopback만 허용하는 LD_PRELOAD로 했다.
  - AF_UNIX만 허용하는 r13 방식에서는 `test_record_demo_offline` 1건이 실패한다. 이 시험이 AF_INET 소켓을 직접 만들기 때문이고, 환경 산물이다.
- xfail 29건: 전부 `test_reviews_dir_format` review SHA 시험이다. `KNOWN_MISSING` 고정 목록이고 strict다. 옛 리뷰 문서 4개의 SHA 22종이 로컬 저장소 6곳 어디에도 없다. 개발 보고와 맞다.
- ci_attacks 16파일: 1086 passed, strict xfail 0, failed 0(짧은 basetemp).
- repro 7종: 각 10/10. q94 루트 9개: 각 10/10, 값은 r13과 같다.
- gitleaks: 기록(baseline) 0, 트리 0, 52ebd3c..8b4b24f 0. 양성 대조(web·sdk에 넣은 2건, 기존 pos 1건)는 검출됐다.
- P23: fbbbf5eb, 핀과 같다. diff --check 0. 7d0c4e4..8b4b24f는 2파일 2줄이다.
- web/chat 46, sdk 44, conformance 16, deploy 17 passed. 이 시험들은 게이트 밖이다.
- 실제 네트워크 시도: 0(차단 기록 0).

## 변이 원자료 (재실행 없음)

- `/tmp/r14-mutsrc`=8b4b24f(깨끗함). 변이 대상 20파일과 러너 3개가 8b4b24f와 바이트가 같다.
- 정적 적용 검사: 120/0. id 집합은 mutants.json과 같다.
- 분포: live 79, P0 17, full 24, 생존 0.
- TF-4·TF-8·TF-9는 포함됐고, `tests/live/test_trusted_file_modes.py`가 죽였다(KILLED(live)). TF-3은 없다(동치).
- N-C4 변이체: 0건.
- V-M1: 변이를 적용하지 않은 같은 배치(`<work>/<ID>/`에 gateway/만 둠)에서 `pytest tests`를 돌리면 수집 오류 2건, exit 2다. tests/live는 291 passed다.
  - 그래서 KILLED(full) 24건(N-U61a~s, TF-1·5·6, N-E2, N-E8c)은 확인되지 않았다.
  - TF-1·5·6은 링크 분기인데 gateway/tests에 링크 시험이 없어 생존 가능성이 높다.
  - r13의 full 2건(N-E2, N-E8c)도 같은 이유로 미확인이다(r13 사본 null 대조 1 failed). r13 판정을 정정한다.

## 중점 항목

| 항목 | 판정 | 위치 |
| --- | --- | --- |
| q356 B50 해시 범위 | 구조 적합, V-B1(낮음)·I-2(정보) | external_mcp.py:88, 320-333, 482, 701 |
| q371 V-S1 | 해소 | enforce.py:1344 |
| q372 V-T1 | 해소 | external_mcp.py:43, 51-56 |
| q372 V-T2 | 해소 | external_mcp.py:59-61 |
| q374 V-U1 | 해소 | demo_views.py:20 |
| q374 L-5 | 해소 | demo_views.py:97-99, 137 |
| q375 L-4 | 해소, L-6(낮음) | enforce.py:891-936, 946-970 |
| q380 args_hash 표시 | 적합 | ui_api.py:85, ui_review.py:373, ui_session.py:335 |
| B44 채팅 L3 가림 | 해소 | web/chat/view.py `_screen_value`·`_project_row`, memory_panel.py |
| SDK 토큰 비기록 | 적합 | openai_adapter.py·anthropic_adapter.py `run` |
| 웹훅 서명·SSRF | 적합, 재전송은 I-1 | webhook_adapter.py:43-75 |
| 대화 UI GET 상태 변경 | 없음, I-5 | web/chat/server.py |
| attacks18 strict xfail 4건 | 단언 그대로 기대 시험으로 전환 | |

## C4 공식 판정

| 조건 | 판정 |
| --- | --- |
| C1 | 충족(live_summary_view.py:86-99, 151) |
| C2 | 충족(live.py:526, mcp_tools.py:360, owner_approve.py:279) |
| C3 | 충족(live.py:91-98, enforce.py:1344). 잔여 I-7 |
| C4 | 충족(test_c4_session_split.py:314) |
| C5 | 미충족(N-C4 0건, V-M1) |

## 새 발견

| ID | 등급 | 위치 | 요지 |
| --- | --- | --- | --- |
| V-M1 | 차단(증거) | run_mutants.py:429-436 | full 단계가 변이 없이도 실패해 KILLED(full) 24건이 무효다 |
| V-B1 | 낮음 | external_mcp.py:88, 320-333 | `from importlib import import_module`·`from runpy import run_path`가 동적 적재 거부를 피한다 |
| L-6 | 낮음 | enforce.py:934, 946-970 | 되감기 실패 시 효과 뒤 원시 OSError가 나가고 멱등 기록은 롤백된다(AUDIT_SINK_FAILED가 아님) |
| I-1~I-10 | 정보 | review-r14.md 5절 | 웹훅 신선도, B50 시작 코드, stream 미연결, 행 라벨, 대화 서버 Origin, 낡은 문구, taint() 사본, 게이트 밖 시험, r13 정정, 링크 분기 시험 공백 |

attacks19의 strict xfail 3종 4건(V-M1, V-B1 2건, L-6)은 수정 모양 사본에서 모두 XPASS(strict)로 바뀐다.
