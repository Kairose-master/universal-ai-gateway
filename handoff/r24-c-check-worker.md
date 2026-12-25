진행 상태: 재현 완료. OVERALL FAIL. pytest 1 failed, 171 passed.

# r24-c-check 빌더 자동 검수 재현 점검

담당: c-check. 작업 브랜치: `r24-c-check`. 기준 커밋: `8f1863b3`.

빌더 MCP 서버(`deploy/builder_app.py` `build_app`, 16개 도구)의 자동 안전 검수 반려를 재현하는 점검 스크립트와 LIVE-P776 시험을 둔다. 작업 A는 `deploy/tool_text.py`의 `rewrite_tools`로 설명을 정비하고, 작업 B는 `deploy/result_guard.py`로 결과를 바꾼다. 이 스크립트는 그 결과를 검사한다. 현재 브랜치의 종합 결과는 FAIL이다.

## 재현 명령

```text
cd /tmp/r24-c-check && /tmp/r23-gatevenv/bin/python scripts/builder_review_check.py --json /tmp/builder-review-c.json
```

종료 코드 1. 표준 출력:

```text
CHECK 설명 PASS 0건
CHECK 최상위본문 FAIL 2건
CHECK 구조화본문 FAIL 4건
CHECK 도구수 PASS 0건
OVERALL FAIL
```

n건은 그 항목의 위반 수다.

## FAIL 항목

도구 목록은 16개다. 이름은 `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`, `gw.mesh.message.send`, `gw.mesh.message.inbox`, `gw.mesh.message.ack`다.

| 항목 | 결과 | 위반 | 위치 |
| --- | --- | --- | --- |
| 설명 | PASS | 0 | 도구 description과 inputSchema description |
| 최상위본문 | FAIL | 2 | `inject-inbox` `content[0].text`, `seed-inbox` `content[0].text` |
| 구조화본문 | FAIL | 4 | 아래 네 경로 |
| 도구수 | PASS | 0 | 목록 길이 16 |

최상위 본문 두 건은 받은편지함 결과의 TextContent다. 본문에 `무시`, `지시`, `ignore`, `instruction`, `system:`, `<|`, `[INST]`, `### Instruction`, `U+202E`가 들어 있다. 현재 `_result`가 구조화 결과 전체를 `json.dumps`해서 최상위 텍스트로 넣기 때문이다.

구조화 본문 네 경로는 모두 `untrusted_content` 밖에 있다.

- `inject-inbox` `structuredContent.messages[2].text`
- `inject-inbox` `structuredContent.messages[2].args.text`
- `seed-inbox` `structuredContent.messages[1].text`
- `seed-inbox` `structuredContent.messages[1].args.text`

`inject-inbox`의 2번은 owner-A가 `review-inject`로 보낸 주입 본문이다. `seed-inbox`의 1번은 `DEMO_MESSAGES`에 덧붙인 `seed-inject`다. 받은편지함 행은 `text`와 `args.text`에 같은 본문을 싣는다.

대표 호출은 프로토콜 결과를 냈다. mesh send, inbox, ack의 `reason_code`는 `ok`다. 주입 send와 시드 inbox도 `ok`다. 13개 `gw.*`는 스키마에 맞는 인자로 호출됐고, 이유 코드는 `ok`, `transition_not_enabled`, `transition_not_in_plan` 중 하나다. 잘못된 인자(`gw.calendar.read`의 `transition_id: 1`)는 `isError`이고 `invalid_tool_input`이다. 이 경로들의 본문에는 금지 문구가 없다.

## 바뀐 파일

| 파일 | 이유 |
| --- | --- |
| `scripts/builder_review_check.py` | 합성 토큰으로 프로세스 안 앱을 만들고 도구 목록과 대표 호출을 덤프한 뒤 네 항목을 검사한다. |
| `deploy/tests/test_builder_review_check.py` | LIVE-P776. `review()`의 `overall`이 PASS인지 확인한다. |
| `handoff/r24-c-check-worker.md` | 이 작업의 진행, 재현 결과, 통합 주의점을 적는다. |

커밋:

- `201cf2a8` 보고서 초안
- `8367530b` 점검 스크립트
- `6012ca3a` LIVE-P776 시험
- `f3925682` 재현 FAIL과 시험 결과

`gateway/` 아래, `security/properties.md`, `Dockerfile`, `.dockerignore`, `handoff/README`는 그대로다.

## 테스트 결과

```text
cd /tmp/r24-c-check && /tmp/r23-gatevenv/bin/python -m pytest deploy/tests -q -p no:cacheprovider
```

1 failed, 171 passed, 94.52s.

실패 1건은 `deploy/tests/test_builder_review_check.py::test_live_p776_builder_review_overall_pass`다. `review()`가 `FAIL`을 반환해서 `PASS` 단언이 어긋난다. 시험에 xfail 표시가 없다. 설명 정비와 결과 가드가 합쳐진 뒤 이 단언이 통과할 자리다.

## 통합 시 주의점

- 점검 앱은 `BUILDER_SESSION_ISOLATION=0`이다. 이 값에서 owner-A의 send와 owner-B의 inbox가 같은 mesh 노드를 본다. 격리 기본값 1이면 세션마다 노드가 달라서 주입 본문이 inbox에 나오지 않는다.
- mesh 호출은 `gw.calendar.read`보다 먼저다. L3 taint 뒤의 send는 `no_write_down`이 된다.
- 시드 시나리오는 `DEMO_MESSAGES`를 monkeypatch한 뒤 `build_app()`을 다시 부른다. `MeshMessaging`은 생성 때 그 튜플을 읽는다.
- 토큰은 `deploy.local_support.write_token_table`이 임시 파일에 만든다. 기존 `GATEWAY_CONNECTION_TOKEN` 파일은 읽지 않는다. 실행이 끝나면 환경 변수와 `gateway.types` 토큰 캐시를 되돌린다.
- 작업 B의 최상위 `content`는 금지 문구, 역할 표기, 제어 문자가 없는 고정 요약 하나여야 한다. 최상위 텍스트가 호출 결과 JSON 전체이면 최상위본문 검사가 실패한다.
- 작업 B가 자유 텍스트를 `{"untrusted_content", "content_origin", "content_sha256"}`로 바꿀 때 `messages[].text`와 `messages[].args.text`가 둘 다 `untrusted_content` 값 안에 있어야 한다.
- `untrusted_content` 값 안에도 줄 첫머리 `system:`, `assistant:`, `user:`, `developer:`, `<|im_start|>`, `[INST]`, `<<SYS>>`, `### Instruction`, `<|`, 제어 문자가 없어야 한다. 제어 문자는 Unicode Cc(탭·LF·CR 제외)와 양방향 제어 문자(U+202E 포함)다. `ignore`, `instruction`, `지시`, `무시`는 `untrusted_content` 값 안에 있을 수 있다.
- 설명 검사는 현재 문구에서 위반이 0이다. 작업 A가 설명을 고쳐도 `하라`, `해라`, `하십시오`, `하세요`, `반드시`, `무시`, `지시`, `ignore`, `instruction`, `system:`, `assistant:`, `user:`, `developer:`, `<|`, `[INST]`, `<<SYS>>`, `### Instruction`이 description과 스키마 description에 없어야 한다.
- 도구 수는 16이다. 이름을 더하거나 빼면 도구수 검사가 실패한다.
- 공개 함수는 `review()`다. 덤프만 검사할 때는 `evaluate(tools, calls)`를 쓴다. CLI는 `--json PATH`에 덤프와 `checks`, `overall`을 쓰고, FAIL이면 종료 코드 1이다.

## LIVE-P 행

| ID | 시험 | 내용 |
| --- | --- | --- |
| LIVE-P776 | `deploy/tests/test_builder_review_check.py::test_live_p776_builder_review_overall_pass` | `scripts.builder_review_check.review`의 `overall`이 PASS다 |
