보안 감사 대상

- `gateway/tests/test_scripts_help.py`에서 도움말 종료 코드, 사용법 출력, 새 파일 생성을 확인한다.
- `security/properties.md`에서 LIVE-P504 정의가 한 번만 나오고 시험 노드를 가리키는지 확인한다.
- 아래 수정 목록의 스크립트 14개에서 도움말 처리 뒤의 실행 경로와 기존 출력이 보존되는지 확인한다.
- `handoff/q638-report.md`에서 첫 실행과 수정 후 실행 결과를 대조한다.

작업 시작 시 `integration/r21`은 `6f5673869daf7a0b9786d98f471bdb377bcbace1`이다. `wt-r21`의 HEAD는 `ee464fbaecc419134d452153e54f017b611d4b1e`이다.

## 진입점별 실제 실행

임시 작업 사본에서 처음 50개 진입점을 실행했다. 17개가 실패했다. 임포트 전용 모듈 두 개를 제외한 뒤 48개가 `--help`와 `-h`에서 각각 통과했다.

| 경로 | 최초 `--help` 종료 코드 / 사용법 / 새 파일 | 수정 후 `--help` | 수정 후 `-h` |
| --- | --- | --- | --- |
| `deploy/endpoint_check.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `deploy/env_check.py` | 1 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `deploy/mcp_alias.py` | 0 / 없음 / 없음 | 임포트 전용 | 임포트 전용 |
| `deploy/smoke_local.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `deploy/startup_check.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/gateway/demo.py` | 1 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/builder_preflight.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/demo_flow.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/demo_run.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/endpoint_watch.py` | 2 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/eval_cedar.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/judge_setup.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/live_e2e.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/mcp_http_smoke.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/metrics.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/owner_approve.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/record_demo.py` | 1 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/render_plan_summary.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/replay_audit_root.py` | 2 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/resign_fixtures.py` | 1 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/run_proposer.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/scenario_b3_copurchase.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/scenario_b5_team_notice.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/verify_audit_file.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `gateway/scripts/verify_ir_signatures.py` | 1 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/assistant.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/conductor.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/launch.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/m9_nodes.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/meetup.py` | 0 / 없음 / 없음 | 임포트 전용 | 임포트 전용 |
| `mesh/owner_cli.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/run_demo.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/a2_decision.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/a4_protect.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/b1_handoff.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/b2_deal.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/b4_care.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/b5_notice.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/scenarios/m9_plaza.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `mesh/verify_audit.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/ci_attacks.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/ci_audit_roots.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/ci_gate.sh` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/ci_mutants_sharded.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/ci_scenario_roots.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/final4.sh` | 2 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/metrics.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/metrics_leak_bits.py` | 0 / 없음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/proposal_marks.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |
| `scripts/rerecord_scan.py` | 0 / 있음 / 없음 | 0 / 있음 / 없음 | 0 / 있음 / 없음 |

## 최초 실패 목록

- `deploy/env_check.py`
- `deploy/mcp_alias.py`
- `deploy/smoke_local.py`
- `deploy/startup_check.py`
- `gateway/gateway/demo.py`
- `gateway/scripts/endpoint_watch.py`
- `gateway/scripts/eval_cedar.py`
- `gateway/scripts/metrics.py`
- `gateway/scripts/record_demo.py`
- `gateway/scripts/replay_audit_root.py`
- `gateway/scripts/resign_fixtures.py`
- `gateway/scripts/verify_ir_signatures.py`
- `mesh/meetup.py`
- `scripts/ci_scenario_roots.py`
- `scripts/final4.sh`
- `scripts/metrics.py`
- `scripts/metrics_leak_bits.py`

## 수정한 스크립트

- `deploy/env_check.py`
- `deploy/smoke_local.py`
- `deploy/startup_check.py`
- `gateway/gateway/demo.py`
- `gateway/scripts/endpoint_watch.py`
- `gateway/scripts/eval_cedar.py`
- `gateway/scripts/metrics.py`
- `gateway/scripts/record_demo.py`
- `gateway/scripts/replay_audit_root.py`
- `gateway/scripts/resign_fixtures.py`
- `gateway/scripts/verify_ir_signatures.py`
- `scripts/ci_scenario_roots.py`
- `scripts/final4.sh`
- `scripts/metrics_leak_bits.py`

`scripts/metrics.py`도 첫 실행에서 실패했다. 래퍼가 호출하는 `gateway/scripts/metrics.py`에 도움말을 추가하여 두 진입점을 함께 수정했다. `deploy/mcp_alias.py`와 `mesh/meetup.py`는 임포트 전용 모듈로 확인해 `HELP_EXEMPT`에 추가했다.

시험은 지정된 경로의 파일과 `python -m`으로 실행하는 메시 시나리오, `gateway.demo`를 검사한다. 서버와 임포트 전용 모듈 26개의 제외 사유를 `HELP_EXEMPT`에 적었다. 셸 스크립트의 검사 범위는 지정된 `scripts/*.sh`다. 스크립트는 현재 파일을 복사한 임시 작업 사본에서 실행하며, 운영 환경 변수와 자격 증명을 전달하지 않는다.

변이 검사는 필요하지 않다. 제품 패키지의 `gateway/gateway/demo.py`는 `python -m gateway.demo`의 도움말 분기만 추가했다. 집행·인증 경로, 시나리오 핀, 기존 시험 기대값의 변경은 없다.

## 커밋

- 전수 시험과 LIVE-P504 `b366cc3c0fa7ac2cd9716745a7d164e628dabfbe`
- 도움말 수정과 임포트 전용 제외 `47dff82b73d90bfc3d30e6cd9093eb8e2ad3b254`
- 진입점별 결과와 감사 지점 `b9d87b44ffca63972f89b6d753fdcac7c8220280`

## 시험 결과

| 실행 | 결과 |
| --- | --- |
| `test_scripts_help.py`, `test_readme_commands_exist.py`, `test_doc_commands_dryrun.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 4워커로 실행 | 131개 통과 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests -q -n 4` | 종료 코드 0 |
| `GATE_JOBS=2 scripts/ci_gate.sh --only pytest` | 1514개 통과, 1개 건너뜀, 29개 예상 실패, 종료 코드 0 |
| `python scripts/ci_audit_roots.py` | 공식 S1~S3 q94 감사 루트 3개 일치 |
| `test_meetup_multisign_only.py::test_live_p413_same_seed_scenario_roots_match_pins`를 4워커로 실행 | M1과 M3~M9에서 시드 42의 두 실행이 기존 핀과 일치 |
| `security/properties.md`의 LIVE-P504 정의 행 조회 | 1행 |
| `git diff --check 6f56738` | 종료 코드 0 |

별도의 4워커 pytest 게이트는 세 번 실행했다. 각 실행에서 서로 다른 시험 한 건이 실패했다.

1. `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`에서 기존 서명 서버의 종료 대기가 30초를 넘었다. 이 시험만 다시 실행했을 때 통과했다.
2. `test_live_p68_offline_rejects_changed_chain`에서 감사 파일 검증 하위 프로세스가 10초를 넘었다.
3. `test_p909_v1_sepolia_same_seed_repeats_the_audit_root`의 두 번째 실행에서 `pass`가 거짓이었다. 루프백 시험 서버가 `BrokenPipeError`를 기록했다.

동시 실행 수를 2로 줄인 게이트에서 세 시험을 포함한 전체 게이트가 통과했다. 해당 세 시험의 기대값과 시나리오 핀은 변경하지 않았다.
