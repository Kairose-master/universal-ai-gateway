보안 감사 대상

- `mesh/launch.py`의 토폴로지 순회, TCP 연결 및 헬스 코드 수집, 출력 필드를 확인한다.
- `mesh/tests/test_launch_status.py`의 노드 종료 판정과 JSON 재현성 시험을 확인한다.
- `mesh/README.md`의 사용법과 `security/properties.md`의 LIVE-P540 시험 연결을 확인한다.
- `handoff/q699-report.md`에 실행 결과를 기록한다.

기준 `integration/r21`은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `80f10e647a1397b111598bdbd3335bd6ab253bb1`이다. 기준은 `f10a873`을 포함한다.

## 루프백 실측

모든 노드는 127.0.0.1에 바인드했다. private-B를 종료하고 종료를 기다린 뒤 두 번째 출력을 수집했다. 각 실행에서 시작한 PID만 종료하고 회수했다.

### HTTP

`init --out DIR --scheme http --port-gateway 19680 --port-shared 19681 --port-private-a 19682 --port-private-b 19683`로 묶음을 만들고 `mesh.node`로 노드 네 개를 실행했다. PID는 게이트웨이 3626123, 공용 3626125, private-A 3626126, private-B 3626129다.

네 노드 기동 상태에서 실행했다.

```text
$ python -m mesh.launch status --dir DIR
노드            포트   응답  코드
gateway       19680  예  200
private-A     19682  예  200
private-B     19683  예  200
shared        19681  예  200
종료 코드 0
$ python -m mesh.launch status --dir DIR --json
[{"node": "gateway", "port": 19680, "responds": true, "code": 200}, {"node": "private-A", "port": 19682, "responds": true, "code": 200}, {"node": "private-B", "port": 19683, "responds": true, "code": 200}, {"node": "shared", "port": 19681, "responds": true, "code": 200}]
종료 코드 0
```

private-B 종료 상태에서 실행했다.

```text
$ python -m mesh.launch status --dir DIR
노드            포트   응답  코드
gateway       19680  예  200
private-A     19682  예  200
private-B     19683  아니오  -
shared        19681  예  200
종료 코드 1
$ python -m mesh.launch status --dir DIR --json
[{"node": "gateway", "port": 19680, "responds": true, "code": 200}, {"node": "private-A", "port": 19682, "responds": true, "code": 200}, {"node": "private-B", "port": 19683, "responds": false, "code": null}, {"node": "shared", "port": 19681, "responds": true, "code": 200}]
종료 코드 1
```
### HTTPS

`init --out DIR --scheme https --port-gateway 19780 --port-shared 19781 --port-private-a 19782 --port-private-b 19783`로 묶음을 만들고 `mesh.node`로 노드 네 개를 실행했다. PID는 게이트웨이 3626477, 공용 3626478, private-A 3626479, private-B 3626480다.

네 노드 기동 상태에서 실행했다.

```text
$ python -m mesh.launch status --dir DIR
노드            포트   응답  코드
gateway       19780  예  200
private-A     19782  예  200
private-B     19783  예  200
shared        19781  예  200
종료 코드 0
$ python -m mesh.launch status --dir DIR --json
[{"node": "gateway", "port": 19780, "responds": true, "code": 200}, {"node": "private-A", "port": 19782, "responds": true, "code": 200}, {"node": "private-B", "port": 19783, "responds": true, "code": 200}, {"node": "shared", "port": 19781, "responds": true, "code": 200}]
종료 코드 0
```

private-B 종료 상태에서 실행했다.

```text
$ python -m mesh.launch status --dir DIR
노드            포트   응답  코드
gateway       19780  예  200
private-A     19782  예  200
private-B     19783  아니오  -
shared        19781  예  200
종료 코드 1
$ python -m mesh.launch status --dir DIR --json
[{"node": "gateway", "port": 19780, "responds": true, "code": 200}, {"node": "private-A", "port": 19782, "responds": true, "code": 200}, {"node": "private-B", "port": 19783, "responds": false, "code": null}, {"node": "shared", "port": 19781, "responds": true, "code": 200}]
종료 코드 1
```

## 시험 및 커밋

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4` | 107개 통과. LIVE-P540, preflight, 규칙 레지스트리, M1 감사 루트 비교를 포함한다. |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 종료 코드 0. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 게이트 PASS. 1609개 통과, 1개 건너뜀, 실패와 오류 0개. |
| `git diff --check 2fc72c85` | 종료 코드 0. |

기존 mesh 시험의 기대값과 M1·공식 S1~S3 핀 파일은 기준과 같다. 변경 범위에 `gateway/gateway` 제품 코드가 없어 변이 검사는 필요하지 않다.

기능 커밋은 `4af2527317a359e1e8fd1040c89157999360176d`다. 시험·속성·사용법 커밋은 `c9ff61b11a876e1db3a4edfc2ea1f296d31ea39d`다. 실측 기록까지 포함한 커밋은 `a8c7d31959471a54dcfadb2b10423cf77ace951f`다.
