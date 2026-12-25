보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/static/plaza_game_logic.js` | 단계 번호와 감사 행 연결, 서버 판정 보존, 말풍선의 고정 문구 |
| `web/harness/static/plaza_game.js`, `plaza_game.css` | 새 이벤트 큐, 텍스트 렌더링, 모션 설정, 상태 배지 |
| `web/harness/static/plaza_game_demo.html` | 합성 상태 및 로컬 자원 |
| `web/harness/tests/test_plaza_game.py`, `security/properties.md` | LIVE-P637과 실제 하네스 연결 |
| `handoff/ux-refs/after/q790-*.png`, `media/ui-compare/plaza-game-demo/*` | 폭·테마·고정 틱 비교 |
| `handoff/q790-report.md` | 변환표, 검증 결과, 연동 제약 |

- 작업 시작 `integration/r21`은 `344f705`다. `wt-r21` HEAD는 `560fd0f0b955f732130855f1afe8a1a537280c34`다.

## 상태 JSON에서 이벤트로

| 입력 | 이벤트 |
| --- | --- |
| `state.owners`, 실시간 `nodes[].machine` | 주인 A/B/C 이름표와 아바타 |
| 실행 응답 `steps[].n/op/decision/reason_code/node_record_hash` | 단계 번호, 동작, 서버 판정·사유. 해시 앞 8자로 감사 행의 actor를 연결 |
| `audit.rows[].node/seq/actor/op/decision/reason/hash8/peer8` | 감사 단독 입력은 행 신원으로 중복 제거. 행의 `n`은 노드 번호이므로 단계 번호 필드에 쓰지 않음 |
| `steps[].status=waiting_confirm`, `confirm_by` | 대기 이벤트. 현재 상태를 반영해 해당 주인의 아이콘 표시 및 해제 |
| 확인 요청의 `ok=false`, `reason=not_your_confirmation` 및 호출자 메타데이터 | 확인 거부 이벤트. 호출자 또는 단계 정보를 응답에 보탠 경우 사용 |
| `declassify.request`, `meetup.propose`, `message.send`, `*.read`, `*.commit` | 제안, 메시지, 읽기, 게시 연출. `deny`는 해당 동작을 거부 연출로 표시 |
| `label`, `summary_ko`, `texts_seen`, `shared_entries` | 말풍선 입력에서 제외. 동작과 사유에 연결한 고정 한국어 문구만 사용 |
| `run_id`, 실행 모드 | 재현 시드 20261204, 실시간은 실행 ID의 결정적 해시 |

실시간 상태는 `steps[].step/actor/from/to`도 읽는다. 공용 게시판에는 `shared_entries`의 공개 키별로 한 번씩 문서가 도착한다. 원문은 사용하지 않으며 공개 항목에 별도 판정을 붙이지 않는다. 감사 전용 입력에는 서버가 주는 단계 번호가 없으므로 노드 순번을 단계 번호로 표시하지 않는다.

## 레퍼런스와 화면 비교

| 열어 본 레퍼런스 | 적용 | 다른 점 |
| --- | --- | --- |
| OMP `omp-tui-run.png`, `readme-advisor-poster.png` | 1px 테두리 카드, 모노스페이스 단계·사유 코드, 상태를 읽는 고정 영역 | 출력 프레임 자리를 격자 지도와 상태 줄로 구성했다. |
| ChatGPT 계열 `openai-canvas-hero.png`, `assistant-ui-chatgpt-clone-light.png`, `open-webui-chat-toolcall.png` | 가운데 768px 데모, 둥근 말풍선, 주변 요소의 낮은 대비와 본문 가독성 | 지도 위 말풍선은 이벤트 발신 아바타에 연결된다. |
| 개편 전 `plaza-mesh-split-step5-1440.png`, `chat-W2-1440.png`, `chat-W2-390.png` | 공개 영역과 확인 상태를 분리하고 모바일에서 한 열로 유지했다. | 도트 아바타와 문서가 움직여 행위의 주체와 게시 결과를 표시한다. |

| UI 문제 목록 | q790 적용 및 확인 |
| --- | --- |
| 2, 3 | 틱 478에서 `✕ 거부`, 한국어 설명, `missing_owner_signature`를 확인했다. 실제 실행의 17·18단계는 `no_write_down`을 유지한다. |
| 4 | 틱 99에 문서가 이동하고 틱 125에는 게시판이 1건을 표시했다. 실제 실행에서는 허용된 게시 4건을 확인했다. |
| 6 | 3개 이름표와 대기 상태에 `주인 A/B/C` 표기를 적용했다. 실제 API의 주인 A 확인 뒤 대기 표시가 해제됐다. |
| 8 | 단계 결과를 받은 경우 실행 단계 번호를 표시한다. 감사 행의 노드 순번은 표시하지 않는다. |

## 캡처

| 고정 틱 | 장면 | 확인한 스크린샷 |
| --- | --- | --- |
| 75 | 주인 A 확인 대기 | 1440×810 다크 대표·라이트, 390×810 다크·라이트 |
| 99 | 문서가 중앙 게시판으로 이동 | 1440×810 다크·라이트, 390×810 다크·라이트 |
| 478 | 모임 제안 거부 | 1440×810 다크·라이트, 390×810 다크·라이트 |

캡처는 `file://` 데모를 Chromium Headless Shell에서 열고 기기 폭과 시스템 색상 모드를 각각 적용했다. 18개의 PNG를 다시 캡처해 커밋본과 바이트가 일치하는지 확인했다. PNG 시퀀스는 `media/ui-compare/plaza-game-demo/`에서 대기·게시·메시지·확인·제안·거부 순으로 읽는다. 고정 틱은 각각 75, 99, 125, 175, 400, 478이다.

## 검증 결과

| 범위 | 실행 결과 |
| --- | --- |
| 새 속성 | `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game.py -q -n 4` 대상의 네 시험이 통과했다. 실제 `RunStore`와 `handle`로 18단계를 실행해 감사 루트 일치, 확인 거부, 해당 주인의 확인 대기, 게시, 개인 원문 배제를 확인했다. |
| 실제 실시간 입력 형식 | 같은 실행의 감사 체인과 공개 저장 결과를 `web.mesh.live.apply_observation`에 넣었다. Node에서 서버 거부 코드, 공개 게시 4건, 같은 입력의 명령 일치를 확인했다. 현재 실시간 투영이 노출한 A/B를 표시하고 재현 입력에서는 A/B/C를 표시한다. |
| 브라우저와 빌더 | 실제 루프백 하네스에서 위젯을 불러오고 세 어댑터를 꽂아 실행했다. 주인 A를 확인한 뒤 대기 아이콘이 사라졌다. 실제 빌더 ASGI에서는 데모 표면의 네 자원에 200과 기존 CSP, MCP 표면의 같은 자원에 404를 확인했다. |
| 속성 문서와 핀 | `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_audit_request_pins.py`, `test_doc_roots_are_pinned.py`, `test_harness_plaza_pin.py`, `test_harness_plaza_repro.py`가 통과했다. |
| 전체 pytest 게이트 | `scripts/ci_gate.sh --only pytest`가 통과했다. 1713건 통과, 1건 건너뜀. |
| 변이 검사 | `gateway/gateway` 변경이 없어 필요 없다. |

## q788 연결과 확인 범위

- `plaza_game.js`와 `plaza_game.css`를 연결하고 `window.PlazaGame.mount(el)`, `window.PlazaGame.update(state)`를 호출한다. 로직 JS는 렌더러가 같은 정적 경로에서 읽는다. 기존 화면의 테마 선택은 공통 `theme.js` 계약을 따르고, 서버 없이 열린 데모는 시스템 색상 설정을 쓴다.
- 실제 하네스에서 단계 번호·판정·발신자를 함께 표시하려면 상태와 함께 `update({state, steps: 실행결과, audit})`를 전달한다. `steps`는 실행 또는 확인 응답의 결과 목록이다. 확인 시도는 `confirm: {ok, reason, owner, step}` 형태로 전달할 수 있다. `GET /plaza/api/state`의 상태 요약은 현재 확인 대기를 표시하며, 감사만 제공하면 서버의 판정은 표시하고 대응 단계 번호는 비워 둔다.
- 브라우저에서는 계약 호출을 직접 연결해 검증했다. q788의 `index.html` 연결과 외부 AI 제공자 호출은 별도 통합에서 확인한다.

산출물 커밋 SHA는 `8f47613962ac6d2e216b172a97af91dbb8da7960`이다.
