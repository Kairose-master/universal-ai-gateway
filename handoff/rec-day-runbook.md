# 녹화 당일 런북

저장소 루트에서 실행한다. 동결일은 2026-12-09이고 촬영일은 2026-12-10이다. `PY`는 `/home/box/gate-venv-t/bin/python`이고 `PYTHONPATH`는 `gateway:.`이다. 리허설 기록은 `TAKES`에 둔다. 이번 실측의 `TAKES`는 `/tmp/q685-run`이다. 채팅은 `127.0.0.1:19066`, 지도는 `127.0.0.1:19067`, x402 화면은 `127.0.0.1:19068`이다. M9 노드 포트는 시나리오 기본값 9100, 9101, 9111, 9112, 9113이고 그 명령이 끝나면 닫힌다. 서버는 띄운 PID만 SIGTERM으로 끝내고 `kill -0`이 실패하는 것을 확인한다.

1행부터 15행, 3명 구간, 2명 시나리오의 소요는 2026-12-04 10:18:26 +0900부터 10:18:52 +0900까지 재었다. 2명 사전 점검 0.208초와 2명 trio 0.075초는 그 시각 뒤에 같은 `TAKES`에서 재었다. 숫자 예상 초는 순서표의 편집 배정이고 합은 355초다. 예상 초가 기록 없음인 장면은 여유 초를 0.000으로 두고 촬영 블록을 소요 초로 둔다. 예상 초가 있는 장면은 촬영 블록을 예상 초로 둔다. B3 터미널과 x402 화면은 예상 초 65를 같이 쓴다.

2026-12-10 촬영의 M9는 아래 2명 구간이다. 3명 구간은 2026-12-07 24:00 KST 이전 절차로 뒤에 둔다.

## 준비

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
TAKES=$(mktemp -d)
```

## 장면

| 순서 | 장면 | 명령 | 기대 확인 | 실패 시 |
| --- | --- | --- | --- | --- |
| 1 | M1 기록 | `$PY -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1` | 종료 0, 마지막 줄 `ok`. `mesh-run.json`은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다. | 그 픽스처를 지도 `--state`에 지정한다. |
| 2 | M1 감사 | `$PY -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json` | `ok` true, 교차 연결 14, private-A `084e23a8` 9건, gateway `38b467e1` 30건, shared `b9f0cec9` 7건, private-B `2e6bdeba` 7건. | 저장한 `m1-verify.txt`를 읽는다. |
| 3 | M1 화면 | `CHAT_PORT=19066 GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" $PY web/chat/server.py` | 첫 로그 `모드: 예시(not_configured)`. `GET /` 200과 `href="/mesh/"`. `GET /?scenario=M1` 200, 단계 링크 18개, 첫 카드 `1. 개인 일정 2건 저장`, 마지막 카드 `18. 비서 A가 개인 B 읽기 시도`. 지도 `?step=4` 제목 `단계 4/18 · 기밀 해제 요청: 화요일 오후`. `?view=split&step=8`에 `컴퓨터 A 시점`과 `컴퓨터 B 시점`. 노드 접두 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`. | 픽스처를 `web/mesh/server.py --state`로 19067에 연다. |
| 4 | A1 준비 | `curl --max-time 2 -sS http://127.0.0.1:9100/healthz`와 9101, 9111, 9112. `claude --version`. `codex --version` | 노드가 떠 있으면 healthz 200. 이어서 [A1 대본](memory-split/a1-recording-script.md)의 도구 호출을 입력한다. | 연결이 거절되면 도구 호출을 입력하지 않는다. M1의 `/?scenario=M1`과 `?view=split&step=17`을 보여 준다. |
| 5 | A2 기록 | `$PY -m mesh.scenarios.a2_decision --dir "$TAKES/m3" --seed 42 --run-id m3` | stdout `ok`. 상태 파일은 `web/mesh/fixtures/m3-state.json`과 바이트가 같다. | 그 픽스처의 `steps`와 `checks`를 터미널에 보여 준다. |
| 6 | A2 화면 | `$PY web/mesh/server.py --state "$TAKES/m3/mesh-run-m3.json" --port 19067` | `?step=6` `단계 6/12 · 주인 A 서명 후 공용에 게시`, `?step=11` `단계 11/12 · 주인 B 서명 후 공용에 게시`, `?step=12` `단계 12/12 · 공용 읽기`. `checks.outcome` 성사, `reject.checks.outcome` 불성사, `missing_side_outcome` 불성사. 단계 4·9는 403 `no_write_down`. | 픽스처 `m3-state.json`의 `checks.outcome`을 읽는다. |
| 7 | A4 기록 | `$PY -m mesh.scenarios.a4_protect --dir "$TAKES/m4" --seed 42 --run-id m4` | 1행 200 `ok`, 2행 403 `reserved_key`, 마지막 줄 `ok`. | 픽스처 `m4-state.json`의 처음 두 단계를 보여 준다. |
| 8 | A4 화면 | `$PY web/mesh/server.py --state "$TAKES/m4/mesh-run-m4.json" --port 19067` | `?step=1` `단계 1/6 · 주인 A가 avail-tue-pm을 기밀 해제로 게시`. `?step=2` `단계 2/6 · 비서 B가 같은 키를 일반 쓰기로 덮으려 함`, 사유 `규칙이 만드는 키라 직접 쓸 수 없어요`. | 화면에 `사유 확인 필요`가 보이면 JSON의 `reason_code`를 읽는다. |
| 9 | B4 기록 | `$PY -m mesh.scenarios.b4_care --dir "$TAKES/m7" --seed 42 --run-id m7` | stdout `ok`. 상태 파일은 `web/mesh/fixtures/m7-state.json`과 바이트가 같다. | 그 픽스처의 공용 문구와 거부 두 건을 보여 준다. |
| 10 | B4 화면 | `$PY web/mesh/server.py --state "$TAKES/m7/mesh-run-m7.json" --port 19067` | `?step=3` 403 `no_write_down`. `?step=6` `수요일 방문 가능`, `?step=7` `수령 가능`. `?step=9` 200 allow. `?step=10` 403 `not_owner`. | 픽스처 `m7-state.json`을 터미널에 보여 준다. |
| 11 | B3 모의 | `$PY gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json` | `audit_root` `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`. | 저장한 `b3-mock.json`의 그 필드를 읽는다. |
| 12 | B3 x402 기록 | 아래 B3 블록의 `runpy` 명령 | `b3.partial_release`는 `deny unsigned_plan`, `b3.payment_pending`은 `pending pending_owner_approval`. 둘의 `merchant_calls`와 `headers_built`는 0. 요약의 402·헤더·검증·정산은 1, `status` 200, `payment_response` true, `payment_amount` 40126. | 저장한 `b3-x402.json`과 `b3-402.txt`를 읽는다. |
| 13 | B3 402 줄 | `rg '/premium-data .* 402 '`와 `cat` | `GET /premium-data`와 `HTTP/1.1 402 Payment Required`가 한 줄에 있다. 포트는 그 실행의 루프백 포트다. | `b3-402.txt`를 재생한다. |
| 14 | x402 화면 | `$PY web/x402view/server.py --result "$TAKES/b3-x402.json" --port 19068` | `GET /` 200, `text/html; charset=utf-8`. 제목 `B3 x402 모의 결제`. 배너 `모의 결제, 테스트넷 이름만 사용`. 노트 `실행 기록 재생 · 네트워크 mock:test`. 카드 네 개. 402 요구 `#challenge`는 `40,126 KRW`, `미기록`, `402`, `11`. 서명 `#signature`는 `40,126 KRW`, `미기록`, `미기록`, `7`. 재요청 `#retry`는 `40,126 KRW`, `미기록`, `미기록`, `11`. 응답 `#response`는 `40,126 KRW`, `미기록`, `200`, `11`. 본문에 `GET /premium-data`, `PAYMENT-SIGNATURE`, `40,126`, `미기록`이 있다. | `b3-402.txt`와 `b3-x402.json`의 같은 필드를 보여 준다. |
| 15 | 감사 대조 | `verify_audit`와 `jq -r .audit_root` 두 파일 | M1 검증 JSON이 2행과 같다. 두 B3 루트가 11행의 루트와 같다. | 저장한 `m1-verify.txt`와 두 JSON의 `audit_root`를 읽는다. |

M1 지도의 링크 배지 `연결 끊김`은 `hidden`이다. 보이는 제목은 `단계 n/18`이다. 다음 단계 버튼 문자는 ▶이다.

## 2026-12-10 M9 2명

3명 사전 점검과 3명 시나리오를 이 구간으로 바꾼다. 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다. 지도 헤더의 `단계 n/14`는 배열 순번이다. 타임라인의 단계 번호는 시나리오 stdout의 단계 번호다. 모임 성사 화면은 `?view=trio&step=10`이고 헤더는 `단계 10/14 · 비서 B가 모임 제안 확인 → 모임 성사`이다. 서명 누락 화면은 `?view=trio&step=11`이고 헤더는 `단계 11/14 · 주인 B 서명을 뺀 일요일 모임 제안 → 거부`이다.

| 순서 | 장면 | 명령 | 기대 확인 | 실패 시 |
| --- | --- | --- | --- | --- |
| 16 | 2명 사전 점검 | `mesh.launch init --out "$TAKES/m9-preflight-2" --run-id m9-2owner` 다음 `mesh.launch preflight --dir "$TAKES/m9-preflight-2"` | 네 항목 PASS, 종료 0. 토큰 파일 6개, 포트 4개, 주인 2명, 노드 4개. | 표의 이유를 읽고 같은 명령을 다시 실행한다. PASS를 확인한 뒤 17행으로 간다. |
| 17 | 2명 시나리오 | `$PY -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports` | 단계 1·4 `private.write allow ok [200]`, 2·5 `pending_owner_approval [202]`, 3·6 `declassify.commit allow ok [200]`, 10·11 `shared.read allow ok [200]`, 13 `meetup.propose allow ok [200]`, 14 `shared.read allow ok [200]`, 15 `missing_owner_signature [403]`, 16 `private.read allow ok [200]`, 17·18 `no_write_down [403]`. 마지막 줄 `ok`. 노드 포트는 gateway 9100, shared 9101, private-A 9111, private-B 9112. | `web/mesh/fixtures`에 2명 파일이 없으면 이 명령의 stdout를 다시 보여 준다. |
| 18 | 2명 판정 | `jq`로 `checks`, `meetup`, `rejected` | `cross_links` 12, `profiles_seen` true, `meeting_confirmed` true, `signed_by` owner-A·owner-B, `missing_owner` owner-B, `approvals` owner-A. 개인 원문과 `secret_leaks`는 0. | 결과 JSON의 그 필드를 읽는다. |
| 19 | 2명 trio | `$PY web/mesh/server.py --state "$RUN/mesh-run-m9-2owner.json" --port 19067` | `?view=trio&step=1` 헤더 `단계 1/14 · 주인 A 관심 원문을 개인 노드에 저장`, 열 left `private-A`, shared `gateway`+`shared`, right `private-B`. `?step=10`과 `?step=11`은 위 문단의 제목이다. | stdout의 같은 단계 줄을 읽는다. |
| 20 | 2명 감사 | `$PY scripts/ci_scenario_roots.py M9-2owner` | stdout `M9-2owner 감사 루트 일치`, 종료 0. 루트는 private-A `98a38bf4` 6건, gateway `0461797c` 25건, shared `a5ce3fd7` 6건, private-B `fe13c226` 4건. | 그 네 루트를 읽어 준다. |

## 3명 M9

2026-12-07 24:00 이전에 3명을 찍을 때 16~20행 자리에 이 표를 쓴다.

| 순서 | 장면 | 명령 | 기대 확인 | 실패 시 |
| --- | --- | --- | --- | --- |
| 16a | 3명 사전 점검 | `mesh.launch init --out "$TAKES/m9-preflight" --run-id m9` 다음 `preflight --dir` | 네 항목 PASS. 토큰 파일 8개, 포트 5개, 주인 3명, 노드 5개. | 표의 이유를 읽고 다시 실행한다. |
| 17a | M9-0 | `$PY -m mesh.m9_nodes --dir "$(mktemp -d)/m9" --check` | `ok` true. 포트 gateway 9100, shared 9101, private-A 9111, private-B 9112, private-C 9113. | 그 포트 목록을 읽어 준다. |
| 18a | M9-1~6 | `$PY -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --run-id m9 --default-ports` | 1~3, 4~6, 7~9가 `private.write` 200, `declassify.request` 202, `declassify.commit` 200. 10~12 `shared.read` 200. 13 `meetup.propose` 200, 14 `shared.read` 200. 15 `missing_owner_signature` 403. 16 `private.read` 200, 17·18 `no_write_down` 403. 마지막 줄 `ok`. | `web/mesh/fixtures/m9-state.json`의 해당 단계를 보여 준다. |
| 19a | M9-4·5·7 | `jq .meetup`, `jq .rejected`, `jq .checks` | `text` `토요일 오후 3시 모임 제안`, `signed_by` owner-A·B·C. `missing_owner` owner-C, `approvals` owner-A·B. `cross_links` 16, `profiles_seen` true, `meeting_confirmed` true, 유출 칸 0. | 픽스처 `m9-state.json`의 같은 필드를 보여 준다. |
| 20a | 3명 trio | 지도 `--state "$RUN/mesh-run-m9.json" --port 19067` | `?view=trio&step=1` 열 left `private-A`, shared `gateway`+`shared`, right `private-B`+`private-C`. `?step=14` 제목 `단계 14/18 · 비서 C가 모임 제안 확인 → 모임 성사`. `?step=15` 제목 `단계 15/18 · 주인 C 서명을 뺀 일요일 모임 제안 → 거부`. | 픽스처를 같은 URL로 연다. |
| 21a | M9-8 | `$PY scripts/ci_scenario_roots.py M9` | stdout `M9 감사 루트 일치`. 루트는 private-A `59f50bcb` 6건, gateway `5a2a5801` 31건, shared `fa06a925` 8건, private-B `dff16641` 4건, private-C `f33bd93f` 4건. | 그 다섯 루트를 읽어 준다. |

## 명령

M1부터 감사 대조까지:

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
TAKES=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json | tee "$TAKES/m1-verify.txt"
CHAT_PORT=19066 GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" "$PY" web/chat/server.py
```

채팅이 뜬 뒤 `http://127.0.0.1:19066/`, `http://127.0.0.1:19066/?scenario=M1`, `http://127.0.0.1:19066/mesh/?step=1`에서 18단계까지, `?view=split&step=8`, `step=13`, `step=16`, `step=18`을 연다. 확인 뒤 그 PID를 끝낸다.

```bash
curl --max-time 2 -sS http://127.0.0.1:9100/healthz
curl --max-time 2 -sS http://127.0.0.1:9101/healthz
curl --max-time 2 -sS http://127.0.0.1:9111/healthz
curl --max-time 2 -sS http://127.0.0.1:9112/healthz
claude --version
codex --version
"$PY" -m mesh.scenarios.a2_decision --dir "$TAKES/m3" --seed 42 --run-id m3
"$PY" web/mesh/server.py --state "$TAKES/m3/mesh-run-m3.json" --port 19067
"$PY" -m mesh.scenarios.a4_protect --dir "$TAKES/m4" --seed 42 --run-id m4
"$PY" web/mesh/server.py --state "$TAKES/m4/mesh-run-m4.json" --port 19067
"$PY" -m mesh.scenarios.b4_care --dir "$TAKES/m7" --seed 42 --run-id m7
"$PY" web/mesh/server.py --state "$TAKES/m7/mesh-run-m7.json" --port 19067
```

지도는 한 장면이 끝나면 그 PID를 끝내고 다음 상태 파일을 연다. A2는 `?step=6`, `?step=11`, `?step=12`를 연다.

```bash
"$PY" gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json > "$TAKES/b3-mock.json"
"$PY" -c 'import logging, runpy; logging.basicConfig(level=logging.WARNING); logging.getLogger("httpx").setLevel(logging.INFO); runpy.run_path("gateway/scripts/scenario_b3_copurchase.py", run_name="__main__")' \
  --seed 42 --payment x402 --json > "$TAKES/b3-x402.json" 2> "$TAKES/b3-http.log"
rg '/premium-data .* 402 ' "$TAKES/b3-http.log" | tee "$TAKES/b3-402.txt"
jq '.steps[] | select(.step_id == "b3.partial_release" or .step_id == "b3.payment_pending") | {step_id, decision, reason_code, merchant_calls, headers_built}' "$TAKES/b3-x402.json"
jq '{payment_amount, x402: (.x402 | {payment_required, headers_built, verify, settle, status, payment_response})}' "$TAKES/b3-x402.json"
"$PY" web/x402view/server.py --result "$TAKES/b3-x402.json" --port 19068
"$PY" -m mesh.verify_audit "$TAKES/m1" --expect mesh/fixtures/m1-state.sample.json
jq -r '.audit_root' "$TAKES/b3-mock.json" "$TAKES/b3-x402.json"
```

2명 M9:

```bash
"$PY" -m mesh.launch init --out "$TAKES/m9-preflight-2" --run-id m9-2owner
"$PY" -m mesh.launch preflight --dir "$TAKES/m9-preflight-2"
RUN=$(mktemp -d); rmdir "$RUN"
"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports
jq '{checks, meetup, rejected}' "$RUN/mesh-run-m9-2owner.json"
"$PY" web/mesh/server.py --state "$RUN/mesh-run-m9-2owner.json" --port 19067
"$PY" scripts/ci_scenario_roots.py M9-2owner
```

trio 주소는 `http://127.0.0.1:19067/?view=trio&step=1`, `step=10`, `step=11`이다.

3명 M9:

```bash
"$PY" -m mesh.launch init --out "$TAKES/m9-preflight" --run-id m9
"$PY" -m mesh.launch preflight --dir "$TAKES/m9-preflight"
"$PY" -m mesh.m9_nodes --dir "$(mktemp -d)/m9" --check
RUN=$(mktemp -d); rmdir "$RUN"
"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --run-id m9 --default-ports
jq .meetup "$RUN/mesh-run-m9.json"
jq .rejected "$RUN/mesh-run-m9.json"
jq .checks "$RUN/mesh-run-m9.json"
"$PY" web/mesh/server.py --state "$RUN/mesh-run-m9.json" --port 19067
"$PY" scripts/ci_scenario_roots.py M9
```

3명 trio 주소는 `?view=trio&step=1`, `step=14`, `step=15`이다.

## 실측과 촬영 블록

| 장면 | 소요 초 | 예상 초 | 여유 초 | 촬영 블록 초 | 누적 분 |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 기존 18단계 | 3.832 | 80 | 76.168 | 80 | 1.333 |
| A1 실비서 두 대 | 0.129 | 55 | 54.871 | 55 | 2.250 |
| A2 양쪽 서명 | 2.916 | 45 | 42.084 | 45 | 3.000 |
| A4 덮어쓰기 거절 | 0.864 | 35 | 34.136 | 35 | 3.583 |
| B4 돌봄 일정 | 1.580 | 40 | 38.420 | 40 | 4.250 |
| B3 공동구매 터미널과 x402 화면 | 2.146 | 65 | 62.854 | 65 | 5.333 |
| 감사 루트 대조 | 0.071 | 35 | 34.929 | 35 | 5.917 |
| 2명 사전 점검 | 0.208 | 기록 없음 | 0.000 | 0.208 | 5.920 |
| 2명 시나리오 | 2.032 | 기록 없음 | 0.000 | 2.032 | 5.954 |
| 2명 판정 | 0.002 | 기록 없음 | 0.000 | 0.002 | 5.954 |
| 2명 trio | 0.075 | 기록 없음 | 0.000 | 0.075 | 5.955 |
| 2명 감사 | 4.250 | 기록 없음 | 0.000 | 4.250 | 6.026 |

숫자 예상 초의 합은 355초다. 그 구간의 여유 초 합은 343.462초다. 2026-12-10 촬영 블록 합은 361.567초, 6.026분이다. 3명으로 찍으면 2명 블록 6.567초 자리에 사전 점검 0.230초, M9-0~M9-8 8.403초, 3명 trio 0.073초를 둔다. 그 합은 8.706초이고 촬영 블록 합은 363.706초, 6.062분이다.

본편 초는 M1 65, A1 45, A2 35, A4 30, B4 30, B3과 x402 60, 감사 35이다. 합은 300이다. 부록으로 옮기는 초는 15, 10, 10, 5, 10, 5이고 합은 55이다. M9는 부록이다.

## 기준 루트

| 구분 | 노드 | 건수 | 감사 루트 |
| --- | --- | ---: | --- |
| M1 | private-A | 9 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| M1 | gateway | 30 | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| M1 | shared | 7 | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| M1 | private-B | 7 | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |
| M9 3명 | private-A | 6 | `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` |
| M9 3명 | gateway | 31 | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` |
| M9 3명 | shared | 8 | `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` |
| M9 3명 | private-B | 4 | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` |
| M9 3명 | private-C | 4 | `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` |
| M9 2명 | private-A | 6 | `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` |
| M9 2명 | gateway | 25 | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| M9 2명 | shared | 6 | `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` |
| M9 2명 | private-B | 4 | `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` |
| B3 | 모의와 x402 |  | `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` |
