보안 감사 대상

- `scripts/harness_plaza_repeat.sh`의 시드, 결과 해시 계산, 부하 프로세스 종료 범위를 확인한다.
- `mesh/tests/test_harness_repeat.py`의 반복 해시 및 핀 대조와 시간 제한을 확인한다.
- `security/properties.md`의 LIVE-P605와 시험 노드 연결을 확인한다.
- `handoff/q757-report.md`에 실행별 해시와 소요 시간을 기록한다.

작업 시작 시 integration/r21은 `c3ca77112b3c73e4a6104cef6a1326e24adbe532`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `59f4c0554854aaaf0fa8914bca57aa7d6930f938`을 반환했다.

## 실행 경로

`python -m mesh.harness_plaza --dir DIR --seed 42 --owners {2,3} --auto --json`은 등록 SDK 어댑터를 주인 순서대로 꽂는다. `_auto`는 확인이 필요한 단계에서 해당 주인의 확인을 호출한다. 관측된 판정·사유·HTTP 상태와 M9 단계 표를 대조하고 실제 노드의 감사를 검증한다. 성공하면 상태·단계·감사를 포함한 정렬 JSON과 종료 코드 0을 낸다.

`_M9Nodes`는 사용자별 임시 잠금으로 광장 노드의 초기화와 기동을 직렬화한다. 루프백 19100–19999에서 사용 가능한 포트를 골라 `mesh.launch.init`으로 묶음을 만들고 `mesh.m9_nodes.start_topology_nodes`를 호출한다. 두 주인에서는 노드 4개, 세 주인에서는 노드 5개를 자식으로 띄우고 `/healthz` 200을 기다린다. 노드 기동 대기는 20초다. CLI 종료 시 `close`가 실행에 속한 노드를 정리한다.

`scripts/harness_plaza_pin_check.py`는 시드 42 고정으로 두 구성을 각각 새 임시 디렉터리에서 실행한다. CLI JSON을 읽어 키를 정렬하고 유니코드를 유지한 UTF-8 바이트의 SHA-256을 구성별 핀과 대조한다. 반복 스크립트와 시험은 같은 직렬화 규칙을 사용한다. 구성마다 핀 값이 다르므로 같은 주인 수의 실행끼리 비교한다.

`scripts/roots_load_repro.sh`는 `yes` 프로세스를 띄우고 회차마다 xdist 워커 1개로 감사 루트 시험을 실행한다. 종료 트랩은 기록한 부하 PID를 종료하고 회차별 로그를 보존한다. `handoff/roots-load-flake.md`는 M9-A와 M7-D에서 바깥 25초 제한을 넘긴 사례와 메시 실행 제한을 120초로 조정한 내용을 기록한다. 별도 M9-A 직접 실행은 CPU 1개와 부하 4개 조건에서 39.527초에 기존 루트와 일치했다. 이번 스크립트의 부하 작업은 PBKDF2 계산을 반복하고 파일에 쓰지 않는다. CLI 실행에는 회차별 90초 제한을 둔다.

## 변경 커밋

| SHA | 내용 |
| --- | --- |
| `5bd06531ce1ac88d118cef39aaad04f199b96019` | 감사 보고서 초안 |
| `335a9de2b374191e14157a47bf693e18a572dfa5` | 반복 스크립트 |
| `f8c9b4ee9a5a89c27dd981a6374209c51ce2a4cf` | 반복 시험과 LIVE-P605 |
| `49ff7280047532e7a3961c4709eb4cc7855c7e79` | 시험의 공통 속성 표기 |
| `ac809c0f17cc545860d62901f2d100a03cf7a820` | 불일치 결과 JSON 보존 |
| `528e26597873ee44b0518b21f57266f477662113` | 게이트 Python 기본 선택 |

## 반복 실행 실측

```bash
PYTHON=/home/box/gate-venv-t/bin/python scripts/harness_plaza_repeat.sh 5 0
PYTHON=/home/box/gate-venv-t/bin/python scripts/harness_plaza_repeat.sh 5 4
```

소요 시간은 각 CLI의 기동부터 종료까지의 경과 초다.

| 부하 K | 주인 수 | 회차 | SHA-256 | 초 |
| --- | --- | --- | --- | --- |
| 0 | 3 | 1 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 3.581 |
| 0 | 3 | 2 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 3.470 |
| 0 | 3 | 3 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 3.442 |
| 0 | 3 | 4 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 3.462 |
| 0 | 3 | 5 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 3.628 |
| 0 | 2 | 1 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 2.952 |
| 0 | 2 | 2 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 3.346 |
| 0 | 2 | 3 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 4.423 |
| 0 | 2 | 4 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 5.628 |
| 0 | 2 | 5 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 4.253 |
| 4 | 3 | 1 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 6.981 |
| 4 | 3 | 2 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 6.641 |
| 4 | 3 | 3 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 7.576 |
| 4 | 3 | 4 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 6.819 |
| 4 | 3 | 5 | `sha256:963d494d03710f49ebacfff0da02ce305ab65058da82b4bf7771f2350d52c549` | 6.640 |
| 4 | 2 | 1 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 7.645 |
| 4 | 2 | 2 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 7.112 |
| 4 | 2 | 3 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 6.279 |
| 4 | 2 | 4 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 5.888 |
| 4 | 2 | 5 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 6.313 |

K=0은 두 구성이 각각 5회 모두 핀과 일치했고 종료 코드 0이었다. K=4는 두 주인이 5회 모두 핀과 일치했다. 세 주인은 5회차에 해시가 달라 스크립트가 종료 코드 1을 반환했다. CLI 20회 모두 정상 종료했으며 시간 초과는 0회였다. CLI 경과 시간 합계는 K=0에서 38.185초, K=4에서 67.894초였다.

## 불일치 추적

위의 K=4 명령이 최초 불일치의 재현 명령이다. 첫 실행은 회차 JSON을 덮어쓴 뒤 작업 디렉터리를 정리했으므로 5회차의 JSON과 감사 체인을 회수하지 못했다. 같은 부하 조건에서 회차별 JSON과 감사 JSONL을 보존해 두 구성을 5번씩 다시 실행했다. 10회 모두 각 핀과 일치했다. 구성별 다섯 실행의 노드 감사 JSONL도 바이트까지 일치했다. 이 표본의 세 주인 정상 결과는 체인 검증 성공, 교차 연결 16개, Gateway 감사 레코드 31개를 반환했다. 최초 불일치 실행은 기존 판정과 체인 검증을 통과한 종료 코드 0이므로 시간 제한 초과는 관측된 현상을 설명하지 못한다.

최종 스크립트는 불일치 때 표준 오류에 공개 결과 JSON 보존 경로를 표시한다. 반복 실행의 인증 묶음과 작업 파일은 정리한다. 다음 불일치가 나면 보존한 JSON의 `audit.nodes`에서 루트와 레코드 수를 비교하고 `steps`에서 처음 다른 `n`, `node_record_hash`, `taint_after`를 확인할 수 있다. 최초 불일치에 대해 실패 범위를 특정할 필드 증거가 없어 LIVE-P605의 핀 및 반복 비교를 그대로 적용했다.

실제 빌더에서 두 주인 흐름을 두 번 실행해 `handle`, `RunStore`, 감사 응답과 정적 화면 파일 응답이 일치함을 확인했다. 세 주인은 실제 Chromium에서 화면과 API를 조작해 두 실행의 화면 요약과 감사 루트가 일치함을 확인했다. 두 주인 화면의 실행 버튼은 세 주인의 연결을 요구하는 기존 결함이 있다. 기존 시험은 해당 단일 단언에 `xfail(strict=True, raises=AssertionError)`를 적용하고 있다.

```bash
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_reset_owners.py::test_live_p593_two_owner_ui_advance -q -n 4 -rx
```

## 검증

- `python -m pytest mesh/tests/test_harness_repeat.py -q --durations=1`은 게이트 가상환경에서 통과했다. 네 실행과 비교에 21.17초가 걸렸다.
- 새 시험, 두 문서 속성 시험, M1 18단계 및 q94 핀 보존 시험, 빌더·화면 시험을 `-q -n 4 -rx`로 함께 실행해 통과했다. 반복 시험은 19.82초였고 두 주인 화면의 기존 xfail이 1개였다.
- `cd gateway && /home/box/gate-venv-t/bin/python ../scripts/ci_audit_roots.py`에서 S1~S3의 공식 핀이 모두 일치했다.
- 제품 코드와 기존 기대값의 변경이 없어 변이 검사 대상이 없다.

첫 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1639개 통과, 1개 실패, 1개 건너뜀, 29개 xfail이었다. `gateway/tests/test_rec_day_check.py::test_live_p554_json_repeat`에서 19163번 포트를 지정한 첫 호출의 종료 코드가 1이었다. 점검 항목 다섯 개 중 하나가 실패했고 pytest는 표준 출력의 상세 항목을 줄여 표시했다. 해당 시험과 스크립트는 기준 커밋과 같다.

## 최종 스크립트 재실행

인자 없는 기본 실행과 `scripts/harness_plaza_repeat.sh 5 4`를 순서대로 다시 실행했다. 두 명령의 종료 코드는 0이었다. 각 행에는 동일한 해시를 낸 다섯 실행의 경과 초를 회차 순으로 적었다.

| 부하 K | 주인 수 | 다섯 회차의 SHA-256 | 회차별 초 | 합계 초 |
| --- | --- | --- | --- | --- |
| 0 | 3 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 6.111, 4.888, 5.528, 6.512, 4.690 | 27.729 |
| 0 | 2 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 3.332, 3.276, 2.978, 2.720, 2.687 | 14.993 |
| 4 | 3 | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | 7.118, 6.329, 5.321, 3.893, 3.595 | 26.256 |
| 4 | 2 | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | 3.032, 2.971, 3.583, 3.305, 3.443 | 16.334 |

## 전체 게이트 재실행

같은 pytest 단계의 두 번째 실행은 1638개 통과, 2개 실패, 1개 건너뜀, 29개 xfail이었다. 두 실패는 `gateway/tests/test_rec_day_check.py`에 있었다.

- `test_live_p554_occupied_port`는 19171–19190 범위에서 수신 소켓을 열지 못했다. 실행 직후 `ss -tan '( sport >= :19160 and sport <= :19190 )'`로 해당 범위의 여러 루프백 포트가 TIME-WAIT 상태임을 확인했다.
- `test_live_p554_json_repeat`는 19163번 포트 점검의 두 JSON 중 바이트 78에서 처음 달랐다. 임시 Git 저장소를 두고 `scripts/rec_day_check.sh --json --root "$repo" --ports 19163-19163`을 실행한 뒤, 자체 루프백 수신 소켓으로 19163번을 점유하고 같은 명령을 실행했다. `ports-19000`이 PASS에서 FAIL로 바뀌었고 첫 차이도 바이트 78이었다. 광장 코어의 루프백 할당 범위와 이 고정 포트가 겹친다.

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rec_day_check.py -q -n 4 --showlocals`로 따로 실행한 네 시험은 모두 통과했다. 이 포트 경합과 최초 광장 해시 불일치를 연결하는 증거는 확보하지 못했다.
