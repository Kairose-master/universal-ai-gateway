보안 감사 대상

- `web/chat/static/verdict.js`의 게이트웨이 판정 표시, 확인자 출처, 상세와 해시 복사
- `web/chat/static/harness-verdict.css`의 상태 표시와 반응형 배치
- `web/chat/static/app.js`의 `mountApprovalCard` 재생 행 연결
- `web/chat/tests/test_harness_verdict.py`와 `security/properties.md`의 LIVE-P582 검증
- `web/chat/tests/test_screen.py`의 기존 조회 전용 검사 선택자

기준 `wt-int21 HEAD`는 `c9b104425034feba49280dba40ca22e459713a04`다.

## 기존 카드

| 경로 | DOM | 표시 필드 |
| --- | --- | --- |
| 메시지 판정 | `.verdict-card > .verdict-icon + .verdict-main` | 판정, 도구, 사유 문장과 코드 |
| 판정 내부 및 오른쪽 패널 대기 | `section.approval-view > p + dl + p` | 대기 제목과 위험 등급, 금액·수신처(있을 때), 도구, 위험 등급, 등급, taint, 서명 안내 |
| 재생 메시지 대기 | `article.approval-card > h3 + p + dl`과 선택 문단 | 제목, 재생 안내, 이후 승인 안내(있을 때), 도구, 전이, 위험 등급, 사유, 행위자, 인자, action_hash. S1~S3 서버 카드에는 BLP, Biba, taint, marking 전후, 시나리오, seed, 단계, args_hash, 출처도 값이 있는 경우 들어간다. |

계획서 전체와 W2 기준 화면, OMP advisor 메모, OMP 질문 카드를 확인했다. 메모와 질문 카드가 제목과 본문을 구분하는 방식을 참고했다.

## 감사 확인 사항

- `TONES`, `REASONS`, `verdictView` 판정 계산을 유지했다. 표시 제목에 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`를 쓰고, 기존 사유 문장과 코드를 같은 제목 줄에 배치했다. 좁은 화면에서는 줄바꿈한다.
- 재생 승인 자료와 오른쪽 패널 대기 목록은 대기 상태가 정해진 자료다. 명시된 decision이 있으면 그 값을 따른다. 실시간 판정 카드는 기존대로 `message.gateway`를 읽는다. W1·W2 재생의 허용·거부 메시지는 표시용 판정 행이 없어 기존 메시지 본문으로 표시된다.
- 확인자 칩은 투영된 행의 `owner_id`를 우선 사용하고, 값이 없으면 같은 행의 `actor_id`를 사용한다. 두 필드가 비어 있는 행에서는 칩을 숨긴다. 기밀 해제 요약의 등급 전이는 행에 `source_conf`와 `destination_conf`가 모두 있을 때 표시한다. W1 재생 행에는 목적지 등급이 없으므로 기존 사유 문장을 표시한다.
- 상세는 기본으로 접힌 `details`다. 서버가 화면용으로 투영한 값과 해시를 그대로 사용하고, 인자 객체는 JSON으로 표시한다. 서버의 키 가림과 기밀 투영 경로를 유지했다. 복사 버튼의 클릭 핸들러는 해시만 클립보드에 쓰며 서명 안내는 카드 아래에 표시한다.
- 오너 승인을 기다리는 사유는 기존 문장에 미실행 안내가 있다. 기밀 해제 보류처럼 해당 안내가 사유에 없을 때 기존 `PENDING_NOTE`를 표시한다. 재생의 이후 승인 안내는 요약 아래에 두고 재생 출처 안내는 상세로 옮겼다.
- `mountApprovalCard`는 재생의 구조화된 표시 필드로 DOM을 만들며 기존 조회 전용 선택자에 해시 복사 버튼 예외를 적용한다. `test_screen.py`의 대응 선택자에서 `button`을 `button:not([data-copy])`로 바꿨다. LIVE-P104의 시험 파일과 기대값은 유지했다.

## 화면 비교

캡처는 공유 `handoff/ux-refs/after/`에 저장했다. 브랜치의 `index.html` 소유권을 지키기 위해 루프백 프록시가 캡처용 응답에 q736의 스타일 링크 한 개를 삽입했다. 서버와 브라우저는 로컬에서 실행했다.

| 화면 | 이전 → 이후 | 관찰 |
| --- | --- | --- |
| W2 1440×900 | `current/chat-W2-1440.png` → `after/q738-chat-W2-1440.png` | 7행 상시 표시가 요약, 진행 단계, owner-B 확인 칩과 접힌 상세로 바뀌었다. 이후 승인 안내가 남아 있으며 아래 허용 메시지 본문이 보인다. |
| W1 1440×900 | `current/chat-W1-1440.png` → `after/q738-chat-W1-1440.png` | 기밀 해제 사유, 진행 단계, owner-A 확인 칩을 먼저 읽을 수 있다. 전체 해시는 상세를 펼치면 표시된다. |
| W2 390×900 | `current/chat-W2-390.png` → `after/q738-chat-W2-390.png` | 폭에 맞춰 사유와 코드, 단계가 줄바꿈한다. 닫힌 카드에서는 서명 안내까지 보인다. |
| 어두운 테마 | `after/q738-chat-W1-dark-1440.png`, `after/q738-chat-W2-dark-1440.png`, `after/q738-chat-W2-dark-390.png`, `after/q738-chat-W2-dark-details-390.png` | 닫힌 상태와 펼친 상세를 확인했다. 카드 제목·사유·상세 제목·서명 안내의 측정 대비 최솟값은 밝은 테마 5.10:1, 어두운 테마 6.94:1이다. |

Chromium headless에서 W1·W2 데스크톱과 W2 모바일을 두 테마로 확인했다. 요약의 키보드 포커스 표시를 확인했다. Enter로 상세를 열고 Tab으로 복사에 이동한 뒤 Enter로 실행했다. 클립보드 내용은 표시된 71자 전체 해시와 같았고 복사 중 네트워크 요청은 0건이었다. W2 390폭의 문서와 카드에 상세를 닫거나 펼쳤을 때 가로 넘침이 없었다.

## 시험과 커밋

| 확인 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 115개 통과. LIVE-P104와 LIVE-P582 포함. |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` | 117개 통과. |
| LIVE-P582 네 입력 | 허용·대기·거부·기밀 해제 보류에서 DOM 재현성, 거짓 모델 본문 독립성, 인자 JSON과 해시 보존, 조회 전용 컨트롤, 확인자 부재 시 칩 생략, 복사 클릭을 시험했다. |
| `scripts/ci_gate.sh --only pytest` | 통과. 1624개 성공, 1개 건너뜀, 실패 및 오류 0건. |
| `git diff --check` | 통과. |
| 변이 검사 | 직접 실행하지 않았다. 기존 변이 목록에 판정 카드 대상이 없어 q738만을 위한 추가 실행은 필요하지 않다. |

구현과 시험을 포함한 커밋은 `83f21fe5a86cfa114d8ae2da46da0cb304a3c5b4`다. q736 병합에서 스타일 파일이 add/add 충돌하면 이 브랜치의 스타일을 취한다.
