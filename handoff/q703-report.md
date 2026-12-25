보안 감사 대상

- `deploy/smoke_local.py`의 단계 선택, 이름 검증, 출력 경로를 확인한다.
- `deploy/tests/test_smoke_only.py`의 실행 순서, 선택 개수, 오류 코드, 출력 재현성을 확인한다.
- `deploy/BUILDER.md`의 사용법을 확인한다.
- `security/properties.md`의 LIVE-P544 정의와 시험 노드 연결을 확인한다.

작업 시작 시점 `integration/r21`은 `7711c44c2818654315bcb226cf920002f5461f1f`이다.
`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b725dbc8b5d7aa02f86767234a83cd8fbce6eef3`이다.

## 실행 결과

저장소 루트에서 `/home/box/gate-venv-t/bin/python deploy/smoke_local.py`에 표의 인자를 붙여 실행했다. 각 출력 열에서 줄바꿈은 줄 단위로 표시했다.

| 인자 | 종료 코드 | 표준 출력 | 표준 오류 |
| --- | ---: | --- | --- |
| `--list` | 0 | `mcp`<br>`S1`<br>`S2`<br>`S3`<br>`interleaved` | 없음 |
| `--only S2` | 0 | `S2 body_sha256=db8a34a576e90072014cd5cef34befc3d5d8334976b780fd533404d9fadd1a82 audit_root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` | 없음 |
| `--only S3 --only S1` | 0 | `S1 body_sha256=f9b78320636c1841bf7ec9813f4af0843df48079898400684e53128bcebe6af5 audit_root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`<br>`S3 body_sha256=e8000af114bd1749fe554482f22ae176139380b50d3341e12d5a21870df43c1f audit_root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` | 없음 |
| `--only unknown` | 2 | 없음 | `usage: smoke_local.py [-h] [--json] [--list] [--only NAME]`<br>`smoke_local.py: error: argument --only: invalid choice: 'unknown' (choose from mcp, S1, S2, S3, interleaved)` |
| `--only mcp --json` | 0 | `{"ok":true,"checks":[{"name":"mcp","ok":true,"reason":"PASS healthz=200 mcp_without_bearer=401 oversized_body=413 unknown_path=404 demo_run=404"}],"surfaces":{"mcp":[{"name":"GET /healthz (200)","method":"GET","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"HEAD /healthz (200)","method":"HEAD","path":"/healthz","expected_status":200,"status":200,"ok":true},{"name":"GET /health (200)","method":"GET","path":"/health","expected_status":200,"status":200,"ok":true},{"name":"POST /mcp (401)","method":"POST","path":"/mcp","expected_status":401,"status":401,"ok":true},{"name":"POST /demo/run (404)","method":"POST","path":"/demo/run","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/state (404)","method":"GET","path":"/demo/state","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/health (404)","method":"GET","path":"/demo/health","expected_status":404,"status":404,"ok":true},{"name":"GET /demo/approval (404)","method":"GET","path":"/demo/approval","expected_status":404,"status":404,"ok":true},{"name":"GET /admin (404)","method":"GET","path":"/admin","expected_status":404,"status":404,"ok":true},{"name":"GET /docs (404)","method":"GET","path":"/docs","expected_status":404,"status":404,"ok":true},{"name":"GET /healthz (400)","method":"GET","path":"/healthz","expected_status":400,"status":400,"ok":true}]},"summary":{"passed":1,"failed":0}}` | 없음 |

선택 이름은 기존 JSON 결과의 단계 이름을 사용한다. 여러 이름을 역순으로 지정해도 기존 순서대로 실행하며 같은 이름을 반복하면 한 번 실행한다. 데모 단계에는 빌더 준비와 데모 표면 점검이 선행된다. `interleaved`를 선택하면 해당 점검 안에서 S1·S2·S3를 교차 호출한다.

기준 커밋과 변경 후 스크립트를 같은 작업 사본에서 각각 실행해 비교했다. 기본 실행은 표준 출력 649바이트, `--json` 단독 실행은 표준 출력 3325바이트가 일치했다. 두 경우 모두 종료 코드 0이고 표준 오류는 비어 있었다. 공식 S1~S3 핀 값, M1 18단계 감사 루트와 기존 시험 기대값은 기준 커밋과 동일하다.

## 커밋

- 보고서 초안 `87760032711082aeeba5474e80276b3d69718860`
- LIVE-P544 시험 `08855acc1cab1a5ea6632d907195b54577498f70`
- 단계 필터 구현, 사용법, 속성 정의 `0f36d1f2662715007fd4ebac525d421f4a23d2c0`
- Python 버전별 오류 메시지 인용부호 차이를 반영한 시험 수정 `2e0ba32f23829c188f3857a65b877482b287cb8a`

`gateway/gateway` 제품 코드 변경이 없어 변이 검사는 불필요하다.

## 시험 결과

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 72개 통과, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 117개 통과, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1608개 통과, 1개 실패, 1개 건너뜀, 예상 실패 29개, 종료 코드 1 |

전체 게이트에서 `gateway/tests/test_docs_whitespace.py::test_live_p519_docs_whitespace`가 실패했다. `handoff/builder-deploy-checklist-run.md` 63행과 68행 끝에 기준 커밋부터 공백이 남아 있다. 해당 문서의 Git 블롭은 기준 커밋과 일치한다. 게이트 로그는 `/tmp/tmp.ZPIMTOZMtM/pytest.log`에 있다.

CLI 실측 표를 기록한 커밋은 `6d3e9fce15dc42b321843bf534007077a3bf6af5`이다.
