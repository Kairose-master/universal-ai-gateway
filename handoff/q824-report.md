보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/chat/static/{app,harness-panel,harness-stream,m1}.css` | W2 대기 배지와 오버레이, M1 공통 팔레트 |
| `web/harness/static/{harness,audit_view}.css` | 모바일 사이드바 오버레이와 감사 검증 배지 |
| `web/mesh/static/memory_map.css` | 메시 지도 허용 배지 |
| `gateway/tests/test_theme_contrast_fixes.py`, `security/properties.md` | LIVE-P671 대비와 정적 규칙 |
| `handoff/ux-refs/after/q824-*.png`, `handoff/q824-report.md` | 두 폭과 두 테마의 전후 증거 |

작업 시작 시 integration/r21 및 wt-r21 HEAD는 모두 `c3ffc51425d58708e56d152c7a22a7a9a40df8dc`이다. `f10a873`을 조상으로 확인했다.

## 수정 전 정적 점검

`/home/box/gate-venv-t/bin/python scripts/ui_theme_check.py`를 실행했다. 수정 범위의 출력은 아래와 같다. q819 보고서의 브라우저 측정값은 채팅 대기 4.02:1, 메시 지도 허용과 감사 검증 허용 각각 4.31:1이다.

| 판정 | 위치 | 규칙 | 상세 |
| --- | --- | --- | --- |
| 하드코딩 색 | web/chat/static/app.css:571 | .shortcut-help | background: rgb(16 20 26 / 40%) |
| 하드코딩 색 | web/chat/static/app.css:728 | @media (max-width: 860px) / .backdrop | background: rgb(16 20 26 / 40%) |
| 변수 누락 | web/chat/static/m1.css:87 | .m1-demo | --bg (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:87 | @media (prefers-color-scheme: light) / .m1-demo | --bg: #ffffff |
| 변수 누락 | web/chat/static/m1.css:88 | .m1-demo | --surface (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:88 | @media (prefers-color-scheme: light) / .m1-demo | --surface: #f7f7f8 |
| 변수 누락 | web/chat/static/m1.css:89 | .m1-demo | --surface-2 (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:89 | @media (prefers-color-scheme: light) / .m1-demo | --surface-2: #ececf0 |
| 변수 누락 | web/chat/static/m1.css:90 | .m1-demo | --border (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:90 | @media (prefers-color-scheme: light) / .m1-demo | --border: #e3e3e8 |
| 변수 누락 | web/chat/static/m1.css:91 | .m1-demo | --text (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:91 | @media (prefers-color-scheme: light) / .m1-demo | --text: #0d0d0f |
| 변수 누락 | web/chat/static/m1.css:92 | .m1-demo | --muted (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:92 | @media (prefers-color-scheme: light) / .m1-demo | --muted: #5f6673 |
| 변수 누락 | web/chat/static/m1.css:93 | .m1-demo | --accent (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:93 | @media (prefers-color-scheme: light) / .m1-demo | --accent: #3b5bdb |
| 변수 누락 | web/chat/static/m1.css:94 | .m1-demo | --ok (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:94 | @media (prefers-color-scheme: light) / .m1-demo | --ok: #1a7f37 |
| 변수 누락 | web/chat/static/m1.css:95 | .m1-demo | --wait (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:95 | @media (prefers-color-scheme: light) / .m1-demo | --wait: #9a6700 |
| 변수 누락 | web/chat/static/m1.css:96 | .m1-demo | --deny (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:96 | @media (prefers-color-scheme: light) / .m1-demo | --deny: #cf222e |
| 변수 누락 | web/chat/static/m1.css:97 | .m1-demo | --info (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:97 | @media (prefers-color-scheme: light) / .m1-demo | --info: #0969da |
| 변수 누락 | web/chat/static/m1.css:98 | .m1-demo | --code-bg (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:98 | @media (prefers-color-scheme: light) / .m1-demo | --code-bg: #f3f4f6 |
| 변수 누락 | web/chat/static/m1.css:99 | .m1-demo | --accent-ink (dark 누락) |
| 하드코딩 색 | web/chat/static/m1.css:99 | @media (prefers-color-scheme: light) / .m1-demo | --accent-ink: #ffffff |
| 하드코딩 색 | web/harness/static/harness.css:142 | #sidebar-backdrop | background: rgba(13, 15, 18, 0.45) |

## 수정 후 점검

대상 CSS의 정적 위반은 29건에서 0건으로 줄었다. 전체 검사에는 아바타 광장 4건과 x402·상태 화면의 기존 항목이 남아 종료 코드 1을 반환한다.

Chromium은 W2 확인 대기, 하네스 연결 전, M9 10단계, 시드 42로 완료한 감사 화면을 각각 1440×810과 390×810에서 열었다. 다음 값은 같은 화면의 수정 전후 전체 가시 텍스트 최솟값이다.

| 화면 | 폭 | 다크 대비 전 → 후 | 라이트 대비 전 → 후 | 라이트 미달 건수 전 → 후 |
| --- | --- | --- | --- | --- |
| 채팅 | 1440 | 6.10:1 → 6.10:1 | 4.02:1 → 4.55:1 | 2 → 0 |
| 채팅 | 390 | 6.10:1 → 6.10:1 | 4.02:1 → 4.55:1 | 1 → 0 |
| 하네스 | 1440 | 6.10:1 → 6.10:1 | 4.55:1 → 4.55:1 | 0 → 0 |
| 하네스 | 390 | 6.10:1 → 6.10:1 | 4.55:1 → 4.55:1 | 0 → 0 |
| 메시 지도 | 1440 | 5.31:1 → 5.31:1 | 4.55:1 → 4.55:1 | 0 → 0 |
| 메시 지도 | 390 | 6.65:1 → 6.65:1 | 4.74:1 → 4.74:1 | 0 → 0 |
| 감사 | 1440 | 6.10:1 → 6.10:1 | 4.87:1 → 4.55:1 | 0 → 0 |
| 감사 | 390 | 6.10:1 → 6.10:1 | 5.08:1 → 4.74:1 | 0 → 0 |
| M1 | 1440 | 7.52:1 → 7.52:1 | 1.03:1 → 5.67:1 | 45 → 0 |
| M1 | 390 | 7.62:1 → 7.62:1 | 1.03:1 → 5.67:1 | 21 → 0 |

채팅 대기 배지는 황색을 유지하고 `--surface`에서 4.55:1이다. 메시 지도와 감사의 허용 배지는 녹색을 유지하고 같은 바탕에서 4.74:1이다. q819의 4.31:1 미달은 작업 시작 기준의 메시 지도와 감사에서 재현되지 않았다. 기준에는 이미 감사 표 배지가 `.av-decision`으로 바뀌어 있었다. 두 화면의 배지에 바탕 토큰을 지정했다.

채팅의 메뉴와 단축키 오버레이는 불투명도 40%, 하네스의 메뉴는 45%로 확인했다. 두 화면의 오버레이는 다크에서 `--bg`, 라이트에서 `--text`를 쓴다. 채팅 메뉴를 열면 닫기 버튼, 단축키를 열면 대화상자의 닫기 버튼, 하네스 메뉴를 열면 광장 링크에 초점이 갔다. M1은 독립 문서의 기기 테마 설정을 루트에 적용했다. M1 문서에는 공통 `theme.js`를 연결하는 HTML 변경이 필요하다.

## 레퍼런스 비교

| 화면 | 레퍼런스 | 공통 요소 | 수정 후 캡처의 차이 | 전후 대표 PNG |
| --- | --- | --- | --- | --- |
| 채팅 W2 | ChatGPT Canvas, 개편 전 W2 | 좌측 탐색, 가운데 대화, 우측 상세 패널 | 우측 패널에 하네스 실행을 표시하고 대기 배지에 황색 글자와 표면색을 적용한다. | [전](ux-refs/after/q824-chat-1440-light-before.png) · [후](ux-refs/after/q824-chat-1440-light-hero.png) |
| 하네스 | OMP 실행 화면 | 모노스페이스 단계 목록과 하단 상태줄 | 세 주인의 연결 설정이 웹 카드에 있고, 모바일 메뉴를 열면 화면 위에 테마색 오버레이가 뜬다. | [전](ux-refs/after/q824-harness-1440-dark-before.png) · [후](ux-refs/after/q824-harness-1440-dark-hero.png) · [열린 메뉴](ux-refs/after/q824-harness-menu-390-light.png) |
| 메시 지도 | 개편 전 메시 지도 분할 보기 | 노드 지도와 양쪽 기록 패널 | 10단계의 메모리 지도에 접을 수 있는 탐색 메뉴와 표면색 판정 배지가 보인다. | [전](ux-refs/after/q824-mesh-1440-light-before.png) · [후](ux-refs/after/q824-mesh-1440-light-hero.png) |
| 감사 | OMP 도구 실행 출력 | 고정폭 글꼴로 실행 세부값을 읽는다. | 체인 검증, 노드·판정 필터, 행별 판정과 해시를 표에서 확인한다. | [전](ux-refs/after/q824-audit-1440-light-before.png) · [후](ux-refs/after/q824-audit-1440-light-hero.png) |
| M1 | 개편 전 채팅 M1 | 위쪽에 단계 목록을 두고 아래쪽에 실행 결과 카드를 쌓는다. | 라이트 단계 글자와 카드 본문에 공통 전경 토큰이 적용된다. | [전](ux-refs/after/q824-m1-1440-light-before.png) · [후](ux-refs/after/q824-m1-1440-light-hero.png) |

PNG 52장을 기록했다. 기본 화면 다섯 개는 각각 두 폭과 두 테마에서 전후를 촬영했고, 채팅 단축키·채팅 메뉴·하네스 메뉴가 열린 상태를 두 테마에서 추가 촬영했다. 변경 후 대표 이미지 다섯 장에 `-hero`를 붙였다.

## 변경 커밋

| 커밋 | 내용 |
| --- | --- |
| `160680cf0a9e1edef825af8f386abc3525d09d62` | 수정 전 점검 보고 |
| `ee13c66ad8fa468b95cbdd7f4f1d3f10000fd5cb` | 대비와 오버레이 CSS 수정 |
| `9c278786888ca5b1899450462855c1362fe1d3b5` | LIVE-P671 정의와 시험 |
| `8931f8e48a594b44a43d2c3502875df891f8cceb` | 전후 화면 52장 |
| `6c822ea5b36e714af8b060366bb097d50bc156fb` | 화면 비교와 통합 검증 보고 |
| `d45a01f775f02ee0811e3b091cd2062e9dbcaa7d` | 배지 대비 회귀 시험에서 실제 CSS 선언과 팔레트 계산 |

## 시험과 통합 확인

| 실행 | 관측 |
| --- | --- |
| `scripts/ui_spec_check.py`, `scripts/ui_xss_lint.py` | 두 명령 모두 종료 코드 0 |
| `scripts/ui_theme_check.py --browser --screens chat harness mesh audit --out /tmp/q824-after` | 대상 화면 16개 조합의 대비 미달 0건. 정적 검사 전역의 범위 밖 항목으로 명령 종료 코드 1 |
| `gateway/tests/test_theme_contrast_fixes.py` | 최종 LIVE-P671 두 시험 통과. 두 문서 참조 시험과 함께 119건 통과 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_ui_theme_check.py` | 속성 참조와 실제 RunStore·handle을 이용한 시드 42 감사 루트 일치 확인 |
| `deploy/tests/test_builder_plaza.py`, `mesh/tests/test_harness_plaza.py`, `mesh/tests/test_harness_audit.py`, `sdk/tests/test_plaza_attach.py` | 빌더 경로와 실제 하네스·감사·SDK 계약 시험 통과. 위 문서 참조 시험과 함께 157건 통과 |
| `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`, `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged` | 두 시험 통과. M1과 S1~S3 고정값 일치 |
| `gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16`, `gateway/tests/test_pins_inventory.py` | LIVE-P671과 함께 네 시험 통과 |
| `gateway/tests/test_doc_roots_are_pinned.py`, `gateway/tests/test_harness_plaza_pin.py` | 초기 CI의 재실행에서 네 시험 통과 |
| `scripts/ci_gate.sh --only pytest` | 첫 실행 1815건 통과, 12건 실패, 4건 건너뜀, 기존 예상 실패 36건. 실패한 12건을 같은 작업 사본에서 재실행해 9건 통과, 기존 UI 비교 문서 3건 실패를 확인함 |

시험은 `/home/box/gate-venv-t/bin/python`으로 실행했다. 변이 검사는 이번 CSS·시험·문서 변경에 필요하지 않다.

정확한 시작 커밋에서 다음 명령으로 기본 pytest 수집 충돌을 재현했다. `gateway/tests`와 `web/x402view/tests`가 둘 다 `tests` 패키지로 로드되어 x402 시험 모듈 5개를 찾지 못한다.

```bash
/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_theme_check.py web --collect-only -q
```

다음 명령을 시작 커밋의 `gateway/`에서 실행하면 기존 문서 시험 3건이 실패한다. `handoff/ui-overhaul-summary.md`의 `04-채팅-환영-화면.png` 링크 대상이 없고, 문서 이미지 목록과 현재 비교 이미지 목록이 다르다.

```bash
/home/box/gate-venv-t/bin/python -m pytest tests/test_handoff_links_exist.py tests/test_ui_overhaul_summary.py::test_live_p663_cited_paths tests/test_ui_overhaul_summary.py::test_live_p663_comparison_pairs -q
```

브라우저 응답 시간 초과를 겪은 뒤 LIVE-P671 회귀 시험은 Chromium 없이 실제 CSS 선언의 전경과 바탕 토큰을 읽어 대비를 계산하도록 조정했다. 위 화면별 관측값과 PNG는 Chromium으로 얻었다.

## 전체 웹 시험의 잔여 실패

`python -m pytest web -q -n 4 --dist loadfile`로 웹 시험을 단독 수집해 333건 통과, 기존 예상 실패 7건, 실패 1건을 확인했다. 앞선 병렬 실행에서 빌더 504와 검증 재계산 오류가 나온 두 시험은 개별 재실행에서 통과했다.

남은 LIVE-P492는 다음 명령으로 이번 브랜치와 시작 커밋 양쪽에서 재현했다. 이 시험은 `uvicorn.run`을 대체하지만, 현 빌더 진입점은 `BuilderServer.run()`을 호출한다. 그 결과 실제 서버가 이미 사용 중인 `127.0.0.1:8765`에 바인드하다 종료 코드 3으로 끝난다. 빌더와 시험 모두 시작 커밋의 소스를 사용한다.

```bash
/home/box/gate-venv-t/bin/python -m pytest web/tests/test_host_reject_contract.py -q
```

회귀 시험과 CI 재검증 기록 커밋은 `dc6ed300314b64bde2ed35376b1f63bf3f328f4d`다.
