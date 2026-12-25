보안 감사 대상

- `web/harness/static/guide.css`: 다음 칩 `::after`는 `content: "다음"`, 가로 48px, 세로 24px, `position: absolute`, `z-index: 10`, `pointer-events: none`이다. `button[data-action="confirm"][data-owner="owner-A"]`와 `#audit-title`은 `position: relative`, `z-index: 20`이다. 감사자는 칩 상자가 확인 단추 테두리와 감사 제목 테두리 밖에 있는지 본다.
- `web/harness/static/guide.js`: `placeChip`은 왼쪽, 위, 아래, 오른쪽, 보이는 영역의 오른쪽 끝 순으로 장애물과 겹치지 않고 보이는 영역 안에 있는 칸을 고른다. `resize`에서 `followViewport`가 같은 계산을 다시 한다. 안내 문구, `data-guide-next`, DOM id는 그대로다.
- `web/harness/tests/test_guide_chip.py`: LIVE-P704. 같은 입력을 두 번 넣어 `dx`, `dy`가 같다. 확인 단추와 `#audit` 제목 상자와 칩이 겹치지 않는다.
- `security/properties.md`: LIVE-P704 정의와 시험 노드.
- `handoff/q858-report.md`, `handoff/ux-refs/after/q858-*.png`: 기준 커밋, 1440·1920·390 측정, 시험 명령.

q852, q854, q855 파일(`api.py`, `plaza_game.js`, `reasons.js`, `harness.css`, `harness-tokens.css`, `plaza_game.css`, `audit_view.js`)은 이 브랜치 diff에 없다. 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`은 바꾸지 않았다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `dd6b9ee3b37cda80cc8eedc2ebde505bb4a57c20`이다. 보고서 작성 시점의 같은 명령은 `46298ac45dee0bf8142f1042964bf8bcb009b40c`이고, 작업 브랜치는 시작 HEAD에 고정되어 있다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`의 자손이다. 브랜치는 `q858-guide-next-chip-overlap`이다. 동결일은 2026-12-09다. push 하지 않았다.

## 재현

수정 전 `::after`는 흐름 안에 있어 대상 테두리 안에 칩이 들어갔다. 1440×900 어두운 화면에서 주인 A 확인 단추는 `{x:342.5, y:413.97, w:147.88, h:44}`, 칩과 단추의 겹친 면적은 약 1989였다. `#audit` 제목은 `{x:339.5, y:1553.48, w:1006, h:40}`이라 그 스크롤에서는 칩과 떨어져 있었다. 완료 상태의 대상은 `#audit-title`이라 같은 배치면 제목 상자 안에 칩이 들어간다. 1920과 390도 칩이 단추 상자 안이었다. 화면은 `q858-before-confirm-1440-dark.png`, `q858-before-confirm-1920-dark.png`, `q858-before-confirm-390-dark.png`이다.

## 배치

칩을 절대 위치로 두고 대상, 주인 A/B/C 확인 단추, `#audit-title`, `.confirm-summary`, `#confirm-card-title` 밖에 둔다. 기본 오프셋은 왼쪽 56px(칩 48px와 간격 8px)이다. 그 칸이 장애물과 겹치거나 보이는 영역 밖이면 위, 아래, 오른쪽, 보이는 영역의 오른쪽 끝을 차례로 본다. 창 너비가 바뀌면 현재 `[data-guide-next="true"]`에 다시 놓는다. 쌓임 10은 확인 단추와 감사 제목의 쌓임 20 안쪽에 있고, 사이드바 30보다 아래다. 칩은 클릭을 받지 않는다. 색, 대비, `prefers-reduced-motion`, 44px 단추 높이는 기존 토큰을 유지한다.

## 수정 후 측정

시드 42. 안내가 주인 A 확인을 가리킬 때 문구는 `3번 단계가 주인 A의 확인을 기다리므로 주인 A 확인을 누른다.`이다. `::after`의 `content`는 `"다음"`이다.

| 화면 | 칩 | 주인 A 확인 | `#audit` 제목 | 단추 겹침 | 제목 겹침 | 글자 겹침 | 화면 안 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 어두운 | 287.5, 414.97, 48×24, left -56px | 342.5, 413.97, 103.67×44 | 339.5, 1553.48, 1006×40 | 0 | 0 | 0 | 맞음 |
| 1920×1080 어두운 | 527.5, 504.97, 48×24, left -56px | 582.5, 503.97, 103.67×44 | 579.5, 1643.48, 1006×40 | 0 | 0 | 0 | 맞음 |
| 390×844 어두운 | 335, 373.97, 48×24, left 298px | 36, 372.97, 103.67×44 | 33, 1606.80, 324×40 | 0 | 0 | 0 | 맞음 |
| 1440×900 밝은 | 287.5, 414.97, 48×24, left -56px | 확인 단추와 같음 | 제목과 같음 | 0 | 0 | 0 | 맞음 |

390에서 왼쪽 칸은 x=-19라 화면 밖이다. 오른쪽 끝 칸이 x=335에 칩을 둔다. 단추 글자 `주인 A 확인`은 칩 밖에 있다.

완료 뒤 대상은 `#audit-title`이다. 문구는 `모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다.`

| 화면 | 칩 | 제목 | 제목 겹침 | 화면 안 |
| --- | --- | --- | --- | --- |
| 1440×900 어두운·밝은 | 283.5, 416.61, 48×24 | 339.5, 416.61, 1006×40 | 0 | 맞음 |
| 1920×1080 어두운 | 523.5, 506.61, 48×24 | 579.5, 506.61, 1006×40 | 0 | 맞음 |
| 390×844 어두운 | 33, 343.05, 48×24 | 33, 375.05, 324×40 | 0 | 맞음 |

1440에서 칩은 제목 왼쪽, 간격 8px이다. 390에서 칩은 제목 위, 간격 8px이다. 제목 글자 `감사`는 칩 밖에 있다.

화면 파일은 `handoff/ux-refs/after/` 아래다. `q858-confirm-1440-dark.png`는 omp-tui-run과 확인 화면을 나란히 둔 것이다. `q858-confirm-1440-light.png`는 assistant-ui 밝은 화면과 확인 화면을 나란히 둔 것이다. `q858-done-compare-1440-dark.png`, `q858-done-compare-1440-light.png`는 완료 화면과 같은 레퍼런스다. 너비별 확인 화면은 `q858-confirm-1920-dark.png`, `q858-confirm-390-dark.png`, `q858-confirm-screen-1440-dark.png`, `q858-confirm-screen-1440-light.png`이다. 완료 화면은 `q858-done-1440-dark.png`, `q858-done-1440-light.png`, `q858-done-1920-dark.png`, `q858-done-390-dark.png`이다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=$PWD/gateway:$PWD /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_chip.py -q -n 2` | 1 passed |
| `같은 해석기로 pytest web/harness/tests/test_guide.py -q -n 2` | 6 passed, 1 xfailed, 1 error. `test_live_p597_done_points_to_passing_chain` 준비에서 `mesh.assistant` `shared-read`가 60초를 넘겼다 |
| `같은 해석기로 pytest web/harness/tests/test_guide.py::test_live_p597_done_points_to_passing_chain web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots -q` | 1 passed, 1 xfailed, 3.80s |
| `같은 해석기로 pytest web/harness/tests/test_guide.py web/harness/tests/test_guide_chip.py -q` | 8 passed, 1 xfailed, 9.87s |
| `같은 해석기로 pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 2` | exit 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py --screen harness` | exit 0. 항목 전부 PASS. dark `--text`/`--bg` 15.80:1, light 19.42:1, light `--muted`/`--surface-2` 4.90:1 |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py --json` | exit 0. ALLOW 15건, FAIL 0 |

xfail은 기존 `test_live_p597_done_points_to_visible_roots`다. 이유 문자열과 기대값은 그대로다. 같은 시드의 감사 루트 시험은 기존 `test_live_p597_guided_run_reproducible` 한 건이고 통과했다. `test_guide.py`의 기대값은 바꾸지 않았다. M1 18단계 핀과 q94 S1~S3 핀 시험은 이번 diff가 그 모듈을 포함하지 않아 다시 실행하지 않았다.

`gateway/gateway` 제품 코드 변경이 없다. `run_mutants.py`, `ci_mutants_sharded.py`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다. 변이 검사는 필요하지 않으며 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

- `6bff3e2ddbb9d961b382c2066fe9915a960cc392` 보고서 초안
- `7e328a4b1c790764a1bf54e4a157fa2db6ac6247` 칩을 확인 단추와 감사 제목 밖에 둠
- `a4104d934f1003d91afa47565e54ac2697f95d14` LIVE-P704 정의와 시험
- `3b00d09fb918e3153cab2c0a581289d384fc6602` 좁은 너비에서 보이는 영역 안에 다시 놓음
- `e5f286a76e5ba60926461e8690031e40028d8132` 화면 파일

프로브 서버는 포트 18758에서 새 세션으로 띄우고 종료 시 그 프로세스 그룹에 SIGTERM을 보냈다. 종료 뒤 `18758` 수신과 이 프로브의 `mesh.node`는 없었다. 다른 부모의 `mesh.node`는 남겼다.

## 보고서 커밋

결과 본문 커밋은 `2a4445110b874177b936335dc781155a89df4135`이다.
