보안 감사 대상

변경 파일:

- `web/harness/static/harness.js`
- `web/harness/tests/test_confirm_banner.py`
- `web/harness/tests/test_ui.py`
- `web/harness/tests/test_taint_label_korean.py`
- `security/properties.md`
- `handoff/q862-report.md`
- `handoff/ux-refs/after/q862-confirm-idle-1440-dark.png`
- `handoff/ux-refs/after/q862-confirm-idle-1440-light.png`
- `handoff/ux-refs/after/q862-confirm-wait-1440-dark.png`
- `handoff/ux-refs/after/q862-confirm-wait-1440-light.png`

감사자가 볼 지점:

- 확인 대기 화면에서 `data-action="confirm"` 단추 3개가 확인 카드 안에 있는지. `#confirms`에는 그 단추가 없는지
- 확인 대기가 아닌 화면에서 `#confirms`와 문서 전체에 `data-action="confirm"` 단추가 없는지. 주인 표기 `주인 A`, `주인 B`, `주인 C`는 `#confirms`에 남는지
- q849 배너. 확인 대기 없이 `not_your_confirmation` 안내가 오면 배너는 `id="steps"`와 `id="plaza-game"` 사이에 있다
- `id="confirm-card-title"`, `id="confirms"`, `id="confirms-title"`. 판정 문구 `✓ 허용`, `⏳ 확인 대기`, `✕ 거부`
- `#plaza-game`, `window.PlazaGame`
- `LIVE-P708`과 `web/harness/tests/test_confirm_banner.py::test_live_p708_idle_buttons`
- 시드 42 감사 루트는 기존 `test_live_p695_same_seed_audit_root` 하나다
- `api.py`, `plaza_game.js`, `reasons.js`, `harness.css`, `guide.js`는 그대로다

## 기준

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a87364a1d8675483d64fc48c9004e0a211f36`을 포함한다. 세션에서 처음 읽은 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `537e900ecc1e2add28909d10978b3a15981716c0`이다. 작업 사본을 나누기 직전에 다시 읽은 값은 `bb91c835fdd47e9efd5b34b6b00ba41e874e7c20`이다. 이 커밋은 `feat/r21-multihost` 팁이며 `integration/r21`의 fast-forward이고 q849 확인 카드가 들어 있다. 로컬 `integration/r21`에는 그 카드가 없다. 작업 사본은 `bb91c835fdd47e9efd5b34b6b00ba41e874e7c20`에서 분기한 `q862-confirm-buttons-only-on-card`이다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 `LIVE-P708`이다.

## 목표

확인 대기 화면의 확인 단추는 확인 카드에만 있다. 확인 대기가 아닌 화면에서는 `#confirms`에 `data-action="confirm"` 단추를 다시 그리지 않는다. q849의 배너 위치, DOM id, 판정 문구는 유지한다.

## 수정

`renderConfirms`는 주인 표기와, 대기 중인 주인과 다른 칸의 `주인 X 차례`만 남긴다. `data-action="confirm"` 단추는 그 함수에서 빠졌다. 확인 카드의 단추는 `renderConfirmCard`에 있다. 확인 대기가 없으면 확인 카드도 없고 문서의 확인 단추는 0개다. `web/harness/tests/test_ui.py`의 파이썬 미러는 같은 마크업을 낸다.

`index.html`의 정적 골격에 있는 확인 단추 3개는 그대로다. `test_live_p576_static_regions`의 개수 3은 유지한다. 화면 스크립트가 그린 뒤에는 대기 아닌 상태에 그 단추가 없다.

`test_live_p576_render_deterministic`는 다섯 상태 모두 확인 단추 3개를 기대했다. 꽂기 전, 꽂힘, 완료의 3개는 아래쪽 단추였다. 그 상태를 빼면 개수는 0이다. 확인 대기와 거부는 카드의 3개를 유지한다. `#confirms` 구간에는 어느 상태에도 `data-action="confirm"`이 없다. `_confirm_flags`는 단추 문자열이 없으면 비활성으로 읽는다. 활성 기대 맵은 그대로다. `test_taint_label_korean.py`의 `주인 A 확인`은 확인 카드 마크업에서 찾는다.

M1 18단계 감사 루트, 공식 S1~S3 핀, `scripts/harness_plaza_pin.json`은 수정하지 않았다. 이번 변경 파일은 그 루트를 계산하지 않는다.

## 재현

수정 전 `render_markup` 개수다.

| 상태 | 합계 | 카드 | `#confirms` |
| --- | --- | --- | --- |
| before_attach | 3 | 0 | 3 |
| attached | 3 | 0 | 3 |
| waiting_confirm | 3 | 3 | 0 |
| complete | 3 | 0 | 3 |
| rejected | 3 | 3 | 0 |

수정 전 Chromium 1440×900이다. 대기 아님(꽂기 전, 꽂힌 뒤)은 `#confirms`에 문구 `확인` 단추 3개, top 944.4, 카드 0개다. 확인 대기는 카드에 `주인 A 확인`, `주인 B 확인`, `주인 C 확인` 3개, top 755, `#confirms` 0개, 제목 `⏳ 확인 대기`다. 다른 주인 확인 뒤에도 카드 3개, top 407.4, `#confirms` 0개다.

수정 후 같은 뷰포트다. 대기 아님 다크·라이트는 확인 단추 0개, 카드 없음, `#confirms` top 404, bottom 530.4다. 확인 대기 다크·라이트는 카드 단추 3개, top 497.4, `#confirms` 0개, 카드 top 339.6, bottom 596, 제목 `⏳ 확인 대기`다. 아래 영역에는 주인 표기와 `주인 A 차례`만 있다.

## 화면

작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽고 디자인 시스템 검색을 했다. 색, 글꼴, 44px 단추, 포커스, 배지 문구는 기존 토큰을 유지한다. 확인 동작은 확인 카드에 둔다. 레퍼런스 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다.

비교 그림은 높이 900이다. 왼쪽은 레퍼런스, 오른쪽은 1440×900 화면이다.

| 파일 | 화면 | 왼쪽 |
| --- | --- | --- |
| `handoff/ux-refs/after/q862-confirm-idle-1440-dark.png` | 대기 아님, 다크, 3211×900 | `omp-tui-run.png` |
| `handoff/ux-refs/after/q862-confirm-idle-1440-light.png` | 대기 아님, 라이트, 2896×900 | `assistant-ui-chatgpt-clone-light.png` |
| `handoff/ux-refs/after/q862-confirm-wait-1440-dark.png` | 확인 대기, 다크, 3056×900 | `open-webui-chat-toolcall.png` |
| `handoff/ux-refs/after/q862-confirm-wait-1440-light.png` | 확인 대기, 라이트, 3056×900 | `open-webui-right-panel.png` |

## LIVE-P708

`security/properties.md`의 LIVE-P708이 대기 아닌 화면의 확인 단추 부재, 확인 대기 화면의 카드 단추 3개, `#confirms`의 단추 부재, 배너 위치, DOM id, 판정 문구, 주인 표기, `#plaza-game`, `window.PlazaGame`, 시드 42 감사 루트를 정의한다. 시험 노드는 `web/harness/tests/test_confirm_banner.py::test_live_p708_idle_buttons`, `web/harness/tests/test_confirm_banner.py::test_live_p695_same_seed_audit_root`다. 시드 42 시나리오 시험은 기존 하나다.

## 검사 결과

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_style.py web/harness/tests/test_ui_overhaul.py web/harness/tests/test_confirm_banner.py web/harness/tests/test_guide_chip.py web/harness/tests/test_taint_label_korean.py -q -n 2` | 선택자 수정 전 `test_live_p706_step16_label` 1건 실패, 22 passed. 카드에서 `주인 A 확인`을 찾도록 고친 뒤 `test_taint_label_korean.py`는 2 passed, 15.95초 |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_confirm_banner.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_report_headers.py -q -n 2` | 종료 코드 0. 진행 표시 `[100%]` |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0. chat, harness, mesh 항목 PASS |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0. ALLOW 15행 |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_viewport.py -q -n 2` | 2 passed, 7.21초 |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide.py web/harness/tests/test_ui.py web/harness/tests/test_confirm_banner.py -q -n 2` | 19 passed, 1 xfailed, 12.24초. xfail은 기존 `test_live_p597_done_points_to_visible_roots` |
| Chromium 1440×900 수정 후 단추 위치 | 위 재현 표. 대기 아님 단추 0, 확인 대기 카드 3, `#confirms` 0 |

전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 실행하지 않았다. 변이 검사(`ci_gate.sh` mutants, `run_mutants.py`, `ci_mutants_sharded.py`)는 실행하지 않았다. `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다. 필요 시 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 실행한다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `d61e7bf2b8e5bdbd6fd73723005472c5810d5158` |
| 아래 확인 단추 제거 | `565a96bb107f12ac15239a7850d5227663d4bb90` |
| LIVE-P708 | `c77dd38f7e418d3f757ca8194bc8fb1f9f026729` |
| 1440 비교 화면 | `4719ebdff117e1cc39cebc1089f2dd5522336ab3` |
| 측정과 검사 결과 | `262ad460b226228c34a8d9c4a786b5a0e837996e` |
