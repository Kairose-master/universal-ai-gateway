보안 감사 대상

변경 파일:

- `web/harness/static/audit_view.css`
- `web/harness/tests/test_audit_view.py`
- `security/properties.md`
- `handoff/q861-report.md`
- `handoff/ux-refs/after/q861-audit-1440-dark.png`
- `handoff/ux-refs/after/q861-audit-1440-light.png`
- `handoff/ux-refs/after/q861-audit-deny-1440-dark.png`
- `handoff/ux-refs/after/q861-audit-deny-1440-light.png`
- `handoff/ux-refs/after/q861-audit-deny-1920-dark.png`
- `handoff/ux-refs/after/q861-audit-deny-1920-light.png`
- `handoff/ux-refs/after/q861-audit-deny-390-dark.png`
- `handoff/ux-refs/after/q861-audit-deny-390-light.png`

감사자가 볼 지점:

- 시드 42 완료 실행에서 판정 필터 `deny`일 때 거부 행 4개의 세로 위치. `.av-table-wrap`의 `scrollHeight`와 `clientHeight`, `max-height`
- 열 머리글, 판정 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, DOM id, `#audit`
- q855 단계 열. `audit_view.js`는 수정하지 않았다
- 주인 표기 `주인 A`, `주인 B`, `주인 C`, `#plaza-game`, `window.PlazaGame`
- `LIVE-P707`과 기존 `test_live_p598_same_seed_same_roots`
- 390×844에서 표의 가로 스크롤. 행의 위·아래는 뷰포트 안에 있고, 오른쪽 열은 표 안에서 가로로 움직인다

## 기준

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 값은 `dd6b9ee3b37cda80cc8eedc2ebde505bb4a57c20`이다. 이 커밋은 q855 감사 표를 포함하고 `integration/r21`의 fast-forward이다. 작업 사본은 그 커밋이다. 동결일은 2026-12-09이다. 브랜치는 `q861-audit-deny-filter-rows-visible`이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P707`이다.

## 목표

HT_데모영상 리허설 장면 11에서 거부 필터를 켜면 감사 표의 안쪽 스크롤 때문에 거부 행 4개가 한 화면에 들어오지 않는다. 시드 42로 끝난 실행의 거부 필터 결과가 1440×900, 1920×1080, 390×844에서 표 높이 안에 모두 보이게 한다. 열 의미, 판정 문구, DOM id, `#audit`는 유지한다.

## 수정

`audit_view.css`에서 판정 선택이 `deny`이면 `.av-table-wrap`의 `max-height`를 없앤다. 전체 행 목록의 `min(520px, 75vh)`는 유지한다. 동작 칸의 코드와 해시 코드는 `white-space: nowrap`이다. 좁은 칸에서 한 글자씩 쌓이던 높이를 줄인다. `audit_view.js`, `reasons.js`, `harness.css`, `plaza_game.css`, `plaza_game.js`, `api.py`, `gateway/gateway`는 그대로다.

## 시드 42 실행

어댑터는 주인 A openai, 주인 B anthropic, 주인 C mcp이다. 완료 감사는 행 55, 교차 연결 17, 체인 검증 통과이다. 노드 루트는 gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`이다.

| 노드 | seq | 단계 | 사유 | 동작 | 행위자 |
| --- | ---: | ---: | --- | --- | --- |
| shared | 8 | 19 | `not_owner` | `shared.commit` | gateway |
| gateway | 22 | 15 | `missing_owner_signature` | `meetup.propose` | assistant-A |
| gateway | 26 | 17 | `no_write_down` | `memory.write` | assistant-A |
| gateway | 28 | 18 | `no_write_down` | `meetup.propose` | assistant-A |

판정 문구는 네 행 모두 `✕ 거부`이다. 다크와 라이트의 수치는 같았다. 필터 줄을 뷰포트 위쪽에 두고 측정했다.

| 폭 | 시점 | 행 | 뷰포트 안 | 표 영역 안 | scrollHeight | clientHeight | max-height | 행 높이 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1440×900 | 수정 전 | 4 | 4 | 4 | 485 | 485 | 520px | 105, 87, 87, 87 |
| 1920×1080 | 수정 전 | 4 | 4 | 4 | 485 | 485 | 520px | 105, 87, 87, 87 |
| 390×844 | 수정 전 | 4 | 3 | 1 | 889 | 518 | 520px | 192, 192, 167, 192 |
| 1440×900 | 수정 후 | 4 | 4 | 4 | 485 | 485 | none | 105, 87, 87, 87 |
| 1920×1080 | 수정 후 | 4 | 4 | 4 | 485 | 485 | none | 105, 87, 87, 87 |
| 390×844 | 수정 후 | 4 | 4 | 4 | 511 | 511 | none | 105, 87, 87, 87 |

390×844 수정 후 표의 가로는 862이고 보이는 가로는 322이다. 네 행의 마지막 하단은 646이고 뷰포트 높이는 844이다.

비교 화면은 `handoff/ux-refs/after/q861-audit-1440-dark.png`, `q861-audit-1440-light.png`이다. 다크 레퍼런스는 `omp-tui-run.png`, 라이트 레퍼런스는 `assistant-ui-chatgpt-clone-light.png`이다. 폭별 화면은 `q861-audit-deny-<폭>-<테마>.png`이다.

## 확인

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
"$PY" scripts/ui_spec_check.py --screen harness
"$PY" scripts/ui_xss_lint.py
"$PY" -m pytest web/harness/tests/test_audit_view.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_states.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_view_declutter.py -q -n 1
"$PY" -m pytest gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py -q -n 2
"$PY" -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin \
  gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
```

- 하네스 화면 규격과 XSS 린트는 통과했다. 글자 대비는 다크·라이트 모두 4.5 이상이다.
- `test_audit_view.py`는 12건 통과, 1건 strict xfail이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. `LIVE-P707`은 그 12건에 들어 있다.
- `test_audit_states.py` 3건, `test_audit_view_declutter.py` 1건이 통과했다. 브라우저 시험은 한 번에 하나만 실행했다.
- 속성 문서 검사 두 파일과 M1 18단계 핀, 공식 S1~S3 q94 루트 검사가 통과했다. 기대값은 바꾸지 않았다.
- 같은 시드 두 번의 감사 루트는 기존 `test_live_p598_same_seed_same_roots` 한 건을 그대로 둔다. 시나리오 시험을 새로 추가하지 않았다.
- `gateway/gateway` 변경이 없다. 변이 검사는 필요 없다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다. 전체 게이트는 실행하지 않았다.

## 커밋

- 초안 `9d17a9960fb1b5659ab697a912c7939a6b38a804`
- 스타일 `7673f6014887bfcf30d339cf615593788ed1c641`
- 시험 `3737db8a71ac775b9d4c37919c75526f6f5a28e5`
- `LIVE-P707` `c125048c925a072517fdffe0b2d900c1fb17d017`
- 화면 `1f3343d83b5060e2b355da838de6362bd3778206`
- 보고서 `6632f5b39721567e0eba184daf80b3496049e213`
