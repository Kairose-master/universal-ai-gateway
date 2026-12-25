보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/harness.js` | `badgeView`는 완료이면서 공개 판정이 pending이면 `⏳ 확인 대기`, `data-status=done`, `data-mark=wait`이다. allow는 `✓ 허용`·`ok`, deny는 `✕ 거부`·`deny`, 공개 판정이 없는 완료는 `ℹ 마침`이다. `traceFromDecisions`는 숫자 키와 allow·deny·pending만 남긴다. `loadAll`은 `readJson`으로 `GET /plaza/api/presentation`을 읽어 trace를 채운 뒤 `paint`한다. `fetch(`는 1곳이고 `ROUTES` 7개는 그대로다. |
| `web/harness/tests/test_ui.py` | 배지 규칙의 파이썬 대응에 pending 완료 분기를 더했다. 기존 샘플 마크업 기대값은 그대로다. |
| `web/harness/tests/test_step_258_badges.py` | LIVE-P703 세 시험. 배지 문구, 같은 시드 두 번의 노드 감사 루트, 브라우저에서 진행 중과 같은 주소 재진입. |
| `security/properties.md` | LIVE-P703 정의와 시험 노드. |
| `handoff/ux-refs/after/q857-steps-1440-dark.png` | 1440×900. 왼쪽 OMP 실행, 오른쪽 다크 단계 목록. 단계 2·5·8은 `⏳ 확인 대기`이다. |
| `handoff/ux-refs/after/q857-steps-1440-light.png` | 1440×900. 왼쪽 assistant-ui, 오른쪽 라이트 단계 목록. 단계 2·5·8은 `⏳ 확인 대기`이다. |
| `handoff/q857-report.md` | 실행 결과와 커밋 SHA. |

`web/harness/static/guide.js`, `audit_view.js`, `reasons.js`, `plaza_game.css`, `harness.css`, `plaza_game.js`, `plaza_game_logic.js`는 이 브랜치 커밋에 없다. `#steps`, `#plaza-game`, `window.PlazaGame`의 `mount`·`update`, 판정 문구 `✓ 허용`·`⏳ 확인 대기`·`✕ 거부`, 주인 표기 주인 A/B/C는 유지한다. `gateway/gateway` 제품 코드, M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

q852 브랜치 `q852-deny-badge-survives-reload` HEAD `fa43c47d8cfb30e5f957d38f07bf35188526a860`는 로컬 `integration/r21`과 `origin/integration/r21`에 없다. 그 LIVE-P698 브라우저 시험은 단계 2 배지를 `ℹ 마침`으로 기대한다. 두 브랜치를 합칠 때 그 기대 문자열을 `⏳ 확인 대기`로 맞춘다. `plaza_game.js`의 `applyRecordedBadges`는 allow·deny인 `data-status=done`만 다시 쓰므로 pending 배지는 `harness.js` 결과를 유지한다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `46298ac45dee0bf8142f1042964bf8bcb009b40c`
- 작업 사본 기준 `integration/r21` = `66c7e54a4c80e57707c178f7e061e537c75725c4`
- `f10a873`은 이 HEAD의 조상이다. 동결은 2026-12-09이다.
- 브랜치 `q857-step-258-badges-not-done`. push는 하지 않았다.

## 동작

시드 42, 어댑터 openai·anthropic·mcp에서 단계 2·5·8의 공개 판정은 `pending`, 사유는 `pending_owner_approval`이다. 단계 상태는 `done`이다. 화면 배지는 `⏳ 확인 대기`, `data-mark`는 `wait`이다. 허용 완료는 `✓ 허용`, 거부 완료는 `✕ 거부`이다. 공개 판정이 없는 완료 단계만 `ℹ 마침`이다.

첫 `advance` 직후 단계 2는 `⏳ 확인 대기`이다. 실행을 끝낸 뒤 같은 주소를 다시 열면 단계 2·5·8이 `⏳ 확인 대기`이다. `presentation` 응답이 실패하면 기존 trace를 비우지 않고 알림을 올리지 않는다. 같은 시드의 두 실행은 노드별 감사 루트가 같고 핀은 `{"owners": 3, "matches": true}`이다.

## 확인

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_step_258_badges.py::test_live_p703_badge_view -q -n 1` | 1 passed in 0.36s, 종료 코드 0. 그 전에 `fetch(` 1, `//` 없음, `http://` 없음, presentation 경로 1 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_step_258_badges.py::test_live_p703_same_seed_audit_root -q -n 1` | 1 passed in 13.29s, 종료 코드 0 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_step_258_badges.py::test_live_p703_browser_steps -q -n 1` | 1 passed in 22.62s, 종료 코드 0. Chromium 1회 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_overhaul.py -q -n 2` | 14 passed in 1.90s, 종료 코드 0 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_nodes_exist.py -q -n 2` | 진행 점 120개, 100%, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0. chat·harness·mesh PASS. 그 전에 `--screen harness`도 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py --root .` | 종료 코드 0. 출력은 ALLOW뿐이고 `harness.js` innerHTML 746행은 기존 허용이다 |

1440×900 캡처는 Chromium을 시험과 따로 한 번 더 썼다. 프로세스는 `setsid`로 새 세션에서 끝났고 `/tmp/q857-work`의 `mesh.node`는 남지 않았다. 단계 2·5·8 배지 문구는 `⏳ 확인 대기`, `data-mark`는 `wait`이다. 뷰포트 좌표는 단계 2 top 289.8·bottom 317.8, 단계 5 top 424.8·bottom 452.8, 단계 8 top 559.8·bottom 587.8이다. 비교 파일은 다크 243983바이트, 라이트 178754바이트이다.

전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다. pytest 병렬은 `-n 2` 이하다.

## 변이 검사

`gateway/gateway` 제품 코드는 변경하지 않았다. 변이 검사는 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 범위다.

## 커밋

| 순서 | SHA | 내용 |
| --- | --- | --- |
| 1 | `21681adbb21ec692834c5baeaae7675fe87d328b` | 보고서 초안 |
| 2 | `576fb9377ad1bf5529da0e6999c2c3773576aa13` | 배지 판정, LIVE-P703, 시험 |
| 3 | `a23b669e0b1242ea45b592705f6d00faea591ef5` | 1440 비교 화면 |
| 4 | `3a42ff320f55224dee32d1aa316abc7920d1c293` | 감사 보고서 |
