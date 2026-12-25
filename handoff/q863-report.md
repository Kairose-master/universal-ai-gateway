보안 감사 대상

## 변경 파일

- `web/harness/static/audit_view.css`
- `web/harness/tests/test_audit_view.py`
- `security/properties.md`
- `handoff/q863-report.md`
- `handoff/ux-refs/after/q863-audit-1440-dark.png`
- `handoff/ux-refs/after/q863-audit-1440-light.png`
- `handoff/ux-refs/after/q863-audit-390-dark.png`
- `handoff/ux-refs/after/q863-audit-390-light.png`

감사자가 볼 지점:

- 감사 표 reason 칸. 길이 14를 넘는 사유는 말줄임 없이 칸 안에서 줄바꿈된다. 요약의 13자 미리보기는 1px 클립이다.
- `reasons.js`에 한글 설명이 있는 코드는 `.av-fold p`가 16px로 앞에 있고, 영문 코드는 12px이다. `live_ai_unavailable`는 한글 문구가 없어 영문 전문만 보인다.
- `reasons.js`의 TEXT 다섯 문구, 판정 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, 열 머리글, DOM id, `#audit`
- q854의 `.reason-ko` `float: left`와 `.reason-code`. q858 안내 칩. q861 거부 필터의 `max-height: none`
- 주인 표기 `주인 A`, `주인 B`, `주인 C`, `#plaza-game`, `window.PlazaGame`
- `LIVE-P709`. 같은 시드 두 번의 감사 루트는 기존 `web/harness/tests/test_audit_view.py::test_live_p598_same_seed_same_roots` 한 건이다.
- 화면의 `gw` seq 22 행과 시험이 덧붙인 gateway 행은 시드 42 응답에 없는 표시 행이다.

## 목표

HT_데모영상 dd6b9ee3에서 감사 표 reason 칸이 `live_ai_unava…`처럼 잘렸다. 칸을 줄바꿈하고 너비를 정해 긴 사유 전문이 읽히게 한다. 한글 설명을 앞에 두고 영문 코드는 보조로 둔다. 판정 문구, 열 의미, DOM id는 유지한다.

## 기준

작업 사본의 기준 커밋은 `537e900ecc1e2add28909d10978b3a15981716c0`이다. 이 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이고 q854, q858, q861 병합을 포함한다. 작업 시작 때 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이고 `origin/integration/r21`은 `986bdd8f37527c54197c475876c04da151aee494`이다. 보고서 작성 시점의 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 값은 `d8b7c796691dd12cb8681077db571b0e953e63e8`이다. 동결일은 2026-12-09이다. 브랜치는 `q863-audit-reason-cell-wrap`이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P709`이다.

## 수정

`web/harness/static/audit_view.css`의 reason 칸(`td:nth-child(9)`)은 너비 18em이다. 접힌 `.av-fold`의 `::details-content`는 `content-visibility: visible`이라 전문이 그려진다. 요약은 1px 클립이고, 포커스 윤곽은 `.av-fold:focus-within`이다. 한글 설명 `p`는 `order: -1`, 16px, 굵기 650이다. 영문 `code`는 `order: 1`, 12px, `var(--muted)`이다. 줄바꿈은 `overflow-wrap: break-word`이다. 거부 필터가 `.av-table-wrap`의 `max-height`를 없애는 규칙과 동작·해시의 `white-space: nowrap`은 그대로다.

`web/harness/static/audit_view.js`, `web/harness/static/reasons.js`, `web/harness/static/harness.css`, `web/harness/static/guide.js`, `gateway/gateway`는 기준 커밋과 같다. `reasons.js`의 TEXT는 `waiting_confirm`, `missing_owner_signature`, `not_your_confirmation`, `no_write_down`, `not_owner` 다섯 문구이다.

## 실측

어댑터는 주인 A openai, 주인 B anthropic, 주인 C mcp이다. 시드 42 완료 감사는 행 55, 교차 연결 17, 체인 검증 통과이다. 노드 루트는 gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`이다. 길이 14를 넘는 시드 사유는 `forward_gateway`, `missing_owner_signature`, `pending_owner_approval`이다. `live_ai_unavailable`는 응답에 없다.

화면은 한글 사유와 영문 전문이 한 프레임에 들어오도록 표시 행을 하나 넣었다. 노드 `gw`, seq 22, 판정 deny, 동작 `meetup.propose`, 행위자 `assistant-A`, 해시 앞 8자 `ab12cd34`, 사유 `live_ai_unavailable`이다. 정렬은 gateway seq 22의 `missing_owner_signature` 다음이다. 시험 `web/harness/tests/test_audit_view.py::test_live_p709_reason_cell_full_text`의 표시 행은 노드 gateway이고 seq는 응답의 최대 seq 다음 값이며 해시 앞 8자는 같다.

1440×900과 390×844의 다크·라이트에서 두 행의 배치 수치는 같았다. 칸 너비 300px, 코드 1줄, 요약 상자 1×1px, 문서 가로는 뷰포트와 같다. 말줄임과 칸 넘침은 없다. 한글이 있는 행은 설명이 코드보다 위다.

| 테마 | 행 | 한글 | 코드 | 한글 px | 코드 px | 한글 대비 | 코드 대비 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| dark | gateway-22 | 주인 서명이 없어 거부 | `missing_owner_signature` | 16 | 12 | 15.80 | 6.51 |
| dark | gw-22 |  | `live_ai_unavailable` |  | 12 |  | 6.51 |
| light | gateway-22 | 주인 서명이 없어 거부 | `missing_owner_signature` | 16 | 12 | 19.42 | 5.78 |
| light | gw-22 |  | `live_ai_unavailable` |  | 12 |  | 5.78 |

1440 비교 화면은 `handoff/ux-refs/after/q863-audit-1440-dark.png`, `handoff/ux-refs/after/q863-audit-1440-light.png`이다. 다크 레퍼런스는 omp-tui-run.png, 라이트 레퍼런스는 assistant-ui-chatgpt-clone-light.png이다. 390 화면은 `handoff/ux-refs/after/q863-audit-390-dark.png`, `handoff/ux-refs/after/q863-audit-390-light.png`이다. 390은 reason 열을 가로로 옮겨 사유 전문이 보이게 찍었다.

## 결과

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
"$PY" -m pytest web/harness/tests/test_audit_view.py -q -n 1 --tb=line
"$PY" -m pytest web/harness/tests/test_audit_view_declutter.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_states.py -q -n 1
"$PY" -m pytest web/harness/tests/test_reason_korean_first.py -q -n 1
"$PY" -m pytest web/harness/tests/test_guide_chip.py -q -n 1
"$PY" -m pytest gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_test_paths.py \
  gateway/tests/test_properties_nodes_exist.py -q -n 2
"$PY" -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 1
"$PY" -m pytest gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
"$PY" scripts/ui_spec_check.py --screen harness
"$PY" scripts/ui_xss_lint.py
```

- `web/harness/tests/test_audit_view.py`는 12건 통과, 1건 실패, 1건 strict xfail이다. 10.22초. `LIVE-P709`는 통과 12건에 들어 있다. xfail은 기존 `web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16`이다.
- 실패는 `web/harness/tests/test_audit_view.py::test_live_p598_no_raw_or_signature`이다. `web/harness/static/audit_view.js` 434행 주석에 `//`가 있고, 시험은 JS와 CSS에서 `//`를 거부한다. 주석과 단언은 기준 커밋 `537e900ecc1e2add28909d10978b3a15981716c0`에 있다. q863은 그 JS를 고치지 않았다. `web/harness/static/audit_view.css`에는 `//`가 없다. 기대값은 그대로 두었다.
- `web/harness/tests/test_audit_view_declutter.py` 1건 6.82초, `web/harness/tests/test_audit_states.py` 3건 6.82초, `web/harness/tests/test_reason_korean_first.py` 2건 15.34초, `web/harness/tests/test_guide_chip.py` 1건 0.31초가 통과했다. 브라우저 시험은 한 번에 하나만 실행했다.
- 속성 문서 시험은 진행 표시 120칸이고 exit 0이다.
- M1 18단계 핀 `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`은 1건 통과, 4.17초이다. 공식 S1~S3 q94 루트 `gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16`은 exit 0이다. 기대값은 바꾸지 않았다.
- 같은 시드 두 번의 감사 루트 시험은 새로 만들지 않았다.
- 하네스 화면 규격과 XSS 린트는 exit 0이다. 글자 대비는 다크·라이트 모두 4.5 이상이다.
- `gateway/gateway` 변경이 없다. 변이 검사는 필요 없다. 전체 게이트는 실행하지 않았다.

## 커밋

- 초안 `13b1195c52f84687d55dc663eb0b8f28d985730a`
- 스타일 `495c7b29127abfd19c287a5b532684ef9b1fc84b`
- 시험 `d266da9e627c47bba4984a4e52885989e57755b4`
- `LIVE-P709` `cd32b884316b58645c44b6a4e4c60db8bc9eb316`
- 화면 `8f6dcb733c033ed9feddfcc17333d7c0465217d3`
- 보고서 `a4bd93e67f6f9b983e9d581a537fbda7a8115cee`
