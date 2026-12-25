# 녹화 당일 시간표

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `716fe5086901c61e695a9e92286536cc2083f235`이다. 측정은 `/workspace/kakao-gateway/wt-q664` 저장소 루트에서 2026-12-04 09:10:56 +0900에 시작해 09:11:29 +0900에 끝났다. 동결은 2026-12-09이다. `PY`는 `/home/box/gate-venv-t/bin/python`이고 `PYTHONPATH`는 `gateway:.`이다. `TAKES`는 `/tmp/q664-takes`이다. M9 3명 결과 디렉터리는 `/tmp/q664-takes/m9run-vxvlo917`이고 건강 검사 디렉터리는 `/tmp/q664-takes/m9check-51zp1osy/m9`이다. 주인 2명 결과 디렉터리는 `/tmp/q664-takes/m9two-_xplkay7`이다.

소요 초는 프로세스 시작부터 종료까지다. 서버는 순서표가 여는 주소를 받은 뒤 그 PID에 SIGTERM을 보냈다. 대기 초는 서버가 수신 주소를 출력할 때까지이고 소요 초에 포함된다. 첫 응답 초는 첫 HTTP 응답까지이고 소요 초에 포함된다. 서버가 아닌 행의 대기 초는 0.000이다. 첫 응답 칸은 비운다. 누적 분은 소요 초의 합을 60으로 나눈 값을 소수 셋째 자리에서 반올림한 것이다. 채팅 서버는 `127.0.0.1:19066`, 지도 서버는 `127.0.0.1:19067`, x402 화면은 `127.0.0.1:19068`이다. M9 건강 검사와 시나리오는 순서표의 9100, 9101, 9111, 9112, 9113을 쓴다. 그 명령이 끝나며 포트를 닫는다.

A1의 9100, 9101, 9111, 9112 `/healthz`는 연결이 거절되어 종료 코드가 7이다. 도구 호출은 입력하지 않았다. `claude --version`은 `2.1.333 (Claude Code)`이고 `codex --version`은 `codex-cli 0.172.0`이다. 서버 PID 2755056, 2756062, 2756288, 2756614, 2759525는 SIGTERM 뒤 종료 코드 -15이고, 종료 확인의 `kill -0`은 실패했다.

M1 `verify_audit`는 종료 코드 0이고 노드 루트 4개와 교차 연결 14가 순서표와 같다. `scripts/ci_scenario_roots.py M9` stdout는 `M9 감사 루트 일치`이다. 두 B3 `audit_root`는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `scripts/ci_scenario_roots.py M9-2owner` stdout는 `M9-2owner 감사 루트 일치`이다.

B3 단계 필터는 `jq '.steps[] | select(.step_id == "b3.partial_release" or .step_id == "b3.payment_pending") | {step_id, decision, reason_code, merchant_calls, headers_built}'`이다. 요약 필터는 `jq '{payment_amount, x402: (.x402 | {payment_required, headers_built, verify, settle, status, payment_response})}'`이다.

## 명령

| 행 | 명령 | 소요 초 | 대기 초 | 첫 응답 초 | 누적 분 |
| --- | --- | ---: | ---: | ---: | ---: |
| M1 기존 18단계 | `$PY -m mesh.run_demo --dir $TAKES/m1 --seed 42 --run-id m1` | 2.990 | 0.000 |  | 0.050 |
| M1 기존 18단계 | `$PY -m mesh.verify_audit $TAKES/m1 --expect mesh/fixtures/m1-state.sample.json` | 0.090 | 0.000 |  | 0.051 |
| M1 기존 18단계 | `CHAT_PORT=19066 GATEWAY_MESH_STATE=$TAKES/m1/mesh-run.json $PY web/chat/server.py` | 2.231 | 2.192 | 2.210 | 0.089 |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9100/healthz` | 0.006 | 0.000 |  | 0.089 |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9101/healthz` | 0.006 | 0.000 |  | 0.089 |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9111/healthz` | 0.005 | 0.000 |  | 0.089 |
| A1 실비서 두 대 | `curl --max-time 2 -sS http://127.0.0.1:9112/healthz` | 0.005 | 0.000 |  | 0.089 |
| A1 실비서 두 대 | `claude --version` | 0.013 | 0.000 |  | 0.089 |
| A1 실비서 두 대 | `codex --version` | 0.074 | 0.000 |  | 0.090 |
| A2 양쪽 서명 | `$PY -m mesh.scenarios.a2_decision --dir $TAKES/m3 --seed 42 --run-id m3` | 3.295 | 0.000 |  | 0.145 |
| A2 양쪽 서명 | `$PY web/mesh/server.py --state $TAKES/m3/mesh-run-m3.json --port 19067` | 0.077 | 0.069 | 0.071 | 0.147 |
| A4 덮어쓰기 거절 | `$PY -m mesh.scenarios.a4_protect --dir $TAKES/m4 --seed 42 --run-id m4` | 1.077 | 0.000 |  | 0.164 |
| A4 덮어쓰기 거절 | `$PY web/mesh/server.py --state $TAKES/m4/mesh-run-m4.json --port 19067` | 0.057 | 0.043 | 0.047 | 0.165 |
| B4 돌봄 일정 | `$PY -m mesh.scenarios.b4_care --dir $TAKES/m7 --seed 42 --run-id m7` | 1.770 | 0.000 |  | 0.195 |
| B4 돌봄 일정 | `$PY web/mesh/server.py --state $TAKES/m7/mesh-run-m7.json --port 19067` | 0.077 | 0.061 | 0.062 | 0.196 |
| M9-0 건강 검사 | `$PY -m mesh.m9_nodes --dir $(mktemp -d)/m9 --check` | 0.330 | 0.000 |  | 0.202 |
| M9-1 주인 A 프로필 | `$PY -m mesh.scenarios.m9_plaza --dir $RUN --seed 42 --run-id m9 --default-ports` | 3.817 | 0.000 |  | 0.265 |
| M9-2 주인 B·C 프로필 | M9-1과 같은 프로세스의 4~9행 | 0.000 | 0.000 |  | 0.265 |
| M9-3 프로필 읽기 | M9-1과 같은 프로세스의 10~12행 | 0.000 | 0.000 |  | 0.265 |
| M9-4 모임 성사 | `jq .meetup $RUN/mesh-run-m9.json` | 0.003 | 0.000 |  | 0.265 |
| M9-5 서명 누락 | `jq .rejected $RUN/mesh-run-m9.json` | 0.002 | 0.000 |  | 0.265 |
| M9-6 쓰기 거부 | M9-1과 같은 프로세스의 16~18행 | 0.000 | 0.000 |  | 0.265 |
| M9-7 유출 검사 | `jq .checks $RUN/mesh-run-m9.json` | 0.002 | 0.000 |  | 0.265 |
| M9-8 감사 루트 | `$PY scripts/ci_scenario_roots.py M9` | 6.736 | 0.000 |  | 0.378 |
| B3 공동구매 터미널 | `$PY gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment mock --json` | 0.902 | 0.000 |  | 0.393 |
| B3 공동구매 터미널 | `$PY -c` 로 `runpy` `scenario_b3_copurchase.py --seed 42 --payment x402 --json` | 1.486 | 0.000 |  | 0.418 |
| B3 공동구매 터미널 | `rg '/premium-data .* 402 ' $TAKES/b3-http.log` | 0.008 | 0.000 |  | 0.418 |
| B3 공동구매 터미널 | 위 B3 단계 필터 | 0.005 | 0.000 |  | 0.418 |
| B3 공동구매 터미널 | `cat $TAKES/b3-402.txt` | 0.002 | 0.000 |  | 0.418 |
| B3 공동구매 터미널 | 위 B3 요약 필터 | 0.005 | 0.000 |  | 0.418 |
| B3 x402 화면 | `$PY web/x402view/server.py --result $TAKES/b3-x402.json --port 19068` | 0.064 | 0.062 | 0.063 | 0.419 |
| 감사 루트 대조 | `$PY -m mesh.verify_audit $TAKES/m1 --expect mesh/fixtures/m1-state.sample.json` | 0.079 | 0.000 |  | 0.420 |
| 감사 루트 대조 | `jq -r .audit_root $TAKES/b3-mock.json $TAKES/b3-x402.json` | 0.002 | 0.000 |  | 0.420 |

명령 소요 합은 25.216초, 0.420분이다.

## 장면별 여유

여유 초는 순서표의 예상 초에서 그 장면의 소요 초 합을 뺀 값이다. 예상 초가 기록 없음인 행은 여유 초를 0.000으로 두고 촬영 블록을 소요 초로 둔다. 예상 초가 있는 장면은 소요가 예상 초보다 짧아 촬영 블록을 예상 초로 둔다. B3 터미널과 x402 화면은 예상 초 65를 같이 쓴다. 촬영 누적 분은 촬영 블록의 합이다.

| 장면 | 소요 초 | 예상 초 | 여유 초 | 촬영 블록 초 | 누적 분 |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 기존 18단계 | 5.311 | 80 | 74.689 | 80 | 1.333 |
| A1 실비서 두 대 | 0.109 | 55 | 54.891 | 55 | 2.250 |
| A2 양쪽 서명 | 3.372 | 45 | 41.628 | 45 | 3.000 |
| A4 덮어쓰기 거절 | 1.134 | 35 | 33.866 | 35 | 3.583 |
| B4 돌봄 일정 | 1.847 | 40 | 38.153 | 40 | 4.250 |
| M9-0 건강 검사 | 0.330 | 기록 없음 | 0.000 | 0.330 | 4.256 |
| M9-1 주인 A 프로필 | 3.817 | 기록 없음 | 0.000 | 3.817 | 4.319 |
| M9-2 주인 B·C 프로필 | 0.000 | 기록 없음 | 0.000 | 0.000 | 4.319 |
| M9-3 프로필 읽기 | 0.000 | 기록 없음 | 0.000 | 0.000 | 4.319 |
| M9-4 모임 성사 | 0.003 | 기록 없음 | 0.000 | 0.003 | 4.319 |
| M9-5 서명 누락 | 0.002 | 기록 없음 | 0.000 | 0.002 | 4.319 |
| M9-6 쓰기 거부 | 0.000 | 기록 없음 | 0.000 | 0.000 | 4.319 |
| M9-7 유출 검사 | 0.002 | 기록 없음 | 0.000 | 0.002 | 4.319 |
| M9-8 감사 루트 | 6.736 | 기록 없음 | 0.000 | 6.736 | 4.431 |
| B3 공동구매 터미널과 x402 화면 | 2.472 | 65 | 62.528 | 65 | 5.515 |
| 감사 루트 대조 | 0.081 | 35 | 34.919 | 35 | 6.098 |

숫자로 적힌 예상 초의 합은 355초다. 그 구간의 여유 초 합은 340.674초다. M9 아홉 장면의 소요 합은 10.890초다. 촬영 블록 합은 365.890초, 6.098분이다.

## 주인 2명

순서표의 2026-12-07 주인 2명 구간을 3명 M9 뒤에 실행했다. 이 구간은 3명 M9 블록을 대체한다. `m9_plaza --owners 2 --default-ports`가 화면 행을 한 프로세스에서 만든다.

| 행 | 명령 | 소요 초 | 대기 초 | 첫 응답 초 | 누적 분 |
| --- | --- | ---: | ---: | ---: | ---: |
| M9 2명 명령 | `$PY -m mesh.scenarios.m9_plaza --dir $RUN --seed 42 --owners 2 --default-ports` | 2.733 | 0.000 |  | 0.046 |
| M9-0 | 2명 명령이 게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112를 띄운다 | 0.000 | 0.000 |  | 0.046 |
| M9-1 | 2명 명령의 1~3행 | 0.000 | 0.000 |  | 0.046 |
| M9-2 | 2명 명령의 4~6행 | 0.000 | 0.000 |  | 0.046 |
| M9-3 | 2명 명령의 10~11행 | 0.000 | 0.000 |  | 0.046 |
| M9-4 | 2명 명령의 13~14행 | 0.000 | 0.000 |  | 0.046 |
| M9-5 | 2명 명령의 15행 | 0.000 | 0.000 |  | 0.046 |
| M9-6 | 2명 명령의 16~18행 | 0.000 | 0.000 |  | 0.046 |
| M9-7 | 2명 명령의 검사 값 | 0.000 | 0.000 |  | 0.046 |
| M9-8 | `$PY scripts/ci_scenario_roots.py M9-2owner` | 4.961 | 0.000 |  | 0.128 |

2명 구간 소요 합은 7.694초, 0.128분이다. 3명 M9 10.890초 자리에 이 7.694초를 두면 촬영 블록 합은 362.694초, 6.045분이다.
