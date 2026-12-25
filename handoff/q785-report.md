보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/index.html`, `app.css`, `mobile.css`, `m1.css` | 기존 DOM ID, 같은 출처 자원, 폼 제출 금지, 공통 토큰 |
| `web/chat/static/theme.js`, `shell.js`, `a11y.js` | 테마 키, 서랍 포커스, 광장 가용성, 서버 값 표시 |
| `web/chat/static/conversation_list.js`, `empty_state.js` | 대화 제목 필터, 기존 대화 및 시나리오 이동 |
| `web/chat/tests/test_shell_overhaul.py`, `security/properties.md` | LIVE-P632 시험 연결 |
| `handoff/ux-refs/after/q785-chat-*.png`, `handoff/q785-report.md` | 화면 비교 및 실행 결과 |

기준 `integration/r21`은 `8609b2a90ebee341b8877c6f78043b03daa6f761`이다. `wt-r21` HEAD는 `344f705a07cebe9f242cffe7235921fc64ec7d4f`이다. `f10a873`이 기준의 조상임을 확인했다.

## 기존 DOM 및 시험 계약

| 범위 | 식별자와 계약 |
| --- | --- |
| 셸 | `app sidebar close-sidebar new-chat conv-label conv-list assistant-label assistant-list backdrop open-sidebar open-panel header-assistant thread-title export-transcript thread-meta thread-roots theme toggle-panel workflow-tabs messages empty-state chat-error demo-error composer draft send-draft panel close-panel show-end panel-body statusbar shortcut-help shortcut-help-title close-shortcut-help` |
| 동적 대화ㆍ메시지 | `conv-search`, `.conv-list button[data-id]`, `.conv-title`, `.message`, `.who`, `.message-session`, `[data-empty-state]`, `[data-empty-state-guide]`, `[data-empty-state-scenarios]` |
| 세션 | `harness-tab-status`, `harness-tab-plaza`, `harness-tab-audit`, `harness-content-status`, `harness-content-plaza`, `harness-content-audit`, `.harness-panel-tabs`, `.harness-panel-map` |
| 기존 셸ㆍ키보드 시험 | LIVE-P580의 자원 순서와 `footer.statusbar`, `.statusbar-mark`, `.statusbar-separator`. `.app`, `.app.panel-collapsed`, `.sidebar.open`, `.panel.open`, `.backdrop`, 양수 tabindex 금지, 닫힌 서랍 inert 및 aria-hidden, 새 대화 단일 버튼 |
| 기타 | `.mesh-link`, `#export-transcript`, 단축키 도움말 순서, `#relay-errors` 삽입 표시, M1의 `.m1-demo`, `.m1-steps`, `.m1-cards` |

## 광장 연결

- 문제 목록 13번의 오른쪽 광장 탭 위치에 하네스 광장 열기 링크를 배치했다. 왼쪽 광장과 감사의 목적지는 각각 `/plaza/`, `/plaza/#audit`이다. 셸은 페이지와 상태 API의 응답으로 가용성을 확인한다. 경로가 없으면 링크를 비활성화하고 안내를 표시한다.
- 브라우저 확인은 임시 루프백 라우터에서 실제 채팅 HTTP 서버와 `BuilderApp` 데모 표면을 같은 출처에 두고 실행했다. 배포 환경에서 채팅과 하네스 광장을 함께 열려면 같은 출처에 두 경로가 제공되어야 한다. 단독 채팅 서버에서는 가용성 확인 뒤 안내가 표시된다.
- 셸의 기존 광장 패널 폴링을 해제했다. 별도 중계 오류 표시기는 단독 채팅에서 `/api/live-state`의 첫 404를 받으면 자체 조회를 종료한다.
- 하단 24px 상태 표시줄은 화면이 제공한 모드, 모델, 실행 ID, 루트 앞 9자리와 체인 검증 상태를 표시한다. 재생 데이터에 모델이나 체인 검증 값이 없으면 `기록 없음`으로 표시한다. 기존 판정 개수와 감사 해시 요약은 함께 읽을 수 있다.
- 공통 테마의 저장 키는 `kg-theme`다. M1 별도 문서는 기기 테마로 표시한다. 도구 카드와 확인 대기 배지 문구는 q786의 작업 범위다.

## 화면 비교

| 실측 캡처 (`handoff/ux-refs/after/`) | 대조한 레퍼런스 | 같은 구성 | 차이 |
| --- | --- | --- | --- |
| [q785-chat-thread-1440-dark-hero.png](ux-refs/after/q785-chat-thread-1440-dark-hero.png) | `omp/omp-tui-run.png`, `omp/readme-advisor-poster.png` | 어두운 본문, 도구 출력 프레임, 하단 모노스페이스 상태 | 채팅에는 폭 260px의 탐색, 접을 수 있는 세션 패널, 실행 ID와 체인 검증 필드가 있다. |
| [q785-chat-thread-1440-light.png](ux-refs/after/q785-chat-thread-1440-light.png) | `chatgpt/openai-canvas-hero.png`, `current/chat-W2-1440.png` | 대화 옆 상세 패널, 메시지 안 도구 출력과 확인 대기 | 상세 영역은 세션 감사이며 하네스 광장으로 이동하는 링크를 둔다. |
| [q785-chat-thread-390-dark.png](ux-refs/after/q785-chat-thread-390-dark.png) | `current/chat-W2-390.png`, `omp/omp-tui-run.png` | 좁은 화면의 한 스레드, 도구 출력 테두리 | 탐색은 메뉴로 열고 하단 상태는 자체 영역에서 좌우로 읽는다. |
| [q785-chat-thread-390-light.png](ux-refs/after/q785-chat-thread-390-light.png) | `current/chat-W2-390.png` | 세로로 읽는 도구 입력·출력과 확인 대기 카드 | 공통 라이트 토큰, 하단 상태 줄, 둥근 입력창을 쓴다. |
| [q785-chat-welcome-1440-dark.png](ux-refs/after/q785-chat-welcome-1440-dark.png) | `omp/omp-tui-idle.png`, `chatgpt/open-webui-chat-toolcall.png` | 어두운 시작 화면과 왼쪽 탐색 | 가운데 한국어 환영 문구 아래에서 시나리오 칩을 열 수 있다. |
| [q785-chat-welcome-1440-light-hero.png](ux-refs/after/q785-chat-welcome-1440-light-hero.png) | `chatgpt/assistant-ui-chatgpt-clone-light.png`, `current/chat-W1-1440.png` | 가운데 환영 문구와 둥근 입력창 | 탐색에 대화 검색·광장·감사를 두고 시작 칩에 서버의 시나리오 이름을 쓴다. |
| [q785-chat-welcome-390-dark.png](ux-refs/after/q785-chat-welcome-390-dark.png) | `chatgpt/open-webui-right-panel.png`, `current/chat-W2-390.png` | 화면 가장자리에서 목록을 고른다. | 열린 탐색이 본문 위에 놓이고 닫기 버튼에서 포커스가 시작된다. |
| [q785-chat-welcome-390-light.png](ux-refs/after/q785-chat-welcome-390-light.png) | `chatgpt/assistant-ui-chatgpt-clone-light.png`, `current/chat-W2-390.png` | 중앙 입력과 세로 화면 | 390px에서 시나리오 칩이 여러 줄로 배치된다. |

캡처는 Chromium의 실제 문서로 1440×810과 390×810에서 실행했다. 재생 W2의 기본 뷰와 새 대화를 촬영했고, 모바일 다크 환영 화면에서 탐색 메뉴를 열었다. 모든 PNG의 실제 크기와 화면 구성을 확인했다.

## 검증

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 131개 통과. LIVE-P632는 실제 하네스 API에서 시드 42를 두 번 실행해 M9 노드별 전체 감사 루트와 공개 감사 JSON을 대조했다. |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 두 문서 속성 검사 통과. |
| `python -m pytest mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4` | 2개 통과. M1 18단계 루트가 핀과 일치했다. |
| `scripts/ci_gate.sh --only roots` | S1 `27183bff058e6df3`, S2 `5a57d162134cb289`, S3 `3f48bae765900949`가 공식 핀과 일치했다. M9 감사 루트도 일치했다. |
| Chromium 실제 페이지 | 375·390·768·799·800·810·1024·1440px에서 페이지 가로 넘침 0건. 260px↔56px, 검색, Alt+K, 모바일 Tab 순환·Esc 후 포커스 복귀, 기기 테마·저장 키·재로딩, 관측한 외부 자원 요청 0건 확인. |
| Chromium 실제 광장 연결 | 양쪽 탐색의 광장·감사 링크 3개에서 같은 탭 이동을 확인했다. 단독 채팅 서버에서는 3개 링크가 비활성화되고 안내가 표시됐다. |
| `scripts/ci_gate.sh --only pytest` 재실행 | 1713개 통과, 1개 건너뜀, 기존 xfail 34개. |
| 변이 검사 | 제품 코드 `gateway/gateway` 변경이 없어 요청할 변이 검사가 없다. |

첫 전체 pytest 게이트는 1711개 통과, 2개 실패, 1개 건너뜀, 기존 xfail 34개였다.

| 첫 전체 게이트 실패 | 관측 내용 | 분리 실행 |
| --- | --- | --- |
| `gateway/tests/test_roots_load_guard.py::test_live_p568_mesh_timeout_and_seed_reproducibility` | 메시 M9 하위 실행에서 shared 노드가 기동 중 종료했다. | 기준 `8609b2a`와 작업 브랜치에서 통과했다. |
| `gateway/tests/test_rec_day_check.py::test_live_p554_json_repeat` | 녹화 점검의 두 JSON 출력 중 하나에 실패 항목이 있었다. | 기준 `8609b2a`와 작업 브랜치에서 통과했다. |

분리 실행은 각각 저장소의 `gateway` 디렉터리에서 다음 명령으로 수행했다.

```sh
DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest -n 4 -q -p no:cacheprovider \
  tests/test_roots_load_guard.py::test_live_p568_mesh_timeout_and_seed_reproducibility \
  tests/test_rec_day_check.py::test_live_p554_json_repeat
```

작업 브랜치는 `q785-ui-chat-shell`이다. 최종 구현 커밋은 `ba27395060eec5764e6c1fa783e8e7a543e7a444`이고, 스크린샷 8장을 추가한 커밋은 `b2990f5`다.
