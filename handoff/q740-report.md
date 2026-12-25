보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/harness-composer.css` | `--chip`·`--frame` 폴백, 둥근 입력·원형 전송·36px 행·명령 목록·빈 화면. 외부 주소와 인라인 스타일 속성 없음 |
| `web/chat/static/harness-composer.js` | Enter·Shift+Enter·조합 중 Enter, `/` 명령이 기존 화면 동작만 호출. 서명·확인·새 서버 경로 없음 |
| `web/chat/static/empty_state.js` | 환영 문구와 제안 칩. 칩 문구는 시나리오 이름만 사용하고 `openScenario`만 호출 |
| `web/chat/static/conversation_list.js` | 묶음 제목, `aria-current`, 검색 입력. 제목은 `textContent` |
| `web/chat/static/error_banner.js` | 기존 오류 문장과 `role="alert"`. 조치 문장을 같은 배너에 붙임 |
| `web/chat/static/app.js` | `sendDraft`, `renderConversations`, `renderAssistants`만. `assistant_id` 전송 경로는 서버가 붙이는 기존 래퍼 |
| `web/chat/tests/test_harness_composer.py` | LIVE-P584 키·비활성·명령·마크업 반복·칩 출처·금지 요소 |
| `security/properties.md` | 파일 끝에 LIVE-P584 행만 추가 |

작업 사본의 부모, 작업 시작 때 받은 `integration/r21`은 `c9b104425034feba49280dba40ca22e459713a04`이다. 보고서 작성 시점의 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `7d3293953bff22eacae3ba6ec497bd9d284fbef5`이다. 브랜치는 `q740-harness-composer`이다. 구현 커밋은 `84754f471c741ea19f9635bc12efa4013371093e`이다. 시험·화면 결과를 담은 보고서 커밋은 `2f9536c426aea10aa4a261bbc6b05ee0a09ba3fc`이다.

## 현재 동작

UI UX Pro Max를 조회했다. 검색이 고른 영상 히어로·외부 서체는 이 화면과 맞지 않아 계획서 §2의 기존 토큰, Pretendard, `textContent`·`createElement`, 키보드 조작, 4.5:1 대비를 따른다. 전송 기호 `↑`는 브리프가 지정한 문자다.

| 영역 | 현재 |
| --- | --- |
| 입력 | `index.html`의 `form#composer`와 `textarea#draft`, 제출 버튼 글자 `보내기`. `app.js` `sendDraft`가 제출을 막고 `/api/messages`로 보낸다. `a11y.js`는 Enter에서 `requestSubmit`하고, Shift+Enter와 `isComposing`은 그대로 둔다. `keyCode` 229는 보지 않는다. 자동 높이·원형 버튼·모드 고지 없음 |
| 빈 화면 | `#empty-state` 템플릿은 `아직 대화가 없습니다.`와 `시나리오를 선택해 대화를 시작하세요.`다. `empty_state.js`는 워크플로·대화의 시나리오 식별자를 버튼 글자로 만들고 `openScenario`를 호출한다. 실제 비서가 선택된 새 대화는 `TRY_LINES`를 입력창에만 채운다. 입력창은 항상 하단이다 |
| 대화 목록 | `conversation_list.js`가 `재생 워크플로`, `공식 시나리오`, 예시 묶음을 `li`로 두고 행은 카드형 버튼이다. 현재 행은 `aria-current="true"`. 검색 입력은 없다. 예시 묶음 제목은 `renderConversations`가 라이브면 `대화`, 아니면 `예시`를 넘긴다 |
| 비서 | 카탈로그 역할은 `로컬 예시` 또는 `실제 LLM · 모델명`이다. 화면 라디오는 `server.py`가 `app.js` 끝에 붙이는 `_ASSISTANT_SWITCH_JS`가 `renderAssistants`를 바꾼 결과다. 메시지 전송의 `assistant_id`도 그 래퍼가 붙인다 |
| 오류 | `#chat-error`는 `role="alert"`이고 `showChatError`가 `message` 또는 `message (code)`를 `textContent`로 넣는다. 조치 문장은 연결 실패 문구 안에만 있다. `#demo-error`는 메시지 오류 코드와 조치 문장을 따로 그린다 |
| q723 | 이 기준에는 내보내기 버튼과 단축키 도움말이 없다 |
| q736·q739 | 작업 사본의 `index.html`은 폼 입력창을 유지한다. `--chip`·`--frame`과 광장·감사 탭은 없다 |

레퍼런스: ChatGPT 클론은 가운데 환영 문구와 둥근 입력, OMP `/`는 명령 이름과 설명 목록, OMP 대기는 하단 입력, Open WebUI는 하단 입력과 오른쪽 패널이다. 현재 W2 1440은 사각 입력과 `보내기` 버튼, 카드형 대화 행이다.

## 구현

`index.html`과 `server.py`, `gateway/gateway`는 고치지 않았다. 스타일 링크와 스크립트 태그가 없으면 `conversation_list.js`가 `/static/harness-composer.css`와 `/static/harness-composer.js`를 한 번 붙인다. q736이 같은 태그를 넣으면 다시 붙이지 않는다. `--chip`과 `--frame`은 이 파일 맨 위의 `:root` 폴백이고 값은 `var(--surface-2)`, `var(--line)`이다.

입력창은 `form#composer`와 `textarea#draft`를 유지한다. 전송 버튼 글자는 `↑`, `aria-label`은 `보내기`, 크기는 44px, 모서리는 원이다. 필드 모서리는 28px이고 높이는 1행에서 6행까지다. 값이 비면 버튼은 비활성이다. Enter는 전송, Shift+Enter는 줄바꿈, `isComposing` 또는 keyCode 229의 Enter는 무시한다. 키 처리는 capture에서 먼저 끝낸다. 폼이면 기존 `requestSubmit`으로 `sendDraft`에 들어가고, q736 병합 뒤 폼이 아니면 `sendDraft`를 바로 부른다. `sendDraft`는 전송 뒤 높이와 고지를 맞춘다.

고지는 입력창 아래 한 줄이다. 이 서버는 `모드: 예시(not_configured)`라 화면 문구는 `예시 응답입니다. 서명은 오너 CLI가 합니다.`이다. `liveSelected()`가 참이면 `실제 비서 응답입니다. 서명은 오너 CLI가 합니다.`이다. 두 문장은 LIVE-P584 시험이 고정 문자열로 확인한다.

빈 화면은 `무엇을 할까요?`와 같은 입력창, 그 아래 칩이다. 칩 식별자는 W1, W2, W3, M1이고 문구는 대화 목록의 제목만 쓴다. 카탈로그 제목은 `W1 · 일정 조율과 회의 생성`, `W2 · 견적 조회·보증·결제·알림`, `W3 · 외부 MCP 조회와 공용 문서 병합`이다. M1 제목은 이 기준에 없어 칩을 만들지 않는다. 칩은 `openScenario`만 호출한다. 대화가 있으면 입력창은 스레드 하단으로 돌아간다.

`/`로 시작하면 입력창 위에 `role="listbox"` 목록이 열린다. 항목은 `/시나리오`, `/비서`, `/광장`, `/감사`, `/내보내기`이다. 위아래 키로 고르고 Enter로 실행하며 Esc는 목록만 닫는다. `aria-activedescendant`는 목록과 입력창에 같이 있다. 이 기준에는 광장 탭, 감사 탭, `#export-transcript`가 없어 세 명령의 설명이 `사용할 수 없음`이고 실행하지 않는다. 시나리오 하위 항목도 제목이 없으면 실행하지 않는다. 명령은 기존 `openScenario`, 비서 라디오, 탭 클릭, 내보내기 컨트롤 클릭만 부른다. 새 경로와 서명·확인은 없다.

대화 목록은 36px 행이다. 묶음 제목은 `재생 워크플로`, `공식 시나리오`, 대화 행이 있으면 `내 대화`이다. 검색은 `type="search"`이고 목록 `ul` 밖에 있다. 현재 행은 `aria-current="true"`, 굵은 글씨, 글자 `현재`이다. `app.js` 수정은 `sendDraft`, `renderConversations`, `renderAssistants` 안이다. 비서 행은 라디오를 유지하고 이름 옆에 `row.role`을 둔다. `assistant_id`는 서버가 붙이는 기존 래퍼가 넣는다.

오류 배너는 `#chat-error`의 `role="alert"`와 기존 `message`, `message (code)`를 유지한다. 문장에 `다시 시도`가 없으면 `잠시 뒤 다시 시도해 주세요.`를 같은 줄에 붙인다. 배너는 글자와 거부 색 테두리를 함께 쓴다.

기존 `web/chat/tests`의 기대 문자열은 바꾸지 않았다. 선택자 수정은 없다.

## 구현·시험·화면 비교

| 항목 | 결과 |
| --- | --- |
| `pytest web/chat -q -n 4` | 통과. 117 passed, 9.38s. `/home/box/gate-venv-t/bin/python` |
| `scripts/ci_gate.sh --only pytest` | 통과. 1624 passed, 0 failed, 1 skipped, 0 errors, 98s. `GATE_PYTHON=/home/box/gate-venv-t/bin/python`, `GATE_OUT=/tmp/q740-gate2`, OVERALL PASS. 변이 단계는 건너뜀 |
| 속성 정의 시험 | 위 게이트의 `gateway/tests`에 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`가 포함되어 통과. LIVE-P584는 `security/properties.md` 끝의 채팅 입력창 절 |
| `?scenario=W2` 1440 | 촬영. `handoff/ux-refs/after/q740-chat-W2-1440.png` 1440×900. `shot-url.sh` |
| `?scenario=W1` 1440 | 촬영. `handoff/ux-refs/after/q740-chat-W1-1440.png` 1440×900 |
| `?scenario=W2` 390 | 촬영. `handoff/ux-refs/after/q740-chat-W2-390.png` 390×844 |
| 밝은 테마·어두운 테마 | 확인. `#theme` 클릭으로 `data-theme`이 light와 dark로 바뀐다. 추가 촬영 `q740-chat-W2-dark-1440.png`, `q740-chat-W2-dark-390.png`. 같은 헤드리스 셸의 디버깅 포트로 찍었고 google-chrome은 쓰지 않았다 |
| 변이 검사 | 실행하지 않음. 필요하면 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다 |

첫 게이트 실행은 채팅 서버와 겹친 상태에서 `test_live_p506_scenario_roots_env_independence[M7-C]` 1건이 `gateway exited during startup`으로 실패했다. 1623 passed, 1 failed. 그 시험만 다시 실행하면 통과했다. 서버 PID 235485를 종료한 뒤 게이트를 다시 실행한 결과가 위 표의 1624 passed이다.

화면 비교. 기준 `ux-refs/current/chat-W2-1440.png`는 카드형 대화 버튼, 사각 입력, 글자 `보내기`이다. q740 W2 1440은 묶음 `재생 워크플로`·`공식 시나리오`, 36px 행, 검색 `대화 검색`, 현재 행 글자 `현재`, 모서리 28px 입력, 44px 원형 `↑`, 고지 `예시 응답입니다. 서명은 오너 CLI가 합니다.`이다. 오른쪽 세션 숫자와 가운데 메시지 내용은 기준과 같다. W1 1440은 같은 입력·목록이고 현재 행이 `W1 · 일정 조율과 회의 생성`이다. 390 폭은 기준과 같이 대화 본문과 하단 입력이 보이고, 전송은 원형 `↑`이다. 문서 `scrollWidth`와 `clientWidth`는 밝은 테마·어두운 테마 모두 390이다. 사이드바는 기존 좁은 화면 서랍으로 화면 왼쪽 밖에 있고 문서 가로 스크롤을 늘리지 않는다.

빈 화면은 `새 대화` 뒤 `q740-empty-1440.png`에서 확인했다. 가운데 문구는 `무엇을 할까요?`이고 입력창은 칩 위에 있다. 칩은 위 세 제목이다. 목록에 `내 대화`가 생긴다. `/` 입력은 `q740-slash-1440.png`에서 목록 다섯 줄이 입력창 위에 열린다. `/광장`, `/감사`, `/내보내기`는 `사용할 수 없음`이다.

측정값. 빈 입력의 전송 버튼 `disabled`는 true, `/`를 넣으면 false. 목록 role은 `listbox`, `aria-activedescendant`는 `command-option-0`. 행 계산 높이는 36px, 필드 `border-radius`는 28px이다.

채팅 서버는 `CHAT_PORT=18740`, PID 235485로 띄웠고 화면 측정 뒤에 그 PID만 종료했다.
