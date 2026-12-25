보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/plaza_game_logic.js` | `recordedBadges`가 allow·deny만 남기고 단계 순으로 정렬한다. 잘못된 키·pending·거부 사유의 형식 이탈은 배지 사유에서 빠진다. |
| `web/harness/static/plaza_game.js` | `data-status="done"` 배지만 다시 쓴다. 거부는 `✕ 거부`·`data-mark="deny"`, 허용은 `✓ 허용`·`data-mark="ok"`이다. 사유 줄은 `createElement`와 `textContent`로 만든다. `window.PlazaGame`은 `mount`·`update`이다. |
| `web/harness/tests/test_deny_badge_reload.py` | LIVE-P698 세 시험. 같은 시드 두 번의 노드 감사 루트, 새로고침 뒤 단계 15·17·18·19 배지. |
| `security/properties.md` | LIVE-P698 정의와 시험 노드. |
| `handoff/ux-refs/after/q852-steps-1440-dark.png` | 1440×900. 왼쪽 OMP 실행, 오른쪽 다크 단계 목록. |
| `handoff/ux-refs/after/q852-steps-1440-light.png` | 1440×900. 왼쪽 assistant-ui, 오른쪽 라이트 단계 목록. |
| `handoff/q852-report.md` | 실행 결과와 커밋 SHA. |

`web/harness/static/harness.js`, `web/harness/static/guide.js`, `web/harness/static/index.html`, `web/harness/api.py`는 이 브랜치 커밋에 없다. 확인 배너 위치와 확인 단추 개수도 그대로다. `#steps`, `#plaza-game`, 판정 문구 `✓ 허용`·`⏳ 확인 대기`·`✕ 거부`, 주인 표기 주인 A/B/C는 유지한다. `gateway/gateway` 제품 코드, M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `5d190a7f9acc2e80f9fac4860409abcb75620370`
- 보고서를 쓰는 시점의 같은 명령은 `dd6b9ee3b37cda80cc8eedc2ebde505bb4a57c20`이다. 작업 사본은 그 사이 갱신을 끌어오지 않았다.
- 작업 사본 기준 `integration/r21` = `66c7e54a4c80e57707c178f7e061e537c75725c4`
- `f10a8736`은 이 HEAD의 조상이다. 동결은 2026-12-09이다.
- 브랜치 `q852-deny-badge-survives-reload`. push는 하지 않았다.

## 동작

완료 단계의 판정은 서버 `presentation.decisions`에 있다. 새로고침은 화면의 trace를 비우고, `harness.js`의 빈 trace는 완료 배지를 `ℹ 마침`으로 그린다. `plaza_game.js`는 기존 `GET /plaza/api/presentation` 응답이 오면 `done` 배지를 저장된 판정으로 다시 쓴다. 시험은 단계 15 배지가 `✕ 거부`이고 `data-mark`가 `deny`가 된 뒤에 나머지 행을 읽는다.

시드 42, 어댑터 openai·anthropic·mcp의 거부 단계는 15 `missing_owner_signature`, 17 `no_write_down`, 18 `no_write_down`, 19 `not_owner`이다. 단계 2의 pending 완료 배지는 `ℹ 마침`이다. `verify()["pin"]`은 `{"owners": 3, "matches": True}`이고 두 실행의 노드별 감사 루트는 같다.

## 확인

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_deny_badge_reload.py -q -n 1` | 3 passed in 20.82s, 종료 코드 0 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_test_paths.py gateway/tests/test_properties_nodes_exist.py -q -n 2` | 진행 점 120개, 100%, 종료 코드 0 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_ui.py web/harness/tests/test_ui_overhaul.py -q -n 2` | 14 passed in 1.46s, 종료 코드 0 |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game.py web/harness/tests/test_plaza_game_two_owners.py web/harness/tests/test_plaza_game_polish.py -q -n 1` | 10 passed, 1 xfailed in 22.59s, 종료 코드 0. xfail은 기존 `test_live_p650_step_19_public_actor` |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py -q -n 1` | 2 passed, 1 xfailed in 10.30s, 종료 코드 0. xfail은 기존 `test_live_p676_public_attempts` |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 종료 코드 0. 그 전에 `--screen harness`도 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py --root .` | 종료 코드 0. 출력은 ALLOW뿐이고 `plaza_game.js`의 innerHTML 4건은 기존 허용이다 |

브라우저 시험과 캡처는 Chromium을 한 번에 하나씩 썼다. 캡처 프로세스는 `setsid`로 새 세션에서 끝났고, 같은 주소를 다시 연 뒤 단계 15·17·18·19가 다크·라이트 모두 `✕ 거부` / `deny`였다. 뷰포트 캡처는 1440×900이다. 비교 파일도 1440×900이다. 다크 194090바이트, 라이트 147539바이트. 단계 15 배지의 뷰포트 좌표는 top 424.8, bottom 452.8이다.

전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다. pytest 병렬은 `-n 2` 이하다.

## 변이 검사

`gateway/gateway` 제품 코드는 변경하지 않았다. 변이 검사는 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 범위다.

## 커밋

| 순서 | SHA | 내용 |
| --- | --- | --- |
| 1 | `d9154821b4c53b2d3ea6f9aabf0f8ea6cc9c61f7` | 보고서 초안 |
| 2 | `c88c0ef063318b206595dcb0890bb80fbb44ba49` | 배지 복원, LIVE-P698, 시험 |
| 3 | `9d5541fa5e269592ec206e11d3d215c1048b2a57` | 1440 비교 화면 |
| 4 | `a5a824894af2f76e03c6e16c99e299b3060d96a5` | 감사 보고서 |
