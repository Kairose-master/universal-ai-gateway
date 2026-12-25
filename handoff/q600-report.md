보안 감사 대상

- `handoff/proposal-marks-priority.md`는 기획서 근거 표시의 파일별 개수, 로컬 근거 후보 28행, 외부 근거 57행을 담는다. 감사자는 로컬 표가 20행 이상인지, 근거 경로가 이 작업 사본에 있는지, `proposal/*.md`가 이 브랜치에서 바뀌지 않았는지를 본다.
- `handoff/q600-report.md`는 기준 SHA, 경로 확인, 인용한 시험의 실행 결과, 변이 검사의 필요 여부를 기록한다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 출력은 `58ea131cbb3d9dc979042f99842c1c06ccfb85b8`이다. `integration/r21`과 `feat/r21-multihost`도 같은 SHA다. `07ce750`은 그 조상이다. 동결일은 2026-12-09다. 작업 사본은 `/workspace/kakao-gateway/wt-q600`이고 브랜치는 `q600-proposal-marks-report`다.

추가 시험은 없다. 속성 ID를 새로 부여하지 않았다. `security/properties.md`는 그대로다.

## 변경

- `handoff/proposal-marks-priority.md`
- `handoff/q600-report.md`

`proposal/*.md`와 `README.md`는 그대로다. 제품 코드 `gateway/gateway`는 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로다. `mesh/rules` 파일을 더하지 않았다.

## 검증

`python3 scripts/proposal_marks.py`와 `python3 scripts/proposal_marks.py --json`의 파일별 개수를 우선순위 문서에 옮겼다. 합계는 외부 83, 운영 48, 기록 시점 58, 근거 필요 108이다.

로컬 근거 후보 28행의 경로를 작업 사본에서 `test -e`로 확인했다. 확인 명령 가운데 파일 검사와 `rg`는 종료 코드 0이었다.

저장소 루트에서 `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest`에 `-q -n 4`를 붙여 표의 게이트웨이 시험 노드를 실행했다. 34개가 통과했다. 대상은 `test_live_p30_propose_installs_no_machine`, `test_live_p83_demo_approval_without_bundle_is_unchanged`, `test_sec_s16_p02_official_scenarios_pass`, `test_ten_runs_identical`, `test_sec_c1_p04_missing_connection_token_refuses_startup`, `test_live_p02_owner_views_follow_flow`, `test_cedar_properties.py`, `test_demo_isolation.py`, `test_demo_mode.py`, `test_mcp_http_missing_token_rejected`다.

`PYTHONPATH=$PWD/gateway:$PWD`로 `mesh/tests/test_scenario_m6.py::test_live_p213_closed_offer_table_quota_and_proposal_hash`와 `mesh/tests/test_scenario_m7.py::test_live_p250_p254_closed_table_and_judge`를 같은 pytest 옵션으로 실행했다. 2개가 통과했다.

공식 시나리오의 같은 시드 재현 시험은 `test_ten_runs_identical` 하나다. 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다. 전체 `scripts/ci_gate.sh --only pytest`는 이번 변경이 핸드오프 문서뿐이어서 실행하지 않았다.

## 감사자가 볼 지점

- `proposal/02_impl_status.md` 44행의 `test_official_scenarios_pass`는 현재 트리에 없다. 우선순위 문서 19행의 확인 명령은 `test_sec_s16_p02_official_scenarios_pass`를 쓴다.
- `gateway/docs/evidence/docker-check.log`에는 S1·S2·S3 seed 42의 통과 기록이 있다. 기획서 58행·90행의 커밋 `800139d1fa766af2283d5049430f0a1c37a7e066`과 시각 19:00:16은 이 파일에 없다. 로그 헤더는 `2026-12-01T11:07:23Z`, 커밋 `bb5a42f16a734ec1c9b1605c0458058000d8513d`다. 감사 루트와 시험 기대값은 바꾸지 않았다.
- `qa/preview/approval.png`, `vape-demo-readonly/`, `Baton-readonly/`, `BlockFlow-readonly/`, 저장소 루트 `.venv`는 이 작업 사본에 없다.

## 커밋

우선순위 문서가 들어간 커밋은 `6b626896c242cf1d10d8a79b18d0e276d4e537bd`다. 이 보고서를 더한 커밋은 `aa874c230c27c1db6d7dfb2534d91c29246a6a2e`다.
