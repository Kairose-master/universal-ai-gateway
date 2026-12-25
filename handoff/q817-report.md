보안 감사 대상

- `web/harness/static/audit_view.js`는 서버 판정, 단계, 순번과 해시를 표시한다. 감사자는 복사 문자열이 공개 해시와 일치하는지, 접기가 행과 값을 보존하는지 확인한다.
- `web/harness/static/audit_view.css`는 감사 제목, 요약, 필터, 표와 상세에 공통 토큰을 적용한다. 감사자는 두 테마에서 글자 대비와 스크롤 영역을 확인한다.
- `web/harness/tests/`와 `security/properties.md`는 기존 감사 계약 및 LIVE-P664를 검증한다.
- `handoff/ux-refs/after/q817-*.png`는 작업 뒤 화면을 담는다. 이 보고서는 기준 화면, 검증 결과와 커밋을 기록한다.

## 기준

- `integration/r21` 시작점은 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. `f10a873`을 포함한다.
- `wt-r21`의 HEAD는 `9077bc51bd90f1e4e8e4d474680650bb76637d33`이다.
- 실제 하네스 서버와 RunStore에서 시드 42로 3주인 실행을 끝냈다. 감사 API는 검증 성공, 교차 연결 17개, 행 55개를 반환했다.

## 변경 전 1440×900

| 구역 | 관찰 |
| --- | --- |
| 제목과 체인 요약 | 제목이 작고 체인 검증, 교차 연결과 행 수가 한 줄에 붙어 있다. |
| 노드 루트 | 짧은 모노스페이스 값이 한 줄에 몰리고 복사 버튼이 없다. |
| 감사 표 | 기본 표가 화면을 먼저 채우고, 같은 기록을 보여 주는 필터 표는 그 아래에 있다. 필터 표의 글자는 13px, 섹션 간격은 12px이다. |
| 단계와 판정 | 단계와 순번을 훑기 어렵고 기본 표의 판정 값은 영문이다. 긴 사유는 접을 수 없다. |

## 화면 비교

| 화면과 레퍼런스 | 같은 점 | 감사 화면의 차이 |
| --- | --- | --- |
| 다크 · OMP `omp-tui-run.png` | 어두운 배경, 얇은 프레임, 모노스페이스 식별자와 줄 단위 기록을 쓴다. | 순번·단계·판정을 열로 맞추고 해시마다 복사 버튼을 둔다. |
| 다크 · Open WebUI `open-webui-chat-toolcall.png`, `open-webui-right-panel.png` | 왼쪽 탐색과 오른쪽 본문을 나누고, 밝기 차이와 테두리로 본문 구조를 드러낸다. | 감사 기록은 열 머리글이 고정된 표를 쓰고 행 상세와 교차 연결 이동을 제공한다. |
| 라이트 · OMP `readme-advisor-poster.png` | 기록과 코드에 모노스페이스를 쓰고 상세를 펼쳐 원래 값을 읽을 수 있다. | 밝은 감사 표에 노드 루트와 복사 버튼을 배치하며, 긴 동작과 사유는 셀에서 펼친다. |
| 라이트 · Assistant UI `assistant-ui-chatgpt-clone-light.png` | 밝은 바탕, 둥근 입력 요소와 큰 제목으로 본문을 구분한다. | 대화 입력 영역 대신 체인 검증 요약, 노드·판정 필터와 감사 표가 이어진다. |
| 변경 전 · `/plaza/#audit` | 감사 순번·단계·행 값과 노드별 루트 표기를 유지한다. | 필터 표를 감사 제목 아래로 옮겼다. 기본 표와 요약은 필터 표 렌더링 후 화면에서 숨긴다. |


- 1440×900 [다크](ux-refs/after/q817-audit-1440-dark.png) · [라이트](ux-refs/after/q817-audit-1440-light.png)
- 1440×810 [다크 대표](ux-refs/after/q817-audit-1440-dark-hero.png) · [라이트](ux-refs/after/q817-audit-1440-light-810.png)
- 390×844 [다크](ux-refs/after/q817-audit-390-dark.png) · [라이트](ux-refs/after/q817-audit-390-light.png)
- 1440×900 화면과 레퍼런스 나란히 보기 [다크](ux-refs/after/q817-audit-1440-dark-comparison.png) · [라이트](ux-refs/after/q817-audit-1440-light-comparison.png)

## 브라우저 실측

| 점검 | 다크 | 라이트 |
| --- | --- | --- |
| 감사 제목 · 표 본문 · 해시·루트 | 32px · 16px · 16px | 32px · 16px · 16px |
| 가장 낮은 감사 행 · 섹션 간격 | 57px · 24px | 57px · 24px |
| 표 본문과 해시의 대비 | 15.80:1 | 19.42:1 |
| 판정 배지 대비 · 허용 / 확인 대기 / 거부 | 7.56 / 8.26 / 5.67:1 | 5.08 / 4.87 / 5.36:1 |
| 필터 행 수 안내 대비 | 6.10:1 | 5.40:1 |
| 375·390·768·1024·1440 폭 | 본문 가로 넘침 0px | 본문 가로 넘침 0px |

좁은 화면은 감사 표 안에서 가로로 스크롤한다. 1440px 화면에서는 표의 모든 열이 들어간다. 기본 실행의 공개 해시 55개와 노드 루트 5개를 확인했고, 실제 클립보드에서 행 해시와 노드 루트 각각 하나를 대조했다.

## 기존 결함 재현

기준 시험에서 strict xfail 다섯 건을 확인했다. 재현에는 지정된 Python과 `-q -n 4 -rx`를 사용한다.

| 현상 | pytest 대상 |
| --- | --- |
| 루트 요약이 `sha256:`을 포함한 16자여서 접두사를 뗀 공개 표기값은 9자다. 화면은 기존 9자를 보여 주고 그대로 복사한다. | `web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16` 및 `web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots` |
| 19단계 공개 감사 행의 행위자가 `assistant-B` 대신 `gateway`로 기록된다. | `web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor` |
| `handle`에 문자열 또는 None 본문을 직접 넘기면 호출자에게 각각 AttributeError와 TypeError가 전달된다. | `web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained` 및 `web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained` |

## 검증 결과

pytest는 `/home/box/gate-venv-t/bin/python`과 `-q -n 4`로 실행했다.

| 실행 | 결과 |
| --- | --- |
| `python -m pytest web/harness` | 120건 통과, 기준 strict xfail 5건. LIVE-P598의 시드 42 두 실행에서 감사 응답 바이트와 노드 루트가 일치했다. |
| `python -m pytest web/harness/tests/test_audit_view_declutter.py` | LIVE-P664 1건 통과. 실제 Chromium에서 행·배지·접기·복사를 확인했다. |
| `python -m pytest deploy/tests/test_builder_plaza.py` | 9건 통과. 빌더의 광장 경계와 응답 계약을 확인했다. |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py` | 118건 통과. 문서 속성 참조와 시드 42로 두 번 실행한 M1의 노드별 루트와 행 수가 핀과 일치했다. |
| `python scripts/ui_spec_check.py` | 세 화면 규격 검사 통과. |
| `python scripts/ui_xss_lint.py` | 통과. 감사 HTML 렌더링은 기존 허용 구문을 사용한다. |
| `bash scripts/ci_gate.sh --only roots` | 공식 S1~S3 핀 3개 일치, M9 감사 루트 일치. |
| `bash scripts/ci_gate.sh --only pytest` | 1791건 통과, 1건 건너뜀, 35건 xfail. |
| `git diff dba74ed --check` | 통과. |

변이 검사는 불필요하다. 제품 코드 변경은 감사 화면의 JS와 CSS에 한정된다.

## 산출물 커밋

| 내용 | SHA |
| --- | --- |
| 기준 화면과 보고서 초안 | `1d96b908af37e385a3df095d3bc21e17dbed77e2` |
| 기본 표 정리, 해시 복사와 접기 | `09a02891fe29d410c459afa17dffd6e2c40f438d` |
| 모바일 배치와 단계 열 | `ad5bdf05bf8876c55d508de5ce54bb084220398c` |
| LIVE-P664 정의와 시험 | `3ec485e103573e807d05ec6671bd1cff35f05cdb` |
| 스크린샷과 레퍼런스 비교 | `47e591ce263205547322cc3b36a20cc1c0a86933` |
| 실측과 비교 보고서 | `7fb1850a7503a29f831e6a10ca1a4758f37170a2` |
