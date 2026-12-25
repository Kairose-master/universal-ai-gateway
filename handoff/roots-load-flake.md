보안 감사 대상

- `scripts/roots_load_repro.sh`의 xdist 워커 수, 반복별 종료 상태, 부하 PID 정리를 확인한다.
- 이 문서의 감사 입력 표와 M4-D·M7-A 이벤트 대조 방법을 확인한다.
- `gateway/tests/test_scenario_roots_env_independence.py`와 `gateway/tests/test_roots_load_guard.py`에서 메시 실행 제한과 M9 두 실행의 핀 대조를 확인한다.
- `security/properties.md`에서 시험 노드 연결을 확인한다.
- `handoff/q727-report.md`에서 기준 SHA와 검증 결과를 확인한다.

## 실행 경로

`gateway/tests/test_scenario_roots_env_independence.py`는 시드 42로 16개 런과 네 환경 조합을 대조한다. S1~S3은 `scripts/ci_audit_roots.py`의 `RUN_ONE`과 q94 핀을 사용한다. 나머지 런은 `scripts/ci_scenario_roots.py`의 `run_roots`를 부르고 `scripts/scenario_roots.json`과 비교한다. M3은 거부 경로의 노드 루트, M8 두 변형은 전송용 Gateway 루트도 비교한다. M4는 `mesh.scenarios.a4_protect`의 6단계, M7은 `mesh.scenarios.b4_care`의 10단계를 실행한다.

| 입력 | 코드 경로와 루트에 미치는 영향 |
| --- | --- |
| 시드·환경 | 시험은 `DEMO_MODE=1`, `PYTHONHASHSEED`, `TZ`, `LC_ALL`을 설정하고 서버 시크릿과 SQLite 경로 환경 변수를 제거한다. M4-D는 `12345/Asia/Seoul/C.UTF-8`, M7-A는 `0/Asia/Seoul/C`다. Mesh 체인의 `run_id`는 레코드 해시 입력이다. |
| 시계 | S1~S3의 `gateway.demo`는 시드와 단계로 식별자를 만든다. B3의 x402 모의 검증기는 고정 `DEMO_TIME`을 사용한다. Mesh `AuditChain.append`의 필드에 시각이 없으며 준비 상태 확인에 단조 시계를 쓴다. OpenSSL 인증서 발급은 벽시계에 의존하고 M4·M7의 루프백 HTTP 실행은 발급한 인증서를 요청에 사용하지 않는다. |
| 시간 제한 | 기준 시험의 `check_output(timeout=25)`는 초과 시 `TimeoutExpired`를 내고 핀 비교 전에 종료한다. Mesh는 기동 대기 20초, 건강 확인 요청 1초, 도구 프로세스 60초, 일반 HTTP 요청 10초, private→gateway 5초, 서버 본문 읽기 2초를 쓴다. OpenSSL 호출, 프로세스 기동, 감사 JSONL의 `fsync` 지연도 바깥 제한에 포함된다. 내부 요청 오류가 감사되는 거부나 오류 경로로 들어가면 레코드가 바뀔 수 있다. |
| 요청과 스레드 순서 | M4·M7의 호출과 상태 조회는 시나리오 단계 순서로 진행한다. 서버는 `ThreadingHTTPServer`를 사용하며 `Node.dispatch`는 노드 잠금으로 요청 처리를 직렬화한다. `AuditChain.append`는 잠금 아래 `seq`와 `prev_hash`를 붙여 JCS 해시를 계산한다. 건강 확인은 레코드를 추가하지 않는다. 상태 조회와 노드 간 교차 해시 입력은 체인에 들어간다. |
| 포트 | `mesh.run_demo.free_port`가 루프백 포트 0에 바인드했다가 닫고 서버가 다시 바인드한다. 경쟁으로 포트를 잃으면 노드 기동 실패가 가능하다. 포트 번호 자체는 Mesh 감사 필드에 없다. |
| 임시 경로 | pytest `tmp_path`는 자식 작업 디렉터리다. `PYTHONPATH`는 원래 CI 모듈 경로를 가리킨다. Mesh는 별도의 `q484-<run_id>-` 디렉터리에 토폴로지, 저장소, 감사 파일을 만든다. B3도 별도 작업 디렉터리를 사용한다. 경로 자체는 Mesh 감사 필드에 없다. |
| 파일·컬렉션 순서 | `mesh.verify_audit.verify_dir`는 `NODE_IDS`와 고정 노드별 경로로 감사 파일을 찾고 각 JSONL을 줄 순서로 검증한다. M4·M7 로그 glob은 정렬한 뒤 검사 합계에 사용한다. 인증서 묶음의 `os.walk`는 파일 권한 설정에 사용한다. 루트 비교는 노드 이름을 키로 쓰는 사전 비교다. |
| 실행마다 생성하는 자격 증명 | `mesh.launch.init`은 실행별 토큰과 키를 생성한다. 감사 필드는 인증된 행위자 식별자, 결정, 사유, 키, 라벨, 콘텐츠 해시, 동료 레코드 해시를 기록한다. |

## 재현과 이벤트 대조

```bash
scripts/roots_load_repro.sh 10 4
```

반복마다 전체 시험 64개 조합을 `-n 1`로 실행한다. 스크립트가 출력한 임시 로그 경로에서 실패한 파라미터 ID, 예외 종류, 루트 비교 결과를 확인한다. 두 번째 인자에 0을 주면 부하 프로세스를 생략한다. `PYTHON`으로 pytest와 xdist를 설치한 Python 경로를 지정할 수 있다.

Mesh 이벤트를 보존하려면 같은 시드와 조합으로 모듈을 직접 실행하고 빈 `--dir`을 지정한다. M4-D는 `mesh.scenarios.a4_protect --seed 42 --run-id m4`, M7-A는 `mesh.scenarios.b4_care --seed 42 --run-id m7`을 사용한다. 시험과 같은 환경 변수를 설정하고 작업 디렉터리를 별도로 둔 뒤 저장소 루트를 `PYTHONPATH`에 넣는다. 원래 시험은 Mesh 출력 디렉터리를 실행 후 정리한다.

저장소 루트에서 다음 명령으로 대조 자료 한 쌍을 만든다. 부하 조건의 자료를 별도로 남기려면 부하가 걸린 셸에서 같은 명령을 다시 실행한다.

```bash
repo=$PWD
python_bin=/home/box/gate-venv-t/bin/python
capture=$(mktemp -d /tmp/q727-mesh-events.XXXXXXXX)
mkdir "$capture/cwd"
(
    cd "$capture/cwd"
    env -u GATEWAY_SERVER_SECRET -u GATEWAY_SQLITE_PATH \
        DEMO_MODE=1 PYTHONPATH="$repo" TZ=Asia/Seoul PYTHONHASHSEED=12345 LC_ALL=C.UTF-8 \
        "$python_bin" -m mesh.scenarios.a4_protect --seed 42 --run-id m4 --dir "$capture/m4"
    env -u GATEWAY_SERVER_SECRET -u GATEWAY_SQLITE_PATH \
        DEMO_MODE=1 PYTHONPATH="$repo" TZ=Asia/Seoul PYTHONHASHSEED=0 LC_ALL=C \
        "$python_bin" -m mesh.scenarios.b4_care --seed 42 --run-id m7 --dir "$capture/m7"
)
printf '%s\n' "$capture"
```

`mesh-run-m4.json` 또는 `mesh-run-m7.json`의 `steps`에서 단계, 결정, 사유, HTTP 결과, `node_record_hash`를 비교한다. 루트가 다른 노드는 해당 `audit.jsonl`의 첫 상이한 `seq`와 필드를 찾는다. `peer_record_hash`만 먼저 달라진 경우 해당 해시의 원본 노드까지 추적한다.

## 이벤트 대조 결과

시나리오 CLI를 직접 실행해 각 런의 기록을 7개씩 보존했다. 8개 CPU를 사용할 수 있는 상태에서 직접 부하를 추가하지 않고 2회, `taskset -c 0,1`에서 `yes` 4개와 함께 5회 실행했다. 두 측정 모두 전체 반복 시험과 겹쳤다. 직접 실행에서는 pytest의 바깥 25초 제한을 적용하지 않았다.

| 조합 | 종료 상태와 실행 시간 | 단계 | 감사 레코드 수 (gateway, shared, private-A, private-B) |
| --- | --- | --- | --- |
| M4-D | 실행 7회 모두 0, CPU 제한을 둔 부하에서 2~3초 | 6단계의 결정·사유·HTTP·노드 레코드 해시 일치 | 12, 6, 5, 0 |
| M7-A | 실행 7회 모두 0, CPU 제한을 둔 부하에서 3~5초 | 10단계의 결정·사유·HTTP·노드 레코드 해시 일치 | 18, 4, 15, 0 |

각 런의 노드별 감사 파일 바이트를 대조했다. 두 런 모두 일곱 기록의 바이트와 노드별 핀이 각각 일치했다.

## M9-A 시간 제한 초과

기준 시험을 부하 프로세스 4개로 10회 실행했다. 9회차에서 `M9-A`의 `mesh.scenarios.m9_plaza` 프로세스가 25초 제한을 넘겨 `subprocess.TimeoutExpired`가 발생했다. 이 회차는 63개 통과, 시간 초과 1개였다. 다른 9회는 64개가 통과했다. 2개 CPU에 부하 프로세스 4개를 둔 별도 2회는 각각 64개가 통과했다.

시간 초과 시 루트를 담은 실행 JSON이 시험으로 반환되지 않았다. 디렉터리 정리 후 남아 있던 노드의 열린 로그에서 private-A 읽기 200, Gateway taint 200, 마지막 Gateway 쓰기 403과 상태 조회 200을 확인했다. `m9_plaza.run`의 16단계 개인 읽기와 17단계 쓰기 거부까지의 흐름에 해당한다. 18단계 요청을 남겼다는 증거는 로그에 없었다. 이 실행의 감사 JSONL은 임시 디렉터리와 함께 정리됐다. 실행 경로로 소속을 확인한 노드 PID 다섯 개를 종료했다.

첫 수정에서 M9의 바깥 시험 제한을 120초로 늘렸다. 노드 다섯 개에서 18단계를 순차 실행하는 런 전체 제한에 여유를 두었으며, 내부 요청 제한은 기준 그대로다. M4-D·M7-A에서 보고된 루트 불일치의 원인은 유보한다.

M9-A를 CPU 0에서 `yes` 네 개와 함께 `nice -n 5`로 직접 실행했다. 39.527초에 18단계를 완료했고 다섯 노드의 루트는 핀과 일치했다. 정상 결과의 마지막 세 단계는 개인 읽기 허용(200), 쓰기 거부(403), 모임 제안 거부(403)였다. 이어 같은 CPU·부하·우선순위 조건에서 수정된 pytest의 M9-A를 `-n 1`로 실행했다. 단계 실행과 핀 대조를 포함한 시험 호출은 51.26초에 통과했다.

## M7-D 시간 제한 초과

M9만 보완한 시점에 전체 pytest와 부하 반복을 함께 실행했다. M7-D의 `mesh.scenarios.b4_care`가 25초 제한을 넘어 `TimeoutExpired`가 발생했다. 시험은 실행 JSON을 받기 전에 끝났다. 같은 전체 pytest 실행에서는 P19 서명기 시험의 30초 시간 초과와 당시 새 시험의 패키지 임포트 오류도 발생했다. 새 시험의 임포트를 수정했다.

M7과 M9은 여러 노드의 기동, 동기 도구 호출 및 종료를 같은 자식 실행 안에서 수행한다. 두 런에서 관측한 바깥 시간 제한 초과를 반영해 메시 런과 변형에 120초를 적용했다. 공식 런과 결제 런의 바깥 제한은 25초다. 새 회귀 시험은 M7-D 한 번과 M9-A 두 번의 실제 실행을 통해 자식에 전달한 제한과 기존 핀 일치를 확인한다.

## 최종 확인

공통 제한 적용 뒤 부하 프로세스 4개로 전체 64개 조합을 두 번 실행했다. 두 회차 모두 통과했다. `cd gateway && python -m pytest tests/test_scenario_roots_env_independence.py -q`도 통과했다. 새 회귀 시험과 두 문서 속성 검사도 통과했다.

M4-D와 M7-A는 두 부하 조건의 모든 반복에서 기존 핀과 일치했다. 별도로 기록한 이벤트에서도 첫 차이를 찾지 못해 두 조합의 기존 실측 원인은 유보한다. 이번에 확인한 시험 실패는 M9-A와 M7-D에서 발생한 바깥 시간 제한 초과다. 제품 코드와 핀에 변경이 없어 변이 검사는 필요하지 않다.
