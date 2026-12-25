보안 감사 대상

- 변경 파일: `web/harness/static/harness.js`, `web/harness/tests/test_ui.py`, `web/harness/tests/test_confirm_banner.py`, `security/properties.md`, `handoff/q849-report.md`
- 범위 밖: `web/harness/static/audit_view.js`, `web/harness/static/audit_view.css`, `gateway/gateway`
- 감사자가 볼 지점: 확인 대기 화면에서 `not_your_confirmation` 안내 배너가 확인 카드 안에 있고 `id="plaza-game"`보다 앞에 있는지. 그 화면의 `data-action="confirm"` 단추가 확인 카드에 있는지. `id="confirm-card-title"`, `id="confirms"`, `id="confirms-title"`와 배지 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`, `ℹ 준비`, `ℹ 막힘`이 유지되는지. `web/harness/tests/test_ui.py`의 확인 단추 개수 기대값이 대기·거부 상태에서 6에서 3으로 바뀐 이유.

## 목표

확인 카드 화면에서 `not_your_confirmation` 안내 배너가 확인 카드와 같은 시야에 있다. 그 화면의 확인 단추는 인라인 확인 카드에 있다. 보안 판정 값과 `gateway/gateway`는 그대로다.

## 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`
- 작업 사본은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`에서 분기했다.
- `feat/r21-multihost` `ef76afb6e66c21796e48bca3e1fac29c809c9905`는 작업 시작 시 `wt-r21` HEAD의 조상이다.

## 재현

수정 전 `render_markup`은 주인 A 확인 대기와 `notices.confirms`에서 다음 위치를 냈다. 확인 카드 9281, `id="plaza-game"` 10386, 안내 배너 10467, `id="confirms"` 10562. 배너는 카드 밖에 있고 광장 자리보다 뒤다. 카드의 `data-action="confirm"`은 3개, 아래쪽 확인 영역의 같은 단추는 3개, 합계 6개다. 카드 단추 문구는 `주인 A 확인`, 아래쪽 단추 문구는 `확인`이다.

수정 후 같은 입력에서 노드 마크업과 파이썬 미러가 같다. 배너는 확인 카드 안에 있고 `id="plaza-game"`보다 앞이다. 카드의 확인 단추는 3개, 아래쪽 확인 영역의 확인 단추는 0개, 합계 3개다. `id="confirm-card-title"`, `id="confirms"`, `id="confirms-title"`와 배지 문구가 마크업과 `harness.js`에 있다. 확인 대기가 없는 화면에는 확인 카드가 없고, 안내 배너는 `id="plaza-game"`보다 앞이며 `id="steps"`와 `id="confirms"` 사이에 있다. 그 화면의 확인 단추는 3개다.

재현은 저장소 루트에서 `PYTHONPATH=. /home/box/gate-venv-t/bin/python`으로 `web.harness.tests.test_ui`의 `render_markup`에 위 모델을 넣는다. 유지 시험은 `web/harness/tests/test_confirm_banner.py::test_live_p695_banner_with_card`다.

## 수정

`web/harness/static/harness.js`의 `renderConfirmCard`가 `notices.confirms` 안내 배너를 확인 카드 제목 다음에 둔다. 확인 대기가 없으면 같은 배너를 단계 영역 안의 카드 자리에 둔다. `renderHarness`는 광장 뒤의 배너 호출을 두지 않는다. 확인 대기가 있을 때 `renderConfirms`는 주인 표기와 `주인 X 차례` 문단을 남기고 `data-action="confirm"` 단추를 비운다. 확인 대기가 없으면 아래쪽 확인 단추 3개를 유지한다. `web/harness/static/harness.css`, `audit_view.js`, `audit_view.css`는 그대로다.

`web/harness/tests/test_ui.py`는 같은 배치를 미러한다. `test_live_p576_render_deterministic`의 확인 단추 개수 기대값은 확인 대기와 거부 상태에서 6이었다. 그 수는 인라인 카드 3개와 아래쪽 영역 3개를 합친 값이다. 확인 카드 화면에서 아래쪽 단추를 빼면 개수는 3이다. 이 기대값을 3으로 맞췄다. M1 18단계 감사 루트, 공식 S1~S3 핀, `scripts/harness_plaza_pin.json`은 수정하지 않았다. 이번 변경 파일은 그 루트를 계산하지 않는다.

모듈 결함으로 남길 항목은 없다. xfail을 추가하지 않았다.

## LIVE-P695

`security/properties.md`의 LIVE-P695가 배너 위치, 확인 단추 위치, DOM id, 판정 배지 문구, 시드 42 감사 루트 일치를 정의한다. 시험 노드는 `web/harness/tests/test_confirm_banner.py::test_live_p695_banner_with_card`, `web/harness/tests/test_confirm_banner.py::test_live_p695_same_seed_audit_root`다. 시드 42 시나리오는 이 파일의 한 시험이다. 실제 `RunStore`와 `handle`로 세 주인을 꽂고, 첫 확인 대기에서 다른 주인의 확인을 호출한다. 응답은 `{"ok": false, "reason": "not_your_confirmation"}`이고 상태 바이트는 그대로다. 올바른 주인 순서로 마친 감사 응답 바이트와 `summary.nodes`가 두 실행에서 같다.

## 브라우저

`scripts/harness_browser_smoke.py`의 `serve`와 `Chromium`으로 실제 `RunStore`를 한 번 띄웠다. 뷰포트는 1440×900이다. 주인 A·B·C를 꽂고 `#advance` 다음 `#confirm-other`를 눌렀다. 결과 JSON은 `buttonCount` 3, `buttonsInCard` 3, `bottomButtons` 0, `bannerInsideCardBox` true, `bannerBeforePlaza` true, `bannerInView` true다. 배너 문구는 `이 확인은 대기 중인 주인의 차례가 아니다.`와 `대기 중인 주인의 확인 버튼을 눌러라.`다. `confirm-card-title`, `confirms`, `confirms-title`이 있다. 종료 코드는 0이다.

## 검사 결과

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_confirm_banner.py -q -n 2` | `2 passed in 7.81s`. 종료 코드 0. |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_style.py web/harness/tests/test_ui_overhaul.py web/harness/tests/test_harness_declutter.py web/harness/tests/test_confirm_banner.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py gateway/tests/test_report_headers.py -q -n 2` | 진행 표시 점 143개, `[100%]`, 실패·건너뜀·xfail 표시 없음. 종료 코드 0. |
| Chromium 1440×900 확인 카드 측정 | 위 JSON. 종료 코드 0. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_report_headers.py gateway/tests/test_report_commit_shas.py -q -n 2` | 최종 보고서 기준. 진행 표시 점 3개, `[100%]`. 종료 코드 0. |

전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 실행하지 않았다. 변이 검사(`ci_gate.sh` mutants, `run_mutants.py`, `ci_mutants_sharded.py`)는 실행하지 않았다. `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다. 필요 시 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `5c573e5385abd1657d3d34c1f1361bc41dc3fd17` | 보고서 초안 |
| `e7f6b58cfe1c4c3e304052acdf5423d414d7370f` | 확인 카드 배너와 확인 단추 배치, `test_ui.py` 미러 |
| `dece5778f4ba8e6fcaae17727aa70d547c834110` | LIVE-P695 정의와 시험 |
| `3b189711d96f90a9c22dd650f00f3d0ce3afdba2` | 재현과 검사 결과를 담은 보고서 |
