# 녹화 상황판

저장소 루트에서 실행한다. 아래 예는 메시 지도 M2 기록, B3 결제 실행 결과, 채팅 W2 재생 기록을 한 화면에 띄운다.

```bash
PY=/home/box/gate-venv-t/bin/python
STATE_DIR=$(mktemp -d)
"$PY" gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --json > "$STATE_DIR/b3.json"
"$PY" web/status/server.py \
  --mesh web/mesh/fixtures/m2-state.json \
  --x402 "$STATE_DIR/b3.json" \
  --chat demo/traces/w2.json
```

브라우저에서 `http://127.0.0.1:8769/`를 연다. 파일이 갱신되면 화면의 **새로고침**을 누른다. `/theme.js`는 localStorage 키 `kg-theme`로 `html`의 `data-theme`를 둔다. 광장 링크는 `/plaza/`, 감사 링크는 `/plaza/#audit`이다. 서버는 각 요청에서 파일을 다시 읽는다. 서버를 시작한 터미널에서 Ctrl+C로 종료한다.

| 옵션 | 입력과 표시 |
| --- | --- |
| `--mesh` | 지도 `/api/state` 또는 `/api/live-state`에서 저장한 JSON이다. `nodes[].id`를 세고 선택 항목 `stale_nodes[].node`에 포함된 노드는 응답 중 집계에서 뺀다. 정적 기록에 오래된 노드 목록이 생략되면 기록된 노드 수를 사용한다. |
| `--x402` | 녹화용 B3 결과 JSON이다. `x402.transactions`가 있으면 거래별 `id`, 음이 아닌 정수 `amount`, `unit`, `stages`를 읽는다. `stages.retry.code`가 정수 2xx인 거래의 금액을 단위별로 합산한다. 목록을 생략하면 `x402.status`와 `payment_amount`를 KRW 거래 한 건으로 요약한다. 지정 가능한 네트워크는 `mock:test`와 `eip155:84532`다. 네트워크 생략 시 `mock:test`를 적용한다. |
| `--chat` | 채팅 `/api/sessions/<시나리오>` 응답 또는 W1~W3 재생 JSON이다. `scenario`와 음이 아닌 정수 `run.steps_auto`, `run.steps_held`를 읽는다. |

세 입력은 UTF-8 JSON이다. 파일을 읽을 수 없거나 요약에 사용하는 필드의 형식이 틀리면 해당 칸에 원인과 조치가 나온다. `/api/board`는 세 칸을 `mesh`, `x402`, `chat`으로 반환한다. 각 칸은 `ok`와 요약 필드 또는 `reason`, `action`을 담는다. 입력 오류가 있어도 다른 칸과 두 경로의 HTTP 200 응답을 유지한다.

`--port`로 포트를 바꾼다. 0을 넘기면 운영체제가 빈 포트를 배정하며 시작 메시지에 주소가 나온다. 서버는 IPv4 루프백에 바인드한다. Host는 `localhost`와 `127.0.0.1`을 허용하며 포트 접미사를 붙일 수 있다. 허용되지 않은 Host는 400이며 GET 이외 메서드는 허용 Host에서 501이다.

위 실행 명령에 `--check`를 추가하면 빈 루프백 포트에서 `/`와 `/api/board`를 호출한다. 각 경로를 `GET 경로 상태코드 본문바이트수` 한 줄로 출력한다. 두 응답이 200이면 0, 그 외에는 1로 종료한다. 칸의 상태는 화면이나 `/api/board`의 `ok`로 확인한다.
