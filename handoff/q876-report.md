보안 감사 대상

- `web/harness/static/harness.js`: `confirmReasonLine`은 확인 카드 사유에만 쓴다. 한글 설명이 있으면 `.reason-ko`가 `.reason-code`보다 앞이다. 설명이 없으면 `.reason-line` 안의 `.reason-code`에 코드 전문을 둔다. 단계 줄의 `reasonLine`과 감사 표 칸은 그대로다. 감사자는 시드 42에서 `다른 주인이 대신 확인 시도` 뒤 카드 문구가 `다른 주인의 확인 차례라 거부` 다음 `not_your_confirmation`인지 본다. 영문 코드는 기존 `.reason-code`의 12px, 굵기 500이다. 한글은 기존 `.reason-ko`의 16px, 굵기 650이다.
- `web/harness/tests/test_ui.py`: 노드 없는 렌더러의 `_confirm_reason_line`이 같은 마크업을 만든다. 기존 단언 문자열은 그대로다.
- `web/harness/tests/test_confirm_reason_order.py`: LIVE-P722. 시드 42로 세 주인 재현을 두 번 실행해 노드별 감사 루트가 같은지 보는 시험 하나다. 한글이 있는 카드는 `.reason-ko`가 앞이고, 설명이 없는 코드는 `.reason-code` 전문만 둔다.
- `security/properties.md`: LIVE-P722 정의와 시험 노드 `web/harness/tests/test_confirm_reason_order.py::test_live_p722_seed42_node_roots`.
- `handoff/q876-report.md`: 이 보고서.
- `handoff/ux-refs/after/q876-*.png`: 수정 전·후 1440×900, 390×900 다크·라이트와 1440 레퍼런스 비교.

DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`, `reasons.js` 문구 값, q873 다음 칩 장애물 선택자는 유지한다. `harness.css`, `guide.js`, `guide.css`, `plaza_layout.css`는 이 브랜치 diff에 없다. 확인 카드 전용 스타일 파일은 추가하지 않았다.

## 목표

시드 42에서 주인 A·B 확인 뒤 `다른 주인이 대신 확인 시도`를 누른 확인 카드의 사유를 한글 설명 먼저, 영문 코드 뒤로 맞춘다. q873-confirm-1440-light.png는 영문 코드 `not_your_confirmation`이 앞에 있고 한글 `다른 주인의 확인 차례라 거부`가 뒤에 있다. 감사 표는 q854가 한글을 앞에, 영문 코드를 뒤에 작게 두었다. 확인 카드도 그 순서로 맞춘다. 판정 배지 문구, DOM id, q873의 다음 칩 장애물 규칙은 유지한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q873 안내 칩, q874 지도 비율, q875 상태 줄 측정은 `feat/r21-multihost`에 있다. 작업 사본 `q876-confirm-reason-korean-first`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`에서 시작한다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P722이다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 레퍼런스 `handoff/ux-refs/omp/omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 기존 하네스 색 토큰과 글자 크기를 유지한다. 본문 대비는 4.5:1 이상, 확인 단추 높이는 44px 이상, 390에서 가로 스크롤이 없게 둔다. 외부 글꼴 주소는 넣지 않는다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai로 꽂았다. 주인 A 확인, 주인 B 확인 다음 단계 9가 주인 C 확인 대기일 때 `다른 주인이 대신 확인 시도`를 눌렀다. `GET /plaza/api/state`의 `seed`는 42, `next`는 9, `confirm_by`는 `owner-C`, 라벨은 `주인 C 서명 → 공용에 '커피 관심 있음'`이다. 상태 줄은 `재현`, `하네스`, `주인 3/3 꽂힘`, `단계 9/19`, `감사 체인 ✓ d71b1f4a`, `seed 42`, `루트 d71b1f4a7`이다. 빨간 테두리 안내 문구는 `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`이다. 설정을 접었다. 1440×900은 스크롤 0이다. 390×900은 사유가 뷰포트 밖에 있어 `.workspace`를 810만큼 내려 확인 카드를 화면에 두었다. 좌표는 뷰포트 기준 px이다. 겹침은 두 상자 교집합 넓이다. 다크와 라이트의 상자는 같다.

DOM 자식 순서는 `reason-code`, `reason-ko`이다. `textContent`는 `not_your_confirmation 다른 주인의 확인 차례라 거부`이다. `.reason-line`은 `inline-flex`이고 `.reason-ko`의 `order`는 -1, `.reason-code`의 `order`는 1이다. 화면 상자는 한글이 앞이다. 한글은 16px, 굵기 650이다. 영문 코드는 12px, 굵기 500이다. q873-confirm-1440-light.png는 영문 코드가 한글 왼쪽에 있다. 이 기준 화면은 q854의 order로 한글 상자가 앞이다.

| 화면 | 한글 사유 | 영문 코드 | 안내 문구 | 한글·코드 겹침 |
| --- | --- | --- | --- | --- |
| 1440×900 | 350, 774.4, 180.7×24 | 538.7, 778.4, 151.2×18 | 350, 614.2, 596×53.6 | 0 |
| 390×900 | 36, 539.0, 180.7×24 | 36, 565.0, 151.2×18 | 36, 301.2, 321×79.2 | 0 |

1440에서 한글은 영문 코드의 왼쪽이다. 390에서 한글은 영문 코드의 위이다. 확인 단추 글자 순서는 `주인 A 확인`, `주인 B 확인`, `주인 C 확인`, `다른 주인이 대신 확인 시도`이다. 높이는 44이다.

| 화면 | 주인 A 확인 | 주인 B 확인 | 주인 C 확인 | 다른 주인이 대신 확인 시도 |
| --- | --- | --- | --- | --- |
| 1440×900 | 350, 717.4, 103.7×44, 꺼짐 | 461.7, 717.4, 103.3×44, 꺼짐 | 572.9, 717.4, 104.4×44, 켜짐 | 685.4, 717.4, 198.2×44, 켜짐 |
| 390×900 | 36, 430.0, 103.7×44, 꺼짐 | 147.7, 430.0, 103.3×44, 꺼짐 | 36, 482.0, 104.4×44, 켜짐 | 148.4, 482.0, 198.2×44, 켜짐 |

다음 칩과 한글·코드의 겹침은 0이다. 1440 칩은 1384, 717.4, 48×24이다. 390 칩은 36, 598.0, 48×24이다. 가로 스크롤은 없다.

화면 파일은 `handoff/ux-refs/after/q876-before-confirm-1440-dark.png`, `q876-before-confirm-1440-light.png`, `q876-before-confirm-390-dark.png`, `q876-before-confirm-390-light.png`이다.

## 수정

`confirmReasonLine`은 확인 카드에서만 쓴다. 한글 설명이 있으면 `.reason-ko`가 `.reason-code`보다 앞이다. 설명이 없으면 `.reason-code`에 코드 전문을 둔다. 단계 줄의 `reasonLine`과 감사 표 칸은 그대로다. `reasons.js` 문구 값, DOM id, 판정 배지, q873 칩 장애물 선택자는 그대로다. `harness.css`, `guide.js`, `guide.css`, `plaza_layout.css`는 그대로다. 영문 코드의 12px와 한글의 16px는 기존 `.reason-code`, `.reason-ko`가 유지한다.

## 수정 후 측정

같은 시드 42 절차다. 다크와 라이트의 상자는 같다. DOM 자식 순서는 `reason-ko`, `reason-code`이다. `textContent`는 `다른 주인의 확인 차례라 거부 not_your_confirmation`이다. 한글은 16px, 굵기 650이다. 영문 코드는 12px, 굵기 500이다. 한글·코드 겹침은 0이다. 다음 칩과 한글·코드의 겹침은 0이다. 가로 스크롤은 없다. 1440×900은 스크롤 0이다. 390×900은 `.workspace` 스크롤 810이다. 확인 단추 상자와 글자 순서, 안내 문구 상자는 수정 전과 같다.

| 화면 | 한글 사유 | 영문 코드 | 한글이 앞 | 겹침 |
| --- | --- | --- | --- | --- |
| 1440×900 | 350, 774.4, 180.7×24 | 538.7, 778.4, 151.2×18 | 왼쪽 | 0 |
| 390×900 | 36, 539.0, 180.7×24 | 36, 565.0, 151.2×18 | 위 | 0 |

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. 다크 왼쪽은 `omp-tui-run.png`, 라이트 왼쪽은 `assistant-ui-chatgpt-clone-light.png`이다. 오른쪽은 1440×900 확인 카드 화면이다.

| 파일 | 화면 |
| --- | --- |
| `handoff/ux-refs/after/q876-confirm-1440-dark.png` | 1440 비교, 다크 |
| `handoff/ux-refs/after/q876-confirm-1440-light.png` | 1440 비교, 라이트 |
| `handoff/ux-refs/after/q876-confirm-screen-1440-dark.png` | 1440×900 원본, 다크 |
| `handoff/ux-refs/after/q876-confirm-screen-1440-light.png` | 1440×900 원본, 라이트 |
| `handoff/ux-refs/after/q876-confirm-390-dark.png` | 390×900, 다크 |
| `handoff/ux-refs/after/q876-confirm-390-light.png` | 390×900, 라이트 |

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=$PWD:$PWD/gateway /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_confirm_reason_order.py -q -n 2` | 1 passed, 6.65s |
| `같은 해석기로 pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_overhaul.py web/harness/tests/test_provider_error_audit.py -q -n 2` | 15 passed, 14.47s |
| `같은 해석기로 pytest web/harness/tests/test_confirm_banner.py -q -n 2` | 3 passed, 6.51s |
| `같은 해석기로 pytest web/harness/tests/test_guide_chip_reason.py -q -n 2` | 1 passed, 6.58s |
| `같은 해석기로 pytest web/harness/tests/test_reason_korean_first.py -q -n 2` | 2 passed, 13.75s |
| `같은 해석기로 pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 2` | 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py --screen harness` | 종료 코드 0. 항목 전부 PASS. dark `--text`/`--bg` 15.80:1, dark `--muted`/`--surface` 6.10:1, light `--text`/`--bg` 19.42:1, light `--muted`/`--surface` 5.40:1, light `--muted`/`--surface-2` 4.90:1. 터치 최소 높이 44px. 외부 URL 없음 |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0. 허용 행 15. `harness.js` 776행 innerHTML은 허용 |

시드 42 재현 시험은 `test_live_p722_seed42_node_roots` 하나다. 노드 집합은 gateway, shared, private-A, private-B, private-C이고 두 실행의 노드별 감사 루트가 같다. 기존 시험의 기대 단언은 바꾸지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. 그 핀 모듈은 이 diff에 없다.

`gateway/gateway` 제품 코드 변경이 없다. `run_mutants.py`, `ci_mutants_sharded.py`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다. 변이 검사는 필요하지 않으며 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

- `7a566b58735bfdaef9bf0d69d0ee128e999cfa40` 보고서 초안
- `310814326088557012cbc858ac9040ef02ccb7b4` 수정 전 확인 카드 사유 순서 측정
- `1214f54d4b598de62cc2ccbd2d0e86bd6ec87c72` 확인 카드 사유 마크업을 한글 설명 앞으로 둠
- `c2d158979e9a2424eab6407f0a35ce1d08386988` 1440과 390 화면
- `7f01a766b660f910aad07d6f7ef9a22596add52f` LIVE-P722 정의와 시드 42 재현 시험

push 하지 않았다. 측정에 쓴 서버는 스크립트가 종료되며 자기 프로세스 그룹을 거뒀다. 다른 부모의 `mesh.node`는 남겼다.

## 보고서 커밋

결과 본문 커밋은 `e21de51210401508bb805a2c98a5f891102d8e29`이다.
