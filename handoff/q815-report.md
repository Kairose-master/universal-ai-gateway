보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/static/memory_map.js` | 판정과 단계 이동에 기존 렌더링 자료를 사용한다. 패널을 접어도 지도는 DOM에 남는다. 버튼형 필터는 상세 단계 목록의 표시만 바꾼다. `kg-mesh-panel`에는 `open` 또는 `closed`만 저장한다. |
| `web/mesh/static/memory_map.css`, `web/mesh/static/replay.css` | 공통 테마 토큰을 사용한다. 지도와 상세 사이 및 내부 섹션 간격은 24px이다. 지도 노드 보조 글자와 상세 배지는 15px, 본문은 16px, 단계와 상태줄의 모노스페이스 글자는 규격에 맞춰 13px이다. |
| `web/mesh/static/replay.js` | 기록 재생도 동일한 지도와 패널을 사용한다. 단계 선택, 공용 항목 산출, 재생 제어는 기존 함수를 따른다. |
| `web/mesh/tests/test_mesh_declutter.py`, `security/properties.md` | LIVE-P662를 실제 루프백 메시 서버와 Chromium에 연결한다. 초기 열림, 키보드 접기, 저장과 복원, 지도 노드 동일성, 필터, 글자와 여백, 모바일 배치를 검증한다. |
| `handoff/ux-refs/after/q815-*.png`, `handoff/q815-report.md` | 두 테마의 캡처와 비교, 시험 결과를 기록한다. |

작업 시작 시점의 `integration/r21`은 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이며 `f10a873`을 포함한다. `wt-r21` HEAD는 `9077bc51bd90f1e4e8e4d474680650bb76637d33`이다. 브랜치는 `q815-mesh-map-declutter`다.

## 화면

1440×900에서 실제 메시 서버의 M9 기록 18단계를 열었다. 개편 전에는 양쪽 주인 카드 열 때문에 중앙이 좁았다. 지도 카드 상단에 공용 노드와 작은 메모리 카드가 몰렸고, 검증 결과는 지도 아래 가로줄에 있었다. 분할 보기 5단계 레퍼런스에서도 단계 목록 두 열이 지도 공간을 점유했다.

개편 후 1440px에서는 지도 열 780px, 상세 열 313px를 측정했다. M9 주인 A·B·C의 개인 노드와 게이트웨이·공용 노드를 지도에 함께 표시한다. 390px에서는 각각 343px 너비로 지도와 상세를 세로로 배치했다. Chromium의 페이지 가로 스크롤 폭은 두 화면 모두 클라이언트 폭과 일치했다. SVG 연결 지도는 작은 화면에서 지도 내부를 가로로 스크롤할 수 있다.

| 레퍼런스 | 같은 점 | 메시 화면에서 다른 점 |
| --- | --- | --- |
| Open WebUI `open-webui-right-panel.png`, `open-webui-chat-toolcall.png` | 왼쪽 탐색과 넓은 작업 영역을 두고, 보조 정보는 오른쪽에서 확인한다. | 중앙에서 메모리 노드와 현재 경로를 보고, 오른쪽에서 판정 범례·필터·공용 카드·주인별 기록을 확인한다. 접기 상태는 다시 열었을 때도 복원된다. |
| assistant-ui `assistant-ui-chatgpt-clone-light.png` | 밝은 배경, 얇은 테두리, 중앙 본문 주변의 여백을 사용한다. | 중앙에는 단계 탐색과 노드가 있다. 오른쪽에는 판정 필터와 기록이 있다. |
| OMP `omp-tui-run.png`, `readme-hero.png`, `readme-advisor-poster.png` | 모노스페이스 단계 기록과 하단 상태줄을 사용하며 단계와 판정을 한 줄에서 식별할 수 있다. | 상태줄은 모드·모델·실행 ID·감사 루트 앞 9자리·체인 검증을 표시한다. 노드 지도는 브라우저 본문으로 배치했다. |
| 기존 `plaza-mesh-split-step5-1440.png` 및 기준 브랜치 M9 18단계 | 현재 경로, 주인별 단계 기록, 공용 메모리, 검증 결과를 확인할 수 있다. | 단계 기록과 검증 결과를 오른쪽에 모으고 현재 경로와 노드를 중앙에 두었다. |

- 1440×900 `q815-mesh-1440-{dark,light}.png`
- 1440×810 `q815-mesh-1440x810-{dark,light}.png`
- 390×900 `q815-mesh-390-{dark,light}.png`
- 대표 화면 `q815-mesh-1440-dark-hero.png`
- 나란히 비교 `q815-mesh-comparison-1440-{dark,light}.png`. 왼쪽이 레퍼런스이고 오른쪽이 M9 18단계다.

## 실행 결과

pytest에는 `/home/box/gate-venv-t/bin/python`을 사용했다.

| 실행 | 결과 |
| --- | --- |
| `python -m pytest web/mesh -q -n 4` | 42건 통과. LIVE-P662 브라우저 시험을 실행했다. |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과. |
| `python scripts/ui_spec_check.py` | 통과. 두 테마의 공통 토큰, 본문 대비, 로컬 테마 스크립트, 외부 URL과 폼 제출 검사를 완료했다. |
| `python scripts/ui_xss_lint.py` | 통과. 기존 SVG 속성 예외가 적용되었다. |
| `python -m pytest web/harness mesh/tests/test_harness_plaza.py mesh/tests/test_harness_audit.py sdk/tests/test_plaza_attach.py deploy/tests/test_builder_plaza.py -q -n 4 -rx` | 통과. 기존 xfail 5건은 아래에 기록했다. |
| `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK`. 시드 42로 두 번 실행한 결과가 바이트 단위로 일치했다. |
| `bash scripts/ci_gate.sh --only pytest` | 1,791건 통과, 건너뜀 1건, xfail 35건. |
| `bash scripts/ci_gate.sh --only roots` | 공식 S1~S3 핀 3/3 일치, M9 감사 루트 일치. |
| `python -m pytest mesh/tests/test_scenario_m9.py -q -n 4 -k 'pins or roots'` | LIVE-P339 통과. M1 18단계와 S1~S3 핀을 확인했다. |
| Chromium에서 M4 `/?view=split&step=4` 및 `/?view=trio&replay=1` | 4단계의 철회 거부 설명과 공용 항목 1건을 확인했다. 5단계에서 허용 후 0건을 확인했다. 분할 보기에서 상세를 접어도 SVG 노드 4개가 남았다. |
| Chromium에서 M9 `/?view=trio&step=18` | 공용 항목 4건, 주인 A·B·C 승인 표기와 기록된 해시를 확인했다. 두 테마를 지정 크기로 캡처했다. |

변이 검사 대상인 `gateway/gateway` 제품 코드는 수정 범위에 없으므로 이번 변경에 변이 검사가 필요하지 않다.

## 통합 시험의 기존 xfail

| 결함 | 재현 |
| --- | --- |
| 하네스 `handle`에 `None` 또는 `str` 본문을 직접 전달하면 각각 `TypeError`, `AttributeError`가 호출자에게 전파된다. | `python -m pytest web/harness/tests/test_api_robust.py -q -rx -k 'none_body_contained or str_body_contained'` |
| 하네스 감사 요약의 루트 앞 16자에 `sha256:`가 포함되어, 하네스 UI의 16진수 검사에서 노드 루트가 빠진다. | `python -m pytest web/harness/tests/test_audit_view.py web/harness/tests/test_guide.py -q -rx -k 'node_roots_hex16 or done_points_to_visible_roots'` |
| 19단계 공개 감사 행의 행위자가 철회 요청 비서 대신 `gateway`로 기록된다. | `python -m pytest web/harness/tests/test_plaza_game_polish.py -q -rx -k step_19_public_actor` |

## 커밋

보고서 초안 `7299ea8`, 지도와 패널 `19af45b`, LIVE-P662 `2de5cef`, 최종 배치 `fd18617`, 화면 산출물까지 포함한 검증 대상 `d9881f30c87572c18da60a3b47b48c8a52529324`.
