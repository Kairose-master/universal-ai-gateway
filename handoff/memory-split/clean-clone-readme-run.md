# 새 복제본의 README 시나리오 런 명령

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`이다. `feat/r21-multihost` 팁도 이 커밋이다. 이 커밋은 `c14071c`의 자손이다. 동결일은 2026-12-09이다.

복제 명령은 `git clone --branch feat/r21-multihost /workspace/kakao-gateway/wt-int21 /tmp/q566-clone`이다. 복제본 HEAD는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`이다. 아래 명령은 이 복제본의 저장소 루트에서 실행했다.

## 준비

README.md 35–38행대로 `PYTHONPATH`를 `$PWD/gateway:$PWD`로 두고 `D=$(mktemp -d)`를 실행했다. `D`는 `/tmp/tmp.f7a0MVHF7Q`이다. 표의 `python`은 이 환경의 가상환경 Python이다.

README.md 13–15행의 `python3 -m venv .venv`와 `python -m pip install -e '.[dev]'`는 패키지 인덱스를 호출한다. 외부 망 호출이라 건너뛰었다. 시나리오 런 명령 표는 gateway 의존성이 설치된 가상환경의 `python`을 쓴다. 이 실행은 `/home/box/gate-venv-t/bin/activate`를 활성화했다. `python`의 실행 파일은 `/home/box/gate-venv-t/bin/python`이다.

표의 17행은 외부 망을 호출하지 않아 모두 실행했다. B3 x402 v1의 `eip155:84532`는 루프백 모의 결제의 네트워크 이름이다.

`deploy/BUILDER.md`의 `docker build -f deploy/Dockerfile -t kakao-gateway-builder:local .`는 기본 이미지 `python:3.12-slim`을 가져온다. 외부 망 호출이라 건너뛰었다. README.md 64행은 빌더 점검 전에 대상 표면을 기동한다고 적는다. 이미지 진입점과 같은 `python -m deploy.builder_app`을 `127.0.0.1:8765`에서 기동했다. 토큰 표는 `deploy.local_support.write_token_table`이 만든 합성 파일이고 모드는 `0600`이다. 값은 적지 않는다. 기동 환경은 `DEMO_MODE=1`, `GATEWAY_SCENARIO=S1`, `GATEWAY_MCP_HTTP_HOST=127.0.0.1`, `BUILDER_PORT=8765`, 행의 `BUILDER_SURFACE`, `D` 아래 SQLite 경로이다. 두 표면의 `GET /healthz`는 200이고 본문은 `{"ok":true,"mode":"demo-fixed"}`이다. MCP 표면은 기동 후 0.976초 뒤에 포트를 열었고, 데모 표면은 1.176초 뒤에 열었다.

README.md 64행에 따라 메모리 지도는 앞 서버의 PID를 종료한 뒤 다음 명령을 실행했다. 빌더 두 행은 포트 8765를 같이 쓰므로 MCP 점검 뒤 그 PID를 종료하고 데모 표면을 기동했다.

서버 행의 종료 코드는 기대 결과를 확인한 뒤 그 PID에 SIGTERM을 보낸 대기 상태이다. 시나리오 명령과 점검 명령은 프로세스가 스스로 끝난 종료 코드이다. 시간은 명령 시작부터 그 종료 또는 기대 결과 확인까지이다. 빌더 행의 시간은 표의 점검 명령 시간이다.

## 결과

| README 줄 | 런 | 명령 | 시간(초) | 종료 코드 | 기대 결과와 같음 | 관찰 |
| --- | --- | --- | --- | --- | --- | --- |
| 44 | M3 회의 결정 | `python -m mesh.scenarios.a2_decision --dir "$D/m3"` | 3.228 | 0 | 같음 | seed 42, run_id m3. 회의 결과는 성사이고 거절 경로는 불성사이다. 마지막 줄은 `ok`이다. |
| 45 | M4 공용 기록 보호 | `python -m mesh.scenarios.a4_protect --dir "$D/m4"` | 1.017 | 0 | 같음 | seed 42. `read_omits_key`는 true이고 `revoked_kind`는 `revoke`이다. 마지막 줄은 `ok`이다. |
| 46 | M5 업무 인수인계 | `python -m mesh.scenarios.b1_handoff --dir "$D/m5"` | 1.869 | 0 | 같음 | seed 42. 승인된 인수인계 문구 3개가 실행 기록의 공용 이력과 같다. 마지막 줄은 `ok`이다. |
| 47 | M6 거래 가격 협의 | `python -m mesh.scenarios.b2_deal --dir "$D/m6"` | 2.07 | 0 | 같음 | seed 42. 기록은 `제시안 600000원 수락 가능`과 `제시안 550000원 거부`이다. 마지막 줄은 `ok`이다. |
| 48 | M7 돌봄 일정 | `python -m mesh.scenarios.b4_care --dir "$D/m7"` | 1.669 | 0 | 같음 | seed 42. 공용 기록은 `수요일 방문 가능`, `수령 가능`, `방문 일정: 수요일`이다. 마지막 줄은 `ok`이다. |
| 49 | M8 팀 공지 | `python -m mesh.scenarios.b5_notice --dir "$D/m8"` | 1.569 | 0 | 같음 | 채널 `mock-messenger`, `message_count` 1, `kakao_mock_calls` 0. 마지막 줄은 `ok`이다. |
| 50 | M8 팀 공지(B5 카카오) | `python -m mesh.scenarios.b5_notice --dir "$D/m8-kakao" --channel mock-kakao` | 2.071 | 0 | 같음 | 채널 `mock-kakao`, `message_count` 1, `kakao_mock_calls` 1. 마지막 줄은 `ok`이다. |
| 51 | M9 광장 | `python -m mesh.scenarios.m9_plaza --dir "$D/m9"` | 3.475 | 0 | 같음 | seed 42. 관심 항목 3개, 모임 서명은 owner-A·owner-B·owner-C, `missing_signature_rejected`는 true이다. 마지막 줄은 `ok`이다. |
| 52 | owner-C 묶음 | `python -m mesh.launch init --out "$D/owner-c" --owner-c` | 0.215 | 0 | 같음 | `machine-C`와 `owner-C` 디렉터리가 있다. `topology.json`의 private-C는 bundle `machine-C`, owner `owner-C`이다. |
| 53 | B3 x402 v2 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 2 --x402-network mock:test --json > "$D/b3-x402.json"` | 1.519 | 0 | 같음 | pass true. confirm A·B·C의 reason_code는 ok이다. `b3.payment_pending`은 `pending_owner_approval`이고 결제 reason_code는 ok이다. verify 1, settle 1, headers_built 1. 수취인은 `mock-merchant-01`이다. |
| 54 | B3 x402 v1 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json > "$D/b3-x402-v1.json"` | 1.468 | 0 | 완료 기록은 같다. 헤더 이름과 네트워크 문자열은 출력에 없다 | pass true. verify 1, settle 1, headers_built 1. 수취인은 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이다. 저장 JSON에 `X-PAYMENT`, `X-PAYMENT-RESPONSE`, `eip155:84532`는 없다. |
| 55 | 메모리 지도 M3~M8 | `python web/mesh/server.py --run m3` | 0.294 | -15 | 같음 | `http://127.0.0.1:8767/`는 200이고 제목은 메모리 지도이다. `/api/state` 23187바이트는 `web/mesh/fixtures/m3-state.json`과 같고 run_id는 m3이다. 같은 프로그램의 `--help` 종료 코드는 0이고 선택 목록에 m3부터 m8까지 있다. PID 1701063에 SIGTERM을 보냈다. |
| 56 | 메모리 지도 M9 | `python web/mesh/server.py --state "$D/m9/mesh-run-m9.json"` | 0.22 | -15 | 같음 | `http://127.0.0.1:8767/`는 200이다. `/api/state` 20589바이트는 `$D/m9/mesh-run-m9.json`과 같고 run_id는 m9이다. PID 1701250에 SIGTERM을 보냈다. |
| 57 | x402 화면 | `python web/x402view/server.py --result "$D/b3-x402.json"` | 0.209 | -15 | 같음 | `http://127.0.0.1:8768/`는 200, 1857바이트이다. 본문 순서는 첫 요청, HTTP 402, 전원 서명 · 완료, 결제 헤더를 붙인 재요청, HTTP 200, 결제 검증 성공, 정산 성공이다. PID 1701416에 SIGTERM을 보냈다. |
| 58 | 빌더 MCP 점검 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface mcp` | 0.166 | 0 | 같음 | 기동 PID 1701658. 점검 PID 1701659. stdout에 `"ok":true`가 있고 surface는 mcp, checks 11건이 모두 true이다. 점검 뒤 기동 PID에 SIGTERM을 보냈고 대기 상태는 -15이다. |
| 59 | 빌더 데모 점검 | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo` | 0.165 | 0 | 같음 | 기동 PID 1702245. 점검 PID 1702257. stdout에 `"ok":true`가 있고 surface는 demo, checks 11건이 모두 true이다. 점검 뒤 기동 PID에 SIGTERM을 보냈고 대기 상태는 -15이다. |
| 60 | 감사 루트 대조 | `python scripts/ci_scenario_roots.py` | 43.585 | 0 | 같음 | M3, M4, M5, M6, M7, M8, M9, M8-kakao, B3, B3-x402, B3-x402-v1, B3-x402-sepolia가 각 줄에서 `감사 루트 일치`이다. 스크립트는 런마다 두 번 실행해 두 결과와 핀을 대조한다. |

## 다른 곳

README.md:54. 기대 문장은 v1 헤더와 Base Sepolia 식별자로 모의 결제를 완료하는 것이다. 종료 코드는 0이고 pass는 true이다. verify와 settle은 1이고 headers_built는 1이다. 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`은 이 명령의 `eip155:84532` 경로가 쓰는 주소이다. 저장한 `$D/b3-x402-v1.json`에는 `X-PAYMENT`, `X-PAYMENT-RESPONSE`, `eip155:84532` 문자열이 없다.

나머지 16행의 관찰은 각 줄의 기대 문장과 같다.

## 종료한 프로세스

시나리오와 점검 프로세스는 종료 코드 0으로 끝났다. SIGTERM을 보낸 PID는 1701063, 1701250, 1701416, 1701658, 1702245이다. 대기 뒤 `kill -0`은 이 PID들에서 실패했다. 같은 실행에서 띄운 다른 PID도 남아 있지 않다.
