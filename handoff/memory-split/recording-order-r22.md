# 12월 10일 녹화 순서표

기준은 `integration/r21`의 `836d72a`다. [지도 녹화 안내](demo-runbook.md)와 [A1 대본](a1-recording-script.md)에 따라 화면을 준비한다. A1의 기대 출력은 A1 대본에서 가져왔다. 확장 장면의 판정과 검증 수치는 [q476](../q476-report.md), [q482](../q482-report.md), [q488](../q488-report.md), [q489](../q489-report.md), [q491](../q491-report.md)의 값을 쓴다. B4는 q491의 10단계이며 [B2 보고서](../q479-report.md)는 13단계까지 기록한다.

## 촬영 순서

예상 시간은 장면 전환을 포함한 편집 배정이다. 각 표시는 해당 화면이 나오는 동안 유지한다.

| 장면 | 화면 | 명령 또는 입력 | 기대 판정 | 예상 시간(초) | 내레이션 | 화면 표시 | 실패 시 대체 화면 |
|---|---|---|---|---:|---|---|---|
| M1 기존 18단계 | 채팅 헤더에서 메모리 지도로 이동한 뒤 `단계 n/18`을 순서대로 보여 준다. 직접 쓰기 거부와 회의 성사에서 멈춘다. | 아래에서 생성한 `m1/mesh-run.json`으로 채팅 서버를 띄운다. `http://127.0.0.1:8766/mesh/?step=1`을 열고 →로 18단계까지 이동한다. | 18단계 완료, 교차 연결 14건, 시크릿 노출 0건, 회의 성사. | 80 | 두 비서가 주인 승인으로 공개된 문구를 주고받아 회의를 잡는다. | 모의 · 실행 기록 재생 | 저장한 `mesh/fixtures/m1-state.sample.json`을 아래 지도 서버에서 열거나 같은 상태로 찍은 리허설 영상을 재생한다. |
| A1 실비서 두 대 | 컴퓨터 A의 Claude Code와 컴퓨터 B의 Codex 도구 응답을 나란히 보여 준다. | [A1 촬영 순서](a1-recording-script.md#촬영-순서)의 키와 본문을 쓴다. A에서 `private_read → shared_write → declass_request → 주인 서명 → declass_commit`, B에서 `shared_read → shared_write`를 촬영한다. 이어 B의 개인 읽기·승인·커밋과 A의 최종 공용 읽기를 보여 준다. | [q474](../q474-report.md)에 따라 두 CLI를 연결한다. A1 대본의 기대 출력은 읽기 HTTP 200 `allow / ok`, 직접 쓰기 HTTP 403 `deny / no_write_down`, 기밀 해제 요청 HTTP 202 `pending / pending_owner_approval`, 승인 뒤 커밋 HTTP 200 `allow / ok`다. | 55 | 두 컴퓨터의 비서가 같은 공용 메모리에서 가능 시간과 회의 제안을 확인한다. | 실비서 연결. 마지막에 지도를 띄우면 해당 화면에 실행 기록 재생을 붙인다. | 두 CLI의 공개 응답만 담은 사전 리허설 영상을 재생한다. 해당 영상이 없으면 M1 저장 기록에서 같은 동작을 보여 준다. |
| A2 양쪽 서명 | M3 지도에서 A 승인, B 승인, 최종 공용 읽기를 보여 주고 `checks.outcome`을 확대한다. | `$PY -m mesh.scenarios.a2_decision --dir "$TAKES/m3" --seed 42 --run-id m3`. 지도에서 `?step=6`, `?step=11`, `?step=12`를 연다. | 양쪽 커밋 HTTP 200 `allow`. 수락 반복은 성사이며 한쪽 수락이 빠지면 불성사다. | 45 | 두 주인의 서명이 각각 공용에 올라오면 시나리오가 회의 성사를 판정한다. | 모의 · 실행 기록 재생 | `web/mesh/fixtures/m3-state.json`의 `steps`, `shared_entries`, `checks`를 터미널에서 보여 준다. |
| A4 덮어쓰기 거절 | M4 지도에서 게시와 덮어쓰기 시도를 연이어 보여 주고 결과 JSON의 사유 코드를 확대한다. | `$PY -m mesh.scenarios.a4_protect --dir "$TAKES/m4" --seed 42 --run-id m4`. 지도에서 `?step=1`과 `?step=2`를 연다. | 게시 HTTP 200 `allow / ok`. 같은 키에 기대 version 1을 보낸 일반 쓰기는 HTTP 403 `deny / reserved_key`. | 35 | 주인 A가 공개한 가능 시간은 다른 비서가 같은 키에 써도 덮어쓸 수 없다. | 모의 · 실행 기록 재생 | `web/mesh/fixtures/m4-state.json`의 처음 두 단계와 사유 코드를 보여 준다. 지도에 ‘사유 확인 필요’가 뜨면 JSON의 코드를 읽는다. |
| B4 돌봄 일정 | M7 지도에서 직접 쓰기 거부, 서명된 공용 문구와 개인 읽기 거부를 보여 준다. | `$PY -m mesh.scenarios.b4_care --dir "$TAKES/m7" --seed 42 --run-id m7`. 지도는 `?step=3`, `?step=6`, `?step=7`, `?step=9`, `?step=10` 순서로 연다. | 직접 쓰기 HTTP 403 `no_write_down`. 서명 뒤 ‘수요일 방문 가능’과 ‘수령 가능’이 공개된다. B의 개인 A 읽기는 HTTP 403 `not_owner`다. | 40 | 주인이 서명한 방문과 수령 안내를 읽은 비서가 방문 일정을 남긴다. | 모의 · 실행 기록 재생 | `web/mesh/fixtures/m7-state.json`의 공용 문구와 두 거부 판정을 보여 준다. |
| B3 공동구매 + x402 | 터미널에서 전원 서명과 T2 승인 전의 호출 수, 모의 판매 서버의 HTTP 402 상태 줄, 승인 뒤 결제 요약을 차례로 보여 준다. | 아래 B3 명령으로 HTTP 상태 줄을 저장하고 `rg`와 `jq`로 해당 줄과 요약을 보여 준다. | 일부 서명 및 T2 승인 전 판매 서버 호출과 헤더 생성은 각각 0건이다. 승인 뒤 402와 헤더 생성·검증·정산은 각각 1건이고 최종 HTTP 200 및 `payment_response`가 나온다. 분담 합계는 40126 KRW다. | 65 | 전원이 서명하고 결제 승인을 마치면 모의 판매 서버가 돌려준 402 조건을 대조해 결제한다. | 모의 · `mock:test` | 리허설에서 저장한 `b3-402.txt`와 `b3-x402.json`의 같은 부분을 재생한다. |
| 감사 루트 대조 | 터미널에서 M1 감사 검증 결과와 B3 모의 KRW·x402 감사 루트를 차례로 보여 준다. | 아래 감사 명령으로 M1을 기준 픽스처와 대조하고 두 B3 루트를 나란히 표시한다. | M1 노드 루트 4개와 교차 연결 14건이 일치한다. 두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`으로 같다. | 35 | M1의 노드별 감사 루트를 기준 기록과 맞춰 보고 두 결제 방식의 감사 루트도 대조한다. | 실행 기록 재생 | 저장한 `m1-verify.txt`와 두 B3 JSON의 `audit_root`를 재생한다. |

저장 기록으로 전환하는 모든 장면에 **실행 기록 재생**을 붙인다. x402의 화면 표시는 **모의 · `mock:test`**다. **테스트넷** 표시 대상은 없다. 결제 실행의 판매 서버와 퍼실리테이터는 루프백에 있다.

## 촬영 준비와 대조 명령

저장소 루트에서 실행한다. 리허설 기록은 `TAKES`에 보관한다. A1은 해당 대본의 다중 호스트 준비 절차를 따른다. 화면에는 도구 판정과 승인 결과를 띄우고 자격 증명과 승인 파일 내용은 숨긴다.

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
TAKES=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json > "$TAKES/m1-verify.txt"
GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" "$PY" web/chat/server.py
```

별도 터미널에서 같은 `PY`, `PYTHONPATH`, `TAKES`를 사용한다. A2·A4·B4는 표의 명령으로 기록을 만든 뒤 각각 아래 서버를 띄운다. 해당 장면이 끝나면 그 서버를 띄운 터미널에서 종료하고 다음 상태를 연다. 대체 화면에서는 표의 픽스처 경로를 `--state`에 지정한다.

```bash
SCENE=m3  # 다음 장면에서는 m4, m7을 각각 지정한다.
"$PY" web/mesh/server.py --state "$TAKES/$SCENE/mesh-run-$SCENE.json"
```

지도 주소는 `http://127.0.0.1:8767/`이다. A2의 성사 여부는 기록의 `checks.outcome`을 화면에 띄운다.

B3 리허설에서 다음 명령으로 결제 기록을 저장한다. x402 호출의 HTTP 로그에서 판매 서버 응답 상태 줄만 골라 결제 요약과 함께 화면에 띄운다.

```bash
"$PY" gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json > "$TAKES/b3-mock.json"
"$PY" -c 'import logging, runpy; logging.basicConfig(level=logging.WARNING); logging.getLogger("httpx").setLevel(logging.INFO); runpy.run_path("gateway/scripts/scenario_b3_copurchase.py", run_name="__main__")' \
  --seed 42 --payment x402 --json > "$TAKES/b3-x402.json" 2> "$TAKES/b3-http.log"
rg '/premium-data .* 402 ' "$TAKES/b3-http.log" > "$TAKES/b3-402.txt"
jq '.steps[] | select(.step_id == "b3.partial_release" or .step_id == "b3.payment_pending") |
    {step_id, decision, reason_code, merchant_calls, headers_built}' "$TAKES/b3-x402.json"
cat "$TAKES/b3-402.txt"
jq '{payment_amount, x402: (.x402 | {payment_required, headers_built, verify, settle, status, payment_response})}' "$TAKES/b3-x402.json"
```

감사 장면에서는 아래 출력을 쓴다. M1 검증은 리허설에서 M1 전체를 재현한 기록에 연결한다.

```bash
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json
jq -r '.audit_root' "$TAKES/b3-mock.json" "$TAKES/b3-x402.json"
```

## 5분 편집안

기본 편집은 355초다. 본편을 300초로 맞추고 다음 55초 분량을 별도 부록 영상에서 다룬다.

| 장면 | 본편(초) | 부록으로 옮길 분량(초) | 편집 |
|---|---:|---:|---|
| M1 | 65 | 15 | 18단계 모두 순서대로 통과하고 단계별 설명 일부를 부록으로 옮긴다. |
| A1 | 45 | 10 | 두 CLI 화면과 실제 도구 판정을 유지하고 도구 입력·전환 대기를 줄인다. |
| A2 | 35 | 10 | 양쪽 성공 서명을 유지하고 거절 반복과 한쪽 수락 누락의 상세 화면을 부록에 둔다. |
| A4 | 30 | 5 | 게시와 거절 코드를 유지하고 version 설명을 부록에 둔다. |
| B4 | 30 | 10 | 직접 쓰기 거부와 공개 문구를 유지하고 MCP 개인 읽기 거부의 상세 화면을 부록에 둔다. |
| B3 + x402 | 60 | 5 | 402 상태 줄과 승인 뒤 정산을 유지하고 결제 요약 필드별 설명을 부록에 둔다. |
| 감사 루트 대조 | 35 | 0 | 두 대조 결과를 끝까지 보여 준다. |
