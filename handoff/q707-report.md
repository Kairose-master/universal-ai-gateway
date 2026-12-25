보안 감사 대상

- `deploy/endpoint_check.py`: `--extra`일 때 기존 행 뒤에 오류 응답 세 행을 붙인다. 기대 상태 코드는 로컬 빌더 실측이다.
- `deploy/tests/test_endpoint_extra.py`: LIVE-P548. 행 이름, 기대 코드, 어긋날 때의 종료 코드 1, 옵션 생략 시 기존 11행 출력을 확인한다.
- `security/properties.md`: LIVE-P548 정의와 시험 노드 두 개.
- `deploy/BUILDER.md`: 점검 절차의 `--extra` 설명 한 줄.
- `handoff/q707-report.md`: 이 기록.

감사자는 다음을 본다. `--extra`가 없을 때 표준 출력 바이트가 변경 전 기준과 같은지, 추가 행의 기대 코드가 아래 실측과 같은지, `--json`이 같은 세 행을 이름과 집계에 넣는지, 응답이 어긋나면 종료 코드가 1인지. 이번 diff에 `deploy/builder_app.py`는 없다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b725dbc8b5d7aa02f86767234a83cd8fbce6eef3`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q707`, 브랜치는 `q707-endpoint-check-rows-extra`이다. 시작점은 `integration/r21`의 `7711c44c2818654315bcb226cf920002f5461f1f`이고 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이다. 동결일은 2026-12-09이다. push하지 않았다.

속성 ID는 LIVE-P548이다. 같은 시드 42로 감사 루트를 두 번 비교하는 시험은 기존 `deploy/tests/test_endpoint_check.py::test_live_p395_same_seed_repeats_audit_root` 한 건이다. 그 파일은 이번 diff에 없다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일도 이번 diff에 없다.

## 실측으로 정한 기대 코드

변경 전에 `python -m deploy.builder_app`과 같은 `build_app()`을 루프백에서 띄우고 메서드 GET·HEAD·POST·PUT·PATCH·DELETE·OPTIONS·TRACE와 FOO·CONNECT를 경로별로 보냈다. 데모는 `127.0.0.1:45589`, MCP는 `127.0.0.1:60747`이다. 상태 501은 0건이다. 405는 데모의 허용 밖 메서드에서만 나왔다.

| 요청 | 데모 | MCP |
| --- | --- | --- |
| `GET /missing` | 404 `{"error":"not_found"}` | 404 `{"error":"not_found"}` |
| `GET /demo/run` | 405 `Allow: POST`, `{"error":"method_not_allowed"}` | 404 `{"error":"not_found"}` |
| `POST /demo/run` 본문 `{` | 400 `{"error":"body must be JSON"}` | 404 `{"error":"not_found"}` |
| `POST /health` | 404 `{"error":"not_found"}` | 404 `{"error":"not_found"}` |
| `PUT /mcp` 본문 `{` | 404 `{"error":"not_found"}` | 401 Bearer 거절 본문 |

MCP의 `POST /mcp` 기대 404는 기존 행과 이름이 겹친다. 추가 행은 이름이 겹치지 않는 요청으로 골랐다. 데모 추가 행은 `GET /missing` 404, `GET /demo/run` 405, 본문 `{`인 `POST /demo/run` 400이다. MCP 추가 행은 `GET /missing` 404, `POST /health` 404, 본문 `{`인 `PUT /mcp` 401이다. 405 행은 본문과 `Allow: POST`를 함께 본다.

## 로컬 빌더 실행

변경 후 같은 기동 방식으로 데모 `127.0.0.1:50695`, MCP `127.0.0.1:49053`에서 `deploy/endpoint_check.py`를 실행했다. 표준 오류는 모두 0바이트다. 옵션 없는 출력과 `--json` 출력의 SHA-256은 변경 전 기준 파일과 같다. `--extra` 출력의 앞 11행은 옵션 없는 출력과 같다. `--extra --json`을 두 번 실행한 표준 출력은 서로 같다.

| 표면 | 옵션 | 종료 | stdout | SHA-256 | 결과 |
| --- | --- | --- | --- | --- | --- |
| demo | 없음 | 0 | 1064 | `a41a34d2c78196e6ad5a93149dc58775bf753797b8aca0ed416dcb25cb9abc86` | 11행, 기준과 같음 |
| demo | `--json` | 0 | 1277 | `8bea5ea6e11725b6bf8c3681fcd5812163bea87fdca2b65017300b0d52170836` | passed 11, failed 0, 기준과 같음 |
| demo | `--extra` | 0 | 1343 | `09b1be77c14dd6be699c82e80bf7dcb2c02a1926c9f79b17157a6a7036cbd0f6` | 14행. 추가 행 길이 21, 30, 29 |
| demo | `--extra --json` | 0 | 1607 | `2bdb1ad17c64390eb069848ba4d3381dcd80cee9fbf76e842c47dd86ac20984f` | passed 14, failed 0 |
| mcp | 없음 | 0 | 1057 | `81b75a293e886cc2b16f42ff97a297139d822a301b74e12009b8cf17fcd099cc` | 11행, 기준과 같음 |
| mcp | `--json` | 0 | 1276 | `f9a69d7d1cce613077eee0dc49aef8e8d1243de9cc819bfaa157a6160266fc1e` | passed 11, failed 0, 기준과 같음 |
| mcp | `--extra` | 0 | 1329 | `208b9f7fcb34b3e2bd7fbf874833ea2375738fed1353ed9462e8454c39f43528` | 14행. 추가 행 길이 21, 21, 85 |
| mcp | `--extra --json` | 0 | 1592 | `e2269595e6a8f1253a266dfead3c2a324dcab26d32890731cef4320fdfb35b9f` | passed 14, failed 0 |

데모 `--extra --json`의 마지막 세 행이다.

```json
[{"name":"GET /missing (404)","method":"GET","path":"/missing","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/run (405)","method":"GET","path":"/demo/run","expected_status":405,"status":405,"ok":true},{"name":"POST /demo/run (400)","method":"POST","path":"/demo/run","expected_status":400,"status":400,"ok":true}]
```

MCP `--extra --json`의 마지막 세 행이다.

```json
[{"name":"GET /missing (404)","method":"GET","path":"/missing","expected_status":404,"status":404,"ok":true},{"name":"POST /health (404)","method":"POST","path":"/health","expected_status":404,"status":404,"ok":true},{"name":"PUT /mcp (401)","method":"PUT","path":"/mcp","expected_status":401,"status":401,"ok":true}]
```

모든 요청에 500과 `{"error":"stub"}`을 주는 로컬 서버에서도 실행했다. 데모는 `127.0.0.1:42399`, MCP는 `127.0.0.1:36659`이다.

| 표면 | 옵션 | 종료 | stdout | 추가 행 `status` | summary |
| --- | --- | --- | --- | --- | --- |
| demo | 없음 | 1 | 1070 | 행 없음, 11행 | 없음 |
| demo | `--extra --json` | 1 | 1622 | 500, 500, 500 | passed 0, failed 14 |
| mcp | 없음 | 1 | 1069 | 행 없음, 11행 | 없음 |
| mcp | `--extra --json` | 1 | 1607 | 500, 500, 500 | passed 0, failed 14 |

인자 오류는 그대로다. `--surface other`는 종료 1, `{"ok": false, "error": "invalid_arguments"}`이다. `--base http://127.0.0.1:1/extra`는 종료 1, `{"ok": false, "error": "invalid_base"}`이다. `--help`는 종료 0이고 사용법에 `--extra`가 있다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 75 passed, 19.43초이다.

`scripts/ci_gate.sh --only pytest`는 `GATE_PYTHON=/home/box/gate-venv-t/bin/python`으로 실행했다. 변이 단계는 건너뛰었다. 결과는 1607 passed, 2 failed, 1 skipped, 29 xfailed, 76.36초, OVERALL FAIL이다.

- `gateway/tests/test_docs_whitespace.py`는 `handoff/builder-deploy-checklist-run.md` 63행과 68행의 줄 끝 공백에서 실패했다. 그 줄은 커밋 `c77f2f1`에 있고 이번 diff에 없다.
- `gateway/tests/test_scenario_roots_env_independence.py`의 M7-B는 `private-B exited during startup`으로 종료 상태 1이었다. 같은 노드를 단독으로 다시 실행하면 종료 코드 0이다. mesh 파일은 이번 diff에 없다.

속성 정의 시험 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_report_headers.py`는 위 공백 시험과 함께 돌렸고, 실패로 찍힌 것은 공백 시험뿐이다.

변이 검사는 필요하지 않다. 변경은 `gateway/gateway` 제품 코드가 아니다. `handoff/hr/mutlock2.sh`와 `ci_gate.sh`의 mutants 단계는 실행하지 않았다.

## 커밋

구현, 시험, LIVE-P548, `deploy/BUILDER.md` 한 줄은 `fbd330d8dce4fc5a4954117e9ae892cfc2524456`이다. 초안은 `0e07d307fb0fdc83ea0ac92d9ddb62e943ccec38`이다. 이 보고서 본문의 SHA는 `c8eaccf7d22de39ebc348960568a8006c9750499`이다.
