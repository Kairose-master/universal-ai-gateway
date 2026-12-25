# 빌더 로컬 MCP 스모크와 릴리즈 호출 모사

저장소 루트에서 게이트웨이 의존성이 설치된 Python으로 실행한다. 스모크는 루프백 빈 포트에 S1 빌더 MCP를 띄우고 임시 합성 토큰을 사용한다. MCP SDK가 초기화, 도구 목록 읽기와 주인 A의 합성 일정 읽기를 수행한다. 초기화 알림과 세션 정리는 SDK가 처리한다.

```bash
python scripts/builder_mcp_smoke.py
python scripts/builder_mcp_smoke.py --alias --json
python scripts/builder_mcp_smoke.py --help
```

표와 JSON은 세 단계의 실제 HTTP 상태와 확인 값을 담는다. 별칭을 켜면 도구 이름의 점이 밑줄로 바뀐다. 종료 코드는 통과 0, 점검 실패 1, 옵션 오류 2다. 임시 MCP 프로세스와 로컬 저장소는 실행 종료 시 정리된다.

## 릴리즈 호출 모사

첫 번째 터미널에서 합성 API 키를 입력하고 실행한다. 키가 비어 있으면 모든 릴리즈 호출의 인증이 실패한다. 기본 실행은 임시 S1 MCP를 함께 띄운다.

```bash
read -rs MIMIC_API_KEY
export MIMIC_API_KEY
python scripts/builder_run_mimic.py --port 8766
```

두 번째 터미널에 같은 합성 키를 입력하고 표준 HTTP 클라이언트로 호출한다.

```bash
read -rs MIMIC_API_KEY
export MIMIC_API_KEY
python - <<'PY'
import http.client
import json
import os

for keyword in ("일정", "문서", "결제", "발신", "감사"):
    connection = http.client.HTTPConnection("127.0.0.1", 8766, timeout=10)
    try:
        body = json.dumps({"input_value": keyword + " 확인", "input_type": "chat", "output_type": "chat"})
        connection.request("POST", "/agent/v1/run", body, {
            "Content-Type": "application/json", "x-api-key": os.environ["MIMIC_API_KEY"],
        })
        response = connection.getresponse()
        print(response.status, response.read().decode("utf-8"))
    finally:
        connection.close()
PY
```

기동 중인 합성 S1 MCP를 재사용하려면 해당 서버의 Bearer 토큰을 `MIMIC_MCP_TOKEN`에 넣고 `--mcp-url http://127.0.0.1:8765/mcp`를 지정한다. API 키는 모사 서버에서만 검증한다. MCP 신원은 Bearer 토큰으로 검증한다. 요청 본문은 루프백 MCP에 전달할 도구를 고르는 데 쓴다.

여러 키워드가 있으면 감사, 발신, 결제, 문서, 일정 순서로 첫 일치를 고른다. 채팅 형식 필드는 생략 시 `chat`을 쓴다. 키워드가 없거나 필드 값이 잘못되면 400을 돌려준다. 본문 한도는 1,000,000바이트다.

| 키워드 | 도구 | 고정 S1에서 확인하는 값 |
| --- | --- | --- |
| 일정 | `gw.calendar.read` | 주인 A의 합성 일정 읽기 판정 |
| 문서 | `gw.memory.read` | 문서 읽기 전이의 게이트웨이 판정 |
| 결제 | `gw.payment.quote` | 모의 견적 전이의 게이트웨이 판정 |
| 발신 | `gw.message.send` | 고정 모의 수신처에 대한 게이트웨이 판정 |
| 감사 | `gw.calendar.read` | 읽기 판정과 해당 호출의 감사 도구 식별자 |

S1에서 문서·견적·발신 전이는 계획에 없으므로 HTTP 200의 채팅 본문에 게이트웨이 거부 사유가 담긴다. 승인을 제출하는 인자는 전달하지 않는다. 감사 요청은 현재 MCP 표면의 일정 읽기 감사 필드를 사용한다. 채팅 텍스트에는 판정, 사유와 도구 식별자만 담긴다. 결과는 `outputs[0].outputs[0].results.message.text`에서 읽는다. MCP 통신 또는 구조화 도구 응답이 실패하면 500과 한국어 한 문장을 반환한다.

첫 번째 터미널에서 Ctrl-C로 서버를 종료한다. 재현 결과와 검증 명령은 [q773 보고서](q773-report.md)에 있다.
