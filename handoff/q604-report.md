보안 감사 대상

- 변경 파일은 `scripts/final4.sh`, 검증 기록은 `handoff/q604-report.md`다.
- 감사 지점은 두 TMPDIR의 pytest 소요 시간과 기존 합격 판정 및 종료 코드다.
- 작업 시작 기준 `integration/r21` 및 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다.
- 동결일은 2026-12-09다.
- (속성 ID 없음)
- 변이 검사는 제품 코드 변경이 없어 필요하지 않다.
- 스크립트 변경 커밋은 `12eee892c4b7c8841ce4b6940e9014e4156639f5`이다.
- `bash -n scripts/final4.sh`와 `git diff --check`가 통과했다. 모의 명령으로 두 실행의 요약 파일과 최종 로그, 성공 시 종료 코드 0과 pytest 실패 시 종료 코드 1을 확인했다.
- `test_freeze_checklist_steps.py`, `test_doc_commands_dryrun.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`가 모두 통과했다.
- `final4.sh`에 `--only` 옵션이 없어 현재 작업 팁에서 기본 TMPDIR로 gateway pytest를 직접 한 번 실행했다. `-n 4`, `--durations=15`, `-m "not mutation"`을 적용했다. 1488개 통과, 1개 건너뜀, 29개 예상 실패, 1개 실패였다. P19 시험에서는 중복 signer 프로세스가 20초 안에 종료되지 않았다. stderr에 `Address already in use`도 기록됐다. 해당 시험만 다시 실행했을 때는 통과했다.
- 이번 실행에서 README 명령 시험은 6.87초, C11 누출량 시험은 2.48초였으며 두 시험 모두 통과했다.

## slow-tests.txt 상위 10개 기록

```text
느린 시험 상위 15 (pytest default)
23.24s call     tests/live/test_p19_isolation.py::test_p19_signer_recovers_stale_socket_and_preserves_live_listener
9.60s call     tests/test_scenario_roots.py::test_live_p420_scenario_variant_roots_match_twice
6.87s call     tests/test_readme_commands_exist.py::test_readme_commands_exist
6.07s call     tests/live/test_c4_session_split.py::test_p61_session_scope_survives_f5_lock_release
4.70s call     tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned
4.50s call     tests/test_audit_request_pins.py::test_live_p491_audit_request_pins
4.13s call     tests/test_pins_inventory.py::test_live_p496_pins_inventory
4.04s call     tests/test_doc_commands_dryrun.py::test_live_p471_doc_command[freeze-property-references]
3.51s call     tests/test_demo_harness.py::test_x1_result_hash
3.07s call     tests/live/test_live_judge_flow.py::test_live_p38_e2e_audit_roots_reproduce
```
