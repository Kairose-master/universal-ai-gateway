보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/index.html`, `harness-shell.css`, `mobile.css` | 기존 ID, 접힌 세부 정보의 감사 루트 순서, 모바일 서랍, 로컬 자원, 폼 제출 제거 |
| `web/chat/static/app.js`, `harness-shell.js` | 화면 데이터에서 읽는 판정과 해시, DOM 텍스트 렌더링, 전송과 키보드 동작 |
| `web/chat/static/harness-stream.css`, `harness-stream.js`, `harness-verdict.css`, `harness-panel.css`, `harness-panel.js`, `harness-composer.css`, `harness-composer.js` | 후속 브리프용 한 줄 주석 파일 |
| `web/chat/tests/test_harness_shell.py`, `security/properties.md` | LIVE-P580 시험과 정의 연결 |

기준 `wt-int21 HEAD`와 `integration/r21`은 모두 `c9b104425034feba49280dba40ca22e459713a04`다.

## 기존 화면

| 파일·영역 | 기존 토큰과 DOM ID |
| --- | --- |
| `app.css` 기본 면과 글자 | `--bg`, `--surface`, `--surface-2`, `--ink`, `--muted`, `--line`, `--accent`, `--accent-ink`, `--code-bg`, `--shadow` |
| `app.css` 판정 | `--ok`, `--deny`, `--replay`, `--pending`, `--pending-bg`, `--pending-border`, `--ok-bg`, `--ok-border`, `--deny-bg`, `--deny-border` |
| `app.css` 폭 | `--sidebar: 280px`, `--panel: 332px` |
| 앱과 레일 | `app`, `sidebar`, `close-sidebar`, `new-chat`, `conv-label`, `conv-list`, `assistant-label`, `assistant-list`, `backdrop` |
| 대화 머리와 스트림 | `open-sidebar`, `open-panel`, `thread-title`, `thread-meta`, `thread-roots`, `theme`, `toggle-panel`, `workflow-tabs`, `messages`, `empty-state`, `chat-error`, `demo-error` |
| 입력과 패널 | `composer`, `draft`, `panel`, `close-panel`, `show-end`, `panel-body` |
| `mobile.css`, `a11y.css`, `a11y.js` | 860px 서랍과 640px 폭 보정, 포커스 테두리, Esc 닫기와 포커스 복귀, Enter 전송 |

계획서 전체와 지정한 화면 세 장을 확인했다. OMP의 하단 모노스페이스 표시줄과 Canvas의 한 줄 머리 구조를 참고했다. UI UX Pro Max의 디자인 시스템과 반응형·포커스 지침을 조회했다. 기준 브랜치의 정적 화면에는 q723 내보내기와 단축키 도움말이 없다.

## 구현 확인

- 구현·시험 커밋은 `38112ae711c9f4707748216bc8c9b5b7d0327d20`다. 이 커밋에 수용 기준의 파일이 모두 포함되어 있다.
- `app.js`의 기준 대비 차이는 `renderThread` 끝의 이벤트 발행 한 줄이다. 예시 대화는 기존 렌더링과 패널 갱신이 끝난 뒤 셸에서 같은 이벤트를 발행한다. 비서 ID와 역할은 기존 부트스트랩 목록에서 읽는다.
- 재생 판정은 화면 응답의 전체 트레이스 행에서 센다. 예시·라이브 대화에서는 메시지의 게이트웨이 판정 행을 쓴다. W1은 허용 16·대기 1·거부 1, 감사 체인 `27183bff`다. W2는 허용 5·대기 2·거부 2, 감사 체인 `559f7888`이다. 두 화면의 시드는 42다.
- `세부`를 열면 W2의 첫 줄에 `audit_root`, 둘째 줄에 결제 흐름 루트가 나온다. 응답에 집계된 최고 오염도 값이 있는 경우에만 표시한다. 브라우저에서 개별 행의 오염도를 합성하지 않는다.
- 390px에서 양쪽 서랍의 키보드 열기, Esc 닫기, 트리거로의 포커스 복귀를 확인했다. 서랍이 열리면 상태 표시줄도 포커스에서 빠진다. 닫힌 상태에서는 방향키로 상태 표시줄을 가로로 읽을 수 있다. 문서 가로 넘침은 0px이다.
- 예시 대화에서 Enter와 보내기 버튼으로 각각 메시지를 전송했다. 비서를 바꾼 뒤 머리와 상태 표시줄에서도 이름이 갱신됐다. 브라우저에서 자바스크립트 예외는 0건이었다.
- 새 토큰 5개는 `harness-shell.css`에 있다. 데스크톱 레일은 248px, 패널은 340px이다. 상태 표시줄은 두 테마에서 28px이며 시스템 모노스페이스 12px을 쓴다. 상태 표시줄의 본문 글자 대비는 밝은 테마 16.18:1, 어두운 테마 14.39:1이다. 기호와 구분자 중 최저 대비는 각각 5.53:1과 7.58:1이다.
- 기존 시험 선택자는 변경하지 않았다. 860px 셸 규칙을 `harness-shell.css`에 두고 `mobile.css`의 단일 640px 미디어 범위를 유지했다. 정적 문서와 런타임의 폼 요소는 0개다. 전송 이벤트는 기존 JSON 요청 함수에 연결한다.

## 스크린샷 비교

현재 화면은 PNG의 머리 경계선과 입력창 위쪽 여백에서 읽었다. 변경 화면은 동일한 뷰포트의 Chromium에서 `.thread-bar`와 `#messages`의 높이를 측정해 픽셀 단위로 반올림했다. 대화 영역에는 입력창과 상태 표시줄 높이를 포함하지 않는다.

| 기준 캡처 | 변경 캡처 | 머리 높이 | 대화 영역 높이 |
| --- | --- | --- | --- |
| `chat-W2-1440.png` | `q736-chat-W2-1440.png` | 153 → 48px, 105px 감소 | 628 → 691px, 63px 증가 |
| `chat-W1-1440.png` | `q736-chat-W1-1440.png` | 114 → 48px, 66px 감소 | 667 → 691px, 24px 증가 |
| `chat-W2-390.png` | `q736-chat-W2-390.png` | 281 → 48px, 233px 감소 | 448 → 636px, 188px 증가 |

지정 스크립트로 1440×900과 390×844의 밝은 테마를 촬영했다. 브라우저 검증에서 테마 버튼으로 바꾼 W2의 어두운 테마도 `q736-chat-W2-dark-1440.png`에 남겼다. 캡처는 `/workspace/kakao-gateway/handoff/ux-refs/after/`에 있다. 서버는 루프백에서 실행하고 검증마다 해당 서버 PID만 종료했다.

## 시험 결과

| 검증 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 113건 통과. LIVE-P524 계열과 LIVE-P580 포함 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` | 117건 통과 |
| `scripts/ci_gate.sh --only pytest` | 최초 실행은 1624건 통과, 1건 건너뜀. 재실행은 세션 잠금 시험 한 건이 시간 초과됐다. 해당 시험은 단독 실행에서 통과했다. 작업자 2개로 실행한 전체 게이트는 1624건 통과, 1건 건너뜀, 실패 0건이다 |
| `git diff --check` | 공백 오류 0건 |

변이 검사 필요 여부는 q736 단독으로는 불필요로 기록한다. 변경은 채팅 정적 자원과 시험·문서에 있으며 게이트웨이 판정 코드에는 변경이 없다. 변이 단계는 실행하지 않았다.

커밋은 `q736-harness-shell`에만 남겼다. 푸시와 배포는 하지 않았다.
