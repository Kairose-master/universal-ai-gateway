보안 감사 대상

- `web/harness/static/index.html`, `harness.js`, `harness.css`, `guide.js`, `guide.css`에서 설정 열기, 키보드 조작, 단계·보조 패널 순서를 확인한다.
- `web/harness/tests/`와 `security/properties.md`에서 LIVE-P659와 기존 판정 회귀 시험을 확인한다.
- `handoff/ux-refs/after/q812-*.png`에 화면을 기록한다.

## 기준과 빽빽한 곳

- 작업 시작 시 `integration/r21`과 `wt-r21` HEAD는 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. `f10a873`이 조상이다.
- [변경 전 라이트 화면](ux-refs/after/q812-harness-before-1440-light.png)은 로컬 하네스 서버의 1440×900 화면이다.
- 상단 한 줄에 제목과 시드, 비서 모드, 실행과 초기화가 놓였다. 펼쳐진 주인 카드 세 개는 약 275px 높이를 차지한다.
- 본문 여백과 섹션 간격은 16px이다. 단계 제목은 18px, 단계 줄은 13px이다.
- 공용 메모리가 오른쪽 320px을 차지한다. 광장 그림이 단계 목록보다 앞에 있어 첫 화면에 단계 줄이 보이지 않는다.

## 변경과 화면 비교

- 단계 패널은 본문 중앙에 폭 1040px로 배치했다. 제목은 24px, 단계 줄은 16px, 섹션 간격은 24px이다. 현재 줄은 반전하고 패널 안에서 따라간다. 공용 메모리, 광장 연출, 감사는 단계 패널 아래에서 볼 수 있다.
- 실행 설정은 기본으로 접힌다. 한 줄 요약에 비서 모드, 시드, 실행 ID, 주인 A/B/C의 어댑터가 나온다. 좁은 화면에서는 요약을 가로로 읽을 수 있다. 버튼의 접힘 상태는 `kg-harness-setup`에 저장한다. 안내가 다음 꽂기를 가리킬 때 접힌 상태에서는 펼치기 버튼을 강조한다.
- 스크린샷은 실제 `web.harness.server.Server`와 임시 `RunStore`를 루프백에서 띄우고 `scripts/harness_browser_smoke.py`의 Chromium DevTools 파이프에서 찍었다. 변경 전후 모두 실행을 시작하지 않은 상태다. 비교 파일은 왼쪽에 하네스, 오른쪽에 레퍼런스를 둔다.

| 해상도 | 다크 | 라이트 |
| --- | --- | --- |
| 1440×900 | [화면](ux-refs/after/q812-harness-1440-dark.png) | [화면](ux-refs/after/q812-harness-1440-light.png) |
| 1440×810 | [화면](ux-refs/after/q812-harness-1440-dark-spec.png) | [화면](ux-refs/after/q812-harness-1440-light-spec.png) |
| 390×844 | [화면](ux-refs/after/q812-harness-390-dark.png) | [화면](ux-refs/after/q812-harness-390-light.png) |
| 1440×900 화면 두 칸 | [OMP 비교](ux-refs/after/q812-harness-1440-dark-hero.png) | [ChatGPT 계열 비교](ux-refs/after/q812-harness-1440-light-hero.png) |

| 레퍼런스 | 같은 점 | 다른 점 |
| --- | --- | --- |
| OMP `omp-tui-run.png`, `readme-advisor-poster.png` | 모노스페이스 출력 프레임과 얇은 하단 상태 표시줄을 쓴다. | 단계 번호, 현재 줄 반전, 한국어 판정 배지를 붙인다. |
| OMP `readme-hero.png` | 굵은 제목 아래에 여백을 둔다. | 하네스에서는 제목 아래 설정 한 줄과 실행 단계가 이어진다. |
| `assistant-ui-chatgpt-clone-light.png` | 왼쪽 탐색과 여백을 둔 중앙 콘텐츠를 쓴다. | 하네스 중앙 열에는 입력창 대신 1040px 단계 프레임과 실행 버튼이 있다. |
| `open-webui-chat-toolcall.png`, `open-webui-right-panel.png` | 탐색에서 본문과 상세 정보로 이어지는 구조다. | 공용 메모리와 감사는 중앙 단계 목록 아래에 둔다. |
| `current/chat-W2-1440.png`, `current/plaza-mesh-split-step5-1440.png` | 확인과 실행 기록을 화면 안에서 제공한다. | 하네스는 단계 목록을 첫 화면의 넓은 열로 올리고 주인 설정을 접어서 시작한다. |

## 대본의 하네스 항목 확인

| 번호 | 확인 결과 |
| --- | --- |
| 1 | Chromium에서 첫 단계 줄이 y=387px에 보이고 DOM에 19줄이 남았다. LIVE-P635가 현재 줄 표시와 자동 스크롤 호출을 확인했다. |
| 2–3 | 브라우저의 15·17·18단계에 각각 `✕ 거부`와 `missing_owner_signature`, `no_write_down`, `no_write_down`이 표시됐다. LIVE-P635가 한국어 사유와 배지 어휘를 확인했다. |
| 4 | LIVE-P635가 공용 메모리의 요약·주인·줄 번호와 개인 원문 미표시를 확인했다. |
| 5–6 | LIVE-P635가 빈 루트의 기록 없음 표기와 주인 표기를 확인했다. |
| 7 | 브라우저에서 접힘 시 펼치기, 펼친 뒤 꽂기에 강조가 붙었다. LIVE-P597 안내 시험도 실행했다. |
| 8 | 실제 감사 표에서 55행, 교차 연결 17건, 체인 검증 허용을 확인했다. LIVE-P635가 감사 열과 순서 표기를 확인했다. |

## 실제 모듈과 재현

- 실제 빌더 `BuilderApp`에 HTTPX ASGI 전송을 연결해 데모의 화면·정적 파일·상태 200, 일반 표면 404, 잘못된 Host 400, 상태 경로의 POST 405를 확인했다. 세 주인을 꽂고 첫 대기에서 다른 주인 확인을 호출했다. 서버는 `not_your_confirmation`을 반환했고 상태는 바뀌지 않았다. 올바른 주인 순서로 완료한 감사 결과는 55행, 교차 연결 17건, 검증 허용이다.
- [브라우저 실행 도구](../scripts/harness_browser_smoke.py)의 `serve`, `Chromium`, `run_flow`를 사용했다. `run_flow` 호출 전에 `#setup-toggle`을 열었다. Chromium에서 Tab과 Enter로 설정을 펼치고, 방향키로 주인 A의 어댑터 선택을 바꿔 요약을 확인했다. 새로고침으로 열린 상태와 닫힌 상태를 각각 복원했고 테마 전환도 같은 출처에서 복원했다. 실행 완료 뒤 화면과 API의 다섯 루트는 `sha256:` 접두사를 제외하면 기준 브랜치와 같았다.
- 새 시드 42 세션에서 마우스와 키보드로 각각 전체 브라우저 흐름을 실행했다. 두 실행의 노드 감사 루트 다섯 개가 전체 길이에서 일치했다.
- `PATH=/home/box/gate-venv-t/bin:$PATH bash scripts/harness_plaza_repro.sh`는 `harness-plaza repro OK`를 출력했다. 기존 시드 42 재현 시험을 사용했다.
- 변이 검사 대상인 `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.

## 기존 모듈 결함 재현

| 결함 | 재현 시험 노드 |
| --- | --- |
| 감사 API 노드 루트가 `sha256:`를 포함한 16자로 전달된다. 브라우저 감사 표는 접두사를 뗀 9자리 값을 보인다. | `web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16`, `web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots` |
| 내부 `handle` 호출에 bytes 대신 str 또는 None을 주면 예외가 호출자에게 전달된다. | `web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained`, `web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained` |
| 19단계의 공개 감사 행은 철회 요청자 대신 gateway를 actor로 기록한다. | `web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor` |

위 노드는 `/home/box/gate-venv-t/bin/python -m pytest -q -n 4 -rx <시험 노드>`로 재현하며 기존 `xfail(strict=True)`가 적용된다.

## 검사 결과

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4 -rx` | 120 통과, 기존 xfail 5건. |
| `/home/box/gate-venv-t/bin/python scripts/ui_spec_check.py` | 84 PASS. |
| `/home/box/gate-venv-t/bin/python scripts/ui_xss_lint.py` | 15 ALLOW, 위반 0건. |
| `pytest -q -n 4 gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py` | 속성 ID 두 검사 통과. |
| `pytest -q -n 4 deploy/tests/test_builder_plaza.py mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged gateway/tests/test_demo_bundle.py::test_m1_recording_roots_repeat gateway/tests/live/test_official_roots.py` | 빌더 시험과 M1 18단계 감사 루트 및 S1~S3 공식 핀 시험 통과. |
| 위 속성 ID, 빌더, M1·S1~S3 시험 묶음 | 131 통과. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` | 1788 통과, 1 건너뜀, 35 xfail, 브라우저 시험 설정 오류 3건. |

전체 게이트의 세 오류는 `gateway/tests/test_harness_browser_smoke.py`의 `chromium_runs` 설정에서 발생했다. 기준 브랜치에서 같은 파일의 시험 8건이 통과했다. q812에서 재현하려면 `gateway/`에서 `/home/box/gate-venv-t/bin/python -m pytest tests/test_harness_browser_smoke.py -q -n 4`를 실행한다. 기존 `run_flow`가 접힌 설정 안의 주인 A 어댑터와 꽂기 버튼에 바로 접근해 대기 시간이 초과된다. q812 검증에서는 화면의 펼치기 버튼을 조작한 뒤 동일한 `run_flow`를 실행했다. 공용 브라우저 실행 도구와 gateway 시험은 지정된 수정 범위 밖이다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `6fd56dd0cc8117da2dfaea52d7f1f9d2484fd9a8` | 변경 전 화면과 밀도 기록 |
| `9ba37060663f59d467905a4357386696307bbaee` | 단계 패널 확대와 실행 설정 접기 |
| `c656bc4c31893e34f7c8653fa3b2ba2421ce1616` | LIVE-P659 정의·시험과 기존 화면 시험 보정 |
| `446c789e247bb70a312890ade60a31263d4bab0d` | 변경 후 화면과 레퍼런스 비교 |
| `c5456f63068dee1d8a8f66a9cc6a4b7c75f5224b` | 모바일 단계 줄과 안내 테마 |
| `80d97da3a67ef5bac8bc6bd500037806d9200857` | 최종 화면과 비교 이미지 |
