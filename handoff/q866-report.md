보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.js` | 리허설 표의 단계 칸은 공개 `audit_steps`의 `node:seq` 양의 정수만 쓴다. 공개 번호가 없는 행의 칸은 그대로 둔다. 열 제목과 DOM id는 유지한다. |
| `web/harness/tests/test_audit_step_blank_rows.py` | LIVE-P712. 시드 42 세 주인 재현을 두 번 실행해 노드별 감사 루트를 비교한다. 같은 시험에서 `state.read`, `private.write`, 거부 행의 단계 칸과 공개 번호 없는 행을 확인한다. |
| `security/properties.md` | LIVE-P712 정의와 시험 노드. |
| `handoff/ux-refs/after/q866-audit-1440-dark.png` | 1440 다크. 왼쪽은 `omp-tui-run.png`, 오른쪽은 감사 표. |
| `handoff/ux-refs/after/q866-audit-1440-light.png` | 1440 라이트. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`. |
| `handoff/ux-refs/after/q866-audit-390-dark.png` | 390 다크. `state.read` 단계 1, `private.write` 단계 1·4·7. |
| `handoff/ux-refs/after/q866-audit-390-light.png` | 390 라이트. 같은 단계 칸. |
| `handoff/ux-refs/after/q866-step13-1440-dark.png` | 단계 13 확인 대기, 1440 다크. |
| `handoff/ux-refs/after/q866-step13-1440-light.png` | 단계 13 확인 대기, 1440 라이트. |
| `handoff/q866-report.md` | 재현 대조, 단계 칸 측정, 시험 결과, 커밋. |

감사자가 볼 지점: 단계 번호는 공개 `GET /plaza/api/presentation`의 `audit_steps`에 있는 값만 쓴다. 없는 번호는 만들지 않는다. q855의 `node:seq` 연결과 q861의 거부 필터 높이는 유지한다. 판정 문구, 주인 표기, `#plaza-game`, `window.PlazaGame`은 유지한다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `80186cee09a4fcc9a39653300a61b93fc8a813df`이다. 이 커밋은 `feat/r21-multihost` 팁이고 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 작업 사본은 이 커밋에서 분기했다. 보고서 작성 시점의 `wt-r21`은 `4a5ddb03fd431553ec41bc8714038f0690467de8`이고, 이 브랜치와의 공통 조상은 `80186cee`이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 q855 단계 열과 q861 거부 필터가 없다. 동결일은 2026-12-09이다. 브랜치는 `q866-audit-step-blank-rows`이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P712이다.

## 목표

q855가 공개 `audit_steps`로 단계 번호를 연결한 뒤에도 리허설 감사 표의 `state.read`, `private.write`, 일부 거부 행은 단계 칸이 `기록 없음`이다. 공개 번호가 있는 행은 그 번호를 보이게 하고, 공개 번호가 없는 행만 `기록 없음`으로 둔다.

## 재현 대조

시드 42, 주인 세 명, 어댑터 openai·anthropic·mcp, 재현 모드로 19단계를 완료했다. `GET /plaza/api/audit`는 행 55, 교차 연결 17, 체인 검증 통과다. 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다. `GET /plaza/api/verify`의 pin matches는 true다.

`GET /plaza/api/presentation`의 `audit_steps`는 55행 모두에 `node:seq` 정수를 둔다. 공개 번호가 없는 행은 0건이다.

완료 화면에서 `#audit-view` 단계 칸 55개는 그 공개 번호다. `기록 없음`은 0건이다. `#audit`는 `av-on`이고 `#audit > .table-wrap`의 display는 none이다. 그 리허설 표의 단계 칸은 50개가 `기록 없음`이고, 50개 모두 공개 번호가 있다. 리허설 표에서 번호가 이미 보이던 5행은 `meetup.propose` 허용 13, `meetup.propose` 거부 15와 18, `memory.write` 거부 17, `private.read` 허용 16이다.

`state.read` 20행과 `private.write` 3행은 리허설 표에서 `기록 없음`이다. 거부 4행 가운데 `shared` seq 8 `not_owner`만 리허설 표가 `기록 없음`이고 공개 번호는 19다. gateway seq 22, 26, 28은 공개 번호 15, 17, 18이고 리허설 표에도 그 번호가 있다.

| 노드 | seq | op | 판정 | 사유 | 공개 단계 |
| --- | ---: | --- | --- | --- | ---: |
| gateway | 0 | `state.read` | allow | `ok` | 1 |
| private-A | 0 | `private.write` | allow | `ok` | 1 |
| private-B | 0 | `private.write` | allow | `ok` | 4 |
| private-C | 0 | `private.write` | allow | `ok` | 7 |
| shared | 0 | `shared.commit` | allow | `ok` | 3 |
| gateway | 1 | `state.read` | allow | `ok` | 2 |
| private-A | 1 | `declassify.request` | pending | `pending_owner_approval` | 2 |
| private-B | 1 | `declassify.request` | pending | `pending_owner_approval` | 5 |
| private-C | 1 | `declassify.request` | pending | `pending_owner_approval` | 8 |
| shared | 1 | `shared.commit` | allow | `ok` | 6 |
| gateway | 2 | `declassify` | allow | `ok` | 3 |
| private-A | 2 | `declassify.commit` | pending | `forward_gateway` | 3 |
| private-B | 2 | `declassify.commit` | pending | `forward_gateway` | 6 |
| private-C | 2 | `declassify.commit` | pending | `forward_gateway` | 9 |
| shared | 2 | `shared.commit` | allow | `ok` | 9 |
| gateway | 3 | `shared.commit` | allow | `ok` | 3 |
| private-A | 3 | `declassify.commit` | allow | `ok` | 3 |
| private-B | 3 | `declassify.commit` | allow | `ok` | 6 |
| private-C | 3 | `declassify.commit` | allow | `ok` | 9 |
| shared | 3 | `shared.read` | allow | `ok` | 10 |
| gateway | 4 | `state.read` | allow | `ok` | 3 |
| private-A | 4 | `private.read` | pending | `taint_report` | 16 |
| shared | 4 | `shared.read` | allow | `ok` | 11 |
| gateway | 5 | `state.read` | allow | `ok` | 4 |
| shared | 5 | `shared.read` | allow | `ok` | 12 |
| gateway | 6 | `state.read` | allow | `ok` | 5 |
| shared | 6 | `shared.commit` | allow | `ok` | 13 |
| gateway | 7 | `declassify` | allow | `ok` | 6 |
| shared | 7 | `shared.read` | allow | `ok` | 14 |
| gateway | 8 | `shared.commit` | allow | `ok` | 6 |
| shared | 8 | `shared.commit` | deny | `not_owner` | 19 |
| gateway | 9 | `state.read` | allow | `ok` | 6 |
| gateway | 10 | `state.read` | allow | `ok` | 7 |
| gateway | 11 | `state.read` | allow | `ok` | 8 |
| gateway | 12 | `declassify` | allow | `ok` | 9 |
| gateway | 13 | `shared.commit` | allow | `ok` | 9 |
| gateway | 14 | `state.read` | allow | `ok` | 9 |
| gateway | 15 | `state.read` | allow | `ok` | 10 |
| gateway | 16 | `state.read` | allow | `ok` | 11 |
| gateway | 17 | `state.read` | allow | `ok` | 12 |
| gateway | 19 | `shared.commit` | allow | `ok` | 13 |
| gateway | 20 | `state.read` | allow | `ok` | 13 |
| gateway | 21 | `state.read` | allow | `ok` | 14 |
| gateway | 23 | `state.read` | allow | `ok` | 15 |
| gateway | 24 | `taint.report` | allow | `ok` | 16 |
| gateway | 25 | `state.read` | allow | `ok` | 16 |
| gateway | 27 | `state.read` | allow | `ok` | 17 |
| gateway | 29 | `state.read` | allow | `ok` | 18 |
| gateway | 30 | `state.read` | allow | `ok` | 18 |
| gateway | 31 | `state.read` | allow | `ok` | 19 |

장면 13은 단계 13 확인 대기이다. 감사 행 36, `audit_steps` 36, 공개 번호가 없는 행은 0건이다. `state.read` 12행의 공개 번호는 1부터 12이고, `private.write`는 private-A 1, private-B 4, private-C 7이다. 거부 행은 없다. 대기 6행도 공개 번호가 있다.

## 화면

`audit_view.js`의 `fillLegacySteps`는 `#audit > .table-wrap`의 머리글이 `단계`, `노드`, `노드 내 순번`일 때 `node:seq`의 공개 양의 정수를 단계 칸에 쓴다. 공개 번호가 없는 행의 칸은 바꾸지 않는다. q855의 `viewModel` 연결, 두 단계 `refresh`, `fetch(` 1회, q861의 거부 필터 높이 규칙은 그대로다. CSS는 수정하지 않았다. `#audit.av-on > .table-wrap`의 display는 none이다.

채운 뒤 완료 화면을 다시 측정했다. 감사 행 55, `audit_steps` 55, 공개 번호가 없는 행은 0건이다. `#audit-view` 단계 칸 55개와 리허설 표 단계 칸 55개는 공개 번호와 같다. `기록 없음`은 0건이고, 칸과 공개 번호가 다른 행은 0건이다. `state.read` 20행, `private.write` 3행, 거부 4행의 칸은 위 표의 공개 단계와 같다. `shared` seq 8 `not_owner`의 칸은 19이다. gateway seq 22, 26, 28의 칸은 15, 17, 18이다. 판정 배지는 `✓ 허용`, `✕ 거부`이다. `#plaza-game`이 있고 `window.PlazaGame`는 object이다.

재촬영 고정 `--step 13`은 화면 단계 13, 확인 대기, 감사 행 36, 상태 표시줄 루트 `17496893e`이다. 장면표의 이름은 07 모임 대기이다. 이 화면의 `#audit-view`와 리허설 표는 각 36행이고, 공개 번호가 없는 행과 `기록 없음`은 0건이다. `state.read` 12행의 단계 칸은 gateway seq 0·1·4·5·6·9·10·11·14·15·16·17에서 1부터 12이다. `private.write`는 private-A seq 0이 1, private-B seq 0이 4, private-C seq 0이 7이다. 거부 행은 없다. 대기 6행을 포함한 나머지 행도 공개 번호와 칸이 같다. 상태 표시줄은 `단계 13/19`, 루트 `17496893e`이다. 1440 화면의 첫 네 행은 gateway `state.read` 단계 1, private-A `private.write` 단계 1, private-B 단계 4, private-C 단계 7이다.

1440 비교 화면의 오른쪽은 같은 네 행이다. `state.read`는 `✓ 허용`과 reason `ok`, hash8 `0ab59d14`이다. 390 화면은 그 네 행의 단계 칸이 가로 뷰포트 안에 있다. 표의 오른쪽 열은 가로 스크롤에 있다.

## 확인

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
"$PY" scripts/ui_spec_check.py --screen harness
"$PY" scripts/ui_xss_lint.py
"$PY" -m pytest gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_nodes_exist.py -q -n 2
"$PY" -m pytest web/harness/tests/test_audit_step_blank_rows.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_view.py -q -n 1
"$PY" -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 1
"$PY" -m pytest gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 1
```

- 하네스 화면 규격은 PASS다. 다크·라이트 글자 대비는 4.5 이상이다.
- XSS 린트 종료 코드는 0이고 항목은 ALLOW이다.
- 속성 문서 시험 네 파일은 종료 코드 0이다.
- `test_audit_step_blank_rows.py` 1건이 15.62초에 통과했다. 두 실행의 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다. 감사 행은 55, 교차 연결은 17, 핀 일치는 true다. 공개 번호가 있는 행의 리허설 단계 칸은 그 번호이고, `audit_steps`에서 뺀 `state.read` 한 행은 `기록 없음`이다.
- `test_audit_view.py`는 13건 통과, 1건 xfail이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다. 기대값은 바꾸지 않았다.
- M1 18단계 핀 1건은 4.11초에 통과했다. 공식 S1~S3 q94 루트 시험 `test_s1_p19_q94_roots_unchanged_by_c16`은 종료 코드 0이다.
- `gateway/gateway` 변경이 없다. 변이 검사는 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다. 전체 게이트와 `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `b7393f4242b49f2cae4160f3aa57a27a71fe23d2` | 보고서 초안 |
| `ab60440937e72e6fc1dba8322f12dcbef2c34a8b` | 재현 대조 |
| `253074b8b7f1e977638682ff2617dcc9bb9debe1` | 리허설 표 단계 칸에 공개 단계 번호 |
| `f465bd049cfa0f67541e5ede6ef22cb2f8d64bad` | 1440·390 화면 |
| `589aae756be0fc51acb859cc12b8c4ca018a6675` | LIVE-P712와 시드 42 시험 |
| `a0aeef3cfbc5d382aef97bc95b92ff6e3a31757e` | 보고서 본문 |

보고서 본문 커밋은 `a0aeef3cfbc5d382aef97bc95b92ff6e3a31757e`이다.
