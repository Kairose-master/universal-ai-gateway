보안 감사 대상

화면 커밋 `9591848fc67d6119c99acdf094ed4d55e802be62`. 이 보고서는 그 다음 커밋이다. 초안 커밋은 `fdfc314bed4bfcbf644e104f7176428fb24d95e6`이다.

## 변경 파일

- `web/harness/static/index.html`
- `web/harness/static/harness.js`
- `web/harness/static/harness.css`
- `web/harness/static/theme.js`
- `web/harness/static/reasons.js`
- `web/harness/static/audit_view.js`
- `web/harness/tests/test_ui.py`
- `web/harness/tests/test_ui_style.py`
- `web/harness/tests/test_ui_overhaul.py`
- `web/harness/tests/test_audit_view.py`
- `security/properties.md`의 LIVE-P576 문구와 LIVE-P635
- `handoff/ux-refs/after/q788-harness-1440-dark.png`
- `handoff/ux-refs/after/q788-harness-1440-light.png`
- `handoff/ux-refs/after/q788-harness-390-dark.png`
- `handoff/ux-refs/after/q788-harness-390-light.png`
- `handoff/ux-refs/after/q788-harness-hero.png`
- `handoff/q788-report.md`

`web/harness/api.py`, `gateway/gateway`, `mesh/harness_plaza.py`, `mesh/harness_audit.py`, `plaza_game.js`, `plaza_game.css`는 수정하지 않았다.

## 감사자가 봐야 할 지점

- 배지의 `data-status`는 서버 진행 상태 `done`, `ready`, `waiting_confirm`, `blocked`를 그대로 둔다. 보이는 글자와 `data-mark`만 규격 배지다. 완료된 거부는 `data-status="done"` `data-mark="deny"`와 `✕ 거부`다.
- `GET /plaza/api/state` 키는 `attached`, `done`, `next`, `owners`, `run_id`, `seed`, `steps`이다. 공용 메모리와 단계 표시는 이 응답과 실행 응답의 `steps`로 화면에서 만든다. `assistant_mode`의 서버 처리는 이 커밋에 없다.
- `다른 주인이 대신 확인 시도`는 `data-action="confirm-other"`이다. 누르면 기존 `POST /plaza/api/confirm`에 그 주인을 보내고, 응답의 `reason`을 카드에 보인다. 서명 값을 만들거나 확인 규칙을 건너뛰지 않는다.
- 비서 선택의 기본값은 `replay`다. `live`일 때만 `POST /plaza/api/run`에 `{"assistant_mode":"live"}`를 보낸다. HTTP 409이면 안내 `키가 없어 실제 AI를 쓸 수 없다.` `재현으로 바꾸지 않았다. 키를 준비한 뒤 다시 시도하라.`를 두고 선택을 `replay`로 되돌리지 않는다. 키 값과 환경 변수 이름은 화면, 시험, 이 보고서에 없다.
- `window.PlazaGame`가 있을 때만 `mount(el)`과 `update(state)`를 부른다. 없거나 예외가 나도 화면 갱신은 계속된다.
- 감사 행에는 단계 번호 필드가 없다. `mesh/harness_audit.py`는 수정하지 않았다. 화면의 단계 열은 `reasons.js`의 `(op, decision, reason)` 표에서 13, 15, 16, 17, 18만 채우고 나머지는 `기록 없음`이다.
- 노드 루트 요약이 `sha256:` 접두를 포함한 앞 16자인 기존 xfail(`test_live_p597_done_points_to_visible_roots`, `test_live_p598_node_roots_hex16`)은 그대로 둔다.
- 재현 모드의 감사 바이트와 M1 18단계 루트, S1~S3 핀은 이 커밋에서 바꾸지 않았다.

## 기준

- 작업 사본 `/workspace/kakao-gateway/wt-q788`, 브랜치 `q788-ui-harness-plaza-overhaul`
- 작업 시작 때의 `integration/r21` HEAD `8609b2a90ebee341b8877c6f78043b03daa6f761`
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `344f705a07cebe9f242cffe7235921fc64ec7d4f`
- 토큰과 배지 글자는 `handoff/ui-overhaul-spec.md` §2, §3과 같다. 테마 키는 `kg-theme`다.

## 문제 1~8

1. `.step-scroll`의 최대 높이는 `min(62vh, 560px)`이다. 132px 제한은 뺐다. 줄 형식은 `01 ▸ 라벨 … 배지`이고 글꼴은 모노 13px이다. 현재 줄은 `is-current`로 반전된다. 실행과 확인 뒤 `scrollIntoView({block:"nearest"})`를 부르고, `prefers-reduced-motion: reduce`이면 `behavior`는 `auto`다. 스크린샷 시점의 단계 줄은 18개이고 현재 줄은 03 `⏳ 확인 대기`다.
2. 배지 글자는 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, `ℹ`다. 준비는 `ℹ 준비`, 막힘은 `ℹ 막힘`, 판정이 아직 없는 완료는 `ℹ 마침`이다.
3. `reasons.js`의 한국어는 `waiting_confirm` 주인 확인을 기다림, `missing_owner_signature` 주인 서명이 없어 거부, `not_your_confirmation` 다른 주인의 확인 차례라 거부, `no_write_down` 더 낮은 등급에는 쓸 수 없어 거부, `not_owner` 주인이 아니라 거부이다. 거부 줄은 `data-mark="deny"`라 허용 색을 쓰지 않는다.
4. 오른쪽 `하네스 공용 메모리`는 내용 요약, 올린 주인, 확인한 주인, 줄 번호를 보인다. 항목은 라벨에 `공용`과 작은따옴표 요약이 있고 상태가 `done`인 단계다. 추적 판정이 있으면 `allow`일 때만 올린다. `PRIVATE_TEXTS`를 상태에 넣어도 마크업에 없다.
5. 비어 있는 목록과 0으로만 된 루트는 `기록 없음`이다. 상태 표시줄의 체인 칸은 0 해시를 건너뛴다.
6. 주인 표기는 `주인 A`, `주인 B`, `주인 C`다. 대기 안내는 `주인 B 차례`다.
7. `index.html`이 `guide.js`와 `guide.css`를 읽는다. 스크린샷에 안내 띠 `3번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다.`가 있다. `harness.js`와 `harness.css`의 `guide` 부분 문자열 개수는 0이다.
8. 감사 표 머리글은 전체 순번, 단계, 노드, 노드 내 순번, actor, op, decision, reason, hash8, peer8이다. 정렬은 seq, 노드 이름, n이다. `audit_view.js`의 필터 표도 같은 열을 쓰고, `#audit-view`는 `#audit` 형제로 붙인다. `#audit`에 `av-on`을 붙이지 않아 브라우저 점검이 세는 본표가 남는다.

확인 대기 카드는 단계 영역 안에 있다. 실제 주인 버튼은 `data-action="confirm"`이고 그 뒤에 `confirm-other`가 있다.

사이드바 `광장`은 `/plaza/`, `감사`는 `/plaza/#audit`이다. `대화`는 앵커가 아니고 문구는 `대화 주소가 없다`. `theme.js`가 문서 시작 시 `data-theme`를 둔다.

## 레퍼런스 비교

비교에 연 파일은 `handoff/ux-refs/omp/omp-tui-run.png`, `handoff/ux-refs/chatgpt/open-webui-right-panel.png`, `handoff/ux-refs/chatgpt/openai-canvas-hero.png`의 목록 설명, 그리고 아래 다섯 장이다. 크기는 Pillow로 읽었다. 1440 두 장과 hero는 1440×810, 390 두 장은 390×810이다.

| 항목 | 레퍼런스 | 개편 화면 | 비교 |
| --- | --- | --- | --- |
| 바탕 | omp-tui-run.png의 어두운 터미널 | 1440 다크. 바탕 `#0d0f12`, 단계 영역 `#0a0c0f` | 어두운 모노 영역이 같다. 강조색은 규격 `#7aa2f7` |
| 단계 줄 | omp 도구 출력의 모노스페이스 프레임 | `01 ▸ 라벨 … 배지`, 03번 줄 반전, 스크롤 | 번호 줄과 현재 줄 강조가 같다. 출력은 규격 카드와 배지로 둔다 |
| 하단 줄 | omp 하단 상태 바 | 높이 24px 모노. `재현`, `하네스`, 주인, 단계, 감사 체인, seed, 루트 9자 | 하단 고정 모노 줄이 같다. 상태 JSON에 모델 필드가 없어 모델 칸은 비어 있다 |
| 왼쪽 | Open WebUI 사이드바, 현재 항목 | 260px. 광장 현재, 감사는 `#audit`, 대화는 `대화 주소가 없다` | 왼쪽 내비와 현재 항목이 같다. 대화 서버 주소가 설정에 없어 링크를 만들지 않았다 |
| 오른쪽 | Open WebUI 우측 패널, Canvas 문서 패널 | `하네스 공용 메모리` | 오른쪽 정보 패널이 같다. 내용은 공용 메모리 카드다 |
| 배지 | 규격 §3 | `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, `ℹ` | 글자가 규격과 같다 |
| 크기 | 규격 §5 | 다섯 PNG | 1440×810, 390×810, 다크, 라이트, hero와 같다 |
| 확인 | omp 질문 카드 | 인라인 `⏳ 확인 대기` 카드와 안내 띠 | 다음 행동이 단계 옆에 있다. 1440 라이트에서도 같은 배치다 |
| 좁은 폭 | 규격의 800px 미만 오버레이 | 390 다크에 `메뉴` 버튼, 주인 열 한 줄, 하단 상태 줄 | 사이드바는 닫혀 있고 본문이 한 열이다 |

## 시험

명령과 종료 코드는 이 작업 사본에서 실행한 결과다.

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_style.py web/harness/tests/test_ui_overhaul.py -q --tb=short` | 종료 코드 0, 18 passed |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness gateway/tests/test_harness_browser_smoke.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4 --tb=line` | 종료 코드 0. 진행 막대에 실패 표시는 없고 xfail 표시가 있다 |
| 같은 대상을 `-p no:xdist`로 재실행 | 종료 코드 0 |

같은 시드의 감사 루트를 두 번 비교하는 시나리오 시험은 새로 두지 않았다. 그 검사는 기존 LIVE-P575와 LIVE-P595에 있다. LIVE-P635의 `test_live_p635_same_input_same_markup`은 같은 화면 입력을 두 번 그려 마크업 바이트를 비교한다.

스크린샷 서버는 `python -m web.harness.server --port 8891`로 띄우고, 촬영 뒤 그 프로세스만 종료했다.

## 변이

`gateway/gateway`를 고치지 않았다. 변이 검사는 필요하지 않고 실행하지 않았다. 통합 담당이 돌릴 명령은 `handoff/hr/mutlock2.sh --shards 3`이다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다.
