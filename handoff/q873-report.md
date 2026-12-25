보안 감사 대상

- `web/harness/static/guide.js`: `placeChip` 장애물에 확인 카드의 `.reason-ko`, `.reason-code`, `#confirm-other`를 넣었다. 후보 순서는 왼쪽, 위, 아래, 오른쪽, 보이는 영역의 오른쪽 끝이고, 다섯 칸이 막히면 같은 축으로 한 칸씩 더 본다. 감사자는 시드 42에서 `다른 주인이 대신 확인 시도` 뒤 칩이 한글 사유 `다른 주인의 확인 차례라 거부`와 영문 코드 `not_your_confirmation` 밖에 있는지 본다.
- `web/harness/static/guide.css`: 다음 칩은 `content: "다음"`, 가로 48px, 세로 24px, `position: absolute`, `z-index: 10`, `pointer-events: none`이다. 주인 A 확인 단추와 `#audit-title`은 `position: relative`, `z-index: 20`이다.
- `web/harness/tests/test_guide_chip_reason.py`: LIVE-P719. 같은 배치 입력을 두 번 넣고, 시드 42 세 주인 재현을 두 번 실행해 노드별 감사 루트가 같은지 본다.
- `security/properties.md`: LIVE-P719 정의와 시험 노드 `web/harness/tests/test_guide_chip_reason.py::test_live_p719_seed42_node_roots`.
- `handoff/q873-report.md`: 이 보고서.
- `handoff/ux-refs/after/q873-*.png`: 수정 전·후 1440×900, 1920×1080, 390×844 다크·라이트와 1440 레퍼런스 비교.

DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`, 사유 문구 값은 유지한다. `audit_view.js`는 이 브랜치 diff에 없다.

## 목표

안내 다음 칩을 확인 카드의 한글 사유와 영문 코드 글자 상자 밖, 화면 안에 둔다. 확인 단추, `#audit-title`, `.confirm-summary`, `#confirm-card-title`을 장애물로 두는 규칙은 유지한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `7c5047ca1ef129ad5cc3a845847f99524e29864f`이다. 작업 브랜치의 기준은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`의 자손이다. 브랜치는 `q873-guide-chip-clears-confirm-reason`이다. 동결일은 2026-12-09다. push 하지 않았다.

UI 작업 전에 `/home/box/.claude/skills/ui-ux-pro-max/SKILL.md`를 읽었다. 레퍼런스 `handoff/ux-refs/omp/omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`, `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`, `open-webui-right-panel.png`, `assistant-ui-chatgpt-clone-light.png`를 열었다. 기존 하네스 색 토큰을 유지했다. 외부 글꼴 주소는 넣지 않았다.

## 수정 전 측정

시드 42. 주인 A·B·C를 꽂고 3번에서 주인 A, 6번에서 주인 B를 확인한 뒤 9번이 주인 C 확인 대기일 때 `다른 주인이 대신 확인 시도`를 눌렀다. 안내 문구는 `9번 단계가 주인 C의 확인을 기다리므로 주인 C 확인을 누른다.`이다. 한글 사유는 `다른 주인의 확인 차례라 거부`, 영문 코드는 `not_your_confirmation`이다. 확인 카드를 화면 가운데로 옮긴 뒤 상자를 쟀다. 안내 띠는 그 스크롤에서 화면 위에 있다. 좌표는 뷰포트 기준이고 단위는 px이다. 겹침은 교차 면적이다.

이 기준의 `::after`는 흐름 안에 있다. 1440×900에서 칩은 약 24.2×22.4이고 주인 C 확인 단추 상자와 541.9만큼 겹친다. 한글 사유, 영문 코드, `#confirm-card-title`, `.confirm-summary`, `#audit-title`, 안내 띠와의 겹침은 0이다. 1920×1080과 390×844도 같다. q869-memory-1440-light.png의 절대 위치 칩은 영문 코드 위에 있다. 이 변경은 그 글자 상자를 장애물에 넣는다.

| 화면 | 한글 사유 | 영문 코드 | 다음 칩 | 주인 C 확인 | 안내 띠 | 사유 겹침 | 코드 겹침 | 단추 겹침 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 어두운·밝은 | 521.6, 497.6, 147.9×15 | 350.0, 495.6, 163.8×17 | 670.4, 446.8, 24.2×22.4 | 572.9, 434.6, 148.6×44 | 330, -524, 1040×58 | 0 | 0 | 541.9 |
| 1920×1080 어두운·밝은 | 761.6, 587.6, 147.9×15 | 590.0, 585.6, 163.8×17 | 910.4, 536.8, 24.2×22.4 | 812.9, 524.6, 148.6×44 | 570, -470, 1040×58 | 0 | 0 | 541.9 |
| 390×844 어두운·밝은 | 207.6, 521.4, 147.9×15 | 36.0, 519.4, 163.8×17 | 133.4, 418.6, 24.2×22.4 | 36.0, 406.4, 148.6×44 | 16, -687, 358×62 | 0 | 0 | 541.9 |

화면 파일은 `handoff/ux-refs/after/q873-before-confirm-1440-dark.png`, `q873-before-confirm-1440-light.png`, `q873-before-confirm-1920-dark.png`, `q873-before-confirm-1920-light.png`, `q873-before-confirm-390-dark.png`, `q873-before-confirm-390-light.png`이다.

## 배치

칩은 절대 위치다. 크기는 48×24, 간격은 8px, 클릭은 받지 않는다. 쌓임 10은 주인 A 확인 단추와 `#audit-title`의 쌓임 20 안쪽에 있고 사이드바 30보다 아래다. `placeChip`은 기준 상자 왼쪽, 위, 아래, 오른쪽, 보이는 영역의 오른쪽 끝 순으로 장애물과 겹치지 않고 보이는 영역 안에 있는 칸을 고른다. 다섯 칸이 막히면 같은 축으로 chip 한 칸(가로 56px, 세로 32px)씩 최대 16걸음 더 본다. 장애물은 기준 단추, 주인 A·B·C 확인 단추, `#audit-title`, `.confirm-summary`, `#confirm-card-title`, `.confirm-card .reason-ko`, `.confirm-card .reason-code`, `#confirm-other`이다. 보이는 영역은 기준 단추의 y에서 위로 400px, 높이 800px, 가로는 `innerWidth`이다. 창 너비가 바뀌면 `followViewport`가 같은 계산을 다시 한다. 색, 대비, `prefers-reduced-motion`, 44px 단추 높이는 기존 토큰을 유지한다.

1440과 1920에서는 왼쪽이 주인 B 확인, 위가 요약, 아래가 사유, 오른쪽이 `#confirm-other`와 겹쳐 보이는 영역의 오른쪽 끝으로 간다. 390에서는 그 다섯 칸이 막혀 아래쪽 한 걸음(dy 84)에 둔다.

## 수정 후 측정

같은 시드 42 절차다. 칩 `content`는 `"다음"`, `pointer-events`는 none, `z-index`는 10이다. 주인 A 확인 단추와 `#audit-title`의 `z-index`는 20이다. 다크와 라이트의 상자는 같다. 안내 띠는 카드 스크롤 뒤 화면 위에 있고 칩과 겹치지 않는다. 잘린 조상은 0건이다. 수정 전 칩이 흐름 안에 있어 주인 C 확인 너비는 148.6이었다. 수정 후 칩이 흐름 밖에 있어 같은 단추 너비는 104.4이다.

| 화면 | 한글 사유 | 영문 코드 | 다음 칩 | 주인 C 확인 | 사유 겹침 | 코드 겹침 | 단추·제목·요약 겹침 | 화면 안 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1440×900 어두운·밝은 | 521.6, 497.6, 147.9×15 | 350.0, 495.6, 163.8×17 | 1385.0, 435.6, 48×24, left 811.078px | 572.9, 434.6, 104.4×44 | 0 | 0 | 0 | 맞음 |
| 1920×1080 어두운·밝은 | 761.6, 587.6, 147.9×15 | 590.0, 585.6, 163.8×17 | 1865.0, 525.6, 48×24, left 1051.08px | 812.9, 524.6, 104.4×44 | 0 | 0 | 0 | 맞음 |
| 390×844 어두운·밝은 | 207.6, 495.4, 147.9×15 | 36.0, 493.4, 163.8×17 | 37.0, 517.4, 48×24, top 84px | 36.0, 432.4, 104.4×44 | 0 | 0 | 0 | 맞음 |

1440에서 `#confirm-other`는 685.4, 434.6, 198.2×44이고 칩과 겹침은 0이다. `#confirm-card-title`은 350.0, 359.4, 1003×25.6, `.confirm-summary`는 350.0, 397.0, 1003×25.6, 안내 띠는 330, -524, 1040×58이다. 1920에서 `#confirm-other`는 925.4, 524.6, 198.2×44, 제목은 590.0, 449.4, 1003×25.6, 요약은 590.0, 487.0, 1003×25.6, 안내 띠는 570, -470, 1040×58이다. 390에서 `#confirm-other`는 148.4, 432.4, 198.2×44, 제목은 36.0, 305.2, 321×25.6, 요약은 36.0, 342.8, 321×25.6, 안내 띠는 16, -661, 358×62이다. 390에서 사유와 코드의 아래 끝은 510.4이고 칩의 위는 517.4이다.

화면 파일은 `handoff/ux-refs/after/` 아래다. `q873-confirm-1440-dark.png`는 `omp-tui-run.png`와 확인 화면을 나란히 둔 것이다. `q873-confirm-1440-light.png`는 `assistant-ui-chatgpt-clone-light.png`와 확인 화면을 나란히 둔 것이다. 확인 화면 원본은 `q873-confirm-screen-1440-dark.png`, `q873-confirm-screen-1440-light.png`, `q873-confirm-1920-dark.png`, `q873-confirm-1920-light.png`, `q873-confirm-390-dark.png`, `q873-confirm-390-light.png`이다.

## 시험

| 명령 | 결과 |
| --- | --- |
| `PYTHONPATH=$PWD/gateway:$PWD /home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_guide_chip_reason.py -q -n 2` | 1 passed, 6.62s |
| `같은 해석기로 pytest web/harness/tests/test_guide.py -q -n 2` | 7 passed, 1 xfailed, 9.35s |
| `같은 해석기로 pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 2` | 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py --screen harness` | 종료 코드 0. 항목 전부 PASS. dark `--text`/`--bg` 15.80:1, light 19.42:1, light `--muted`/`--surface-2` 4.90:1 |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0 |

xfail은 기존 `test_live_p597_done_points_to_visible_roots`다. 기대값은 바꾸지 않았다. 시드 42 재현 시험은 `test_live_p719_seed42_node_roots` 하나다. `test_guide.py`의 기대값은 바꾸지 않았다. M1 18단계 핀과 q94 S1~S3 핀 모듈은 이 diff에 없다.

`gateway/gateway` 제품 코드 변경이 없다. `run_mutants.py`, `ci_mutants_sharded.py`, `scripts/ci_gate.sh`, `scripts/final4.sh`는 실행하지 않았다. 변이 검사는 필요하지 않으며 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

- `8eee6a4a9de1791ed1a7e2b0731614bbcdebd5cf` 보고서 초안
- `2fae681d5535aba46fd1d07d368ce653f31a0264` 수정 전 확인 카드 상자 측정
- `714f1f9612a63a25f89af1e2bf9ccf213f39bfd0` 안내 칩이 확인 사유와 영문 코드를 피하게 함
- `c782beb3b4fb35cee0d2ccb314baea8116ce7a35` LIVE-P719 정의와 시드 42 재현 시험
- `5e713ff383ad3cd3e61d6d480bb2b7e27fc7eba8` 확인 카드 다음 칩 화면

프로브 서버는 포트 51671, PID 75633으로 새 세션에서 띄우고 종료 시 그 프로세스 그룹에 SIGTERM을 보냈다. 종료 뒤 그 PID와 자식 `mesh.node`는 없었다. 다른 부모의 `mesh.node`는 남겼다.

## 보고서 커밋

결과 본문 커밋은 `5479aebc3090517f2ff8fe83ed4daa9b1a3d1742`이다.
