보안 감사 대상

- `handoff/scenario-timing-matrix.md`의 런, 회차, 소요 초, 감사 루트 앞 16자, 일치, 런별 최소·최대·중앙값을 본다.
- 같은 시드에서 루트가 갈라지거나 소요가 중앙값의 3배를 넘는 런이 있는지 본다.
- M1 18단계 감사 루트, 공식 S1~S3 q94 핀, `scripts/scenario_roots.json`이 기준 커밋과 같은지 본다.
- `handoff/q677-report.md`는 이 보고서이다.

## 변경 파일

- `handoff/scenario-timing-matrix.md`
- `handoff/q677-report.md`

제품 코드, `security/properties.md`, 핀, 시험 기대값은 이 브랜치에 없다.

## 감사자가 봐야 할 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `5b03e78718635c438800cd586cceb6ba482e3154`이다. 이 커밋은 그때의 `integration/r21` HEAD이고 `feat/r21-multihost`와 같다. `f10a873`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q677`, 브랜치는 `q677-scenario-timing-matrix`이다. push하지 않았다. 동결일은 2026-12-09이다.

[시간 표](scenario-timing-matrix.md)는 `scripts/ci_scenario_roots.py`의 런 13개와 공식 S1~S3, M1을 시드 42로 세 번씩 실행한 결과이다. 회차는 51행이고 종료 코드는 모두 0이다. 감사 루트 앞 16자는 세 회차가 같고 핀과 같다. 소요가 중앙값의 3배를 넘는 회차는 없다. 최대를 중앙값으로 나눈 값 가운데 가장 큰 것은 S1과 M4의 1.154이다. 이 조건에 해당하는 런이 없어 원인 조사와 그 조건의 재실행은 없다.

M1 첫 세 회차는 `python -m mesh.run_demo`가 모듈을 `__main__`으로 실행해 19000번대 포트 래퍼가 빠졌다. 그 회차의 감사 루트는 핀과 같았고 소요는 2.463초, 2.540초, 2.565초였다. 표의 M1은 래퍼를 적용해 09:50:14 +0900부터 09:50:22 +0900까지 다시 실행한 값이다. 포트는 `127.0.0.1`의 19000–19011이다.

노드를 띄우는 런의 관측 포트는 `127.0.0.1`의 19000–19122이다. 시나리오가 노드를 닫았고 측정 프로세스 그룹에 남은 PID는 없었다. 다른 프로세스는 종료하지 않았다. S1~S3와 B3 계열은 수신 포트를 열지 않았다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `handoff/`는 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`의 검사 대상 밖이라 `security/properties.md`는 바꾸지 않았다. 같은 시드로 두 번 돌려 감사 루트가 같은 확인은 기존 `mesh/tests/test_demo.py`의 `test_live_p116_two_demo_runs_have_same_roots_and_steps` 한 건으로 둔다.

`gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 변이 단계의 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 시험

같은 시드 감사 루트 시험, M1과 공식 S1~S3 핀 시험, 문서 속성 ID 두 검사, 보고서 머리 문구, 보고서 SHA, handoff 링크, 문서 공백 시험을 `/home/box/gate-venv-t/bin/python -m pytest … -q -n 4`로 실행했다. 진행 표시 126건이 모두 점이고 종료 코드는 0이다. 출력은 `/tmp/q677-runs/pytest-targeted.txt`이다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 2026-12-04 09:53:43 +0900에 시작해 09:55:28 +0900에 끝났다. pytest는 105초에 PASS이고 1609 passed, 0 failed, 1 skipped, 0 errors이다. OVERALL은 PASS이다. 로그는 `/tmp/tmp.vRapLhCodT`이다. mutants 단계는 `--only pytest`로 건너뛰었다.

## 커밋

- 보고서 초안 `5ddb561bdb65f3bec91580ca12568106e18066eb`
- 시간 표 `a4cb39a2acf5a5e34863bdc1f657f61b2abb4b7d`
- 보고서 본문 `1118936c071c89fa8611a41b3cebcae7ab2216c6`
