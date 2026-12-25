보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/avatars.css` | 아바타 채움 `--surface`, 테두리 1px, 주인 색 `--info`·`--ok`·`--wait`, 이름표 `--text`·`--font-ui`·`--radius` |
| `web/harness/static/plaza_game.css` | 첫 줄 `@import url("avatars.css");` 한 줄만 추가 |
| `web/harness/tests/test_plaza_avatar_style.py` | LIVE-P702 토큰 시험, 시드 42 감사 루트 시험 하나 |
| `security/properties.md` | LIVE-P702 정의와 시험 노드 |
| `handoff/ux-refs/after/q856-plaza-avatar-1440-dark.png` | 1440×900 다크, 주인 A·B·C |
| `handoff/ux-refs/after/q856-plaza-avatar-1440-light.png` | 1440×900 라이트 |
| `handoff/ux-refs/after/q856-plaza-avatar-390-dark.png` | 390×900 다크, 가로 넘침 0 |
| `handoff/ux-refs/after/q856-plaza-avatar-390-light.png` | 390×900 라이트, 가로 넘침 0 |
| `handoff/ux-refs/after/q856-plaza-compare-1440-dark.png` | 1440×900, 왼쪽 Open WebUI 참조, 오른쪽 광장 |
| `handoff/ux-refs/after/q856-plaza-compare-1440-light.png` | 1440×900, 왼쪽 assistant-ui 참조, 오른쪽 광장 |
| `handoff/q856-report.md` | 기준 SHA, 실행 결과, 커밋 SHA |

작업 브랜치 `q856-plaza-avatar-style-fit`의 기준은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `dd6b9ee3b37cda80cc8eedc2ebde505bb4a57c20`이다. `feat/r21-multihost` `f10a8736`은 두 커밋의 조상이다.

## 목표

광장 아바타의 형태, 여백, 테두리를 글자, 배지, 카드와 같은 토큰으로 맞춘다. 아바타가 가리키는 주인과 단계, DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), `#plaza-game`, `window.PlazaGame`는 유지한다.

아바타 몸체는 반지름 12px 둥근 사각형이다. 채움은 `--surface`, 테두리는 1px `currentColor`이다. 주인 A는 `--info`, 주인 B는 `--ok`, 주인 C는 `--wait`이다. 이름표 글자는 16px `--text`와 `--font-ui`이고 모서리는 `--radius`이다. 카드와 이름표 사이 간격은 12px이다. `prefers-reduced-motion: reduce`에서 발과 눈의 변형을 끈다.

`plaza_game.js`, `reasons.js`, `harness.css`, `harness-tokens.css`, `web/harness/api.py`, `scripts/plaza_record.py`는 고치지 않았다. `gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh` 범위이며 이 작업에서 돌리지 않았다.

## 확인 결과

| 항목 | 결과 |
| --- | --- |
| `scripts/ui_spec_check.py` | 종료 코드 0. PASS 84, FAIL 0, WARN 0 |
| `scripts/ui_xss_lint.py` | 종료 코드 0. FAIL 0 |
| `web/harness/tests/test_plaza_avatar_style.py -q -n 2` | 2 passed, 7.54초 |
| `gateway/tests/test_report_headers.py -q -n 2` | 종료 코드 0 |
| `gateway/tests/test_design_docs_property_refs.py -q -n 2` | 종료 코드 0 |
| `gateway/tests/test_docs_property_ids_defined.py -q -n 2` | 종료 코드 0 |
| `gateway/tests/test_theme_contrast_fixes.py -q -n 2` | 종료 코드 0 |
| `gateway/tests/test_ui_spec_check.py -q -n 2` | 종료 코드 0 |
| `gateway/tests/test_ui_xss_lint.py -q -n 2` | 종료 코드 0 |
| `web/harness/tests/test_plaza_game.py -q -n 2` | 6 passed, 7.83초 |
| `web/harness/tests/test_plaza_game_two_owners.py -q -n 2` | 3 passed, 12.75초 |
| `web/harness/tests/test_ui_overhaul.py -q -n 2` | 5 passed, 0.55초 |
| `web/harness/tests/test_ui.py -q -n 2` | 9 passed, 1.26초 |
| 스크린샷 | 여섯 장. 장면 네 장은 1440×900 또는 390×900. 비교 두 장은 1440×900 |
| M1 감사 루트, S1~S3 핀 | 기대값을 바꾸지 않았다. 위 기존 시험이 통과했다 |

캡처는 정적 디렉터리를 127.0.0.1 임시 포트로 열고 `plaza_game_demo.html?freeze=76`을 Chromium에서 찍었다. 테마는 `prefers-color-scheme`이다. `prefers-reduced-motion`은 reduce이다. 계산 스타일은 세 아바타, 이름 `주인 A`·`주인 B`·`주인 C`, 배지 `✓ 허용`, 몸체 `d`가 반지름 12 경로, 채움은 다크 `rgb(20, 23, 28)`·라이트 `rgb(247, 247, 248)`, 테두리 1px, 이름표 `rx` 12px, 문서 가로 넘침 0이다. 다크 비교의 왼쪽은 `handoff/ux-refs/chatgpt/open-webui-chat-toolcall.png`이다. 라이트 비교의 왼쪽은 `handoff/ux-refs/chatgpt/assistant-ui-chatgpt-clone-light.png`이다. 작업 전에 `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png`를 열었다.

시드 42 시험은 `scripts/ui_shots.py`의 `audit_roots`로 서로 다른 임시 디렉터리에서 두 번 실행한다. 노드별 감사 루트가 같고 노드 집합은 gateway, private-A, private-B, private-C, shared이다.

이름표와 표식의 `--text`·`--info`·`--ok`·`--wait`는 라이트·다크 `--surface` 위에서 대비 4.5:1 이상이다. 하네스 규격 점검의 본문 대비도 4.5:1 이상이다.

## 커밋

| 단계 | SHA |
| --- | --- |
| 보고서 초안 | `abc41202791681b149461496c9dbf5acb8dffdef` |
| 아바타 스타일 | `3ac50d60f65bc04a134f0e3ceb87c282112360e7` |
| 스크린샷 | `ddbfad7dbac988597522bd2ffe4cfddab918084c` |
| LIVE-P702 | `86622f5d41aef3c3376745eb0e3b7ef093ccf1a3` |
| 시험 모듈 경로 | `9692e4362293da00c46596e7fdf5e7f9971f6e95` |
| 실행 결과 | `9f7c3f3244cb869b91add094dd033cca6c9b0cb8` |
