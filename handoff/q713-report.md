보안 감사 대상

## 변경 파일

- `scripts/rec_day_check.sh`
- `gateway/tests/test_rec_day_check.py`
- `security/properties.md`의 LIVE-P554
- `handoff/rec-day-check.md`
- `handoff/q713-report.md`

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `a4235441e8b2349514c8d5ac3fa0d2445915b4ed`이다. 같은 시각의 `integration/r21`도 이 커밋이다. `f10a873`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q713`, 브랜치는 `q713-recording-day-rehearsal-script`이다. 동결일은 2026-12-09이다. push하지 않았다.

감사자가 볼 곳은 다음이다.

- 스크립트는 항목이 실패해도 다섯 항목을 모두 실행하고, 실패가 있으면 종료 코드 1을 반환한다. 출력에 시각은 없다.
- `mesh-preflight`는 임시 디렉터리에 `python -m mesh.launch init --run-id m9`와 `preflight`를 실행한 뒤 디렉터리를 지운다. 경로와 묶음 내용은 출력하지 않는다. 기본 M9 포트 점검은 `/tmp/rec-day-check-preflight.lock`으로 직렬화한다.
- `endpoint-check`는 `deploy/endpoint_check.py`의 파일, `check_endpoints`, 루프백 기본 주소 `http://127.0.0.1:8765`, `--help` 종료 코드 0을 본다. 빌더에 HTTP 요청을 보내지 않는다.
- `ports-19000`의 기본 범위는 `127.0.0.1`의 19000–19999다. `--ports`는 범위만 바꾸고 항목 이름은 유지한다. `--root`는 작업 트리 점검 저장소만 바꾼다.
- 시험은 `--root`의 임시 저장소와 `--ports`의 단일 포트로 돌린다. 호출 쪽 작업 트리와 19000번대 다른 리스너에 결과를 묶지 않는다.
- LIVE-P554 정의와 시험 노드 네 개가 `security/properties.md`에 있다. `mesh`, `deploy`, `web`, `gateway/gateway`는 읽기만 했다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. 시나리오 감사 루트를 두 번 비교하는 새 시험은 없다. 재현성 시험은 JSON 두 번의 바이트 일치다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요 없다. `handoff/hr/mutlock2.sh`, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다.

초안 커밋은 `8f2ef871f5d995f8195c2638f647b83e8b6f2301`이다. 스크립트는 `9e5434d0bb9ae8412ea354465cb06a01274740e1`이다. 포트 점검 직렬화는 `db9bba701fb38fb5479db2da6dfaeb880fb385f7`이다. 시험·속성·사용법은 `5e8c06c41994f474a5017dbc2872e561a9400c4b`이다. 보고서 본문 커밋은 `4c50ba79422615a612290f5a194397f192e0adbb`이다. 이 SHA 기록은 그 다음 커밋이다.

## 문서에서 고른 항목

| 항목 | 실행으로 확인한 근거 | 스크립트 이름 |
| --- | --- | --- |
| 파이썬과 필수 모듈 | 순서표 촬영 준비와 시간표 명령이 `PY`와 `PYTHONPATH=gateway:.`로 mesh 시나리오와 화면 서버를 부른다. 이번 인터프리터는 `/home/box/gate-venv-t/bin/python` 3.13.5이다. | `python` |
| 19000번대 포트 | 시간표 5행은 채팅 `127.0.0.1:19066`, 지도 `19067`, x402 화면 `19068`이다. 장면 09–11 재점검 5행은 `19009`·`19010`이다. | `ports-19000` |
| mesh.launch preflight | 순서표 16행은 `init --run-id m9` 다음 `preflight`이고 기대는 네 항목 PASS, 종료 코드 0이다. 런북 45행의 2명 사전 점검과 57행의 3명 사전 점검도 같은 명령이다. | `mesh-preflight` |
| endpoint_check 로컬 점검 | `deploy/endpoint_check.py` 10행 `DEFAULT_BASE`는 `http://127.0.0.1:8765`이다. 녹화 순서의 장면 명령에 빌더 기동은 없다. | `endpoint-check` |
| 작업 트리 청결 | `scripts/freeze_check.sh` 41행은 porcelain이 비면 PASS, 43행은 변경이 있거나 상태를 읽지 못하면 FAIL이다. | `worktree` |

`scripts/ci_scenario_roots.py`는 순서표 M9-8과 감사 루트 대조에서 시드 42를 두 번 실행해 핀과 비교한다. 아침 환경 항목에는 넣지 않았다.

## 실측

측정 때의 작업 트리는 깨끗했다. 명령은 저장소 루트의 `scripts/rec_day_check.sh`이다.

정상 실행의 종료 코드는 0이다.

```text
python PASS
ports-19000 PASS
mesh-preflight PASS
endpoint-check PASS
worktree PASS
집계 통과 5 실패 0
```

같은 상태에서 `--json`을 두 번 실행했다. `cmp`가 같았고 둘 다 244바이트, SHA-256 `7018c1db967c438549d41257562a53da2b8a6d1b8dc40585facc6d921b723666`이다.

```text
{"items":[{"name":"python","verdict":"PASS"},{"name":"ports-19000","verdict":"PASS"},{"name":"mesh-preflight","verdict":"PASS"},{"name":"endpoint-check","verdict":"PASS"},{"name":"worktree","verdict":"PASS"}],"summary":{"passed":5,"failed":0}}
```

19066은 PID 3968455의 루프백 수신 소켓으로 점유했다. 종료 코드는 1이다. 포트 항목만 FAIL이고 나머지 네 항목은 PASS다.

```text
python PASS
ports-19000 FAIL
조치: 19066 포트의 수신을 종료한 뒤 다시 실행한다.
mesh-preflight PASS
endpoint-check PASS
worktree PASS
집계 통과 4 실패 1
```

점유 상태의 `--json` 두 번도 `cmp`가 같았다. 둘 다 316바이트, SHA-256 `0067ff0b628fbb77f89fc8ccd3e2c1c9583eb54bbdbe9dc95e15c0cc36ae90ba`이다.

```text
{"items":[{"name":"python","verdict":"PASS"},{"name":"ports-19000","verdict":"FAIL","action":"19066 포트의 수신을 종료한 뒤 다시 실행한다."},{"name":"mesh-preflight","verdict":"PASS"},{"name":"endpoint-check","verdict":"PASS"},{"name":"worktree","verdict":"PASS"}],"summary":{"passed":4,"failed":1}}
```

측정 뒤 PID 3968455에 SIGTERM을 보냈고 `kill -0`은 실패했다. 19066은 다시 바인드됐다. 경로를 잘못 둔 채 띄웠던 PID 3967833, 3968106과, 직렬화 전에 재었던 PID 3953654도 같은 방식으로 종료했다. `pkill`은 쓰지 않았다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

`--help`의 종료 코드는 0이다.

```text
Usage: rec_day_check.sh [--json] [--help] [--root PATH] [--ports START-END]
녹화 당일 아침에 파이썬, 19000번대 포트, 메시 사전 점검, 엔드포인트 점검, 작업 트리를 확인한다.
```

사용법은 [녹화 당일 점검](rec-day-check.md)에 있다.

## 시험

`cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_rec_day_check.py tests/test_scripts_help.py -q`의 종료 코드는 0이다. 출력은 점 다섯 개와 `[100%]`이다. 노드 네 개는 LIVE-P554이고, `test_scripts_help.py`가 새 스크립트의 `Usage:`를 포함한다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q713-gate scripts/ci_gate.sh --only pytest`는 2026-12-04T12:17:39+09:00에 시작해 12:18:56+09:00에 끝났다. 종료 코드는 0이다. pytest는 `1614 passed, 0 failed, 1 skipped, 0 errors`이고 로그의 요약 줄은 `1614 passed, 1 skipped, 29 xfailed in 76.05s`이다. mutants, roots, gitleaks, p23, rerecord, diffcheck는 SKIP이다. OVERALL은 PASS이다.
