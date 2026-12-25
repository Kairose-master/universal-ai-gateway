# q463 대화 UI '새 대화' 항목 중복 정리

- 기준: integration/r21 `212b7cc`
- 브랜치: `q463-ui-newchat` (worktree `/workspace/kakao-gateway/wt-q463`). push하지 않았다.
- 변경 파일: `web/chat/static/a11y.js`, `web/chat/static/app.css`, `web/chat/tests/test_keyboard_access.py`

## 원인

`index.html`에서 '새 대화' 버튼(`#new-chat`)은 한 번만 렌더된다. JS가 이를 복제하지도 않는다. 사본은 반응형 서랍에서 생긴다.

- 폭이 860px 이하이면 사이드바(`#sidebar`)는 고정 위치 서랍이 된다. 서랍이 닫혀 있을 때는 `transform: translateX(-110%)`로 화면 밖에 밀려날 뿐 DOM과 렌더 트리에 그대로 남는다.
- 640px 이하에서는 `mobile.css`가 닫힌 서랍에 `visibility: hidden`을 걸지만, 641–860px 구간에는 이 규칙이 없다. `a11y.js`는 `inert`만 걸고 `aria-hidden`은 걸지 않는다.
- '새 대화'를 누르면 서랍이 닫히고, 화면에는 제목(h1) '새 대화'만 보인다. 하지만 DOM의 닫힌 서랍 안에는 `#new-chat` 버튼과 방금 만든 '새 대화' 목록 행이 남는다.
- Playwright `get_by_role` / `get_by_text`처럼 `inert`를 보지 않는 자동화는 800px에서 화면 밖의 이 사본들을 '보이는' 요소로 잡았다. 수정 전 측정: 800px에서 '새 대화' 클릭 뒤 닫힌 서랍 안 사본이 visibility visible, aria-hidden 없음으로 남았다.

## 수정

화면에 보이는 모습은 바꾸지 않았다. 숨은 쪽만 확실히 숨겼다.

1. `a11y.js` `syncDrawers()`: 좁은 화면에서 닫힌 서랍에 기존 `inert`와 함께 `aria-hidden="true"`를 건다. 서랍이 열리거나 넓은 화면이면 이 속성을 지운다.
2. `app.css` `@media (max-width: 860px)`: 닫힌 `.sidebar, .panel`에 `visibility: hidden`, `.open`에 `visibility: visible`을 준다. 지금까지 640px 이하에만 있던 규칙을 860px 이하 전체로 넓혔다. `mobile.css`는 그대로 둔다.

## 재현성 테스트

`web/chat/tests/test_keyboard_access.py::test_q463_new_chat_item_is_exposed_exactly_once`

- `index.html`에서 텍스트가 '새 대화'인 컨트롤이 정확히 1개(`#new-chat`)인지 단언한다.
- node vm에서 `a11y.js`를 돌린다. 넓은 화면과 열린 서랍에서는 사이드바가 노출되고(inert·aria-hidden 없음), 닫힌 서랍에서는 `inert`와 `aria-hidden="true"`가 함께 걸리는지 확인한다.
- `app.css` 860px 이하 구간에 닫힘 hidden / 열림 visible 규칙이 있는지 확인한다.

## 테스트 결과

실행: `gateway/.venv/bin/python -m pytest -q web` (worktree 루트에서 실행)

| 상태 | 결과 |
|---|---|
| 수정 후 | **105 passed** (15.1s) |
| 수정 전 코드 + 새 테스트 | 1 failed (`test_q463_…`, 닫힌 서랍 `ariaHidden: None`), 104 passed |

브라우저 확인(Playwright + Chromium으로 로컬 서버를 띄우고 측정. 리포에는 넣지 않음):

- 800px·390px에서 '새 대화'를 누른 뒤 닫힌 서랍 안의 `#new-chat`과 '새 대화' 행은 aria-hidden·inert·visibility hidden 상태다. `get_by_role("button", name="새 대화")`는 0개다. 서랍을 다시 열면 정확히 1개가 잡히고 `aria-hidden`은 지워진다.
- 1280·800·390px에서 첫 화면과 서랍을 연 화면의 스크린샷 SHA-256이 수정 전과 같다. 보이는 화면은 바뀌지 않았다.

## 남은 점(이번 범위 밖)

- 넓은 화면에서는 '새 대화'를 누르면 `#new-chat` 버튼과 새로 생긴 목록 행 '새 대화'(배지 '예시' 포함)가 둘 다 화면에 보인다. 이 둘은 숨은 사본이 아니라 서로 다른 항목이라 그대로 두었다. 녹화 스크립트는 `#new-chat` 또는 `get_by_role("button", name="새 대화", exact=True)`로 잡기를 권한다. 행 제목을 바꾸려면 별도 결정이 필요하다.
- 서버의 예시 대화는 프로세스 메모리에 쌓인다. 같은 서버로 여러 번 녹화하면 '새 대화' 행이 계속 늘어난다. 녹화 전에 서버를 재시작해야 한다.
