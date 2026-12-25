보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/static/*`, `web/mesh/server.py` | 읽기 전용 화면과 정적 파일 허용 목록 |
| `web/mesh/tests/*`, `security/properties.md` | 서버 판정 보존 및 LIVE-P636 연결 |
| `handoff/ux-refs/after/q789-*.png`, `handoff/q789-report.md` | 화면 산출물과 검증 내역 |

## 기준과 기존 구조

- 작업 기준은 `integration/r21`의 `8609b2a`다. `wt-r21` HEAD는 `344f705a07cebe9f242cffe7235921fc64ec7d4f`다.
- `server.py`는 정적 자산 허용 목록과 실행 상태 응답을 제공한다. `live.py`는 감사 기록과 공용 읽기 응답을 표시용 상태로 투영한다.
- `memory_map.js`의 `layout`은 단계 판정, 노드, 공용 항목을 조합한다. 사유 설명표는 이 파일에 있고, 재생 모드는 같은 `layout`을 사용한다. 재생 자산은 HTML에 연결되어 있으나 서버 자산 목록에 빠져 있다.
- M9 카드가 최초 버전의 이전 해시 센티널을 표시하고 C 주인 이름을 기본 이름표에서 찾지 못한다. M4 목록은 성공 커밋 수로 잘라 그리므로 철회 결과를 반영하지 못한다.
- 기존 시험은 Node에서 표시 모델과 재생을 검증하고 실제 HTTP 요청으로 Host, CSP, 상태 코드 및 상태 응답을 확인한다.

## 표시 구현

| 문제 | 실행 확인 |
| --- | --- |
| 9 | M9 18단계에서 공용 카드 4개를 표시했다. 주인 A·B·C 이름을 공통 이름표에서 읽고 내용 해시 앞 12자 `a2a2488d00cf`, `13095c7059fe`, `23c526819ff9`를 확인했다. 내용 해시가 없으면 기록된 이전 해시를 사용한다. 두 값이 비었거나 0 센티널이면 `기록 없음`으로 표시한다. |
| 10 | M4 4단계에서 `✕ 거부`, `not_owner`, `주인이 아니라 거부 · 항목의 주인만 철회할 수 있다.`를 확인했다. 지도와 재생이 같은 설명표를 사용한다. |
| 11 | M4 재생에서 4단계의 공용 메모리 1건과 5단계의 0건을 확인했다. 읽기 6단계도 0건이다. 표시기는 기록상 허용된 철회만 반영한다. 키가 없는 이전 단계 기록은 활성 항목이 하나일 때 그 항목을 제거한다. 실시간 모드는 기존 공용 읽기 스냅샷을 사용한다. |

## 레퍼런스 비교

| 레퍼런스 | 캡처에서 확인한 공통점 | 메모리 지도에 맞춘 차이 |
| --- | --- | --- |
| OMP `omp-tui-run.png`, `readme-advisor-poster.png` | 단계 목록, 사유 코드, 하단 상태 줄에 모노스페이스를 사용했다. 현재 단계 머리줄은 반전되며 상세 패널에 들어오도록 스크롤한다. | CLI 입력 대신 단계 이동 버튼과 재생 조작을 둔다. 공용 메모리는 접을 수 있는 카드로 표시한다. |
| ChatGPT 계열 `openai-canvas-hero.png`, `open-webui-right-panel.png` | 데스크톱에서는 왼쪽 사이드바와 중앙 콘텐츠, 접을 수 있는 상세를 확인했다. 모바일 메뉴는 모달로 열린다. | 중앙에는 공용 메모리 지도와 노드 상태를 표시하고 주인별 감사 단계를 양옆에 둔다. |
| 개편 전 `plaza-mesh-split-step5-1440.png` | 주인별 이벤트와 중앙 지도 및 검증 요약을 유지한다. | 공통 다크·라이트 토큰, 단계별 판정과 사유, 공용 항목 수, 해시 표시, 390px 세로 배치를 적용했다. |

## 실행 검증

| 명령 또는 화면 | 결과 |
| --- | --- |
| `PATH=/home/box/gate-venv-t/bin:$PATH python -m pytest web/mesh -q` | 41건 통과 |
| `/home/box/gate-venv-t/bin/python -m pytest web/mesh gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과. LIVE-P636 정의와 세 시험 노드를 연결했다. |
| M4·M9 시나리오, 코어 단계기, 감사, SDK 꽂기, 하네스 API·정적 화면, 빌더 경로, 공식 핀의 대상 시험 | 통과. `gateway/tests/test_doc_roots_are_pinned.py`, `gateway/tests/test_audit_request_pins.py`, `gateway/tests/test_harness_plaza_pin.py`를 포함했다. |
| `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | 같은 시드의 실제 실행 두 건에서 JSON 바이트 일치 |
| `/home/box/gate-venv-t/bin/python scripts/harness_browser_smoke.py --keyboard` | 실제 하네스에서 감사 53행, 교차 연결 16건, 화면 루트 일치, 체인 정상 |
| 합성 토큰과 임시 SQLite로 시작한 실제 `deploy.builder_app.build_app()`의 ASGI 요청 | `/plaza/`, 하네스 스크립트, 상태, 세 어댑터 연결, 주인 확인, 감사 조회 통과. 18단계가 끝났고 감사 53행, 교차 연결 16건, 서명 누락과 No Write Down 거부를 확인했다. |
| 실제 지도 서버와 Chromium 헤드리스 | 지도 M9 18단계와 재생 M4 5단계를 각각 1440×810·390×810 및 다크·라이트로 검증했다. 두 화면 모두 390px에서 문서 가로 스크롤 0, 외부 요청 0이었다. 375·768·800·1024px에서도 두 테마의 가로 스크롤이 0이었다. 메뉴의 탭 순환과 Esc 및 초점 복귀, `kg-theme` 저장과 새로고침 적용도 확인했다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | PASS. 1,713건 통과, 1건 건너뜀, 기준의 xfail 34건. |
| `git diff --check 8609b2a` | 통과 |

캡처는 `handoff/ux-refs/after/q789-mesh-*.png` 9장이다. 지도와 재생 각각의 1440px 다크 대표본에는 `-hero`를 붙였다. M4 거부 설명 확인용 4단계 캡처도 포함했다.

정적 자산 허용 목록에 `theme.js`, `replay.js`, `replay.css`를 추가했다. Host, CSP, 상태 처리와 `--check`는 기준 코드 그대로다. 지도 단독 서버에서 서비스 메뉴는 공통 경로를 가리킨다. 해당 서비스 응답은 통합 호스트의 라우팅에 의존한다.

`gateway/gateway` 변경이 없어 변이 검사는 필요 없다. 통합 확인에서 외부 담당 모듈에 신규 strict xfail을 추가할 결함은 발견하지 않았다.

구현과 캡처가 포함된 커밋은 `a566220206e5bba5bd8330525d8e220ef7279440`다.
