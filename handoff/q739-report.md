보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/harness-panel.js` | 탭 키보드 조작, 광장 데이터 출처 |
| `web/chat/static/harness-panel.css` | 두 테마, 390px 폭, 포커스 표시 |
| `web/chat/static/app.js` | 패널 값 보존, 감사 행의 대화 이동 |
| `web/chat/tests/test_harness_panel.py` | 재현성, 조회 전용 마크업 |
| `security/properties.md` | LIVE-P583과 시험 노드 |
| `handoff/q739-report.md` | 기준 커밋과 실행 결과 |

기준 integration/r21 및 wt-int21 HEAD는 `7d3293953bff22eacae3ba6ec497bd9d284fbef5`다.

## 기존 패널 데이터

| 표시 | 입력 |
| --- | --- |
| 요약 | `marking`, `audit_count`, `pending_t2`와 `pending_other`의 건수 |
| 등급 표시 순서 | `screen.lattice.blp`, `screen.lattice.biba` |
| 행위자 등급 | `actors[].actor_id`, `labels.conf`, `labels.integ`, `blp`, `biba` |
| 행위자 오염 | `actors[].taint.conf`, `actors[].taint.integ` |
| 대기 목록 | `pending_t2`, `pending_other`의 전이, 도구, 위험 등급, 사유, 행위자, 등급, 오염 |
| 감사 행 | `audit[]`의 순번, 도구, 전이, 판정, 사유, 기록 해시, 이전 해시 |
| 루트 | `screen.roots`, `screen.trace.result_hash` |
| 종료 메모리 | `run.memory`의 두 건수와 `cursor.memory`의 L1 키·상태 |
| 이전 값 비교 | 직전 커서의 집계, 행위자 등급·오염, 마지막 감사 순번 |

## 검증

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 116건 통과. 대기 있음, 대기 없음, 세 주인 실시간 응답, M9 재생 입력을 Node로 실행했다. 각 입력의 마크업을 다시 그려 비교하고 탭 이동과 감사 행의 Enter 동작을 검사했다. |
| `test_memory_panel.py`, `test_screen.py`, 속성 정의·참조 시험 2개, 보고서 머리 시험 | 129건 통과. 기존 시험 파일의 기대값을 유지했다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1,624건 통과, 1건 건너뜀, 29건 예상 실패. 보고서 초안 뒤 첫 실행은 아직 정의가 없던 LIVE-P583 참조로 실패했다. 정의를 추가한 뒤 재실행해 통과했다. |
| Chromium headless shell | W2에서 오른쪽 화살표로 상태→광장→감사를 이동했다. 감사 순번 1에서 Enter를 누르면 W2:1 메시지가 선택되고 감사 탭과 행 포커스가 유지됐다. 390px 열린 서랍과 문서 모두 가로 넘침이 없다. 패널에 사용한 글자·배경 토큰 조합의 최소 대비는 밝은 테마 5.10:1, 어두운 테마 7.58:1이다. 콘솔 예외는 0건이다. |
| 시험 병합 | 작업 중 갱신된 integration/r21 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`과 `git merge-tree`를 실행했다. `app.js`는 자동 병합됐다. 두 패널 자산은 이 브랜치 내용을 취하고, 속성 문서는 integration/r21 끝에 LIVE-P583 정의를 추가하면 된다. 임시 정적 파일에서 병합된 셸과 패널의 브라우저 시험도 통과했다. |
| 변이 검사 | 통합 단계에서 실행이 필요하다. 조회 전용 마크업, 해시·판정·등급 보존이 새 시험의 관찰점이다. 직접 실행하지 않았다. |

## 화면 비교

캡처는 공용 `handoff/ux-refs/after/`에 저장했다. 로컬 채팅 서버는 루프백 주소에 띄웠고 비교용 프록시가 q736의 패널 자산 태그 두 개를 임시로 연결했다. 병합 화면은 최신 통합 셸 자산과 자동 병합된 `app.js`를 프록시에서 제공했다. 작업 트리의 `index.html`은 수정하지 않았다. 기동한 채팅 서버와 프록시를 종료했다.

| 기준 화면 | 캡처 | 비교 결과 |
| --- | --- | --- |
| `current/chat-W2-1440.png` | `q739-chat-W2-1440.png` | 아래에 있던 T2 대기를 탭 바로 아래로 옮겼다. 요약은 `marking 0x0002 · 감사 3 · 대기 1`에 대응하는 칩 한 줄이다. 등급·오염은 행위자별로 묶었다. |
| `current/chat-W1-1440.png` | `q739-chat-W1-1440.png` | T1 대기가 위에 보이고 비어 있는 T2 목록은 생략된다. 주인 A·B·C의 등급·오염을 한 행씩 읽을 수 있다. 긴 값은 칩 안에서 다음 줄로 흐른다. |
| `current/chat-W2-390.png` | `q739-chat-W2-390.png`, `q739-chat-W2-panel-390.png`, `q739-chat-W2-panel-dark-390.png` | 접힌 화면의 대화 너비를 유지했다. 열린 서랍에서 두 테마의 탭과 대기 칩을 읽을 수 있다. |
| `current/chat-W2-1440.png`의 최근 감사 기록 | `q739-chat-W2-audit-1440.png` | 순번 2·1·0의 세로선 타임라인과 판정 기호·문구, 해시 칩이 보인다. 루트 요약은 16자이고 펼치면 전체 루트가 보인다. |
| `current/plaza-mesh-split-step5-1440.png` | `q739-chat-M9-plaza-1440.png` | 단계 지도와 비교해 오른쪽 패널은 주인 이름, 등급, 오염, 확인 상태를 카드로 보여 준다. 노드 체인 결과와 기존 지도 경로를 제공한다. |
| 통합 셸 브라우저 확인 | `q739-merged-chat-*` | 병합 예정 정적 파일에서 감사 행 이동, 두 테마의 390px 서랍, M9 세 주인 카드와 노드 체인을 확인했다. |

## 입력과 표시 조건

- M9 캡처는 `GATEWAY_MESH_STATE`에 저장소의 `web/mesh/fixtures/m9-state.json`을 지정했다. `?scenario=M9`로 들어오면 기존 `/api/mesh/state`를 읽는다. 기본 채팅 서버가 해당 설정 없이 M2를 반환하면 세 주인 실시간 응답 또는 현재 커서의 행위자 카드를 표시한다.
- 체인 문구는 응답에 명시적인 `checks.chains_ok` 값이 있는 경우 표시한다. W1·W2 채팅 화면 데이터에는 채팅 감사 체인 검증 결과 필드가 없어 감사 탭에서 루트와 감사 행만 보인다.
- 감사 행의 메시지 이동에는 명시된 메시지 ID 또는 메시지 커서의 기록 해시를 쓴다. 일부 공식 시나리오의 커서는 런 종료 기록을 공유하므로 개별 메시지와 연결할 수 없는 행이 있다.
- q736 자산을 로드한 패널의 공식 시나리오 메모리 항목은 `entries`에서 DOM 노드로 그린다. q736 병합 전 정적 페이지에는 기존 메모리 HTML 호환 경로가 남아 있다.

구현 및 시험 커밋의 최종 SHA는 `533ce37634c20a64b2e429f4dfca1cafd9bc681b`다.

검증 결과 보고서 커밋 SHA는 `37259203ac0e27f1983b7a8abf5923b21668669d`다.
