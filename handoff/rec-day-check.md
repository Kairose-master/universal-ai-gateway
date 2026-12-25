# 녹화 당일 점검

저장소 루트에서 아침 촬영 전에 한 번 실행한다. 동결일은 2026-12-09이고 촬영일은 2026-12-10이다. 촬영 순서는 [녹화 순서표](memory-split/recording-order-r22-final.md)이고, 포트와 소요는 [녹화 당일 시간표](recording-day-timing.md)와 [녹화 당일 런북](rec-day-runbook.md)에 있다. 장면 09–11 재점검이 쓴 대체 포트도 19000번대다. 절차는 [장면 09–11 실행 재점검](rerecord-scenes-0911-run.md)에 있다.

`PY`가 실행 파일이면 그 파이썬을 쓴다. 없으면 `/home/box/gate-venv-t/bin/python`을 쓰고, 그것도 없으면 `python3`를 쓴다. `PYTHONPATH`에는 저장소의 `gateway`와 저장소 루트를 앞에 붙인다.

```bash
scripts/rec_day_check.sh
scripts/rec_day_check.sh --json
```

종료 코드 0은 다섯 항목이 모두 PASS인 상태다. 하나라도 FAIL이면 종료 코드 1이다. 실패한 항목 뒤에도 남은 항목을 실행한다. 출력에 시각은 없다.

## 항목

| 이름 | 확인 | 실패하면 |
| --- | --- | --- |
| `python` | 파이썬 3.11 이상. `mesh.launch`, `mesh.run_demo`, `mesh.verify_audit`, `mesh.m9_nodes`, A2·A4·B4·M9 시나리오, `deploy.endpoint_check`, `httpx`를 불러온다. 채팅·지도·x402 서버, B3 시나리오, `scripts/ci_scenario_roots.py`, `deploy/endpoint_check.py` 파일이 있다. | 출력된 모듈과 파일을 갖춘 뒤 다시 실행한다. |
| `ports-19000` | `127.0.0.1`의 19000–19999가 바인드된다. 채팅 19066, 지도 19067, x402 화면 19068이 이 범위에 있다. | 출력된 포트의 수신을 종료한 뒤 다시 실행한다. |
| `mesh-preflight` | 임시 디렉터리에 `python -m mesh.launch init --out ... --run-id m9`를 실행한 뒤 `python -m mesh.launch preflight --dir ...`를 실행한다. 순서표의 M9 사전 점검과 같은 명령이다. 통과는 종료 코드 0이다. 임시 묶음은 지우고 경로와 내용은 출력하지 않는다. | 실패한 사전 점검 항목을 해소한 뒤 같은 명령을 다시 실행한다. |
| `endpoint-check` | [deploy/endpoint_check.py](../deploy/endpoint_check.py)가 있고 `check_endpoints`를 부를 수 있으며 기본 주소가 루프백 HTTP다. `python deploy/endpoint_check.py --help`의 종료 코드가 0이다. 빌더 프로세스에는 접속하지 않는다. | 모듈과 파일을 맞춘 뒤 다시 실행한다. 배포 직후 HTTP 점검은 빌더를 띄운 다음 `python deploy/endpoint_check.py`로 실행한다. |
| `worktree` | `git status --porcelain`이 비어 있다. [freeze_check.sh](../scripts/freeze_check.sh)의 작업 트리 항목과 같다. | 변경을 정리한 뒤 다시 실행한다. |

텍스트는 항목마다 `이름 PASS` 또는 `이름 FAIL` 한 줄이다. FAIL 다음에는 `조치:`로 시작하는 한 문장이 온다. 마지막 줄은 `집계 통과 N 실패 M`이다.

`--json`은 같은 항목 순서와 집계를 한 줄 JSON으로 낸다. 실패 항목에만 `action`이 있다. 같은 상태에서 두 번 실행한 JSON은 바이트가 같다.

## 옵션

| 옵션 | 동작 |
| --- | --- |
| `--help` | `Usage:`로 시작하는 사용법을 내고 종료 코드 0으로 끝난다. 점검은 실행하지 않는다. |
| `--json` | 텍스트 대신 JSON을 낸다. |
| `--root PATH` | 작업 트리 점검의 저장소. 기본값은 스크립트가 있는 저장소다. |
| `--ports START-END` | 포트 항목의 범위. 기본값은 `19000-19999`다. 항목 이름은 `ports-19000`으로 유지한다. |

지원하지 않는 옵션은 종료 코드 1이다.

촬영 본편의 명령은 런북을 따른다. 이 스크립트는 그 명령을 대신 실행하지 않는다. `scripts/ci_scenario_roots.py`의 시드 42 대조는 촬영 중 감사 루트 확인에 둔다.
