보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/owner_cli.py` | 노드 이벤트 조회, 출력 허용 필드, 종료 코드 |
| `mesh/tests/test_owner_history.py` | 시간순, 필터, 한도, 토큰 부재, 재실행 출력 |
| `security/properties.md` | 새 속성 정의와 시험 노드 연결 |
| `handoff/owner-cli-history.md` | 호출 방법과 오류 처리 |
| `handoff/q716-report.md` | 기준과 실측 결과 |

작업 시작의 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. 동결일은 2026-12-09다.

## 기존 명령

| 명령 | 필수 인자 | 선택 인자 | 동작 |
| --- | --- | --- | --- |
| `sign-declass` | `--bundle`, `--proposal` | `--out`, `--rule`, `--slot` | 주인의 기밀 해제 제안에 서명한다. 출력 경로의 기본값은 제안 옆 `approval.json`이다. |
| `sign-meetup` | `--bundle`, `--intent`, `--out` | 없음 | 제안의 관련 주인 집합에 포함된 주인이 모임 제안에 서명한다. |

두 명령은 서명을 권한 0600 파일에 쓰고 표준 출력에는 결과 JSON을 쓴다. LIVE-P532는 하위 명령 누락과 알 수 없는 명령에서 2, 묶음 디렉터리 부재에서 1, 토큰 표 부재에서 2를 검증한다. 오류는 원인과 조치를 한 문장씩 안내한다.

## CLI 실측

임시 묶음의 기록을 `AuditChain.append`로 생성했다. 짝수 순번은 `private.write` 허용, 홀수 순번은 `private.read` 거부다. 각 입력에서 `python -m mesh.owner_cli history --bundle DIR/owner-A`를 같은 옵션으로 두 번 실행했다. 표의 줄바꿈은 `<br>`, 탭은 공백으로 표시했다.

| 입력 | 옵션 | 출력 위치와 본문 | 종료 코드 | 두 실행 바이트 일치 |
| --- | --- | --- | --- | --- |
| 0건 | 기본 | stderr<br>`개인 노드의 감사 기록이 비어 있다. 노드에 활동이 기록된 뒤 다시 조회한다.` | 1 | 일치 |
| 3건 | 기본 | stdout<br>`번호 종류 요약`<br>`0 private.write 허용`<br>`1 private.read 거부`<br>`2 private.write 허용` | 0 | 일치 |
| 50건, 기본 한도 20 | 기본 | stdout<br>`번호 종류 요약`<br>`30 private.write 허용`<br>`31 private.read 거부`<br>`32 private.write 허용`<br>`33 private.read 거부`<br>`34 private.write 허용`<br>`35 private.read 거부`<br>`36 private.write 허용`<br>`37 private.read 거부`<br>`38 private.write 허용`<br>`39 private.read 거부`<br>`40 private.write 허용`<br>`41 private.read 거부`<br>`42 private.write 허용`<br>`43 private.read 거부`<br>`44 private.write 허용`<br>`45 private.read 거부`<br>`46 private.write 허용`<br>`47 private.read 거부`<br>`48 private.write 허용`<br>`49 private.read 거부` | 0 | 일치 |
| 종류 필터 | `--kind private.write --limit 0 --json` | stdout<br>`[{"seq": 0, "kind": "private.write", "summary": "허용"}, {"seq": 2, "kind": "private.write", "summary": "허용"}]` | 0 | 일치 |
| 모르는 종류 | `--kind invalid-kind` | stderr<br>`알 수 없는 기록 종류다. 알려진 종류 중 하나를 지정한다 (audit.read, declassify.commit, declassify.request, private.read, private.write, unknown).` | 2 | 일치 |
| 파일 없음 | 기본 | stderr<br>`개인 노드의 감사 기록 파일이 없다. 노드가 활동을 기록한 뒤 다시 조회한다.` | 1 | 일치 |

## 구현과 회귀 확인

- 주인 묶음의 소유자에 해당하는 개인 노드를 토폴로지에서 찾는다. `load_records`로 각 레코드의 해시를 확인하고, 노드 ID·실행 ID·연속 순번을 검증한다. 감사 순번은 기존 기록의 시간 순서를 나타낸다.
- 명령 누락과 알 수 없는 명령의 기존 조치 문구는 LIVE-P532의 기대값과 일치한다. 새 명령은 최상위 `--help`에 표시된다. 서명 CLI의 직접 호출, 잘못된 주인과 규칙의 서명 거부, MCP 승인 파일, 시나리오의 서명 결과에 대한 기존 검사를 검토했다.
- M1을 시드 42로 실행했다. 18단계, 노드 감사 루트 4개, 교차 연결 14개를 `mesh.verify_audit --expect mesh/fixtures/m1-state.sample.json`으로 검증했다. 같은 실행의 A 주인 묶음에서 `history --limit 3 --json`으로 순번 6–8을 조회했다.
- `scripts/ci_audit_roots.py` 결과는 `ROOTS 3/3 match`다. 공식 q94 루트의 접두사는 S1 `27183bff`, S2 `5a57d162`, S3 `3f48bae7`이다.
- `test_owner_history.py`, `test_owner_cli_errors.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 함께 `-q -n 4`로 실행해 종료 코드 0을 확인했다.
- 변이 검사는 `gateway/gateway` 제품 코드 변경이 없어 필요하지 않다.

## 작업 커밋

| SHA | 내용 |
| --- | --- |
| `73b989fa026d8112d14795c41009b4aaad03f3fc` | 기준과 기존 명령 표 |
| `c2e8642f842f080da4f620d08b05002e8cb9d444` | 조회 명령 구현 |
| `53db20cfe38fd96bc7f18e6c267bb32715fdf52a` | CLI 실측 표 |
| `64234520c95cbce33e1fdc2cb4d702850630b343` | 시험과 LIVE-P557 정의 |
| `9f1138829decb9d114fcbccbeaab32bd400dc1a4` | 사용법과 수용 대상 네 파일을 모두 포함하는 커밋 |

## 전체 시험

- `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`는 121건 통과, 종료 코드 0이다. 기존 규칙 레지스트리 시험을 포함한다.
- `scripts/ci_gate.sh --only pytest` 첫 실행은 1610건 통과, 1건 실패, 1건 건너뜀이다. LIVE-P542 시험에서 `scripts/ci_scenario_roots.py --json B3 M8-kakao`의 첫 JSON 실행이 종료 코드 1을 반환했다. 당시 하위 명령의 출력은 게이트 로그에 기록되지 않았다. 같은 명령을 다시 실행하니 고정 루트 2개가 모두 일치했고 LIVE-P542 시험의 격리 실행도 통과했다.

- 같은 pytest 게이트를 단독으로 재실행했다. 1611건 통과, 0건 실패, 1건 건너뜀으로 종료 코드 0과 `OVERALL: PASS`를 확인했다. 첫 시험 결과를 기록한 커밋은 `e0e7050a3b8be4f10d2861e00a8490f12f2d5316`이다.

공식 감사 루트 확인을 기록한 커밋은 `0396ee40cf472543ea72db76ed4b25196b34e79a`다.
