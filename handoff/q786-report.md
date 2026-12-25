보안 감사 대상

기준 `wt-r21` HEAD(작업 시작): `344f705a07cebe9f242cffe7235921fc64ec7d4f`
이 커밋은 `f10a873`의 자손이다. 작업 중 `wt-r21`은 `eef1b500f8a3f27c30d8375fca43cd6f94166da8`까지 움직였다. 이 브랜치는 `integration/r21` `8609b2a90ebee341b8877c6f78043b03daa6f761`에서 갈라졌고 재배치하지 않았다.
브랜치: `q786-ui-chat-thread-cards`
초안 커밋: `8b816e3096325561f20ca516235e9f7e807c8e0f`
구현 커밋: `d4afdb319a6f263af14e54f6065c55f932163ab5`
보고서·스크린샷 커밋: `37b4b0b3c0313b07f12e578c29cc93dc234d229c`

## 변경 파일과 감사 지점

| 파일 | 감사자가 볼 지점 |
| --- | --- |
| `web/chat/static/app.js` | 사용자 말은 `.user-bubble`, 비서는 아바타와 본문. `kg-theme`를 읽고 쓴다. `/api/live-state`가 404이면 폴링을 멈춘다. 승인 URL과 승인 버튼을 추가하지 않았다. |
| `web/chat/static/cards.css` | 규격 §2 토큰. 색 리터럴은 토큰 정의에만 있다. `app.js`가 `link#chat-cards-css`로 `/static/cards.css`를 붙인다. `index.html`은 수정하지 않았다. |
| `web/chat/static/reasons.js` | 배지 `✓ 허용` `⏳ 확인 대기` `✕ 거부` `ℹ`. 사유 다섯 줄. `paymentSummary`는 표시 문자열만 만든다. |
| `web/chat/static/verdict.js` | `decision`으로 tone을 정한다. 대기 제목은 `확인 대기`. 결제 도구일 때만 요약을 붙인다. 상세 `details`는 하나이고 복사 버튼만 있다. |
| `web/chat/static/harness-stream.js` | 도구 프레임 배지, 접기 화살표, 빈 본문 `기록 없음`, 결제 요약. |
| `web/chat/static/harness-panel.js` | 광장 관찰은 같은 `liveStateUi` 루프를 쓴다. 링크는 `/mesh/` 하나다. |
| `web/chat/display.py`, `web/chat/view.py` | 금액·받는 곳 요약 HTML. 판정 필드와 감사 루트 계산은 그대로다. 서버 응답 코드는 그대로다. |
| `web/chat/tests/test_thread_cards.py` | LIVE-P633 네 노드. |
| `web/chat/tests/test_verdict_card.py`, `test_screen.py`, `test_harness_stream.py`, `test_harness_panel.py`, `test_harness_verdict.py` | 배지 문구만 새 어휘로 맞췄다. 판정 의미, 진행 문자열, `OFFICIAL_ROOTS`는 그대로다. |
| `security/properties.md` | LIVE-P633 행. |
| `handoff/ux-refs/after/q786-chat-*.png` | W2 화면. |

손대지 않은 파일: `index.html`, `app.css`, `mobile.css`, `server.py`, `gateway/gateway`, `markdown.js`, `harness-stream.css`, `harness-verdict.css`, `harness-panel.css`, 데모 트레이스. `theme.js`는 만들지 않았다. 화면 뼈대의 스크립트 연결은 q785 범위다.

## 카드와 그리는 함수

| 종류 | 함수 | 화면 |
| --- | --- | --- |
| 사용자 말 | `renderMessage` | `article.message.user` 안의 `.user-bubble`. 역할 이름은 `.sr-only`. |
| 비서 말 | `renderMessage`, `GatewayStream.author`, `messageBody` | 원형 이니셜 `.stream-avatar`. 본문은 `.stream-body`. 말풍선 배경 없음. |
| 마크다운 | `markdown.js` `renderMarkdown` | 라이브 비서 본문만. 이 파일은 수정하지 않았다. |
| 도구 호출 | `gatewayCards`, `toolCallBlock`, `GatewayStream.toolFrame` | 머리줄에 도구 이름, 배지, 위험 등급. 입력·출력은 `details`. 빈 입력은 `기록 없음`. |
| 판정 카드 | `verdictView`, `renderVerdictCard` | `decision`이 allow·pending·deny. 배지는 `✓ 허용` `⏳ 확인 대기` `✕ 거부`. |
| 확인 대기 | `mountApprovalCard`, `renderApprovalView`, `view.render_approval_card` | 클래스 `verdict-card tone-pending` 또는 `approval-card wait-card`. 왼쪽 `--wait` 띠. |
| 결제 요약 | `reasons.paymentSummary`, `display.payment_summary`, `appendPaymentSummary`, `payBlock`, `_payment_summary_html` | 도구 이름에 `payment`가 있을 때만. 금액은 천 단위, 없으면 `확인 필요`. |
| 패널 대기 | `sectionPending` | 같은 `renderApprovalView`. |
| 감사 배지 | `sectionAudit`, `DECISION_LABEL` | `✓ 허용` `⏳ 확인 대기` `✕ 거부`. |
| 폴링 | `liveStatePollPlan`, `runLivePoll`, `refreshRelayErrors`, `paintLiveStateNotice`, `ensureLiveStateLoop` | 404는 정지와 `실시간 상태 없음`. 503은 지연을 두 배, 상한 30000ms. |
| 사유 | `reasons.js` `explain` | 코드가 표에 없으면 빈 문자열. `verdict.js`는 그때 기존 표를 쓴다. |

## 문제 12

W2 선택 메시지의 도구 카드와 승인 카드는 금액 `30,000 KRW`, 받는 곳 `확인 필요`다. 스크린리더 문구는 `결제 요약. 금액 30,000 KRW. 받는 곳 확인 필요.`다. 입력 JSON은 접힌 `details`에 `{"amount": 30000, "currency": "KRW"}`로 남아 있다. 트레이스 원문은 고치지 않았다.

오른쪽 패널의 `pending_t2` 행에는 `args`가 없다. 그 카드의 금액과 받는 곳은 `확인 필요`다. 서버 JSON의 키는 유지했다.

S3 결제 카드는 `30,000 KRW`와 `mock-merchant-01`이다. `gw.message.send`에는 결제 요약을 붙이지 않는다. 감사 루트는 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다.

## 문제 13

`/api/live-state`가 404이면 `liveStatePollPlan`이 `stop`과 문구 `실시간 상태 없음`을 반환한다. 상태 막대에 그 문구를 한 번 붙이고 다음 요청을 예약하지 않는다. 503이면 지연이 1000, 2000, 4000, 8000, 16000, 30000밀리초로 늘고 30000을 넘지 않는다. 200이면 지연이 1000밀리초로 돌아가고 문구를 지운다. 상태 코드가 없으면 기본 지연으로 한 번만 이어 가고 예외를 내지 않는다. 서버의 404·503은 `server.py`에 그대로 있다.

채팅 서버 로그에서 W2 첫 로드는 `GET /api/live-state` 404가 한 번이었다. 화면 상태 막대 텍스트에 `실시간 상태 없음`이 있다.

문제 13의 오른쪽 광장 탭을 `/plaza/`에 잇는 마크업은 `index.html`에 있다. 그 파일은 q785 범위라 고치지 않았다. 패널의 메모리 지도 링크는 `/mesh/` 하나다. LIVE-P583이 이 목록을 고정한다.

## 배지와 말풍선

카드 배지는 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`다. 정보 배지는 `ℹ`다. 사유 문장은 규격 §3과 같다. `waiting_confirm`은 `주인 확인을 기다림`, `missing_owner_signature`는 `주인 서명이 없어 거부`, `not_your_confirmation`은 `다른 주인의 확인 차례라 거부`, `no_write_down`은 `더 낮은 등급에는 쓸 수 없어 거부`, `not_owner`는 `주인이 아니라 거부`다.

진행 줄 `주인 확인 ⏳ 대기`는 기존 시험이 고정한 문자열이라 그대로 두었다. 카드 배지와 진행 줄은 다른 자리다.

사용자 글의 계산된 스타일은 배경 `rgb(27, 31, 38)`(`--surface-2`), 모서리 24px, 왼쪽 여백 auto다. 비서 아바타는 32×32, 모서리 999px, 이니셜 `에`다. 규격 §4의 확인 버튼과 다른 주인 시도 버튼은 넣지 않았다. LIVE-P104와 LIVE-P582가 폼, 승인 호출, 복사 버튼 이외의 버튼을 금지한다.

## 스크린샷

서버는 `127.0.0.1:18766`, `?scenario=W2`. 테마는 로드 전에 `localStorage` 키 `kg-theme`로 넣었다. 뷰포트 대기는 `networkidle`을 쓰지 않았다. 실시간 요청이 남아 있으면 그 대기가 끝나지 않는다. `domcontentloaded` 뒤에 `.pay-summary`와 `.statusbar-live`를 기다렸다. 찍은 뒤 그 서버만 종료했다.

| 파일 | 크기 | 확인한 값 |
| --- | --- | --- |
| `handoff/ux-refs/after/q786-chat-1440-dark.png` | 1440×810 | `data-theme=dark`, 금액 `30,000 KRW`, 상태 막대에 `실시간 상태 없음` |
| `handoff/ux-refs/after/q786-chat-1440-light.png` | 1440×810 | `data-theme=light`, 같은 금액과 문구 |
| `handoff/ux-refs/after/q786-chat-390-dark.png` | 390×810 | 다크. 금액과 받는 곳이 세로로 쌓임 |
| `handoff/ux-refs/after/q786-chat-390-light.png` | 390×810 | 라이트. 같은 카드 |
| `handoff/ux-refs/after/q786-chat-1440-dark-hero.png` | 카드 요소 704×862 | 도구 머리줄, 접힌 입력 JSON, 큰 금액, 왼쪽 대기 띠 |

1440 뷰포트는 결제 카드로 스크롤했다. 사용자 말풍선은 그 위로 약 750px에 있어 이 네 장에는 보이지 않는다. 같은 페이지에서 사용자 `article`만 따로 재면 오른쪽 말풍선과 원형 아바타가 있다.

## 레퍼런스와 비교

레퍼런스는 `/workspace/kakao-gateway/handoff/ux-refs/`의 omp, chatgpt, current를 열어 봤다.

| 항목 | 레퍼런스에서 본 것 | 이번 화면 |
| --- | --- | --- |
| 사용자 말 | `chatgpt/openai-canvas-hero.png`의 오른쪽 회색 말풍선 | `.user-bubble`, 다크 `--surface-2`, 모서리 24px, 오른쪽 정렬 |
| 비서 답변 | 같은 이미지의 원형 로고와 말풍선 없는 본문 | 32px 원, 이니셜, 본문 배경 없음 |
| 도구 프레임 | `omp/omp-tui-run.png`의 테두리, 명령, 모노 출력 | 1px `--border`, 도구 이름 모노, 배지, `▸`/`▾`, `pre` |
| 하단 상태 | OMP의 모노스페이스 상태 줄 | 기존 막대에 `실시간 상태 없음`을 모노로 붙임 |
| 결제 금액 | `current/chat-W2-1440.png`는 인자 JSON 한 칸 | 스레드 카드에 `30,000 KRW`와 `확인 필요`를 따로 표시. JSON은 접힌 블록에 남음 |
| 대기 배지 | current 화면의 `승인 대기` | 카드 제목 `⏳ 확인 대기` |
| 확인 버튼 | 규격 §4와 OMP ask 카드의 버튼 | 채팅 카드에는 복사 버튼만 있다. 승인 버튼은 넣지 않았다 |
| 사이드바 `광장` | 규격은 `/plaza/`, `감사`는 `/plaza/#audit` | `index.html`은 이 브리프 밖이다. 패널 링크는 `/mesh/` |
| 테마 키 | 규격의 `kg-theme`와 `theme.js` | `app.js`가 `kg-theme`를 쓴다. `theme.js` 연결은 q785 |

## 시험

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py gateway/tests/test_report_commit_shas.py -q -n 4` | exit 0. 253 passed |

`web/chat/tests/test_screen.py`의 S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`은 바꾸지 않았다. 시험이 그 값을 통과했다.

이 브리프는 시나리오 감사 루트를 새로 만들지 않았다. M1 18단계와 S1~S3 핀을 움직일 입력이 없다. 같은 시드 재현 시험은 기존 화면 시험이 담당한다. 결함으로 `xfail`을 단 시험은 없다.

변이 검사(`ci_gate.sh` mutants, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`)는 실행하지 않았다. `gateway/gateway` 변경이 없다. 필요하면 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.
