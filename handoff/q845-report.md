보안 감사 대상

| 변경 파일 | 감사자가 볼 지점 |
| --- | --- |
| `web/chat/live.py` | 같은 견적 호출의 결과와 감사 기록에 L1 공개 범위를 적용한다. 금액과 통화는 결과에서 읽고 받는 곳은 조회에 쓰인 S3 결제 계획에서 읽는다. |
| `web/chat/static/app.js`, `web/chat/static/harness-stream.js`, `web/chat/static/verdict.js` | 스트림 카드와 판정 카드가 같은 행의 `quote`를 표시한다. 값이 없으면 `확인 필요`를 표시한다. 결제 생성 요약의 인자, 판정 문구, DOM ID를 유지했다. |
| `web/chat/tests/test_harness_stream.py`, `security/properties.md` | LIVE-P691은 0원과 30,000원, 받는 곳, 결과가 없는 재호출, 기존 판정 및 사유를 검증한다. |
| `handoff/q845-report.md` | 기준 이력, 재현 명령, 검증 결과, 커밋을 기록한다. |

동결일은 2026-12-09다. 심사용 시연 v2 장면 15의 3:55.8에서 보고된 견적 카드 표시를 수정했다.

지정 명령으로 작업 사본 `/workspace/kakao-gateway/wt-q845`와 브랜치 `q845-chat-quote-card-amounts`를 만들었다. 작업 시작 시 `integration/r21` 최신은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`다. `git merge-base 66c7e54 ef76afb` 결과는 `66c7e54`의 전체 SHA다. 작업 사본 기준은 명시된 `integration/r21`로 잡았다. 따라서 `ef76afb`는 작업 사본의 조상 커밋에 없다.

## 재현

수정 전에는 빈 인자의 `gw_payment_quote` 호출에서 게이트웨이가 30,000 KRW를 반환했다. `LiveConversation`은 도구 결과를 모델에 전달했다. 채팅 화면의 견적 행에는 호출 인자만 전달되어 `display.py`와 `reasons.js`의 값 누락 처리에서 두 칸이 `확인 필요`가 됐다. `app.js`의 스트림 카드와 `verdict.js`의 판정 카드가 이 경로를 사용한다. `cards.css`는 결제 요약의 배치와 서식을 정한다.

다음은 수정 전 기준에서 실행한 재현이다. 외부 모델 응답에 고정 입력을 주고 실제 채팅 세션으로 견적을 조회한다.

```bash
PYTHONPATH=web/chat:web/chat/tests:gateway:sdk:. /home/box/gate-venv-t/bin/python - <<'PY'
from test_live_assistant import calls, say, ScriptedTransport, live
from display import payment_summary
import json

transport = ScriptedTransport([calls(("gw_payment_quote", {})), say("견적은 30,000원입니다.")])
conversation = live.LiveConversation(live.LiveConfig(enabled=True, model="synthetic"), transport)
reply = conversation.turn("결제 견적을 먼저 조회해줘.")
row, = reply["gateway"]
print(reply["text"], row["decision"], row["reason_code"])
print(json.loads(transport.requests[-1]["messages"][-1]["content"])["result"])
print(payment_summary(row.get("args")))
PY
```

모델 답변은 `견적은 30,000원입니다.`, 판정은 `allow/ok`, 도구 결과는 `{"amount": 30000, "currency": "KRW"}`, 카드 요약은 `{"amount": "확인 필요", "payee": "확인 필요"}`였다. 수정 뒤에는 같은 차례의 카드에 `30,000 KRW`와 `mock-merchant-01`이 표시됐다.

## 검증 결과

pytest는 `/home/box/gate-venv-t/bin/python -m pytest`로 실행했다. 서버 시험과 브라우저 스모크는 순서대로 실행했다.

| 실행 대상과 옵션 | 결과 |
| --- | --- |
| `web/chat/tests/test_harness_stream.py web/chat/tests/test_thread_cards.py web/chat/tests/test_verdict_card.py web/chat/tests/test_live_assistant.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 2` | 164개 통과. LIVE-P691, 기존 카드와 판정, 문서 속성 정의 및 참조, M1 18단계와 공식 S1~S3 q94 핀을 확인했다. |
| `mesh/tests/test_harness_integration.py sdk/tests/test_plaza_attach.py -q -n 1` | 24개 통과. 실제 SDK 꽂기와 `RunStore`, `handle`, 주인 확인 순서, 단계별 거부, 초기화를 확인했다. 기존 통합 시험에서 시드 42로 두 번 실행해 API 응답 바이트와 다섯 노드의 감사 루트가 같았다. |
| `deploy/tests/test_plaza_e2e.py -q -n 1` | 1개 통과. 실제 빌더에서 데모의 광장 HTML·JS·CSS·API, MCP 표면의 광장 404, 공식 시나리오의 루트를 확인했다. |
| 채팅 Chromium 스모크 | 실제 채팅 HTTP 서버에서 새 대화를 열고 고정 모델 응답으로 두 번 제출했다. 첫 카드의 `30,000 KRW`, `mock-merchant-01`과 말풍선의 `30,000원`을 확인했다. 새 공개 결과가 없는 재호출 카드의 두 값은 `확인 필요`였다. |
| 광장 Chromium 스모크 | 실제 화면에서 꽂기부터 감사까지 진행했다. 감사 API는 55행, 체인 검증은 `ok`, 교차 연결은 17개, 노드 루트는 5개였다. 기존 스모크의 DOM 집계는 110행이었다. 임시 검증은 통과 1개와 strict xfail 1개였다. |
| 작업 자원과 변이 검사 | `ps -eo pid,ppid,args \| grep mesh.node`로 자체 노드 종료를 확인했다. 자체 임시 디렉터리를 정리했다. 전체 게이트는 통합 담당이 실행한다. `gateway/gateway` 변경이 없어 변이 검사 대상이 없다. |

## 범위 밖 결함

광장 브라우저 스모크의 `run_flow`는 `#audit tbody tr td:first-child:not([colspan])`로 감사 행을 센다. 기본 표와 필터 표에 각각 55행이 있고 기본 표는 CSS로 숨겨진다. 선택자가 숨은 표까지 세어 110행을 반환한다.

```bash
PYTHONPATH=gateway:sdk:. /home/box/gate-venv-t/bin/python scripts/harness_browser_smoke.py
```

임시 브라우저 검증에서 `audit_rows == audit.summary.rows` 단언만 `xfail(strict=True, reason="브라우저 스모크가 숨겨진 기본 감사 표와 필터 감사 표의 행을 합산한다.")`로 표시했다. API 행 수와 체인 판정, 교차 연결 수, 노드 수는 정상 단언으로 확인했다. 광장 소스와 기존 시험 기대값을 유지했다.

## 커밋

- `84ecafc7` 보고서 초안
- `19ff8db1` 견적 결과와 받는 곳의 카드 연결
- `dd7e3688` LIVE-P691과 시험 노드
- `c4f14e9e` 결과가 없는 견적의 표시
- `9c2dc6f7` 게이트웨이 재생 판정에 맞춘 시험
- `9d231fcc` 브라우저 전역을 반영한 시험 환경
