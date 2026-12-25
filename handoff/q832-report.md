보안 감사 대상

변경 파일:

- `scripts/orphan_nodes.py`: `ps` 행에서 `mesh.node`와 `--bundle`을 읽고, 기본은 보고만 한다. `--kill`은 번들 경로가 없는 프로세스만 SIGTERM으로 종료한다.
- `gateway/tests/test_orphan_nodes.py`: 임시 번들과 `python -c` 인자 흉내로 보고·종료 판정을 확인하고, 시드 42 감사 루트를 두 번 비교한다.
- `security/properties.md`: LIVE-P679 정의와 시험 노드 세 개.
- `handoff/orphan-nodes.md`: 사용법과 2026-12-04 22:07:28 KST 측정.
- `handoff/q832-report.md`: 기준 커밋, 통합 표, 시험 결과.

감사자가 볼 지점:

- 종료 조건은 두 단계다. 목록을 읽을 때 `Path(bundle).exists()`가 거짓이고, 신호를 보내기 직전 `/proc/<pid>/cmdline`에 토큰 `mesh.node`와 같은 `--bundle` 경로가 있을 때만 `os.kill(pid, SIGTERM)`을 호출한다. 디렉터리와 파일은 모두 존재하는 경로로 보아 종료 대상에서 빠진다. PID 1과 자기 PID는 빠진다. `ProcessLookupError`는 무시한다.
- 텍스트 모드는 대상 PID를 `SIGTERM <pid>` 줄로 표준 출력 앞에 쓴 뒤 신호를 보낸다. JSON 모드는 같은 줄을 표준 오류에 먼저 쓰고, 표준 출력 JSON의 `kill_pids`에 그 PID를 넣는다.
- `pkill`, `killall`, SIGKILL은 도구에 없다. 시험은 `--ps-file`로 주입한 목록과 자기가 `start_new_session`으로 띄운 PID만 신호 대상으로 삼는다. 이번 측정과 H-0~H-9는 박스에 이미 있던 `mesh.node`에 종료 신호를 보내지 않았다.
- 같은 시드 시험은 `python -m mesh.harness_plaza --dir <빈 디렉터리> --seed 42 --auto --json`을 두 번 실행해 표준 출력 바이트와 노드 감사 루트가 같은지 본다. 속성 문장은 `(속성 ID 없음)`이다.
- `gateway/gateway`와 M1·공식 S1~S3 핀 파일은 이 브랜치 차이에 없다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 이번 작업에서 실행하지 않았다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `f10a873`은 그 커밋의 조상이다.

브랜치 `q832-orphan-test-nodes-report`는 작업 시작 때 `cf42352`를 가리켰고, 그 커밋은 `integration/r21`의 조상이다. 그 포인터의 고유 커밋은 0개다. 작업 사본을 그 브랜치에 붙인 뒤 fast-forward로 `66c7e54a4c80e57707c178f7e061e537c75725c4`에 맞췄다. 브랜치 삭제는 하지 않았다.

보고서 작성 시점의 `wt-r21` HEAD는 `9d3bcd5707faf8ebbd8f204dc658a7bbfa1ff365`다. `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. 작업 브랜치의 기준은 시작 시점의 `integration/r21`이다. 작성 시점의 `feat/r21-multihost` 속성 표에 LIVE-P679 행은 없다.

## 커밋

- `541c764` q832 보고서 초안을 남긴다.
- `9d3c049` mesh.node 고아 프로세스를 보고하고 묶음이 없는 것만 종료한다.
- `fe62052` LIVE-P679 시험과 고아 프로세스 측정 문서를 추가한다.

결과 기록 커밋은 `77cee4b02a67affb0249151ab011759e310f2c5c`다.

## 인자 해석

`mesh/node.py`의 기동 인자는 `--bundle`(필수)과 `--role`(`gateway`, `shared`, `private`)이다. `mesh/run_demo.py`의 `start_node`는 `python -m mesh.node --bundle <묶음> --role <역할>`을 띄운다. `scripts/ci_gate.sh`와 `scripts/final4.sh`는 `mesh.node`를 직접 호출하지 않고 pytest를 호출한다. pytest 안의 mesh 시험이 위 기동을 실행한다.

도구는 `ps -ww -eo pid,ppid,etimes,pcpu,args`를 `LC_ALL=C`로 읽고 인자 열을 공백으로 나눈다. 토큰 `mesh.node`가 있고 `--bundle` 다음 값 또는 `--bundle=` 값이 있으면 그 경로를 묶음으로 본다. `--bundle`만 있는 `mesh.assistant` 같은 프로세스는 목록에 넣지 않는다. 경로 원소 안의 공백은 복원하지 않는다. 상대 경로는 도구의 현재 디렉터리 기준으로 존재 여부를 본다. 실제 노드는 절대 경로를 넘긴다.

기본 출력은 총 개수, 번들별 개수, 오래된 순 상위 N(기본 20), CPU 합이다. `--min-age`는 초 단위 하한이다. 잘못된 옵션과 읽을 수 없는 `--ps-file`은 종료 코드 2다. `--help`는 종료 코드 0이고 사용법에 `usage`가 있다.

## 측정

2026-12-04 22:07:28 KST, 저장소 루트에서 `python scripts/orphan_nodes.py --json --top 20`을 실행했다. 보고 전용이다.

| 항목 | 값 |
| --- | --- |
| 총 개수 | 121 |
| CPU 합 | 1.5 |
| 묶음 경로 수 | 97 |
| 경로가 있는 묶음 | 20 |
| 경로가 없는 묶음 | 77 |
| 경로가 있는 프로세스 | 25 |
| 경로가 없는 프로세스 | 96 |
| 경로가 있는 프로세스의 CPU 합 | 0.6 |
| 경로가 없는 프로세스의 CPU 합 | 0.9 |

허브 묶음 하나에서 `gateway`와 `shared`가 같이 떠 프로세스 수와 묶음 경로 수가 다르다. 가장 오래된 나이는 8708초이고 경로는 `/tmp/harness-plaza-qgkwlv73/run-1/hub`이며 그 경로는 남아 있다. 나이 2413초인 `/tmp/ui-snapshot-guard-h7__cguv/builder-plaza-kq6o9dqv/run-0/hub`는 경로가 없다. 이 프로세스에는 종료 신호를 보내지 않았다.

## 시험

명령은 저장소 루트의 `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_orphan_nodes.py -q`다. 자원 규칙에 따라 `-n` 없이 직렬로 실행했다. 종료 코드 0, 출력 `....` 4건 통과다.

`test_live_p679_report_kill_and_determinism`은 같은 `--ps-file`을 두 번 넣어 JSON과 텍스트가 같은지 보고, 번들이 남은 프로세스·파일로 남은 경로·나이 하한 미만·cmdline이 `mesh.node`가 아닌 PID는 종료 대상에서 빼는지 본다. `--kill` 표준 오류는 시험이 띄운 피해자 PID 한 줄이다. `test_live_p679_option_error`는 종료 코드 2, `test_live_p679_help`는 종료 코드 0이다.

`test_same_seed_audit_root`는 시드 42 자동 실행 두 번의 표준 출력 바이트가 같고, `ok` true, 오류 0, 교차 연결 17, 노드 루트 5개가 같다. 이어서 `mesh.harness_audit` 요약은 `ok` true, 교차 연결 17, 행 55다. 끝난 뒤 그 임시 경로를 cmdline에 가진 `mesh.node`에 SIGTERM을 보낸다.

모듈 결함은 없다. xfail은 없다.

## 통합 표

서버는 `bash deploy/run_local.sh plaza --port 8766`이다. 자식 환경은 `PYTHON=/home/box/gate-venv-t/bin/python`, `PYTHONPATH`에 이 작업 사본의 `gateway`와 저장소 루트, `BUILDER_REQUEST_TIMEOUT_SECONDS=180`, `TMPDIR=/tmp/q832-h0`이다. 기동 줄은 `builder-ready mode=demo port=8766 endpoints=5`이고 준비 URL은 `http://127.0.0.1:8766/plaza/`다. `start_new_session=True`로 띄우고 종료 시 프로세스 그룹에 SIGTERM 후 SIGKILL을 보냈다. 정지 후 그 임시 경로의 `mesh.node`는 0개다.

| 단계 | 실행 결과 |
| --- | --- |
| H-0 | `python -m deploy.endpoint_check --base http://127.0.0.1:8766 --surface demo --extra --plaza --json` 종료 코드 0. 요약 passed 18, failed 0, `ok` true. `GET /plaza/` 200. 본문에 `재현(기본)`, `꽂기` 버튼, `하네스 공용 메모리`가 있다. |
| H-1 | `GET /plaza/api/state?mode=details`는 seed 42, next 1, done false, `assistant_mode` replay, `run_id` m9, attached 0건. 꽂기 해시 앞 8자: owner-A openai `146977eb`, owner-B anthropic `10a9e388`, owner-C mcp `92b500b1`. 이후 state의 attached는 세 주인, ready 단계는 1. |
| H-2 | advance는 단계 1 allow HTTP 200, 단계 2 pending `pending_owner_approval` HTTP 202, 대기 단계 3 confirm_by owner-A. owner-B 확인은 `ok` false, reason `not_your_confirmation`. state next는 3, confirm_by는 owner-A. 공용 메모리 0건. |
| H-3 | owner-A 확인으로 단계 3 allow HTTP 200, next 4, 메모리 1. advance 후 단계 4 allow, 단계 5 pending, 대기 6 owner-B. owner-B 확인으로 단계 6 allow, next 7, 메모리 2. advance 후 단계 7 allow, 단계 8 pending, 대기 9 owner-C. owner-C 확인으로 단계 9 allow, next 10, 메모리 3. |
| H-4 | advance는 단계 10·11·12 allow, 대기 13 owner-A. owner-A 확인 후 대기는 owner-B, owner-B 확인 후 대기는 owner-C. owner-C 확인으로 단계 13 allow HTTP 200, next 14, 메모리 4. |
| H-5 | advance는 단계 14 allow, 대기 15 owner-A. owner-A 확인 후 대기는 owner-B. owner-B 확인으로 단계 15 deny `missing_owner_signature` HTTP 403, next 16. 메모리 4. |
| H-6 | advance는 단계 16 allow, 단계 17 deny `no_write_down` HTTP 403, 대기 18 owner-A. owner-A, owner-B 확인 뒤 owner-C 확인으로 단계 18 deny `no_write_down` HTTP 403, next 19. 메모리 4. |
| H-7 | advance는 단계 19 deny `not_owner` HTTP 403, status done, next null, done true. state seed 42, done true. 메모리 4. |
| H-8 | `GET /plaza/api/audit`는 `ok` true, 교차 연결 17, 행 55. 노드 앞 16자: gateway `sha256:f96a81c38`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`, shared `sha256:a7541534e`. 이 접두어는 `media/harness-plaza/script-v4.md`의 시드 42 기록과 같다. |
| H-9 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` 표준 출력 `harness-plaza repro OK`, 종료 코드 0. 실행 전후 `mesh.node --bundle` 프로세스 수는 126과 126이다. |

거부 단계의 HTTP 상태와 reason은 서버가 돌려준 값이다. 기대 핀과 기존 시험 기대값은 바꾸지 않았다.

## 검증 명령

저장소 루트에서 다음 명령을 한 번 실행했다. 종료 코드 0이다. 진행 표시는 72점 58%, 이어서 52점 100%로 124건이 통과했다.

```bash
/home/box/gate-venv-t/bin/python -m pytest \
  gateway/tests/test_report_headers.py \
  gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_docs_whitespace.py \
  gateway/tests/test_handoff_links_exist.py \
  gateway/tests/test_properties_nodes_exist.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_test_paths.py -q
```

작업 종료 확인에서 `ps -eo pid,ppid,args`의 `mesh.node`와 `time.sleep` 행 가운데 `q832`, `orphan-test`, `q832-h0`를 포함한 프로세스는 0개다. `time.sleep(300)` 행은 0개다. `/tmp/q832-h0`, `/tmp/q832-integrate.json`, `/tmp/q832-integrate.py`, `/tmp/q832-live.json`은 지웠다.
