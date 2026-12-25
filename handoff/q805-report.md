보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/rerecord_state.py` | 시드 42 재현 실행을 단계 실행 전에 고정한다. 하네스 서버는 `127.0.0.1`에만 연다. 종료 시 자기가 띄운 PID만 신호한다. 판정은 기존 `advance`·`confirm` 응답을 그대로 쓴다. 환경에 인증 키와 `GATEWAY_CONNECTION_TOKEN`을 넘기지 않는다. |
| `handoff/rerecord-state-freeze.md` | 장면별 권장 단계. 2·5·8·11·12·17은 확인 없는 묶음의 첫 화면에서 멈춘다. 테마는 페이지의 `kgTheme.set`으로 맞춘다. |
| `gateway/tests/test_rerecord_state.py` | LIVE-P652. `--list-steps`, 잘못된 옵션 종료 코드 2, `--check --step 3`과 `--step 19`의 두 번 일치, 수신 주소가 루프백인지. |
| `security/properties.md` | LIVE-P652 정의와 시험 노드 4개. |
| `handoff/ux-refs/after/q805-step-3.png` | 단계 3 `waiting_confirm`, 주인 A. 1440×810. |
| `handoff/ux-refs/after/q805-step-12.png` | 요청 12의 화면은 단계 10 `ready`. 1440×810. |
| `handoff/ux-refs/after/q805-step-19.png` | 단계 19 `ready`, 1~18은 실행됨. 1440×810. |
| `handoff/q805-report.md` | 기준 SHA, 재현 명령, 실행 결과. |

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c828247df06160cf2218b719e3a3b1b23ada29a1`이다. 한 줄 메시지는 `q801-plaza-live-ai-provider-failures 병합`이다.
- 이 브랜치의 기준은 `integration/r21` `d34efcbc7891b4668d48bcc4e3bbe8d135e254cf`다. `feat/r21-multihost` `f10a873`의 후손이다.
- 보고서를 쓰는 시점의 `wt-r21` HEAD는 `0fc23f7a3ca68a53e697d6a6f4378d7b7c92e092`이다. 한 줄 메시지는 `r22 batch10 보고서: 15번째 이후 병합 기록`이다. 이 브랜치는 `d34efcb` 위에 있다.
- 동결은 2026-12-09다. 브랜치는 `q805-rerecord-state-freeze-tool`이다. push는 하지 않았다.
- `gateway/gateway`는 diff에 없다. 변이 검사는 필요 없다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`는 `--only pytest`로 변이 단계를 빼었다.

## 고정 동작

`--step N`은 단계 N을 실행하기 전에 멈춘다. `advance`가 확인 없는 연속 단계를 한 번에 실행하므로 요청 2·5·8·11·12·17의 화면 단계는 1·4·7·10·10·16이다. `--check` 네 줄은 화면 단계를 적는다. 시드는 42이고 시드 플래그는 없다. 어댑터는 주인 A `openai`, 주인 B `anthropic`, 주인 C `mcp`다.

단계 19 화면은 19를 실행하기 전이다. 감사 행 53, 루트 앞 9자리 `5a2a58010`이다. 19를 실행한 뒤의 안내서 장면 7(행 55, `gateway f96a81c38`)은 그 화면에서 `실행`을 한 번 누른 상태다.

## 실행 결과

| 명령 | 결과 |
| --- | --- |
| `--list-steps` | 종료 코드 0. 0 열기부터 19 철회 시도까지 20줄. |
| `--list-steps --owners 2` | 종료 코드 0. 16줄. 7·8·9·12 없음. |
| `--step 20` | 종료 코드 2. stderr `옵션이 올바르지 않다.` stdout 비어 있음. |
| `--step 7 --owners 2` | 종료 코드 2. stderr `옵션이 올바르지 않다.` |
| `--check --step 0` | 종료 코드 0. `단계 0` / `확인 대기 아니오` / `감사 0` / `루트 000000000`. |
| `--check --step 3` 두 번 | 종료 코드 0. 두 출력 동일. `단계 3` / `확인 대기 예` / `감사 4` / `루트 916972288`. |
| `--check --step 12` | 종료 코드 0. `단계 10` / `확인 대기 아니오` / `감사 30` / `루트 754faa03f`. |
| `--check --step 19` 두 번 | 종료 코드 0. 두 출력 동일. `단계 19` / `확인 대기 아니오` / `감사 53` / `루트 5a2a58010`. |
| `--check --step 6 --owners 2` | 종료 코드 0. `단계 6` / `확인 대기 예` / `감사 14` / `루트 105aea202`. |
| `--check --step 3 --json` | 종료 코드 0. `screen_step` 3, `confirm_by` `owner-A`, `seed` 42, `waiting_confirm` true, `root9` `916972288`. 주소 키 없음. |
| `--step 12 --theme light --for 1` | 종료 코드 0. 접속 주소 `http://127.0.0.1:46317/plaza/`. 화면 단계 10. `kgTheme.set("light")`. 1초 뒤 종료. |
| Chromium 1440×810 dark | `q805-step-3.png` 120447바이트, 현재 단계 `3 waiting_confirm`. `q805-step-12.png` 113416바이트, 현재 단계 `10 ready`. `q805-step-19.png` 118915바이트, 현재 단계 `19 ready`. IHDR 1440×810. |
| `pytest gateway/tests/test_rerecord_state.py`와 속성 표 시험 `-q -n 4` | 종료 코드 0. 진행 100%. `--collect-only`에서 `test_rerecord_state.py`는 4건. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rerecord_state.py -q -n 4` | 종료 코드 0. 점 4개, 100%. |

상태 표시줄의 루트 앞 9자리는 `--check`의 루트와 같다. 단계 3은 `916972288`, 단계 10 화면은 `754faa03f`, 단계 19 화면은 `5a2a58010`이다. 단계 19 화면의 감사 요약은 체인 검증 허용, 교차 연결 16, 행 수 53, `gateway 5a2a58010`, `private-A 59f50bcb1`, `private-B dff166413`, `private-C f33bd93fc`, `shared fa06a9254`이다.

## 결함

모듈 결함으로 남길 항목은 없다. 요청 12의 화면이 10인 것은 `advance`가 10·11·12를 한 번에 실행하는 동작이고, 도구는 그 화면에서 멈춘다. 기존 감사 요약과 시나리오 검증의 완료 시점 차이는 이 브리프에서 재현 대상으로 삼지 않았다. `gateway/gateway`와 M1 18단계 감사 루트, 공식 S1~S3 핀은 바꾸지 않았다.

## 커밋

- `b100904d05af2d0b53d94d85c8df996c0d8eb25c` 보고서 초안
- `20effe74db2834edee264f36b26c0f0301604f37` 재녹화 단계 고정 도구
- `eeb0843a84f1eb10c8860a7c8477dc3131258dad` 재녹화 절차와 장면별 단계 번호
- `a62a84c69630b51215b4814372c656058c631338` LIVE-P652 시험과 속성 정의
- `68b0d8627db94c86434508e0532293a032668ceb` 단계 3·12·19 화면
- `5d5087dbde82b31e3c6da76b2a78af5a401a65ce` 실행 결과 기록

## 게이트

| 명령 | 결과 |
| --- | --- |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q805-ci scripts/ci_gate.sh --only pytest` | 종료 코드 1. 186초. `pytest FAIL`. 값 `1745 passed, 1 failed, 1 skipped, 0 errors`. mutants 단계는 SKIP. OVERALL FAIL. 실패는 `tests/test_builder_mcp_smoke.py::test_live_p620_smoke_repeat[True]`. stdout `{"ok": false, "checks": []}`. pytest 로그 `1 failed, 1745 passed, 1 skipped, 34 xfailed in 153.37s`. |
| `pytest tests/test_builder_mcp_smoke.py::test_live_p620_smoke_repeat -q` | 종료 코드 0. `..` 100%. 단독 실행은 통과한다. 게이트 안의 실패는 MCP 서버가 8초 안에 뜨지 않은 경우다. 이 브리프의 파일과 기대값은 바꾸지 않았다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q805-ci2 scripts/ci_gate.sh --only pytest` | 종료 코드 0. 131초. `pytest PASS`. 값 `1746 passed, 0 failed, 1 skipped, 0 errors`. pytest 로그 `1746 passed, 1 skipped, 34 xfailed in 129.36s`. mutants 단계는 SKIP. OVERALL PASS. |
