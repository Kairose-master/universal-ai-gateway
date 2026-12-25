보안 감사 대상

- 변경 파일은 `handoff/clean-clone-repro-1204.md`, `README.md`, `handoff/q632-report.md`다.
- 감사자는 [재현 기록](clean-clone-repro-1204.md)의 1·2·3단계 표가 `/tmp/q632-work/<단계>.log`의 초·종료 코드와 같은지 본다. README 13–16행의 설치 네 줄은 32행 게이트 실패와 34행 통과의 원인과 맞아야 한다. 공식 S1~S3 핀과 M1 18단계 감사 루트는 기대값 그대로다.
- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `72748be6854b4b15504800098026dc45dfb94617`이다. 이 커밋은 `6f56738`의 자손이다. 동결일은 2026-12-09다. 복제본 `/tmp/q632-clone`의 HEAD도 같다.
- 속성 ID는 (속성 ID 없음)이다. 제품 코드(`gateway/gateway`)를 바꾸지 않아 변이 검사(`handoff/hr/mutlock2.sh`)는 불필요하다. 시나리오 확인은 공식 S1~S3를 같은 시드 42로 두 번 실행해 감사 루트가 같은지 보는 한 가지이고, 두 회차 모두 q94 핀과 같다.
- M1은 18단계, 노드별 감사 루트가 `mesh/fixtures/m1-state.sample.json`과 같다. `scripts/ci_scenario_roots.py` 13개 런은 모두 `감사 루트 일치`다.
- README 설치만으로는 게이트 pytest가 실패한다. 실패는 `tests/test_doc_commands_dryrun.py`의 `freeze-property-references`가 `xdist`를 찾지 못한 한 건이다. `pytest-xdist` 설치 뒤 `GATE_PYTHON=/tmp/q632-venv/bin/python scripts/ci_gate.sh --skip-mutants`는 `OVERALL: PASS`(1493 passed, 23 skipped)다. README에 더한 항목은 `pytest-xdist`, gitleaks 8.28.0, `git`과 전체 이력, `flock`이다.
- 작업 사본에서 문서·속성 시험 여섯 파일은 `/home/box/gate-venv-t/bin/python -m pytest ... -q -n 4` 종료 코드 0이다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1515 passed, 1 skipped, 0 failed, `OVERALL: PASS`다.
- 커밋은 `e5e11056ab36f93ab2a2bbe179f1436d752a178d`(보고서 초안), `4f6a97244baf63a8fc345cafee3a088ad979f831`(재현 기록), `bc2767898ab107b6f8c88449c98de4fdec3fb4e3`(README), `8a5170d399a4eb7e7cc5f7db2acb7177f661ea6c`(보고서 본문), `20a3d380088a8bad71cefcd96828d14068b8b2fb`(본문 SHA 기록)이다.
- 브랜치는 `q632-clean-clone-repro`다. push하지 않았다.
