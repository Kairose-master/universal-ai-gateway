보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.css` | 600px 이상 op 칸(`td:nth-child(7)`)의 `.av-fold` `max-width`는 none이다. op 본문 코드와 사유 본문 코드(`td:nth-child(9) .av-fold div code`)의 `overflow-wrap`과 `word-break`는 normal이다. 열 제목, DOM id, `#audit`, `#audit-view`는 유지한다. |
| `web/harness/static/audit_view.js` | 사유 본문만 점과 밑줄 뒤에 `<wbr>`를 넣는다. 동작 코드와 미리보기는 한 텍스트 노드다. `textContent`는 코드 전문이다. `innerHTML` 호출은 1곳이고 `esc` 뒤에 고정 태그를 붙인다. |
| `web/harness/tests/test_audit_op_reason_break.py` | `LIVE-P749`. 네 크기·두 테마에서 op·사유 영문 코드가 점·밑줄이 아닌 자리에서 줄을 바꾸는지, 시드 42를 두 번 돌려 노드별 감사 루트가 같은지. docstring은 (속성 ID 없음)이다. |
| `security/properties.md` | `LIVE-P749` 정의와 시험 경로. |
| `handoff/ux-refs/after/q904-*.png` | 수정 전후 화면과 1440 레퍼런스 비교. |
| `handoff/q904-report.md` | 기준 SHA, 측정, 시험, 커밋. |

감사자가 볼 지점: 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 `declassify.request`와 `declassify.commit`은 한 줄 전문이고 칸 안에 있다. `pending_owner_approval`은 `pending_owner_` / `approval`, `missing_owner_signature`는 `missing_owner_` / `signature`이다. 점이나 밑줄이 아닌 줄바꿈은 0이다. 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지한다. q894의 op 전문, q895의 안내 띠와 첫 행 겹침 0, q882의 peer8 머리글·해시·assistant-A 한 줄, 표 가로 넘침 0을 유지한다. op 칸 너비는 137.7에서 152.4로 늘고 사유 칸은 136.7에서 131.9로 줄었다. 기대값은 유지한다.

## 목표

HT_데모영상이 `1a7eb3cc` 화면에서 본 감사 표의 op 열과 사유 열은 단어 중간에서 줄을 바꾼다. 예는 `declassify.reque`와 `st`, `pending_owner_appr`와 `oval`이다. 점(.)이나 밑줄(_) 위치에서만 줄을 바꾸거나 한 줄로 보이게 한다. q894가 600px 이상에서 op 전문을 칸 안에 두며 쓴 `overflow-wrap: anywhere`가 아무 글자 사이에서 줄을 바꿀 수 있다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `86e9fb95de8338fa2202d3ae582056ebe9020d22`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

q895 병합 `0f88419f`, q894 병합 `b9e85027`, q882 병합 `81769b72`는 이 팁의 조상이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q894의 op 칸 `overflow-wrap: anywhere`, `LIVE-P739`, `LIVE-P740`, `LIVE-P723`은 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q904`의 브랜치 `q904-audit-op-reason-break-at-sep`는 `86e9fb95de8338fa2202d3ae582056ebe9020d22`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P749`이다.

## 변경

`@media (min-width: 600px)` 안의 op `.av-fold` `max-width`는 none이다. op 본문 `div > code`는 `white-space: normal`, `overflow-wrap: normal`, `word-break: normal`이다. 사유 본문 `#audit .av-table td:nth-child(9) .av-fold div code`도 `overflow-wrap: normal`, `word-break: normal`이다. 한글 설명 `p`의 `overflow-wrap: anywhere`는 그대로다. 390의 `@media (max-width: 599px)` 블록은 그대로다.

`foldedValue`는 사유 호출만 `breaks`가 참이다. 길이 14를 넘거나 한글 설명이 있으면 본문을 접고, 사유 본문은 `esc`한 문자열의 점과 밑줄 뒤에 `<wbr>`를 붙이며 `title`에 전문을 둔다. 동작 코드는 `<code>` 안의 한 텍스트 노드다. 미리보기 summary는 앞 13자와 `…`이고 600px 이상에서 상자는 1px이다. 열 제목, DOM id, `#audit`, `#audit-view`는 바꾸지 않았다.

`146328c000a3dd0dc1e30ead63d261e551628954`는 동작과 사유 본문에 모두 `<wbr>`를 넣었다. `b0c806f98fddce5060ee9045af1c0b5c98d45712`는 동작 코드를 한 텍스트 노드로 두고 사유 본문만 `<wbr>`를 남겼다. 390에서 동작 코드의 `getClientRects` 줄 수는 1이다.

## 수정 전 측정

시드 42, 단계 19/19, 완료. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 감사 행 55, 교차 연결 17, 체인 검증 통과. 노드 루트는 gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`이다. 상태 줄은 `시드 42`, 루트 `f96a81c38`이다. 다크와 라이트의 칸 너비, 줄바꿈, 표 가로 넘침은 같다. 1440×810, 1440×900, 1920×1080의 열 너비와 줄바꿈도 같다. 문서 가로 넘침은 0이다. 표 가로 넘침은 0이다.

표 영역은 `.av-table-wrap`이다. 1440×900 다크의 상자는 x 347, y 492.6, 너비 991, 높이 520이다. scrollWidth와 clientWidth는 974이다. 1920×1080의 표 너비는 991로 같고 x는 587이다. 390×844의 상자는 x 33, y 865.8, 너비 324, 높이 520이고 scrollWidth와 clientWidth는 322이다.

1440 이상 열 너비는 px이다. 머리 줄은 글자 상자의 줄 수다.

| 열 | 너비 | 머리 줄 |
| --- | ---: | ---: |
| 상세 | 56 | 1 |
| 전체 순번 | 42.8 | 2 |
| 단계 | 39.7 | 1 |
| 노드 | 80 | 1 |
| 노드 내 순번 | 44.6 | 3 |
| actor | 122.5 | 1 |
| op | 137.7 | 1 |
| decision | 112.7 | 1 |
| reason | 136.7 | 1 |
| hash8 | 93.7 | 1 |
| peer8 | 107.7 | 1 |

본문 코드의 `white-space`는 normal이고 `overflow-wrap`은 anywhere이다. 칸의 scrollWidth는 clientWidth 이하이고 글자 상자는 칸 안에 있다. 점이나 밑줄이 아닌 자리에서 줄이 바뀌는 본문은 13개다. 같은 크기에서 행마다 같다.

| 칸 | 코드 | 줄 | 행 수 | 칸 너비 |
| --- | --- | --- | ---: | ---: |
| op | `declassify.request` | `declassify.reque` / `st` | 3 | 137.7 |
| op | `declassify.commit` | `declassify.commi` / `t` | 6 | 137.7 |
| reason | `pending_owner_approval` | `pending_owner_app` / `roval` | 3 | 136.7 |
| reason | `missing_owner_signature` | `missing_owner_sig` / `nature` | 1 | 136.7 |

`forward_gateway`, `no_write_down`, `taint_report`와 길이 14 이하 동작은 한 줄이다. `assistant-A`는 한 줄이다. peer8 머리 글자는 `peer8`이고 한 줄이다. 해시는 한 줄이다. 판정 배지는 ✓ 허용, ⏳ 확인 대기, ✕ 거부이다. `#audit`, `#audit-view`, `#plaza-game`이 있고 `window.PlazaGame`는 object이다.

390×844에서 위 네 코드는 한 줄 전문이다. `declassify.request`의 op 칸은 140.4이고 `white-space`는 nowrap이다. `declassify.commit`의 op 칸은 132.6이다. 사유 칸 너비는 322이고 `pending_owner_approval`, `missing_owner_signature`, `forward_gateway`는 한 줄이다. 머리 글자는 모두 한 줄이다. 점이나 밑줄이 아닌 줄바꿈은 0이다.

수정 전 화면은 `handoff/ux-refs/after/q904-before-audit-1440x810-dark.png`, `q904-before-audit-1440x810-light.png`, `q904-before-audit-1440x900-dark.png`, `q904-before-audit-1440x900-light.png`, `q904-before-audit-1920x1080-dark.png`, `q904-before-audit-1920x1080-light.png`, `q904-before-audit-390x844-dark.png`, `q904-before-audit-390x844-light.png`이다.

## 수정 후 측정

같은 시드 42, 단계 19/19, 감사 행 55, 노드 루트, 배지 문구, `#audit`, `#audit-view`, `#plaza-game`, `window.PlazaGame` object는 수정 전과 같다. 상태 줄은 단계 19/19, 감사 체인 ✓ `f96a81c3`, seed 42, 루트 `f96a81c38`이다. 다크와 라이트는 같다. 여덟 화면에서 문서 가로 넘침은 0이고 표 가로 넘침은 0이다. 안내 띠와 머리글의 겹침은 0이고 안내 띠와 첫 행의 겹침은 0이다. 점이나 밑줄이 아닌 줄바꿈은 0이다.

| 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 |
| --- | --- | ---: | ---: | ---: |
| 1440×810 | 347, 516.6, 991, 520 | 974 | 974 | 0 |
| 1440×900 | 347, 492.6, 991, 520 | 974 | 974 | 0 |
| 1920×1080 | 587, 516.6, 991, 520 | 974 | 974 | 0 |
| 390×844 | 33, 865.8, 324, 520 | 322 | 322 | 0 |

1440 이상 열 너비는 상세 56, 전체 순번 41.1, 단계 39.7, 노드 80, 노드 내 순번 41.8, actor 122.5, op 152.4, decision 112.7, reason 131.9, hash8 91, peer8 105이다. 머리 줄은 전체 순번 2, 노드 내 순번 3이고 나머지는 1이다. 1920의 열 너비와 줄바꿈은 1440과 같다.

1440 이상에서 두 줄인 본문은 사유 4행이다. 칸 scrollWidth는 clientWidth 이하이고 글자 상자는 칸 안에 있다.

| 칸 | 코드 | 줄 | 행 수 | 칸 너비 | white-space |
| --- | --- | --- | ---: | ---: | --- |
| op | `declassify.request` | `declassify.request` | 3 | 152.4 | normal |
| op | `declassify.commit` | `declassify.commit` | 6 | 152.4 | normal |
| reason | `pending_owner_approval` | `pending_owner_` / `approval` | 3 | 131.9 | normal |
| reason | `missing_owner_signature` | `missing_owner_` / `signature` | 1 | 131.9 | normal |

`forward_gateway`, `no_write_down`, `taint_report`, `meetup.propose`는 한 줄이다. `assistant-A`는 한 줄이다. peer8 머리 글자는 `peer8`이고 한 줄이다. 해시는 한 줄이다.

390×844에서 `declassify.request`는 한 줄이고 칸은 140.4, `white-space`는 nowrap이다. `declassify.commit`은 한 줄이고 칸은 132.6이다. 사유 칸은 322이고 `pending_owner_approval`, `missing_owner_signature`, `forward_gateway`는 한 줄 전문이다. 머리 글자는 모두 한 줄이다.

수정 후 화면은 `q904-audit-1440x810-dark.png`, `q904-audit-1440x810-light.png`, `q904-audit-1440x900-dark.png`, `q904-audit-1440x900-light.png`, `q904-audit-1920x1080-dark.png`, `q904-audit-1920x1080-light.png`, `q904-audit-390x844-dark.png`, `q904-audit-390x844-light.png`이다.

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. `q904-audit-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백과 간격은 rgb(13, 15, 18)이다. `q904-audit-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 감사 화면이다.

## 시험

```text
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_op_reason_break.py::test_live_p749_op_reason_break_at_sep -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_op_column_full.py -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_band_audit_rows.py -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_table_fit_390.py web/harness/tests/test_audit_op_reason_break.py::test_live_p749_same_seed_audit_root -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_states.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_reason_korean_first.py -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view_declutter.py -q -p no:xdist
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -p no:xdist
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
```

- `test_live_p749_op_reason_break_at_sep` 1건이 1.07초에 통과했다. 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 영문 코드의 줄 끝은 점이나 밑줄이고, 동작 코드는 한 줄이며 칸 안에 있다. 600px 미만 동작 코드의 `white-space`는 nowrap이다. 600px 이상에서 길이 14를 넘는 동작 코드의 `white-space`는 normal이다.
- `test_audit_op_column_full.py` 2건이 13.77초에 통과했다. `LIVE-P739`이다.
- `test_guide_band_audit_rows.py` 2건이 13.44초에 통과했다. `LIVE-P740`이다.
- `test_audit_table_fit_390.py`와 `test_live_p749_same_seed_audit_root` 2건이 26.03초에 통과했다. 앞은 `LIVE-P723`이다. 뒤는 시드 42 두 실행의 노드 루트가 gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`로 같다.
- `test_audit_view.py`는 13건 통과, 1건 xfail, 9.17초이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. 기대값은 유지한다.
- 속성 문서 시험 다섯 파일과 `test_audit_states.py`는 123건, 종료 코드 0이다. 속성 문서 시험 수집 수는 120이다.
- `test_reason_korean_first.py` 2건이 13.77초에 통과했다.
- `test_audit_view_declutter.py` 1건이 6.86초에 통과했다.
- M1 18단계 핀 `test_live_p325_m1_twice_matches_pin`과 공식 S1 q94 루트 시험 `test_s1_p19_q94_roots_unchanged_by_c16`은 2건, 종료 코드 0이다. 기대값은 유지한다.
- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. FAIL 0, ALLOW 15이다. `audit_view.js` 468행 `innerHTML`은 ALLOW이다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `b10444e2608dc36a6dc59e3e78e29dda715334d0` | 보고서 초안 |
| `6cf569d52393a365b88c47c2a7176205a39caa74` | 수정 전 측정과 화면 |
| `146328c000a3dd0dc1e30ead63d261e551628954` | 동작과 사유 본문에 `<wbr>` |
| `b0c806f98fddce5060ee9045af1c0b5c98d45712` | 동작은 한 줄, 사유는 점과 밑줄, `LIVE-P749` |
| `40a732cd1a58c0fd366bf464e03824a0853c7114` | 수정 후 화면과 1440 비교 |
| `b8ad280ef27b1daa72c36c559ac8370d2a0e80df` | 보고서 본문 |

보고서 본문 커밋은 `b8ad280ef27b1daa72c36c559ac8370d2a0e80df`이다.

## 레퍼런스

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용할 규칙은 내용이 뷰포트 너비 안에 들어가 가로로 잘리지 않는 것, 코드가 칸 밖으로 잘리지 않는 것, 본문 대비 4.5:1, 다크와 라이트를 둘 다 보는 것, 390과 1440에서 표가 가로로 넘치지 않는 것이다. 기존 배지 문구, 색, 글꼴, DOM 계약은 유지한다.

작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 1440 비교 그림의 다크 왼쪽은 `omp-tui-run.png`, 라이트 왼쪽은 `assistant-ui-chatgpt-clone-light.png`로 둔다.
