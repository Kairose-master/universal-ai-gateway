보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.css` | 600px 이상에서 op 칸(`td:nth-child(7)`)만 고쳤다. summary는 1px로 가리고 본문 코드는 `white-space: normal`, `overflow-wrap: anywhere`로 칸 안에서 줄바꿈한다. 390 규칙, 열 제목, DOM id, `#audit`, `#audit-view`, `audit_view.js`는 그대로다. |
| `web/harness/tests/test_audit_op_column_full.py` | `LIVE-P739`. 네 크기·두 테마에서 op 전문이 칸 안에 있는지, 시드 42를 두 번 돌려 노드별 감사 루트가 같은지. |
| `security/properties.md` | `LIVE-P739` 정의와 시험 경로. |
| `handoff/ux-refs/after/q894-*.png` | 수정 전후 화면과 1440 레퍼런스 비교. |
| `handoff/q894-report.md` | 기준 SHA, 측정, 시험, 커밋. |

감사자가 볼 지점: 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 `declassify.request`와 `declassify.commit` 전문이 op 칸 안에 보이는지. summary DOM에는 앞 13자와 `…`가 남아 있고, 600px 이상에서는 그 summary 상자가 1px이다. 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 유지한다. q882의 peer8 머리글·해시·assistant-A 한 줄, q877의 390 줄바꿈, q863 사유 칸 줄바꿈, 표 가로 넘침 0을 유지한다. `audit_view.js`는 변경하지 않았다.

## 목표

HT_데모영상이 `d7845102`에서 본 감사 표 op 열의 `declassify.re…`, `declassify.co…` 말줄임을 없앤다. 1440×810, 1440×900, 1920×1080, 390×844에서 op 코드 전문이 칸 안에 보이게 한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `ab1beb440f62c73d4463ab5a687bff594134d3a8`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09이다.

q882 병합 `81769b72`, q877 병합 `c543a880`, q863 병합 `91cf5512`는 이 팁의 조상이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. q882·q877·q863의 `audit_view.css`와 `LIVE-P728`·`LIVE-P723`·`LIVE-P709`는 로컬 `integration/r21`에 없다. 작업 사본 `/workspace/kakao-gateway/wt-q894`의 브랜치 `q894-audit-op-column-full`는 `ab1beb440f62c73d4463ab5a687bff594134d3a8`에서 분기했다.

속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P739`이다.

## 변경

`@media (min-width: 600px)` 안의 op 칸에만 규칙을 더했다. 칸의 `min-width`는 8.5em이다. `.av-fold summary`는 가로 1px, 세로 1px, `clip: rect(0, 0, 0, 0)`이다. `::details-content`는 `content-visibility: visible`이다. 본문 `div > code`는 `white-space: normal`, `overflow-wrap: anywhere`이다. 390의 `@media (max-width: 599px)` 블록은 그대로다. 열 제목, DOM id, `#audit`, `#audit-view`, `audit_view.js`는 바꾸지 않았다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 단계 13은 `waiting_confirm`, 확인 주인은 주인 A, 감사 행 36, 교차 연결 12, 체인 검증 통과, 상태 줄 루트 `17496893e`이다. 노드 루트는 gateway `sha256:17496893e`, private-A `sha256:cbbfce973`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:43384baa3`이다. `declassify.request` 행을 표 안에 두고 재었다. 다크와 라이트의 칸 너비, 넘침, 보이는 글자는 같다. 문서 가로 넘침은 0이다. 표 가로 넘침은 0이다.

표 영역은 `.av-table-wrap`이다. `scrollW`는 표 내용 너비, `clientW`는 보이는 너비다. 1920×1080의 표 영역 너비는 1440과 같다.

| 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 | 세로 scrollH / clientH |
| --- | --- | ---: | ---: | ---: | --- |
| 1440×810 | 347, 163.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |
| 1440×900 | 347, 208.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |
| 1920×1080 | 587, 357.2, 991, 520 | 974 | 974 | 0 | 3484 / 518 |
| 390×844 | 33, 135.4, 324, 520 | 322 | 322 | 0 | 5363 / 518 |

1440 이상에서 열 너비는 같다. 단위는 px다. 머리 줄은 글자 상자의 줄 수다.

| 열 | 너비 | 머리 줄 | 1440×810에서 표 안에 보이는 머리 글자 |
| --- | ---: | ---: | --- |
| 상세 | 56 | 1 | 상세 |
| 전체 순번 | 43.4 | 2 | 전체순번 |
| 단계 | 39.7 | 1 | 단계 |
| 노드 | 80 | 1 | 노드 |
| 노드 내 순번 | 45.5 | 3 | 노드내순번 |
| actor | 122.5 | 1 | actor |
| op | 138.1 | 1 | op |
| decision | 112.7 | 1 | decision |
| reason | 133 | 1 | reason |
| hash8 | 94.5 | 1 | hash8 |
| peer8 | 108.6 | 1 | peer8 |

1440 이상의 op 칸은 138.1×행 높이이고 `text-overflow`는 clip이다. 칸 `scrollWidth`와 `clientWidth`는 138이다. 길이 14를 넘는 동작은 `audit_view.js`의 summary가 앞 13자에 `…`를 붙인다. 화면에 보이는 summary 글자는 `declassify.request`가 `declassify.re…`, `declassify.commit`이 `declassify.co…`이다. summary 코드의 `white-space`는 nowrap이고 상자 너비는 109.2이다. 접힘 본문 코드의 글자 상자 너비는 124.8이고 줄 수는 2이다. 그 상자에서 칸 경계 안에 걸리는 글자는 `declassify.reque`, `declassify.commi`라 끝의 `st`와 `t`가 칸 밖에 있다. 길이 14 이하인 `state.read`, `private.write`, `shared.commit`, `declassify`, `shared.read`는 전문이 한 줄이다.

`assistant-A`는 한 줄이다. 1440에서 칸은 612.5, 너비 122.5이다. peer8 머리 글자는 `peer8` 전문이고 해시는 `d99b4671` 전문, 한 줄, 너비 76.8이다. 긴 사유 `pending_owner_approval`은 칸 너비 133에서 두 줄이고 `text-overflow`는 clip이며 칸 안 글자는 전문이다.

390×844에서 op 칸의 summary는 칸 안에 글자가 없고, 본문 전문이 한 줄이다. `declassify.request` 칸은 140.4, `scrollWidth`와 `clientWidth`는 140이다. `declassify.commit` 칸은 132.6, `scrollWidth`와 `clientWidth`는 133이다. `text-overflow`는 clip이고 `white-space`는 nowrap이다. 머리 글자는 모두 한 줄이다. `assistant-A`는 한 줄이다. 사유 `pending_owner_approval`은 행 너비 322에서 한 줄 전문이다.

수정 전 화면은 `handoff/ux-refs/after/q894-before-audit-1440x810-dark.png`, `q894-before-audit-1440x810-light.png`, `q894-before-audit-1440x900-dark.png`, `q894-before-audit-1440x900-light.png`, `q894-before-audit-1920x1080-dark.png`, `q894-before-audit-1920x1080-light.png`, `q894-before-audit-390x844-dark.png`, `q894-before-audit-390x844-light.png`이다.

## 수정 후 측정

같은 시드 42, 단계 13, 행 36, 교차 연결 12, 상태 줄 루트 `17496893e`, 노드 루트도 수정 전과 같다. 다크와 라이트는 같다. 문서 가로 넘침은 0이다. 표 가로 넘침은 0이다. 표 영역 상자와 세로 scrollH / clientH는 수정 전 표와 같다.

1440 이상 열 너비는 상세 56, 전체 순번 43.4, 단계 39.7, 노드 80, 노드 내 순번 45.5, actor 122.5, op 138, decision 112.7, reason 133.1, hash8 94.6, peer8 108.6이다. 수정 전 op 138.1, reason 133, hash8 94.5와 같은 자리다. 머리 줄 수도 수정 전과 같다.

1440 이상에서 op 칸은 138이고 `scrollWidth`와 `clientWidth`는 138, 가로 넘침은 0, `text-overflow`는 clip이다. `declassify.request`와 `declassify.commit`의 본문 `fullVisible`은 전문이고 줄 수는 2, 글자 상자 너비는 124.8이다. summary DOM 문자열은 `declassify.re…`, `declassify.co…`이고 summary 코드의 레이아웃 너비는 109.2이다. `getClientRects`는 `clip`을 반영하지 않아 집계 문자열에 그 미리보기가 남는다. 집계 스크립트는 그 너비가 2보다 크면 white-space를 summary 코드에서 읽어 nowrap으로 적는다. 화면에 그려진 본문은 두 줄이다. 1440×900 다크 op 칸은 `declassify.reque` / `st`이다. `state.read`, `private.write`, `shared.commit`, `declassify`, `shared.read`는 전문이 한 줄이다.

`assistant-A`는 한 줄, `white-space`는 nowrap, 1440에서 칸 너비 122.5, x는 612.6이다. 1920에서 x는 852.6이고 너비와 줄 수는 같다. peer8 머리 글자는 `peer8` 전문, 한 줄, 너비 108.6이다. 1440에서 상자는 1213.4, 164.2, 108.6×89.3이고 1920에서 x는 1453.4, y는 358.2이다. 해시 `d99b4671`은 한 줄, nowrap, 너비 76.8이다. 사유 `pending_owner_approval`은 칸 너비 133.1에서 두 줄, `text-overflow`는 clip, 보이는 글자는 전문이다.

390×844에서 `declassify.request`는 전문 한 줄이다. 칸은 140.4, `scrollWidth`와 `clientWidth`는 140이다. `declassify.commit`은 전문 한 줄, 칸 132.6, `scrollWidth`와 `clientWidth`는 133이다. summaryVisible은 빈 문자열이다. `text-overflow`는 clip이고 본문 `white-space`는 nowrap이다. 머리 글자는 모두 한 줄이고 op 머리 너비는 19.2이다. `assistant-A`는 한 줄이다. 사유 `pending_owner_approval`은 행 너비 322에서 한 줄 전문이다. 표 영역은 33, 135.4, 324, 520이고 scrollW / clientW는 322 / 322이다.

수정 후 화면은 `q894-audit-1440x810-dark.png`, `q894-audit-1440x810-light.png`, `q894-audit-1440x900-dark.png`, `q894-audit-1440x900-light.png`, `q894-audit-1920x1080-dark.png`, `q894-audit-1920x1080-light.png`, `q894-audit-390x844-dark.png`, `q894-audit-390x844-light.png`이다.

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. `q894-audit-1440-dark.png`의 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었고 여백은 rgb(13, 15, 18)이다. `q894-audit-1440-light.png`의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이고 간격은 흰색이다. 오른쪽은 1440×900 감사 화면이다.

## 시험

```text
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_op_column_full.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_peer_header_1440.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_table_fit_390.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_step_blank_rows.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest \
  gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_nodes_exist.py \
  gateway/tests/test_properties_test_paths.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view_declutter.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_reason_korean_first.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
```

- `test_audit_op_column_full.py` 2건이 16.51초에 통과했다. `test_live_p739_op_code_full_text`는 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 op 전문, summary 상자 2px 이하, 390 한 줄, 표 가로 넘침 0을 확인한다. `test_live_p739_same_seed_audit_root`의 두 실행 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다.
- `test_audit_peer_header_1440.py` 1건이 14.06초에 통과했다. `LIVE-P728`이다. 노드 루트는 위와 같다.
- `test_audit_table_fit_390.py` 1건이 14.02초에 통과했다. `LIVE-P723`이다. 노드 루트는 위와 같다.
- `test_audit_step_blank_rows.py` 1건이 15.91초에 통과했다. `LIVE-P712`이다. 노드 루트는 위와 같다.
- 속성 문서 시험 다섯 파일은 120건 통과, 1.92초, 종료 코드 0이다.
- `test_audit_view.py`는 13건 통과, 1건 xfail, 9.55초이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. `test_live_p707_deny_filter_rows_visible`, `test_live_p709_reason_cell_full_text`, `test_live_p701_audit_step_column`이 포함되어 통과했다. 기대값은 바꾸지 않았다.
- `test_audit_view_declutter.py` 1건이 7.56초에 통과했다.
- `test_reason_korean_first.py` 2건이 14.10초에 통과했다.
- M1 18단계 핀 `test_live_p325_m1_twice_matches_pin` 1건은 4.06초에 통과했다. 공식 S1~S3 q94 루트 시험 `test_s1_p19_q94_roots_unchanged_by_c16`은 종료 코드 0이고 호출 시간은 0.05초이다. 기대값은 바꾸지 않았다.
- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. FAIL 0, ALLOW 15이다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `5ce73c66fa8ce10d420e311ef4004afa3fbee9fc` | 보고서 초안 |
| `4913c6adff4beb7cd9f18bfe4d067d985c238c73` | 수정 전 측정과 화면 |
| `4aeb0a14b532fac881766ed44a0a6f20e5cc3026` | 600px 이상 op 칸 줄바꿈 |
| `fca4becc9e9b289e157c7d045d9106951f332dea` | 수정 후 화면과 1440 비교 |
| `eaee42e6e24fd2e0ae13f2fd699efc4f9b20ba84` | LIVE-P739와 시드 42 시험 |
| `e72cbe69b13c69c6ffcd71f7c382f3358b4d5c55` | 보고서 본문 |

보고서 본문 커밋은 `e72cbe69b13c69c6ffcd71f7c382f3358b4d5c55`이다.

## 레퍼런스

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용할 규칙은 내용이 뷰포트 너비 안에 들어가 가로로 잘리지 않는 것, 중요한 코드가 칸 밖으로 잘리지 않는 것, 본문 대비 4.5:1, 다크와 라이트를 둘 다 보는 것, 390과 1440에서 표가 가로로 넘치지 않는 것이다. 기존 배지 문구, 색, 글꼴, DOM 계약은 유지한다.

작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 1440 비교 그림의 다크 왼쪽은 `omp-tui-run.png`, 라이트 왼쪽은 `assistant-ui-chatgpt-clone-light.png`로 둔다.
