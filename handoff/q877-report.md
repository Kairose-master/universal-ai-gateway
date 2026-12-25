보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.css` | `@media (max-width: 599px)`에서만 감사 표를 줄바꿈한다. 열 제목, DOM id, `#audit`, `#audit-view`는 유지한다. 1440 이상 표 규칙은 그대로다. |
| `web/harness/tests/test_audit_table_fit_390.py` | `LIVE-P723`. 시드 42 세 주인 재현을 두 번 실행해 노드별 감사 루트를 비교한다. |
| `security/properties.md` | `LIVE-P723` 정의와 시험 노드. |
| `handoff/ux-refs/after/q877-done-before-390-dark.png` | 수정 전 완료, 390 다크. |
| `handoff/ux-refs/after/q877-done-before-390-light.png` | 수정 전 완료, 390 라이트. |
| `handoff/ux-refs/after/q877-done-before-1440-dark.png` | 수정 전 완료, 1440 다크. |
| `handoff/ux-refs/after/q877-done-before-1440-light.png` | 수정 전 완료, 1440 라이트. |
| `handoff/ux-refs/after/q877-step13-before-390-dark.png` | 수정 전 단계 13, 390 다크. |
| `handoff/ux-refs/after/q877-step13-before-390-light.png` | 수정 전 단계 13, 390 라이트. |
| `handoff/ux-refs/after/q877-step13-before-1440-dark.png` | 수정 전 단계 13, 1440 다크. |
| `handoff/ux-refs/after/q877-step13-before-1440-light.png` | 수정 전 단계 13, 1440 라이트. |
| `handoff/ux-refs/after/q877-done-390-dark.png` | 수정 후 완료, 390×844 다크. |
| `handoff/ux-refs/after/q877-done-390-light.png` | 수정 후 완료, 390×844 라이트. |
| `handoff/ux-refs/after/q877-step13-390-dark.png` | 수정 후 단계 13, 390×844 다크. |
| `handoff/ux-refs/after/q877-step13-390-light.png` | 수정 후 단계 13, 390×844 라이트. |
| `handoff/ux-refs/after/q877-done-1440-dark.png` | 2896×900. 왼쪽 `omp-tui-run.png`, 오른쪽 완료 1440 다크. |
| `handoff/ux-refs/after/q877-done-1440-light.png` | 2896×900. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽 완료 1440 라이트. |
| `handoff/ux-refs/after/q877-step13-1440-dark.png` | 2896×900. 왼쪽 `omp-tui-run.png`, 오른쪽 단계 13 1440 다크. |
| `handoff/ux-refs/after/q877-step13-1440-light.png` | 2896×900. 왼쪽 `assistant-ui-chatgpt-clone-light.png`, 오른쪽 단계 13 1440 라이트. |
| `handoff/q877-report.md` | 기준 SHA, 수정 전후 칸 크기, 가로 스크롤, 시험 결과, 커밋. |

감사자가 볼 지점: 390×844 다크·라이트에서 `.av-table-wrap`의 `scrollWidth`가 `clientWidth`와 같은지. 열 머리가 한 글자씩 쌓이지 않는지. 동작 코드와 hash8이 한 줄인지. 긴 사유 칸에 `missing_owner_signature`와 `주인 서명이 없어 거부`가 있고 칸 스크롤이 없는지. 판정 배지 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 주인 표기 `주인 A/B/C`, `#plaza-game`, `window.PlazaGame`이 유지되는지. 공개 단계 번호, 거부 필터의 `max-height: none`, 한글 설명이 영문 코드보다 앞인 규칙이 유지되는지. `harness.css`, `guide.js`, `plaza_layout.css`, `audit_view.js`는 변경 목록에 없다. 1440 표는 수정 전과 같이 표 안 가로 넘침 103px가 남는다.

## 목표

390×844 다크·라이트에서 감사 표가 `.av-table-wrap` 안에 들어가게 한다. 열 의미는 유지한다. 칸이 한 글자씩 세로로 쌓이거나 말줄임으로 동작 코드와 해시가 잘리지 않게 한다. 긴 사유는 칸 안에서 줄바꿈한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 그 팁의 조상이다. `LIVE-P709`, `LIVE-P712`, q866 단계 칸은 로컬 `integration/r21`에 없다. 작업 사본 `q877-audit-table-fits-390`는 `6f0e143eb3ff98e3e5cc871fea488640924f0e4d`에서 분기했다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P723`이다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 적용한 규칙은 다크와 라이트를 둘 다 보는 것, 390과 1440을 재는 것, 본문 16px와 44px 조작 높이를 유지하는 것, 390에서 표가 가로로 잘리지 않게 하는 것이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다.

## 수정 전 측정

시드 42. 주인 A는 gemini, 주인 B는 mcp, 주인 C는 openai. 단계 13은 `waiting_confirm`, 확인 주인은 주인 A, 감사 행 36, 상태 줄 루트 `17496893e`이다. 완료 화면은 단계 19/19, 감사 행 55, 교차 연결 17, 체인 검증 통과, 노드 루트 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다. `#audit > .table-wrap`의 display는 none이다. 다크와 라이트의 칸 크기는 같다.

표 영역은 `.av-table-wrap`이다. 문서 가로 스크롤은 없고, 표 안 가로 스크롤이 있다. `scrollW`는 표 내용 너비, `clientW`는 보이는 너비다.

| 화면 | 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 | 표 높이 scrollH / clientH |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 단계 13 | 390×844 | 33, 70, 324, 520 | 1077 | 322 | 755 | 3484 / 518 |
| 단계 13 | 1440×900 | 347, 177, 991, 520 | 1077 | 974 | 103 | 3484 / 503 |
| 완료 | 390×844 | 33, 70, 324, 520 | 1077 | 322 | 755 | 5221 / 518 |
| 완료 | 1440×900 | 347, 178, 991, 520 | 1077 | 974 | 103 | 5221 / 503 |

열 너비는 390과 1440이 같다. 단위는 px다.

| 열 | 너비 | 머리 줄 |
| --- | ---: | ---: |
| 상세 | 56 | 1 |
| 전체 순번 | 39.7 | 2 |
| 단계 | 39.7 | 1 |
| 노드 | 80 | 1 |
| 노드 내 순번 | 39.7 | 3. 가운데 줄 너비 14 미만 |
| actor | 80 | 1 |
| op | 138.1 | 1 |
| decision | 112.7 | 1 |
| reason | 300 | 1 |
| hash8 | 88.8 | 1 |
| peer8 | 102.8 | 1 |

390에서 보이는 폭 322px에는 상세, 전체 순번, 단계, 노드, 노드 내 순번과 actor의 앞부분만 들어간다. op, decision, reason, hash8, peer8은 가로 스크롤 안에 있다. 단계 칸은 39.7×86.6이고 완료 첫 행 글자는 `1`, 긴 사유 행 gateway-22의 단계 칸은 `15`다. 노드 칸은 `gateway` 한 줄이다. reason 칸은 300×86.6이고 gateway-22의 사유는 `missing_owner_signature`와 `주인 서명이 없어 거부`다. hash8 칸은 88.8×86.6이고 코드 `0ab59d14`의 글자 너비는 76.8이다. `assistant-A`는 actor 칸 80px 안에서 두 줄로 나뉜다.

## 수정

`audit_view.css`의 `@media (max-width: 599px)`에만 규칙을 더했다. 표와 thead, tbody는 block이다. 머리 행과 본문 행은 flex-wrap이다. 칸의 최소 너비는 내용 너비이고, 사유 칸은 행 너비 전체를 쓰며 `white-space: normal`이다. 동작 코드와 해시는 `white-space: nowrap`이다. 길이 14를 넘는 동작의 summary는 1px로 가리고 `::details-content`로 코드 전문을 보인다. 1440과 1920의 표 너비 규칙은 그대로다. `audit_view.js`의 단계 연결, `harness.css`, `guide.js`, `plaza_layout.css`는 변경하지 않았다.

## 수정 후 측정

같은 시드 42 실행이다. 완료 루트는 수정 전과 같다. 단계 13 상태 줄은 `단계 13/19`, 루트 `17496893e`, 행 36이다. 완료 상태 줄은 `단계 19/19`, 루트 `f96a81c38`, 행 55이다. 문서 너비는 뷰포트와 같다. `#audit > .table-wrap`의 display는 none이다. 칸 너비와 스크롤 폭은 다크와 라이트가 같다.

| 화면 | 뷰포트 | 표 영역 x, y, w, h | scrollW | clientW | 가로 넘침 | 표 높이 scrollH / clientH |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 단계 13 | 390×844 | 33, 56, 324, 520 | 322 | 322 | 0 | 5363 / 518 |
| 단계 13 | 1440×900 | 347, 177, 991, 520 | 1077 | 974 | 103 | 3484 / 503 |
| 완료 | 390×844 | 33, 56, 324, 520 | 322 | 322 | 0 | 8165 / 518 |
| 완료 | 1440×900 | 347, 178, 991, 520 | 1077 | 974 | 103 | 5221 / 503 |

390 열 머리는 모두 한 줄이고 높이 26.6이다. 너비 14 미만인 머리 줄은 없다.

| 열 | 너비 |
| --- | ---: |
| 상세 | 27.7 |
| 전체 순번 | 59 |
| 단계 | 27.7 |
| 노드 | 27.7 |
| 노드 내 순번 | 76.5 |
| actor | 39.5 |
| op | 19.2 |
| decision | 63.8 |
| reason | 51.7 |
| hash8 | 47 |
| peer8 | 44.6 |

390 완료 첫 행 gateway-0의 높이는 146.8이다. 단계 칸은 `1`, 9.8×26.6, 한 줄이다. 노드 칸은 `gateway`, 61.2×26.6, 한 줄이다. op는 `state.read`, 78×21.8, 한 줄이다. reason은 `ok`, 322×21.8이고 칸의 scrollWidth와 clientWidth는 322다. hash8은 `0ab59d14`와 복사 단추, 124.8×45, 코드 글자 너비 76.8, 한 줄이다.

390 완료의 긴 사유 행 gateway-22 높이는 150이다. 단계 칸은 `15`, 19.7×26.6, 한 줄이다. op는 `meetup.propose`, 109.2×21.8, 한 줄이다. reason 칸은 322×25이고 scrollWidth와 clientWidth는 322다. 칸 문자열에 `missing_owner_signature`와 `주인 서명이 없어 거부`가 있다. 칸 안의 첫 `code`는 가려진 summary라 미리보기 `missing_owner…`를 돌려준다. 보이는 코드 전문은 `div > code`이며 `test_live_p709_reason_cell_full_text`가 390 다크·라이트에서 칸 안 전문, 말줄임 없음, 한글이 앞임을 통과했다. hash8은 `d5374834`, 124.8×45, 한 줄이다.

단계 13의 390 화면에는 gateway-22 행이 없다. 첫 행 칸 크기는 완료 첫 행과 같다. 표 안 가로 넘침은 0이다.

1440 열 너비와 머리 줄은 수정 전과 같다. `노드 내 순번` 머리는 세 줄이고 가운데 줄 너비는 14 미만이다. 완료 첫 행 높이는 86.6이다. gateway-22의 reason 칸은 300×86.6이고 문자열에 같은 사유가 있다. 표 안 가로 넘침 103px는 peer8 쪽이다. 문서 너비는 1440이다.

1440 비교 그림은 2896×900이다. 가운데 간격은 16px이다. 다크 왼쪽은 `handoff/ux-refs/omp/omp-tui-run.png`를 1440×900 안에 비율을 유지해 두었다. 라이트 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 오른쪽은 같은 뷰포트의 완료 또는 단계 13 화면이다.

## 시험

```text
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest \
  gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_nodes_exist.py -q -n 2
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_table_fit_390.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_step_blank_rows.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_states.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view_declutter.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_reason_korean_first.py -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 1
PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py
/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py
```

- 속성 문서 시험 네 파일은 종료 코드 0이다.
- `test_audit_table_fit_390.py` 1건이 13.68초에 통과했다. 두 실행의 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다.
- `test_audit_view.py`는 13건 통과, 1건 xfail, 9.61초이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. `test_live_p707_deny_filter_rows_visible`와 `test_live_p709_reason_cell_full_text`가 포함되어 통과했다. 기대값은 바꾸지 않았다.
- `test_audit_step_blank_rows.py` 1건이 13.66초에 통과했다. 노드 루트는 위와 같다.
- `test_audit_states.py` 3건이 6.48초에 통과했다.
- `test_audit_view_declutter.py` 1건이 7.55초에 통과했다.
- `test_reason_korean_first.py` 2건이 14.21초에 통과했다.
- M1 18단계 핀 1건은 3.92초에 통과했다. 공식 S1~S3 q94 루트 시험 `test_s1_p19_q94_roots_unchanged_by_c16`은 종료 코드 0이다. 기대값은 바꾸지 않았다.
- `scripts/ui_spec_check.py`는 종료 코드 0이다. 채팅·하네스·메시 각 28항목, 합계 PASS 84, FAIL 0이다.
- `scripts/ui_xss_lint.py`는 종료 코드 0이다. FAIL 0, ALLOW 15이다.

`gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`, `scripts/ci_gate.sh`, `scripts/final4.sh`, `run_mutants.py`는 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `9524663615b67e25f7ef3a3f8a768a2ec67dd6e5` | 보고서 초안 |
| `25618c6cbe58857cb3949890cb7c10a5391951fe` | 수정 전 측정과 화면 |
| `24fa90d44c3f587fd3521ea45d9144f2b4aee213` | 390 폭 감사 표 줄바꿈 |
| `a64a2c514462c215f900c8f3deb80f0a56821721` | LIVE-P723과 시드 42 시험 |
| `16f88f89b1a2b89f1f7a9c040febdf6228ac00f8` | 수정 후 390·1440 화면 |
| `410c90782b414a92c08b2bcac5de6b6e91fe51d4` | 보고서 본문 |

보고서 본문 커밋은 `410c90782b414a92c08b2bcac5de6b6e91fe51d4`이다.
