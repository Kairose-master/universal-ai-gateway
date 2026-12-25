보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `deploy/endpoint_check.py` | `--plaza`가 없을 때 표준 출력과 종료 코드가 변경 전 11행과 같은지, 데모 표면에서 기존 행 뒤에 광장 네 행이 붙는지, MCP 표면의 `--plaza` 출력이 옵션 생략과 같은지 |
| `deploy/tests/test_endpoint_plaza.py` | LIVE-P591. 행 순서, 상태 JSON 키 집합, 두 번 실행의 바이트 일치, 응답이 어긋날 때의 종료 코드 1 |
| `deploy/BUILDER.md` | `--plaza` 설명 한 줄. 기존 문장은 유지 |
| `handoff/harness-plaza-recording-draft.md` | H-0~H-8의 실측 상태 코드, 단계 상태, 판정, 사유 코드. H-2와 H-7의 어긋남. 개인 원문과 서명값 부재 |
| `security/properties.md` | LIVE-P591 정의와 시험 노드 두 개 |
| `handoff/q743-report.md` | 기준 커밋, 점검 출력, 녹화 실측, 게이트 결과, 커밋 SHA |

감사자는 `--plaza` 생략 시 출력 바이트, 데모 광장 네 행의 기대 코드와 상태 JSON 키 집합, `--json` 반복 바이트, 어긋난 응답의 종료 코드 1, MCP에서 출력이 옵션 생략과 같은 점, 녹화 표의 판정이 기존 모듈 값인지를 본다. `gateway/gateway`와 `deploy/builder_app.py`는 이번 diff에 없다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `4078f67a1e54998236efed2115ad0d5cbf5be468`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q743`, 브랜치는 `q743-harness-plaza-endpoint-recording`이다. 시작점은 `integration/r21`의 `4078f67a1e54998236efed2115ad0d5cbf5be468`이고 `f10a873`의 자손이다. 동결일은 2026-12-09이다. push하지 않았다.

추가 속성 ID는 (속성 ID 없음)이다. 새 속성은 LIVE-P591 하나다. 같은 시드로 감사 루트를 두 번 비교하는 시험은 기존 `deploy/tests/test_endpoint_check.py::test_live_p395_same_seed_repeats_audit_root` 한 건이다. 그 파일은 이번 diff에 없다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일도 이번 diff에 없다.

`gateway/gateway` 제품 코드의 차이는 0줄이다. 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다.

## 점검 출력

데모 빌더는 PID `314427`, `http://127.0.0.1:45211`, `BUILDER_REQUEST_TIMEOUT_SECONDS=300`이다. MCP 빌더는 PID `314457`, `http://127.0.0.1:52687`이다. 표준 오류는 0바이트다. `--plaza`를 넣기 전의 출력 SHA-256과 코드를 넣은 뒤 옵션을 뺀 출력 SHA-256은 같다.

| 표면 | 옵션 | 종료 | stdout | SHA-256 | 결과 |
| --- | --- | --- | --- | --- | --- |
| demo | 없음 | 0 | 1064 | `a41a34d2c78196e6ad5a93149dc58775bf753797b8aca0ed416dcb25cb9abc86` | 11행. 변경 전과 같음 |
| demo | `--json` | 0 | 1277 | `8bea5ea6e11725b6bf8c3681fcd5812163bea87fdca2b65017300b0d52170836` | passed 11, failed 0. 변경 전과 같음 |
| demo | `--extra` | 0 | 1343 | `09b1be77c14dd6be699c82e80bf7dcb2c02a1926c9f79b17157a6a7036cbd0f6` | 14행. 변경 전과 같음 |
| demo | `--plaza` | 0 | 1456 | `e5c6acfb7e997c7b4f8c11475df81ff618a26a3194f6a7f4b63b876603051175` | 15행. 추가 행 길이 5398, 2343, 24, 21 |
| demo | `--plaza --json` | 0 | 1749 | `c411ea59dfaa533ed093763fe295c764831053fc7bbea2efdd12c21947256d0b` | 두 번 실행의 표준 출력이 같다. passed 15, failed 0 |
| mcp | 없음 | 0 | 1057 | `81b75a293e886cc2b16f42ff97a297139d822a301b74e12009b8cf17fcd099cc` | 11행. 변경 전과 같음 |
| mcp | `--plaza` | 0 | 1057 | `81b75a293e886cc2b16f42ff97a297139d822a301b74e12009b8cf17fcd099cc` | 옵션 생략과 같은 바이트, 종료 0 |

데모 `--plaza --json`의 마지막 네 행이다.

```json
[{"name":"GET /plaza/ (200)","method":"GET","path":"/plaza/","expected_status":200,"status":200,"ok":true},{"name":"GET /plaza/api/state (200)","method":"GET","path":"/plaza/api/state","expected_status":200,"status":200,"ok":true},{"name":"POST /plaza/api/attach (400)","method":"POST","path":"/plaza/api/attach","expected_status":400,"status":400,"ok":true},{"name":"GET /plaza/nope (404)","method":"GET","path":"/plaza/nope","expected_status":404,"status":404,"ok":true}]
```

상태 JSON 키는 `attached`, `done`, `next`, `owners`, `run_id`, `seed`, `steps`다. 틀린 본문 `{`의 400 본문은 `{"error":"invalid_json"}` 24바이트다. `GET /plaza/nope`의 404 본문은 `{"error":"not_found"}` 21바이트다.

## 녹화 순서

같은 데모 빌더에서 H-0~H-8을 실행했다. 표는 `handoff/harness-plaza-recording-draft.md`다. 어댑터는 주인 A `openai`, 주인 B `anthropic`, 주인 C `mcp`다. 가장 긴 POST는 0.512초다.

H-0, H-1, H-3, H-4, H-5, H-6, H-8은 메모의 기대와 같다. H-8은 종료 0, 표준 출력 `harness-plaza repro OK`, 표준 오류 0바이트다.

H-2는 단계 1 `private.write` `allow` `ok` 200과 단계 2 `declassify.request` `pending` `pending_owner_approval` 202가 `done`이고, 단계 3은 `waiting_confirm` owner-A다. 확인 전 shared 행은 0건이다. 메모의 공용 프로필 0건과 주인 A 대기와 같다. 공용에 올리는 단계 3의 상태는 `waiting_confirm`이다.

H-7 `GET /plaza/api/audit`는 200이다. `rows` 49, `summary.ok` false, `links` 14다. 노드 앞부분은 gateway `sha256:5a2a58010`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, shared `sha256:fa06a9254`이고 M9 표의 네 루트와 같다. private-C 행은 0건이다. 같은 디렉터리에서 `mesh.scenarios.m9_plaza.verify_nodes`는 `ok` true, `links` 16, private-C 4건이고 다섯 루트는 M9 표와 같다. `verify_dir`의 오류는 `peer_record_hash does not resolve` 1건이다. 개인 원문 검색은 0건이고 감사 파일의 서명 필드 이름은 0건이다.

재현은 빈 디렉터리 `DIR`에서 `PYTHONPATH=gateway:. python -m mesh.harness_plaza --dir DIR --auto --json` 다음 `python -m mesh.harness_audit DIR --json`이다. 앞 명령은 `audit.ok` true, `links` 16이다. 뒤 명령은 종료 코드 1, `summary.ok` false, `links` 14, `rows` 49이다. `mesh/harness_audit.py`는 이번 범위 밖이라 고치지 않았다. `--plaza` 시험은 이 판정을 기대값으로 두지 않아 xfail 줄은 없다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`는 108 passed, 34.57초이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 pytest PASS, 1628 passed, 0 failed, 1 skipped, 0 errors, 151초이다. mutants 단계는 SKIP이다. OVERALL PASS다.

## 커밋

| 내용 | SHA |
| --- | --- |
| 보고서 초안 | `0159203f603427f2a1e3dc58b035f05fe78dab4c` |
| `--plaza` 행 | `dcdc980b2c695fb607d42121b6a07a40dbcda0f8` |
| 시험 | `59cbfea321bd1272a8d917bc660ccf027b61b9d1` |
| `deploy/BUILDER.md` 한 줄 | `c23d0f13913f430cdf9452196df598f4f873b4a0` |
| LIVE-P591 | `7d3c810198180d18023e1178db2dd820bc1fa7b8` |
| 녹화 순서표 실측 | `e1026d8fecbe350fafeb8af36fdc13dfd8bb1c0d` |

실측을 담은 보고서 커밋은 `be36a6a5ab5ce973ba927e2195810a526bfd6a57`이다.
