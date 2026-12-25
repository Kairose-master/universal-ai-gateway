보안 감사 대상

변경 파일: `scripts/ui_shots.py`, `gateway/tests/test_ui_shots.py`, `security/properties.md`, `handoff/q796-report.md`, `handoff/ux-refs/after/shots/README.md`, `handoff/ux-refs/after/shots/*.png` 80장.

감사자가 볼 지점:
- 수집기는 채팅·하네스·메모리 지도 서버를 임시 포트의 재현 모드, 시드 42로 띄우고, 자기가 만든 PID만 종료한다. `--check`와 촬영이 끝난 뒤 프로필 디렉터리 `.chromium-profile`은 없다.
- 테마는 페이지 스크립트 전에 localStorage 키 `kg-theme`에 넣는다. 광장 게임 데모는 `?freeze=` 틱으로 고정한다. 시계는 `2026-12-04T00:00:00Z`, 난수 시드는 20261204, 애니메이션은 끈다.
- 파일 이름은 `<화면>-<시나리오>-<폭>-<테마>.png`이다. 화면은 chat, harness, mesh, plaza. 시나리오는 first, mid, confirm, deny, done. 폭은 1440과 390이고 높이는 둘 다 810이다. 테마는 dark, light.
- 잘못된 옵션은 종료 코드 2이다. Chromium이 없거나 서버를 띄우지 못하면 한국어 안내와 종료 코드 3이다.
- `LIVE-P643`은 `security/properties.md`에 있고 시험 노드 6개로 이어진다. 같은 시드 42의 하네스 재현을 두 번 끝까지 진행해 노드별 감사 루트가 같은 시험은 `test_live_p643_same_seed_audit_root` 하나다.
- 채팅 거부 장면은 S3 첫 거부 문장으로 스크롤하고, 하네스 거부 장면은 15단계 행으로 스크롤한다. 그 행의 배지는 `✕ 거부`, 사유는 `missing_owner_signature`와 `주인 서명이 없어 거부`이다.
- 제품 코드 `gateway/gateway`는 바꾸지 않았다. 변이 검사는 하지 않았다. 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 돌린다.
- 외부 URL, 외부 스크립트, 폼 제출을 넣지 않았다. 기존 LIVE 판정, 서버 응답 규칙, M1 18단계 감사 루트, 공식 S1~S3 핀은 유지한다. 채팅 바닥의 루트 접두는 W1·S1 `27183bff`, W2 `559f7888`, S2 `5a57d162`, S3 `3f48bae7`로 기존 핀 접두와 같다.
- `media/harness-plaza/script.md`의 UI 문제 목록 13건은 이 브리프의 수정 범위 밖에 있다. 화면 CSS와 서버 코드는 그대로 두고 수집기만 더했다.
- 사이드바 `광장`은 `/plaza/`, `감사`는 `/plaza/#audit`이다. 채팅·하네스·메모리 지도 HTML에 그 링크가 있고, 1440 샷의 사이드바에 두 항목이 보인다.

기준: 작업 사본을 만든 시점의 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`이다. 작업 사본의 부모도 그 커밋이다. `f10a873`은 그 조상이다. 동결일은 2026-12-09이다. 브랜치는 `q796-ui-shots-all-screens`이다. 보고서 작성 시점에 `wt-r21` HEAD는 `270ba1599af4b8046b885539b4837a2168cd66c2`이고, `integration/r21`은 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`이다.

커밋:
- `cd0d15f2638145dbf6084ee6d15ad0d07edd49e3` 보고서 초안
- `38f8bd491545b0ec4f5647075987407739827902` 수집기, 시험, `LIVE-P643`
- `562c7f2a4a8796bd319a47fcb13e6cc69677f3e8` 거부 단계 스크롤
- `c8361b59f5a6a0ea3112019e1797b4e45846dd5c` 색인과 PNG 80장
- `42cd8fb3e60253ca3fb4c70c62bb47e66fd8126b` 실행 결과와 레퍼런스 비교

## 실행

| 명령 | 결과 |
| --- | --- |
| `scripts/ui_shots.py` 기본 출력 `handoff/ux-refs/after/shots/` | 종료 코드 0. PNG 80. IHDR 1440×810 40장, 390×810 40장. 깨진 PNG 0. 화면별 20장, 시나리오별 16장, 테마별 40장. `README.md` 표 80행. |
| `scripts/ui_shots.py --list` | 종료 코드 0. 80줄. 첫 줄 `chat-first-1440-dark.png`, 마지막 줄 `plaza-done-390-light.png`. |
| `scripts/ui_shots.py --bogus` | 종료 코드 2. stderr `옵션이 올바르지 않다. unrecognized arguments: --bogus`. |
| `scripts/ui_shots.py --screens nope` | 종료 코드 2. stderr `옵션이 올바르지 않다. 알 수 없는 화면이다: nope`. |
| `scripts/ui_shots.py --check` | 종료 코드 0. stdout `Chromium과 채팅, 하네스, 메모리 지도 서버를 확인했다.` |
| `scripts/ui_shots.py --screens chat,harness --out /tmp/q796-reshoot` | 종료 코드 0. 63.30초. PNG 40. 같은 이름의 첫 촬영과 바이트가 같은 파일 27장. 거부 8장은 스크롤 이후라 다르다. 나머지 5장은 아래 픽셀 비교. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_shots.py -q -n 4` | 종료 코드 0. 19.59초. 진행 표시 점 6개, 100%. |
| `pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 종료 코드 0. 5.42초. 진행 100%. `--collect-only -q`는 각각 94건, 23건. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q796-gate scripts/ci_gate.sh --only pytest` | 종료 코드 0. pytest PASS, 117초. 요약 `1735 passed, 0 failed, 1 skipped, 0 errors`. 로그 줄 `1735 passed, 1 skipped, 34 xfailed in 116.56s`. mutants 단계는 SKIP. OVERALL PASS. |

두 번째 촬영에서 거부 장면을 뺀 차이 픽셀은 다음과 같다. `chat-first-1440-light.png`, `chat-confirm-1440-light.png`, `chat-done-1440-light.png`의 차이 상자는 (23, 759, 24, 763)이다. `harness-first-1440-light.png`의 차이 상자는 (276, 192, 278, 197)이고 채널 합 최댓값은 5이다. `harness-confirm-1440-dark.png`의 차이 상자는 (1422, 484, 1424, 489)이고 채널 합 최댓값은 2이다. 저장소에 넣은 거부 8장은 두 번째 촬영본이다.

## 화면에 보인 상태

| 파일 접두 | 1440 다크에서 보인 상태 |
| --- | --- |
| chat-first | W1. `⏳ 확인 대기`, `held_pending_declassification`, 주인 A, 바닥 시드 42, 루트 접두 `27183bff`. |
| chat-mid | S2. `note_status: QUARANTINED`와 `REVOKED`, 대기 0, 루트 접두 `5a57d162`. |
| chat-confirm | W2. `gw.payment.create`, `⏳ 확인 대기`, `pending_owner_approval`, 주인 B, 루트 접두 `559f7888`. |
| chat-deny | S3. 스레드에 `직접 브라우저 접속을 거부했습니다`, `s3.direct_denied · deny · no_direct_browser`. 오른쪽 세션 칸은 이후 단계의 `⏳ 확인 대기`이다. 루트 접두 `3f48bae7`. |
| chat-done | S1. 기밀 해제 `⏳ 확인 대기`와 `현재 marking에서 이 전이를 거부했습니다`가 함께 보인다. 루트 접두 `27183bff`. |
| harness-first | 시드 42, 실행 m9. 주인 0/3, 단계 1/18, 주인 A `꽂기`. |
| harness-confirm | 단계 3/18. 주인 A `⏳ 확인 대기`. 안내 문구는 3번 단계의 주인 A 확인이다. |
| harness-mid | 단계 10/18. 주인 3/3 꽂힘. 안내 문구는 10번 단계부터 실행이다. |
| harness-deny | 15행 `✕ 거부`, `missing_owner_signature`, `주인 서명이 없어 거부`. 16행은 `ℹ 준비`. 바닥은 단계 16/18, 시드 42. |
| harness-done | 단계 18/18. 주인 A·B·C에 `✓ 확인`. 안내 문구는 모든 단계가 끝났다는 문장이다. |
| mesh-first | `?step=1`. 제목 `단계 1/18`. 지도 배지 `✓ 허용`. |
| mesh-mid | `?step=10`. 제목 `단계 10/18`. 공용 메모리 3건. |
| mesh-confirm | `?step=2`. 제목 `단계 2/18`. 배지 `⏳ 확인 대기`, `pending_owner_approval`. |
| mesh-deny | `?step=15`. 제목 `단계 15/18 · … → 거부`. 배지 `✕ 거부`, `missing_owner_signature`. |
| mesh-done | `?step=18`. 제목 `단계 18/18`. 배지 `✕ 거부`, `no_write_down`, `더 낮은 등급에는 쓸 수 없어 거부`. |
| plaza-first | `?freeze=0`. 1단계. `✓ 허용`, `개인 항목 저장`. 게시판 0건. |
| plaza-mid | `?freeze=270`. 10단계. `✓ 허용`, `공용 항목 읽기`. 게시판 3건. |
| plaza-confirm | `?freeze=76`. 2단계. `⏳ 확인 대기`, `waiting_confirm`, `확인 대기 주인 A`. |
| plaza-deny | `?freeze=425`. 15단계. `✕ 거부`, `missing_owner_signature`, `주인 서명이 없어 거부`. 게시판 3건. |
| plaza-done | `?freeze=600`. 18단계. `✕ 거부`, `no_write_down`, `더 낮은 등급에는 쓸 수 없어 거부`. 게시판 3건. |

라이트 샷은 같은 문장과 배지이고 배경이 밝다. 390 샷은 사이드바가 숨고 왼쪽 위 `메뉴` 버튼이 보이며 높이는 810이다. 메모리 지도 1·2·10단계에서는 화살표 위 노드 글자가 `ite-C`로 잘려 보이고, 15·18단계에서는 `private-C`가 보인다. 하네스 광장 칸의 게시판은 단계가 끝나도 0건이고, 같은 실행의 공용 메모리 표에는 항목이 있다. 광장 게임 데모의 게시판은 10단계부터 3건이다.

## 레퍼런스와 비교

비교에 연 파일: `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`, `openai-canvas-hero.png`, `open-webui-chat-toolcall.png`, `omp/omp-tui-idle.png`, `omp/omp-tui-run.png`, `omp/readme-ask.png`, `current/chat-W1-1440.png`, `current/chat-W2-1440.png`, `current/plaza-mesh-split-step5-1440.png`. 수집 샷은 위 표의 1440 다크·라이트와 390 다크를 열었다.

| 수집 화면 | 레퍼런스 | 같은 점 | 다른 점 |
| --- | --- | --- | --- |
| 채팅 | `chatgpt/assistant-ui-chatgpt-clone-light.png` | 밝은 배경, 왼쪽의 좁은 레일, 아래쪽의 둥근 입력창. | 레퍼런스는 소개 페이지와 빈 환영 문구 `Where should we begin?`이다. 수집 화면은 사이드바·스레드·세션 칸이고 시나리오 카드와 `⏳ 확인 대기`가 있다. |
| 채팅 | `chatgpt/openai-canvas-hero.png` | 본문 옆에 오른쪽 패널이 있다. 사용자 말은 오른쪽 말풍선, 비서 답은 왼쪽이다. | 레퍼런스 오른쪽은 문서 편집 면이다. 수집 화면 오른쪽은 marking, 감사 수, 주인 등급이다. |
| 채팅 | `chatgpt/open-webui-chat-toolcall.png` | 어두운 3열, 왼쪽 목록, 아래 입력창, 도구 이름이 있는 줄. | 레퍼런스 오른쪽은 Files와 Browser이다. 수집 화면 오른쪽은 세션·감사·등급이고 배지는 `✓ 허용`, `⏳ 확인 대기`이다. |
| 채팅 | `current/chat-W1-1440.png`, `current/chat-W2-1440.png` | 같은 W1·W2, 시드 42, 루트 접두 `27183bff`·`559f7888`, marking `0x8000`·`0x0002`, 승인 카드의 도구와 사유. | current는 해시 전문과 `보내기` 버튼, 어시스턴트 선택이 한 화면에 있다. 수집 화면은 `kg-theme` 다크·라이트, 배지 카드, 바닥 상태 줄이다. |
| 하네스 광장 | `omp/omp-tui-idle.png`, `omp/omp-tui-run.png` | 어두운 바탕, 바닥 상태 줄, 다음 행동을 보여주는 띠. 실행 샷에는 명령과 출력이 한 프레임에 있다. | 레퍼런스는 터미널이다. 수집 화면은 웹 3열, 주인 카드, 광장 칸, `✓ 허용`·`⏳ 확인 대기`·`✕ 거부`이다. |
| 하네스 광장 | `omp/readme-ask.png` | 다음 입력을 강조한 카드가 본문 한가운데 있다. | 레퍼런스는 여러 항목을 고르는 질문이다. 수집 화면의 강조는 안내 띠와 `꽂기`·`실행` 버튼이다. |
| 메모리 지도 | `current/plaza-mesh-split-step5-1440.png` | 컴퓨터 A, 지도, 컴퓨터 B의 3열. 단계 제목. `✓ 허용`, `✕ 거부`, `⏳ 확인 대기`. 공용 메모리와 검증 결과 줄. | current는 밝은 5단계이고 노드 이름이 `주인 A`이다. 수집 화면은 m9의 1·2·10·15·18단계이고 다크·라이트와 390 폭이 있다. 일부 노드 글자가 `ite-C`로 잘린다. |
| 광장 게임 데모 | `omp/omp-tui-idle.png`의 픽셀 표시, 하네스 샷의 광장 칸 | 픽셀 인물, 격자, 공용 게시판, 배지 `✓ 허용`·`⏳ 확인 대기`·`✕ 거부`. 사유 문장은 규격의 `주인 서명이 없어 거부`, `더 낮은 등급에는 쓸 수 없어 거부`와 같다. | 레퍼런스 터미널에는 광장 격자가 없다. 데모는 `freeze` 0, 76, 270, 425, 600으로 1·2·10·15·18단계를 고정한다. |

규격 §5의 브리프 파일 이름은 `qNNN-<화면>-<폭>-<테마>.png`이고 위치는 `handoff/ux-refs/after/`이다. 이 수집기의 이름은 `<화면>-<시나리오>-<폭>-<테마>.png`이고 위치는 `handoff/ux-refs/after/shots/`이다. 폭 390의 높이도 810이다.
