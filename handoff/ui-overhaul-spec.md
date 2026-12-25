# UI 전면 개편 공통 규격 (KAK-42, 2026-12-04 15:55 KST)

대상: web/chat(대화), web/harness(하네스 광장), web/mesh(광장 메모리 지도). 구현은 화면별 브리프가 나눠 맡고, 이 문서의 값은 모두 같게 쓴다.
레퍼런스: `/workspace/kakao-gateway/handoff/ux-refs/` (omp/*.png = OMP 터미널 하네스, chatgpt/*.png = ChatGPT 계열 웹 UI, current/*.png = 개편 전 화면). 계획서: `/workspace/kakao-gateway/handoff/ux-harness-plan.md`.
제약: 바닐라 HTML/CSS/JS, 빌드 단계 없음, 외부 URL·외부 스크립트·폼 제출 없음, 기존 LIVE 속성 시험(허용 Host, 응답 코드, 서버 규칙)의 기대값은 바꾸지 않는다. 보안 판정 표시는 서버가 준 값을 그대로 그린다(화면이 판정을 바꾸지 않는다).

## 1. 레이아웃
- 왼쪽 사이드바 260px(접으면 56px 아이콘 레일): 맨 위 로고와 '새 대화', 항목 `대화`(대화 목록), `광장`(하네스 광장 실행·메모리 지도), `감사`(감사 표·검증), 맨 아래 테마 전환과 상태점. 폭 800px 미만에서는 사이드바가 숨고 왼쪽 위 메뉴 버튼으로 연다(오버레이, Esc로 닫힘, 포커스 가둠).
- 가운데 대화 스레드: 최대 폭 768px 가운데 정렬. 사용자 말은 오른쪽 정렬 옅은 회색 말풍선, 비서 답변은 말풍선 없이 왼쪽 아바타(원형, 이니셜)와 본문. 하단에 둥근 입력창(최소 높이 52px, 보내기 버튼 원형, Enter 전송, Shift+Enter 줄바꿈).
- 채팅(web/chat)은 769px 이상에서 스레드 최대 폭 1120px, 가운데 정렬이다. 768px 이하는 위 줄의 768px와 기존 반응형을 유지한다. 이유: 2026-12-04 18:30 KST 비교에서 1440 채팅 열이 768px에 갇혀 있다.
- 도구 호출과 확인 대기는 스레드 안 인라인 카드(아래 §4). 오른쪽 패널은 접을 수 있는 상세(공용 메모리, 단계 패널).
- 하단 상태 표시줄 24px(OMP풍, 모노스페이스): `모드 · 모델 · 실행 ID · 루트 앞 9자리 · 체인 검증 상태`.

## 2. 토큰(CSS 변수 이름과 값을 그대로 쓴다)
다크(기본, `:root[data-theme="dark"]`): --bg #0d0f12, --surface #14171c, --surface-2 #1b1f26, --border #2a3039, --text #e7e9ee, --muted #8e97a6, --accent #7aa2f7, --ok #3fb950, --wait #d6a21a, --deny #f2564b, --info #58a6ff, --code-bg #0a0c0f.
라이트(`:root[data-theme="light"]`): --bg #ffffff, --surface #f7f7f8, --surface-2 #ececf0, --border #e3e3e8, --text #0d0d0f, --muted #5f6673, --accent #3b5bdb, --ok #1a7f37, --wait #9a6700, --deny #cf222e, --info #0969da, --code-bg #f3f4f6.
공통: --radius 12px(카드 12, 입력창 24, 배지 999), --gap 8/12/16/24px, --font-ui "Pretendard", "Noto Sans KR", system-ui, sans-serif, --font-mono ui-monospace, "JetBrains Mono", "D2Coding", Menlo, monospace(외부 글꼴 파일 로딩 없이 시스템 글꼴만). 본문 16px(모바일도 16px 이상), 줄 높이 1.6, 모노 13px.
테마: 첫 방문은 `prefers-color-scheme`을 따르고, 선택은 localStorage 키 `kg-theme`에 저장한다. 세 화면이 같은 키를 쓴다(같은 출처라면 공유). 전환 시 깜빡임 없이 `<html data-theme>`를 head의 짧은 인라인이 아닌 파일 스크립트(theme.js)로 가장 먼저 설정한다.
대비: 본문 4.5:1 이상, 포커스 링 2px --accent, 터치 대상 44px 이상, 움직임 줄이기 설정 존중, 색만으로 상태를 구분하지 않는다(아이콘 문자 + 한국어 글자 병기).

## 3. 상태 배지(전 화면 공통 어휘)
허용 `✓ 허용`(--ok), 대기 `⏳ 확인 대기`(--wait), 거부 `✕ 거부`(--deny), 정보 `ℹ`(--info). 거부 단계는 절대 '완료'로 보이지 않는다. 사유 코드는 배지 옆에 한국어 한 줄 설명과 함께(코드는 모노스페이스 작은 글자): waiting_confirm=주인 확인을 기다림, missing_owner_signature=주인 서명이 없어 거부, not_your_confirmation=다른 주인의 확인 차례라 거부, no_write_down=더 낮은 등급에는 쓸 수 없어 거부, not_owner=주인이 아니라 거부. 주인 표기는 항상 `주인 A/B/C`.

## 4. 카드
- 도구 호출 카드(OMP의 도구 출력 프레임): 1px 테두리, 머리줄에 도구 이름(모노) + 배지 + 접기 화살표, 본문은 입력/결과를 모노스페이스 블록, 비어 있으면 '기록 없음'.
- 확인 대기 카드: 왼쪽 굵은 --wait 띠, 요약(금액·받는 곳·대상은 큰 글자로 따로), 확인 버튼(주인별), 다른 주인 시도 버튼(거부 시연). 버튼은 서버가 준 허용 목록에서만 활성화.
- 단계 패널(OMP풍 터미널 톤): 모노스페이스, 한 줄에 `07 ▸ 모임 제안 … ✓ 허용`, 현재 단계는 반전 줄, 전체 단계가 모두 보이고 현재 단계로 자동 스크롤.
- 빈 루트·빈 값은 '기록 없음'(0으로 채운 해시를 실제 해시처럼 보이지 않는다).

## 5. 시험·산출물 규칙
- 화면마다 1440x810, 390 폭, 다크/라이트 4장을 handoff/ux-refs/after/ 아래 `<브리프번호>-<화면>-<폭>-<테마>.png`로 남긴다(`handoff/ux-refs/shot-url.sh` 또는 scripts/harness_browser_smoke.py의 방식 사용, 자기가 띄운 서버만 종료).
- 비교용: 레퍼런스 이미지와 나란히 둘 수 있게 각 화면의 대표 1장은 파일 이름 끝에 `-hero`를 붙인다.
