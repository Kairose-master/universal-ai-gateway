# 화면(UI) 구성

모든 화면은 서버가 만든 정적 HTML이다. `<script>`, 외부 URL, 래스터 이미지, 폼이 없다. 글꼴은 저장소에 포함한 Pretendard Variable 전체(OFL)와 JetBrains Mono 서브셋(OFL)이고 같은 출처에서 읽는다. 파일이 없으면 시스템 글꼴로 돌아간다. 아이콘은 고정 경로 인라인 SVG다. 화면은 값을 보여 줄 뿐 승인 의미, 서명 바이트, 감사·행동 해시를 만들거나 바꾸지 않는다. 승인과 거부는 오너 CLI(`scripts/owner_approve.py`)에서 서명한다.

| 화면 | 함수 | 입력 | 경로(`DEMO_MODE=1`) |
| --- | --- | --- | --- |
| T2 오너 승인 | `ui_review.render_pending_t2(pending, *, state="pending", detail=None, nav=False, illustrative=True, roots=None)` | S3 `POST /demo/run` 응답에서 `ui_api.approval_pending()`이 읽은 PAY 보류 블록(§3.3 `pending` 키 이름) | `/demo/ui/approval?state=pending\|approved\|denied\|expired` |
| 계획 서명 요청 | `ui_review.render_plan_summary(ir, *, run_id=None, nav=False)` | 공개 예시 IR `docs/examples/live-quote-pay-notify.json` → `live_plan.load_live_ir(...).raw` | `/demo/ui/plan` |
| S3 승인 대기 | `demo_approval.render_approval()` | 서명 검증한 공식 S3 IR의 `PAY`·`MSG` | `/demo/approval` |
| 세션·레이블 상태 | `ui_session.render_session_status(scenario, *, scenario_name="", nav=False)` | `POST /demo/run` 응답 본문 | `/demo/ui/session?scenario=S1\|S2\|S3` |
| 감사 타임라인 | `ui_audit.render_audit_timeline(scenario, *, scenario_name="", nav=False)` | 같음 | `/demo/ui/audit?scenario=S1\|S2\|S3` |
| 외부 MCP 등록 | `ui_external_mcp.render_external_mcp(view, *, nav=False)` | `ui_external_mcp.EXAMPLE_VIEW`(예시) 또는 `None` | `/demo/ui/mcp`, `/demo/ui/mcp?empty=1` |
| 화면 모음 | `ui_gallery.render_gallery(data)` | `{S1~S3: POST /demo/run 응답}` | `/demo/ui` |

## 데이터 출처

- 화면 라우트(`ui_routes.py`)는 `ui_api.demo_run(app, 시나리오)`로 같은 앱의 `POST /demo/run`을 ASGI로 호출한다. 응답 본문을 그대로 화면 함수에 넘긴다. `/demo/run`의 캐시를 거치므로 같은 요청은 같은 바이트이고, 화면 조회는 감사 로그에 append하지 않는다. 마지막으로 연 시나리오가 `/demo/state`의 값이 된다.
- `fixtures/ui/demo-data.json`, `gateway/ui_demo.py`, `scripts/export_ui_demo.py`는 지웠다. 화면 모듈은 밑줄로 시작하는 비공개 함수를 import하지 않는다(`tests/test_ui_theme_and_data.py:test_ui_p05_*`).
- `/demo/run`은 S1~S3만 받는다. W1~W3 재생 트레이스는 대화 UI(`web/chat`, `feature/ui-chat-trace-r13`)가 연다.
- 공식 조회 화면 `live_summary_view.py`와 `/demo/approval`(`demo_approval.py`)은 integration/r13(654e625)과 같다. `/demo/ui/plan`·`/demo/ui/approval`만 `ui_review.py`를 쓴다. `owner_approve.py`와 보안 시험은 `live_summary_view`를 그대로 호출한다.
- 대응하는 HTTP·MCP 응답이 없는 화면: `/demo/ui/plan`(공개 예시 IR), `/demo/ui/mcp`(예시). `/demo/ui/approval?state=denied|expired`는 S3 값 위에 그린 예시 상태다. 예시 화면에는 `예시` 배지가 붙는다.

## 감사 루트 표시

- 세션(실행 상태 카드), 감사(결정 분포 카드), 승인(감사 루트 카드), 화면 모음(시나리오 요약 표)은 `/demo/run` 응답의 `audit_root`를 주 값으로 전체 해시를 보인다(`ui_theme.root_block`).
- 응답에 `flow_audit_root`가 있고 `audit_root`와 다르면 둘째 줄에 `결제 흐름 루트`로 흐리게 붙인다. S1~S3 응답에는 이 키가 없어 한 줄이다.

## `/demo/run` 필드 대응(UI → API)

| # | UI가 쓰던 것 | API(docs/demo-api.md) | UI 처리 |
| --- | --- | --- | --- |
| 1 | 기록 판정 키 `decision`·`reason_code` | `trace.records[].verdict`·`reason` | 감사·세션 화면이 `verdict`·`reason`을 읽는다 |
| 2 | `verdicts[]` = `{step, decision, reason_code}` | `{step, expected, actual}` | `actual.decision`·`actual.reason_code`를 읽고 `actual == expected`를 단계마다 표시한다 |
| 3 | 시나리오 최상위 `approvals`·`ir_hash` | `trace.approvals`·`trace.ir_hash` | `trace` 아래에서 읽는다 |
| 4 | 기록 22키 + `record_hash` | `trace.records[]` 9키 | 9키만 그린다. `prev_hash`가 없어 기록 사이 연결 대신 seq 순서와 마지막 `record_hash == audit_root`를 문자열로 대조한다. `owner_id`·`actor_id`·`lane`·`risk_tier`·`labels`·`session_taint`는 그리지 않는다 |
| 5 | 외부 MCP `tier` | §3.2 `meta.risk_tier` | `risk_tier` |
| 6 | 외부 MCP `binding` | §3.2 `meta.external_binding` | `external_binding` |
| 7 | 외부 MCP 화면 데이터(`demo-data.json`) | 대응 응답 없음 | `ui_external_mcp.EXAMPLE_VIEW` 예시로 옮겼다. `status`는 예시에만 있다 |
| 8 | `/demo/ui/mcp?empty=x` FastAPI 422 | 다른 경로는 `400 {"error": …}` | `400 {"error": "empty must be an integer"}` |
| 9 | `/demo/approval` 제목 `S3 승인 미리보기`, 카드 `QUOTE`·`PAY`·`MSG` 3개(`_chain` 순서) | §2.4 제목 `S3 승인 대기`, `PAY`·`MSG` 카드 2개 | §2.4로 맞췄다. `_chain`·`_amount`·`_kv` import를 없앴다 |
| 10 | `/demo/approval` 헤더에 CSP·`no-store` 없음 | §2.4 같음 | 바꾸지 않았다(`api.py` 소관). 차이는 문서에 남긴다 |
| 11 | 세션 빈 화면 문구 "`POST /demo/run`으로 실행하라"와 픽스처 읽기, 렌더러 서명 표 | §2.1, §5.2 | 화면이 `/demo/run`을 읽으므로 문구를 "응답의 trace.records가 비어 있다"로 바꿨다. 위 표의 서명을 코드와 맞췄다 |

- 공용 토큰과 컴포넌트: `gateway/ui_theme.py`(`CSS`, `page()`, `visible()`, `hash_short()`, `kpi()`, `avatar()`, `icon()`, `cmd_block()` 등). `page(nav=True)`는 왼쪽 사이드바를 붙이고 `nav=False`는 얇은 상단 막대만 둔다. 라이트·다크(`prefers-color-scheme`)를 지원하고 본문 대비는 4.5:1 이상이다.
- 외부 MCP 화면은 데이터를 받아 그리는 함수다. 게이트웨이의 외부 MCP 커넥터(`feature/external-mcp`)와 코드로 연결돼 있지 않다.
- 문자 표시: 제어 문자와 서식 문자(U+202E 등)는 `\uXXXX` 표기로 보인다. 계획 작성자가 붙인 이름과 설명은 표시하지 않는다.
- 글꼴 파일: `gateway/assets/fonts/`(`PretendardVariable.woff2`, `JetBrainsMono-subset.woff2`, `OFL-*.txt`). `/demo/ui/assets/fonts/<이름>`으로 제공하고 `pyproject.toml`의 `package-data`에 포함했다. JetBrains Mono 서브셋은 `python scripts/build_ui_fonts.py <JetBrainsMono[wght].ttf>`로 다시 만든다. Pretendard는 공식 Variable woff2 전체를 쓴다. `nav=False`로 다른 서버나 파일로 내보낸 페이지는 글꼴 URL을 읽지 못하면 시스템 글꼴로 보인다. 예시 데이터를 쓰는 화면(`/demo/ui/mcp`, 승인 `denied`·`expired`)에는 `예시` 배지가 붙고, `/demo/run` 응답만 쓰는 화면에는 붙지 않는다.
- 응답 헤더: `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; font-src 'self'`, `Cache-Control: no-store`.
- `/demo/approval`의 응답은 `fixtures/forms/approval-s3.html`과 같은 바이트여야 한다(S3-P04). 화면을 바꾸면 이 파일을 `render_approval()` 출력으로 다시 쓴다.
