보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/app.js` | 지정된 네 함수의 입력 정제와 게이트웨이 행 연결 |
| `web/chat/static/harness-stream.js` | 판정, 접힘, 해시, 응답 대기 및 클릭 시 복사 |
| `web/chat/static/harness-stream.css` | 메시지 배치, 키보드 포커스, 모션 설정 |
| `web/chat/tests/test_harness_stream.py`, `security/properties.md` | LIVE-P581 정의와 시험 |

기준 `wt-int21 HEAD`와 작업 브랜치의 시작점은 `c9b104425034feba49280dba40ca22e459713a04`다.

## 기존 DOM

| 함수·파일 | 태그·클래스 | data 속성 |
| --- | --- | --- |
| `renderMessage` | `article.message.<role>`, 조건부 `.selected`, `div.who`, 예시 `span.badge`, `p.fallback-line` | 메시지 `data-id` |
| `roleLabel` | 사용자·에이전트·도구 텍스트를 `.who`에 넣는다 | 없음 |
| `messageBody` | 일반 `p`, 라이브 비서 `div.md` | 없음 |
| `toolCallList` | `tool_calls`의 객체를 고른다 | 없음 |
| `toolCallBlock` | 닫힌 `details.tool-call > summary + pre` | 없음 |
| `gatewayCards`, `verdict.js` | `.verdict-card.tone-*`, `.verdict-icon`, `.verdict-main`, `.verdict-head`, `.verdict-title`, `.verdict-tool`, `.verdict-reason`, `.verdict-code`, 대기의 `.approval-view` | `data-tone`, 대기의 `data-readonly`, 승인 세부 항목의 `data-fact` |
| `markdown.js` | 프래그먼트의 `p`, `ul`, `ol`, `li`, `strong`, `em`, `br`, `code`, `pre > code` | 없음. 펜스의 언어 정보도 DOM에 남기지 않는다 |

계획서 전체와 지정 레퍼런스 네 장을 확인했다. OMP에서는 도구의 입력과 출력 경계 및 모노스페이스 프레임을, Canvas와 Open WebUI에서는 사용자 말풍선의 위치, 비서 저자 표시와 동작 줄을 참고했다. UI UX Pro Max의 디자인 시스템 및 반응형·포커스 지침을 조회했다.

## 구현과 감사 경계

- 비서 본문의 동작 줄은 화면의 본문을 복사한다. 해시가 여럿이면 중복을 제거하고 원본 해시를 줄바꿈으로 이어 복사한다. 프레임 요약에는 `sha256:` 표기 뒤 첫 8자를 넣는다. 클립보드 쓰기는 버튼 활성화에만 연결하며 성공 문구를 1.5초 뒤 되돌린다.
- 라이브 판정은 `message.gateway`를 읽는다. W1·W2 재생은 메시지 ID와 감사 행 순번을 대조한다. 대기 입력은 도구명과 승인 해시가 맞는 기존 승인 카드에서 가져온다. 인자 자료가 없는 행은 입력 영역에 `인자 정보 없음`을 표시한다. 판정과 사유는 공통 마스킹을 거쳐 표시하며, 마스킹 대상이 섞인 구조화 값은 생략한다.
- 현재 전송 경로는 단일 JSON 응답을 받는다. 기존 `sendJSON` 호출에서 메시지 요청을 기다리는 동안 상태와 커서를 표시하고 요청이 끝나면 그 노드를 제거한다.
- 마크다운 렌더러가 펜스의 언어 정보를 DOM에 전달하지 않아 CSS로 기본 라벨 `텍스트`를 붙였다.
- q736 합류 때 `harness-stream.css`와 `harness-stream.js`의 q737 내용을 취한다. 브라우저 점검에는 q736의 셸 자산과 `gw:view` 이벤트 한 줄을 루프백 임시 프록시에서 결합했다.

## 검증

| 항목 | 실행 결과 |
| --- | --- |
| LIVE-P581 Node 렌더 | 사용자·비서·허용·대기·거부 마크업 두 번 일치. 거짓 본문의 `decision: allow`와 별개로 게이트웨이 판정·사유 보존. 허용 닫힘, 대기·거부 열림. 마스킹 대상 0건. 복사 줄 이외 버튼, 폼, 외부 주소 속성, 인라인 스크립트 0건 |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 112건 통과. 기존 스트림 조각·마크다운 XSS 시험 포함. 기존 시험 파일 수정 0건 |
| `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py` | 117건 통과 |
| Headless Chromium 키보드와 복사 | Enter와 Space로 접기·펼치기, Enter로 본문과 전체 해시 복사, 성공 문구와 복귀 확인 |
| Headless Chromium 응답 대기와 코드 | 로컬 응답을 지연시켜 대기 문구, 커서, 모션 감소, 응답 뒤 제거를 확인. 라이브 마크다운의 코드 프레임과 기본 라벨 확인. 브라우저 예외 0건 |
| Headless Chromium 레이아웃 | W2 1440px·390px의 밝은·어두운 테마에서 페이지와 스트림 가로 넘침 각각 0px. 사용자 최대 폭 70%, 오른쪽 정렬, 비서 본문 테두리 0px. 판정 배지 최소 대비 5.10:1 및 8.08:1. 프레임 9개의 기본 접힘 상태 확인 |

전체 게이트는 `GATE_PYTHON=/home/box/gate-venv-t/bin/python`으로 실행했다. 첫 실행에서 `M9-D` 하위 프로세스가 25초 제한에 걸렸다. `GATE_JOBS=2`로 재실행한 `scripts/ci_gate.sh --only pytest`는 1624건 통과, 1건 건너뜀, 예상 실패 29건으로 통과했다.

## 화면 비교

캡처는 `/workspace/kakao-gateway/handoff/ux-refs/after/`에 저장했다. 밝은 테마 세 장에는 지정된 `shot-url.sh`를 사용했다.

| 기준 화면 | 캡처 | 비교 |
| --- | --- | --- |
| `current/chat-W2-1440.png` | `q737-chat-W2-1440.png` | 평문으로 표시하던 결제 도구와 판정을 프레임 제목의 대기 배지 및 T2 칩으로 옮겼다. 금액 인자, 사유 코드, `owner-B · 02_PAY · 5c0cc556` 요약이 승인 카드 위에 보인다. |
| `current/chat-W1-1440.png` | `q737-chat-W1-1440.png` | 기밀 해제 보류 문장은 비서 본문에 남고, 아래 프레임에 대기 배지와 `held_pending_declassification`이 보인다. 뒤따르는 일정 도구 행은 거부 배지를 표시한다. |
| `current/chat-W2-390.png` | `q737-chat-W2-390.png` | 결제 대기 프레임과 펼쳐진 입출력, 해시 요약이 한 열에 들어간다. 가로 넘침은 0px이다. |
| W2 밝은 테마 캡처 | `q737-chat-W2-1440-dark.png`, `q737-chat-W2-390-dark.png` | 제목, 대기 배지, 펼쳐진 입출력 및 요약이 어두운 테마에서도 구별된다. |

## 커밋

- 화면 구현 `6f07b276977af8c55a2eeca6bf38091670779e3f`
- LIVE-P581 정의와 시험 `1c09fef1f171b5ae66f8369c31afc9f02a350d97`
- 마크다운 경계와 도구 입력 보완 `e51d231be3883b79e785655b95662a0dbe91378f`

이번 변경의 판정 출처와 DOM 계약은 LIVE-P581로 검증하며 q737 범위에서 별도 변이 검사는 필요 없다. 통합 변이 검사는 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 절차를 따른다.

검증 결과를 기록한 보고서 커밋은 `b1ba1abac8989502d83b34deffd863b9c9ff852e`다.
